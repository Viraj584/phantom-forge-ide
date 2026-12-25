use super::*;
use std::{
    os::unix::{fs::PermissionsExt, process::ExitStatusExt},
    process::Stdio,
};
use tokio::{
    io::{AsyncReadExt, AsyncWriteExt},
    process::Command,
};
pub fn tool(name: &str) -> Option<PathBuf> {
    env::split_paths(&env::var_os("PATH")?)
        .map(|p| p.join(name))
        .find(|p| {
            p.is_absolute()
                && p.is_file()
                && p.metadata()
                    .is_ok_and(|m| m.permissions().mode() & 0o111 != 0)
        })
}
const LANGS: [(&str, &str, &str, &str, &str); 6] = [
    (
        "c",
        "C",
        "c",
        "gcc",
        "#include <stdio.h>\nint main(void){puts(\"Hello\");return 0;}",
    ),
    (
        "cpp",
        "C++",
        "cpp",
        "g++",
        "#include <iostream>\nint main(){std::cout << \"Hello\\n\";}",
    ),
    (
        "rust",
        "Rust",
        "rs",
        "rustc",
        "fn main(){println!(\"Hello\");}",
    ),
    ("python", "Python", "py", "python3", "print('Hello')"),
    (
        "javascript",
        "JavaScript",
        "js",
        "node",
        "console.log('Hello');",
    ),
    (
        "asm_x86_64",
        "x86-64",
        "s",
        "as ld",
        ".global _start\n.text\n_start:\n mov $60,%rax\n xor %rdi,%rdi\n syscall\n",
    ),
];
pub fn languages() -> V {
    V::Array(LANGS.iter().enumerate().map(|(i,(id,name,ext,tools,example))|{
 let missing:Vec<_>=tools.split_whitespace().chain(["bwrap"]).filter(|s|tool(s).is_none()).collect();
 json!({"id":id,"name":name,"extensions":[ext],"mode":if i<3{"compile"}else if i==5{"assemble"}else{"interpret"},"available":missing.is_empty(),"missing_tools":missing,"opt_levels":if i<3{vec!["-O0","-O2","-O3"]}else{vec!["-O0"]},"xray":i<3,"debug":i==0||i==5,"example":example})
}).collect())
}
struct Job {
    dir: tempfile::TempDir,
    start: Instant,
    timeout: Duration,
    out: Vec<u8>,
    err: Vec<u8>,
    timed: bool,
    truncated: bool,
    code: Option<i32>,
    signal: Option<i32>,
    stage: &'static str,
}
impl Job {
    async fn invoke(
        &mut self,
        stage: &'static str,
        program: &str,
        args: &[&str],
        input: &str,
        sanitizer_mode: bool,
    ) -> R<bool> {
        self.stage = stage;
        self.code = None;
        self.signal = None;
        let mut executable = if program == "./app" {
            PathBuf::from(program)
        } else {
            tool(program).ok_or(UNAVAILABLE)?
        };
        let mut cmd = Command::new(tool("bwrap").ok_or(UNAVAILABLE)?);
        for dir in ["/bin", "/lib", "/lib64"] {
            if let Ok(link) = fs::read_link(dir) {
                cmd.arg("--symlink").arg(link).arg(dir);
            } else if Path::new(dir).is_dir() {
                cmd.args(["--ro-bind", dir, dir]);
            }
        }
        if matches!(program, "rustc" | "clippy-driver")
            && executable.canonicalize()?.ends_with("rustup")
        {
            static SYSROOT: std::sync::OnceLock<Option<PathBuf>> = std::sync::OnceLock::new();
            let root = SYSROOT
                .get_or_init(|| {
                    let rustc = tool("rustc")?;
                    let output = std::process::Command::new(&rustc)
                        .env_remove("PHANTOM_SESSION_TOKEN")
                        .args(["--print", "sysroot"])
                        .output()
                        .ok()?;
                    output
                        .status
                        .success()
                        .then(|| PathBuf::from(String::from_utf8_lossy(&output.stdout).trim()))
                })
                .as_ref()
                .ok_or(UNAVAILABLE)?;
            cmd.arg("--ro-bind").arg(root).arg("/rust");
            executable = PathBuf::from(format!("/rust/bin/{program}"));
        }
        cmd.env_clear()
            .env("PATH", "/usr/bin:/bin")
            .env("HOME", "/tmp")
            .env("LANG", "C.UTF-8");
        if sanitizer_mode {
            cmd.env("ASAN_OPTIONS", "detect_leaks=0:color=never")
                .env("UBSAN_OPTIONS", "print_stacktrace=1:halt_on_error=1:color=never");
        }
        cmd.args([
                "--die-with-parent",
                "--unshare-all",
                "--new-session",
                "--ro-bind",
                "/usr",
                "/usr",
                "--dev",
                "/dev",
                "--proc",
                "/proc",
                "--tmpfs",
                "/tmp",
                "--bind",
            ])
            .arg(self.dir.path())
            .args(["/work", "--chdir", "/work", "--"])
            .arg(executable)
            .args(args)
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .kill_on_drop(true);
        unsafe {
            cmd.pre_exec(move || {
                let mut limits: Vec<(libc::__rlimit_resource_t, u64)> = vec![
                    (libc::RLIMIT_CPU, 32),
                    (libc::RLIMIT_FSIZE, 64 << 20),
                    (libc::RLIMIT_NPROC, 2048),
                    (libc::RLIMIT_CORE, 0),
                ];
                if !sanitizer_mode {
                    limits.push((libc::RLIMIT_AS, 8 << 30));
                }
                for (kind, n) in limits {
                    if libc::setrlimit(
                        kind,
                        &libc::rlimit {
                            rlim_cur: n,
                            rlim_max: n,
                        },
                    ) != 0
                    {
                        return Err(io::Error::last_os_error());
                    }
                }
                Ok(())
            });
        }
        let mut child = cmd.spawn().map_err(|_| UNAVAILABLE)?;
        let (mut stdin, mut stdout, mut stderr) = (
            child.stdin.take().unwrap(),
            child.stdout.take().unwrap(),
            child.stderr.take().unwrap(),
        );
        let bytes = input.as_bytes().to_owned();
        tokio::spawn(async move {
            let _ = stdin.write_all(&bytes).await;
        });
        let mut x = [0; 8192];
        let mut y = [0; 8192];
        let (mut a, mut b) = (true, true);
        let deadline = tokio::time::Instant::from_std(self.start + self.timeout);
        while a || b {
            let (bytes, dest) = tokio::select! {
            n=stdout.read(&mut x),if a=>{let n=n?;a=n>0;(&x[..n],&mut self.out)},
            n=stderr.read(&mut y),if b=>{let n=n?;b=n>0;(&y[..n],&mut self.err)},
            _=tokio::time::sleep_until(deadline)=>{self.timed=true;break}
            };
            dest.extend_from_slice(bytes);
            let excess = (self.out.len() + self.err.len()).saturating_sub(1 << 20);
            if excess > 0 {
                let buf = if std::ptr::eq(bytes.as_ptr(), x.as_ptr()) {
                    &mut self.out
                } else {
                    &mut self.err
                };
                buf.truncate(buf.len() - excess);
                self.truncated = true;
                break;
            }
        }
        if !self.timed && !self.truncated {
            if let Ok(status) = tokio::time::timeout_at(deadline, child.wait()).await {
                let status = status?;
                self.code = status.code();
                self.signal = status.signal();
                if !status.success() && self.err.starts_with(b"bwrap:") {
                    return Err(UNAVAILABLE);
                }
                return Ok(status.success());
            }
            self.timed = true;
        }
        let _ = child.kill().await;
        Ok(false)
    }
}
fn diagnostics(stderr: &str) -> Vec<V> {
    let re = regex::Regex::new(r#"main\.\w+(?::|", line )(\d+)(?::(\d+))?"#).unwrap();
    let mut pos = (None, None);
    let mut result = vec![];
    let mut rust = None;
    for line in stderr.lines().take(5000) {
        if let Some(c) = re.captures(line) {
            pos = (
                c[1].parse::<usize>().ok(),
                c.get(2).and_then(|s| s.as_str().parse::<usize>().ok()),
            );
            if line.contains("-->") {
                if let Some(i) = rust.take() {
                    let v: &mut V = &mut result[i];
                    v["line"] = json!(pos.0);
                    v["col"] = json!(pos.1);
                }
                continue;
            }
        }
        let lower = line.to_lowercase();
        let Some(severity) = ["error", "warning", "note"]
            .into_iter()
            .find(|s| lower.contains(&format!("{s}:")) || lower.starts_with("error["))
        else {
            continue;
        };
        if line.starts_with("error[") || line.starts_with("warning:") || line.starts_with("error:")
        {
            rust = Some(result.len());
        }
        result.push(json!({"severity":severity,"line":pos.0,"col":pos.1,"message":line}));
        if result.len() == 100 {
            break;
        }
    }
    result
}
fn mapped(text: &str, file: &str) -> Vec<V> {
    let mut ids = std::collections::HashSet::new();
    let mut line = None;
    text.lines()
        .take(50000)
        .map(|s| {
            let mut parts = s.split_whitespace();
            match parts.next() {
                Some(".file")
                    if s.contains(&format!("\"{file}\"")) || s.contains(&format!("/{file}\"")) =>
                {
                    ids.insert(parts.next().unwrap_or(""));
                }
                Some(".loc") => {
                    line = if ids.contains(&parts.next().unwrap_or("")) {
                        parts
                            .next()
                            .and_then(|n| n.parse::<usize>().ok())
                            .filter(|n| *n > 0)
                    } else {
                        None
                    }
                }
                Some(".cfi_endproc") => line = None,
                _ => (),
            }
            json!({"text":s,"source_line":line})
        })
        .collect()
}
pub async fn run(op: &str, v: &V) -> R {
    let lang = field(v, "language")?;
    let src = field(v, "source")?;
    let (_, _, ext, _, _) = LANGS.iter().find(|t| t.0 == lang).ok_or(BAD)?;
    let input = v.get("stdin").map_or(Ok(""), |_| field(v, "stdin"))?;
    if src.len() > 262144 || input.len() > 65536 {
        return Err(LARGE);
    }
    let opt = v
        .get("opt_level")
        .map_or(Ok("-O0"), |_| field(v, "opt_level"))?;
    let strict = v.get("strict").and_then(V::as_bool).unwrap_or(false);
    let xray = op == "POST xray";
    let debug = op == "POST debug/step";
    let compiled = matches!(lang, "rust" | "c" | "cpp");
    let use_sanitizers = strict && !xray && !debug && matches!(lang, "c" | "cpp");
    let steps = v.get("steps").map_or(Some(1), V::as_u64).ok_or(BAD)?;
    let ms = if debug {
        10000
    } else {
        v.get("timeout_ms")
            .map_or(Some(if strict { 9000 } else { 5000 }), V::as_u64)
            .ok_or(BAD)?
    };
    if !(1..=30000).contains(&ms)
        || steps > 256
        || debug && !matches!(lang, "c" | "asm_x86_64")
        || !compiled && xray
        || !matches!(opt, "-O0" | "-O2" | "-O3")
        || (!compiled || debug) && opt != "-O0"
    {
        return Err(BAD);
    }
    let mut j = Job {
        dir: tempfile::tempdir()?,
        start: Instant::now(),
        timeout: Duration::from_millis(ms),
        out: vec![],
        err: vec![],
        timed: false,
        truncated: false,
        code: None,
        signal: None,
        stage: "",
    };
    let file = format!("main.{ext}");
    fs::write(j.dir.path().join(&file), src)?;
    let dest = if xray { "code.s" } else { "app" };
    let built = match lang {
        "c" | "cpp" => {
            let mut args = vec![
                if lang == "c" {
                    "-std=c17"
                } else {
                    "-std=c++20"
                },
                opt,
                "-g",
            ];
            if use_sanitizers {
                args.extend([
                    "-Wall",
                    "-Wextra",
                    "-Wpedantic",
                    "-Wshadow",
                    "-fsanitize=address,undefined",
                    "-fno-omit-frame-pointer",
                ]);
            }
            args.extend([file.as_str(), "-o", dest]);
            if xray {
                args.extend(["-S", "-masm=intel"])
            }
            j.invoke(
                "compile",
                if lang == "c" { "gcc" } else { "g++" },
                &args,
                "",
                false,
            )
            .await?
        }
        "rust" => {
            let level = format!("opt-level={}", &opt[2..]);
            let use_clippy = strict && !xray && !debug && tool("clippy-driver").is_some();
            let mut args = vec!["--edition=2021"];
            if use_clippy {
                args.extend(["--crate-name=main", "-W", "clippy::all"]);
            } else if strict && !xray && !debug {
                args.extend(["-W", "warnings", "-W", "unused"]);
            }
            args.extend(["-C", &level, "-C", "debuginfo=2", &file, "-o", dest]);
            if xray {
                args.extend(["--emit=asm", "-C", "llvm-args=-x86-asm-syntax=intel"])
            }
            j.invoke(
                "compile",
                if use_clippy { "clippy-driver" } else { "rustc" },
                &args,
                "",
                false,
            )
            .await?
        }
        "asm_x86_64" => {
            j.invoke(
                "assemble",
                "as",
                &["--64", "-g", &file, "-o", "main.o"],
                "",
                false,
            )
            .await?
                && j.invoke(
                    "link",
                    "ld",
                    &["-e", "_start", "main.o", "-o", "app"],
                    "",
                    false,
                )
                .await?
        }
        _ => true,
    };
    if xray {
        let assembly = if built {
            let mut s = String::new();
            use io::Read;
            fs::File::open(j.dir.path().join(dest))?
                .take(4 << 20)
                .read_to_string(&mut s)?;
            mapped(&s, &file)
        } else {
            vec![]
        };
        let mut diag = diagnostics(&String::from_utf8_lossy(&j.err));
        if !built && diag.is_empty() {
            diag.push(json!({"line":null,"col":null,"severity":"error","message":if j.timed{"Compilation timed out"}else{"Assembly generation failed"}}));
        }
        return Ok(json!({"assembly":assembly,"diagnostics":diag}));
    }
    if debug {
        let mut snapshots = vec![];
        let mut stop = "build_error";
        let mut exit = None;
        if built {
            fs::write(j.dir.path().join("input"), input)?;
            let script = format!(
                "steps={steps}\nentry='{}'\n{}",
                if lang == "c" { "main" } else { "_start" },
                include_str!("trace.py")
            );
            j.invoke(
                "execute",
                "gdb",
                &[
                    "-nx",
                    "-q",
                    "-batch",
                    "-iex",
                    "set auto-load off",
                    "-ex",
                    &format!("python exec({})", json!(script)),
                    "./app",
                ],
                "",
                false,
            )
            .await?;
            stop = "limit";
            for l in String::from_utf8_lossy(&j.out).lines() {
                if let Some(s) = l.strip_prefix("@@") {
                    if let Ok(row) = serde_json::from_str::<V>(s) {
                        if row.get("stop").is_some() {
                            stop = if row["stop"] == "signal" {
                                "signal"
                            } else {
                                "exited"
                            };
                            exit = row["code"].as_i64()
                        } else {
                            snapshots.push(row)
                        }
                    }
                }
            }
            if snapshots.is_empty() && !j.timed {
                return Err(UNAVAILABLE);
            }
        }
        if j.timed {
            stop = "timeout"
        }
        return Ok(
            json!({"snapshots":snapshots,"stop":stop,"exit_code":exit,"diagnostics":diagnostics(&String::from_utf8_lossy(&j.err))}),
        );
    }
    if built {
        match lang {
            "python" => {
                if strict {
                    let lint_py = r#"import ast, sys
src = open('main.py', encoding='utf-8').read()
try:
    tree = ast.parse(src, 'main.py')
except SyntaxError:
    sys.exit(0)
BUILTINS = {'list','dict','set','tuple','str','int','float','id','type','len','sum','min','max','open','input','map','filter','zip'}
for node in ast.walk(tree):
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        for d in node.args.defaults + [x for x in node.args.kw_defaults if x]:
            if isinstance(d, (ast.List, ast.Dict, ast.Set)):
                print(f"main.py:{d.lineno}: warning: mutable default argument in `{node.name}()` — use `None` and initialize inside the function", file=sys.stderr)
    elif isinstance(node, ast.ExceptHandler) and node.type is None:
        print(f"main.py:{node.lineno}: warning: bare `except:` catches KeyboardInterrupt/SystemExit — catch `Exception` or a specific error", file=sys.stderr)
    elif isinstance(node, ast.Compare):
        for op, comp in zip(node.ops, node.comparators):
            if isinstance(op, (ast.Eq, ast.NotEq)) and isinstance(comp, ast.Constant) and comp.value is None:
                print(f"main.py:{node.lineno}: warning: compare to None using `is None` / `is not None`, not `==`/`!=`", file=sys.stderr)
    elif isinstance(node, ast.Assign):
        for t in node.targets:
            if isinstance(t, ast.Name) and t.id in BUILTINS:
                print(f"main.py:{t.lineno}: warning: variable `{t.id}` shadows built-in `{t.id}()`", file=sys.stderr)
"#;
                    let _ = j.invoke("compile", "python3", &["-I", "-c", lint_py], "", false).await;
                }
                let py_args: &[&str] = if strict {
                    &["-I", "-W", "default", &file]
                } else {
                    &["-I", &file]
                };
                j.invoke("execute", "python3", py_args, input, false)
                    .await?
            }
            "javascript" => j.invoke("execute", "node", &[&file], input, false).await?,
            _ => {
                j.invoke("execute", "./app", &[], input, use_sanitizers)
                    .await?
            }
        };
    }
    let stderr = String::from_utf8_lossy(&j.err);
    Ok(
        json!({"stage":j.stage,"stdout":String::from_utf8_lossy(&j.out),"stderr":stderr,"diagnostics":diagnostics(&stderr),"duration_ms":j.start.elapsed().as_millis(),"timed_out":j.timed,"truncated":j.truncated,"strict":strict,"exit_code":j.code,"signal":j.signal}),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn map_only_submitted_file() {
        let asm =
            ".file 1 \"main.c\"\n.file 2 \"system.h\"\n.loc 1 8 1\nmov eax, 2\n.loc 2 1 1\nret";
        let rows = mapped(asm, "main.c");
        assert_eq!(rows[3]["source_line"], 8);
        assert!(rows[5]["source_line"].is_null());
    }

    #[test]
    fn diagnostic_positions() {
        for msg in [
            "main.c:3:4: error: bad type",
            "error[E001]: bad type\n   --> main.rs:3:4",
        ] {
            let d = diagnostics(msg);
            assert_eq!(d[0]["line"], 3);
            assert_eq!(d[0]["col"], 4);
        }
    }
}
