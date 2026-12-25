use super::*;
use fs::File;
use io::{Read, Write};
use std::os::{
    fd::AsRawFd,
    unix::fs::{MetadataExt, OpenOptionsExt},
};
pub fn anchor(f: &File) -> PathBuf {
    format!("/proc/self/fd/{}", f.as_raw_fd()).into()
}
fn validate(path: &str) -> R<()> {
    if path.len() > 4096
        || path.contains(['\\', '\0'])
        || path
            .split('/')
            .any(|c| matches!(c, "" | "." | ".." | ".git"))
    {
        Err(BLOCK)
    } else {
        Ok(())
    }
}
fn directory(root: &File, path: &str) -> R<File> {
    let mut dir = root.try_clone()?;
    if !path.is_empty() {
        validate(path)?;
        for part in path.split('/') {
            let p = anchor(&dir).join(part);
            if p.is_symlink() {
                return Err(BLOCK);
            }
            dir = File::options()
                .read(true)
                .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
                .open(p)?;
        }
    }
    Ok(dir)
}
fn ensure_directory(root: &File, path: &str) -> R<File> {
    let mut dir = root.try_clone()?;
    if !path.is_empty() {
        validate(path)?;
        for part in path.split('/') {
            let p = anchor(&dir).join(part);
            if p.is_symlink() {
                return Err(BLOCK);
            }
            if !p.exists() {
                fs::create_dir(&p)?;
            }
            dir = File::options()
                .read(true)
                .custom_flags(libc::O_DIRECTORY | libc::O_NOFOLLOW)
                .open(p)?;
        }
    }
    Ok(dir)
}
fn parent_create(root: &File, path: &str) -> R<(File, PathBuf)> {
    validate(path)?;
    let (base, name) = path.rsplit_once('/').unwrap_or(("", path));
    let dir = ensure_directory(root, base)?;
    let path = anchor(&dir).join(name);
    Ok((dir, path))
}
fn parent(root: &File, path: &str) -> R<(File, PathBuf)> {
    validate(path)?;
    let (base, name) = path.rsplit_once('/').unwrap_or(("", path));
    let dir = directory(root, base)?;
    let path = anchor(&dir).join(name);
    Ok((dir, path))
}
fn check(p: &Path) -> R<fs::Metadata> {
    let m = p.symlink_metadata()?;
    if !m.is_file() || m.nlink() != 1 {
        return Err(BLOCK);
    }
    Ok(m)
}
pub fn read(root: &File, path: &str) -> R<String> {
    let (_dir, p) = parent(root, path)?;
    check(&p)?;
    let f = File::options()
        .read(true)
        .custom_flags(libc::O_NOFOLLOW | libc::O_NONBLOCK)
        .open(p)?;
    let m = f.metadata()?;
    if !m.is_file() || m.nlink() != 1 {
        return Err(BLOCK);
    }
    let mut data = vec![];
    f.take(1048577).read_to_end(&mut data)?;
    if data.len() > 1048576 {
        return Err(LARGE);
    }
    String::from_utf8(data).map_err(|_| BAD)
}
pub fn atomic(p: &Path, bytes: &[u8]) -> R<()> {
    let mut tmp = tempfile::NamedTempFile::new_in(p.parent().ok_or(BLOCK)?)?;
    tmp.write_all(bytes)?;
    tmp.as_file().sync_all()?;
    tmp.persist(p).map_err(|e| e.error)?;
    Ok(())
}
pub fn handle(a: &App, op: &str, v: &V, status: &mut u16) -> R {
    let _lock = a.writes.lock().unwrap();
    if op == "GET files" {
        let path = v["path"].as_str().unwrap_or("");
        let dir = directory(&a.root, path)?;
        let mut items = vec![];
        for ent in fs::read_dir(anchor(&dir))? {
            let ent = ent?;
            let Ok(name) = ent.file_name().into_string() else {
                continue;
            };
            if validate(&name).is_err() {
                continue;
            }
            let m = ent.metadata()?;
            if !m.is_dir() && (!m.is_file() || m.nlink() != 1) {
                continue;
            }
            let name = if path.is_empty() {
                name
            } else {
                format!("{path}/{name}")
            };
            items.push(json!({"path":name,"kind":if m.is_dir(){"directory"}else{"file"},"size_bytes":m.is_file().then_some(m.len()),"modified_at":stamp(m.mtime()*1000+m.mtime_nsec()/1000000)}))
        }
        return page(items, v, &format!("files/{path}"));
    }
    let path = field(v, "path")?;
    let content = match op {
        "GET file" => read(&a.root, path)?,
        "PUT file" => {
            let data = field(v, "content")?;
            if data.len() > 1048576 {
                return Err(LARGE);
            }
            let (_dir, p) = parent_create(&a.root, path)?;
            match check(&p) {
                Ok(_) => (),
                Err(E(404, _)) => *status = 201,
                Err(e) => return Err(e),
            }
            atomic(&p, data.as_bytes())?;
            data.into()
        }
        _ => {
            let (_dir, p) = parent(&a.root, path)?;
            check(&p)?;
            fs::remove_file(p)?;
            *status = 204;
            return Ok(V::Null);
        }
    };
    Ok(json!({"path":path,"content":content}))
}
fn publish(root: &File, path: &str, build: impl FnOnce(&Path) -> R<()>) -> R<()> {
    use std::ffi::CString;
    let (dir, p) = parent(root, path)?;
    let tmp = tempfile::tempdir_in(anchor(&dir))?;
    build(tmp.path())?;
    let from = CString::new(tmp.path().as_os_str().as_encoded_bytes()).unwrap();
    let to = CString::new(p.as_os_str().as_encoded_bytes()).unwrap();
    if unsafe {
        libc::renameat2(
            libc::AT_FDCWD,
            from.as_ptr(),
            libc::AT_FDCWD,
            to.as_ptr(),
            libc::RENAME_NOREPLACE,
        )
    } != 0
    {
        return Err(io::Error::last_os_error().into());
    }
    let _ = tmp.keep();
    Ok(())
}
pub fn scaffold(a: &App, path: &str, project: &V) -> R<()> {
    let _lock = a.writes.lock().unwrap();
    publish(&a.root, path, |dest| {
        let mut entries = vec![];
        let files = ["files", "scaffold", "templates", "starter_files"]
            .iter()
            .find_map(|k| project.get(k))
            .ok_or(BAD)?;
        let files = files.get("files").unwrap_or(files);
        if let Some(obj) = files.as_object() {
            for (k, v) in obj {
                entries.push((k.as_str(), v.as_str().or(v["content"].as_str()).ok_or(BAD)?))
            }
        }
        if let Some(arr) = files.as_array() {
            for f in arr {
                entries.push((field(f, "path")?, field(f, "content")?))
            }
        }
        if entries.is_empty() {
            return Err(BAD);
        }
        for (file, data) in entries {
            validate(file)?;
            let p = dest.join(file);
            fs::create_dir_all(p.parent().unwrap())?;
            fs::write(p, data)?;
        }
        Ok(())
    })
}
fn copy(src: &File, dest: &Path, depth: u8, budget: &mut usize) -> R<()> {
    if depth > 32 {
        return Err(LARGE);
    }
    for ent in fs::read_dir(anchor(src))? {
        let e = ent?;
        let name = e.file_name().into_string().map_err(|_| BLOCK)?;
        let lower = name.to_lowercase();
        if lower.starts_with('.')
            || ["node_modules", "target", "id_rsa", "id_ed25519"].contains(&lower.as_str())
            || [
                "secret",
                "credential",
                "token",
                "password",
                ".pem",
                ".key",
                ".p12",
            ]
            .iter()
            .any(|s| lower.contains(s))
        {
            continue;
        }
        validate(&name)?;
        let p = dest.join(&name);
        *budget = budget.checked_sub(1024).ok_or(LARGE)?;
        if e.metadata()?.is_dir() {
            fs::create_dir(&p)?;
            copy(&directory(src, &name)?, &p, depth + 1, budget)?
        } else {
            let data = read(src, &name)?;
            *budget = budget.checked_sub(data.len()).ok_or(LARGE)?;
            fs::write(p, data)?
        }
    }
    Ok(())
}
pub fn export(a: &App, path: &str) -> R {
    let _lock = a.writes.lock().unwrap();
    let src = directory(&a.root, path)?;
    let _ = fs::create_dir(anchor(&a.root).join("exports"));
    let out = format!("exports/{}", id());
    let mut hash = String::new();
    publish(&a.root, &out, |dest| {
        copy(&src, dest, 0, &mut (32 << 20))?;
        for args in [
            &["init", "--template="][..],
            &["add", "."],
            &["commit", "--allow-empty", "-m", "Initial snapshot"],
            &["rev-parse", "HEAD"],
        ] {
            let result = std::process::Command::new(engine::tool("git").ok_or(UNAVAILABLE)?)
                .current_dir(dest)
                .env_clear()
                .env("PATH", "/usr/bin")
                .env("GIT_CONFIG_NOSYSTEM", "1")
                .env("GIT_CONFIG_GLOBAL", "/dev/null")
                .args([
                    "-c",
                    "core.hooksPath=/dev/null",
                    "-c",
                    "user.name=Phantom Forge",
                    "-c",
                    "user.email=forge@localhost",
                ])
                .args(args)
                .output()?;
            if !result.status.success() {
                return Err(E(500, "Git snapshot failed"));
            }
            hash = String::from_utf8_lossy(&result.stdout).trim().into();
        }
        Ok(())
    })?;
    Ok(json!({"path":out,"commit":hash}))
}
#[test]
fn traversal() {
    let tmp = tempfile::tempdir().unwrap();
    let f = File::open(tmp.path()).unwrap();
    std::os::unix::fs::symlink("/etc", tmp.path().join("link")).unwrap();
    for s in ["../x", "link/passwd", "/etc/passwd", "a//b", ".git/config"] {
        assert!(matches!(read(&f, s), Err(E(403, _))))
    }
}
