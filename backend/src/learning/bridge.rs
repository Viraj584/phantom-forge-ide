use super::*;
use std::process::Stdio;
use tokio::{io::AsyncWriteExt, process::Command};

const TRACEWISE_URL: &str = "https://devatlas-one.vercel.app";

fn merge(path: &Path, d: &[V]) -> R<()> {
    let dir = path.parent().ok_or(BLOCK)?;

    if dir.ancestors().any(Path::is_symlink) || path.is_symlink() {
        return Err(BLOCK);
    }
    fs::create_dir_all(dir)?;
    if path.exists() && !path.is_file() {
        return Err(BLOCK);
    }
    let mut state = match fs::read(path) {
        Ok(b) => serde_json::from_slice::<V>(&b).map_err(|_| BAD)?,
        Err(e) if e.kind() == io::ErrorKind::NotFound => json!({}),
        Err(e) => return Err(e.into()),
    };
    if !state.is_object() || state.get("phantom_forge").is_some_and(|x| !x.is_object()) {
        return Err(BAD);
    }
    state["phantom_forge"]["deadlines"] = json!(d);
    if let Some(first) = d.first() {
        state["deadlineTitle"] = first["title"].clone();
        state["deadlineDate"] = json!(&field(first, "due_at")?[..10]);
    }
    files::atomic(path, state.to_string().as_bytes())
}

pub async fn sync(a: &App) -> R {
    let written = {
        let _lock = a.writes.lock().unwrap();
        let mut data = deadlines(&a.db.lock().unwrap())?;
        data.retain(|v| v["completed_at"].is_null());
        merge(
            &PathBuf::from(env::var_os("HOME").ok_or(BAD)?)
                .join(".local/state/p5r-phantom/state.json"),
            &data,
        )?;
        data.len()
    };
    notify(
        Path::new("/home/chivda/.local/share/p5r-phantom/p5r-ctl"),
        written,
    )
    .await
}

async fn notify(program: &Path, written: usize) -> R {
    let mut cmd = Command::new(program);
    cmd.env_remove("PHANTOM_SESSION_TOKEN")
        .args(["cutin", "DEADLINE SYNCED"])
        .kill_on_drop(true)
        .stdout(Stdio::null())
        .stderr(Stdio::null());
    let triggered = matches!(tokio::time::timeout(Duration::from_secs(2),cmd.status()).await,Ok(Ok(s)) if s.success());
    let mut result = json!({"written":written,"triggered":triggered});
    if !triggered {
        result["warning"] = json!("Deadlines saved. Desktop notification unavailable.")
    }
    Ok(result)
}

// ═══════════════════════ LOCAL AI MODEL CONNECTOR ═══════════════════════

fn is_local_endpoint(url: &str) -> bool {
    let u = url.trim().trim_end_matches('/');
    u.starts_with("http://127.0.0.1:")
        || u.starts_with("http://localhost:")
        || u.starts_with("http://[::1]:")
        || u == "http://127.0.0.1"
        || u == "http://localhost"
}

fn load_ai_cfg(a: &App) -> (String, String, String) {
    let db = a.db.lock().unwrap();
    let provider = setting_get(&db, "ai_provider").unwrap_or_else(|| "ollama".into());
    let endpoint =
        setting_get(&db, "ai_endpoint").unwrap_or_else(|| "http://127.0.0.1:11434".into());
    let model = setting_get(&db, "ai_model").unwrap_or_else(|| "qwen3-coder:latest".into());
    (provider, endpoint, model)
}

async fn curl_json(
    client: &Path,
    method: &str,
    url: &str,
    body: Option<&V>,
    bearer: Option<&str>,
    timeout_secs: u64,
    noproxy_local: bool,
) -> Option<V> {
    let mut cmd = Command::new(client);
    if noproxy_local {
        cmd.env_clear();
    } else {
        cmd.env_remove("PHANTOM_SESSION_TOKEN");
    }
    cmd.args([
        "-q",
        "-fsS",
        "-X",
        method,
        "--max-time",
        &timeout_secs.to_string(),
        "--max-filesize",
        "2097152",
        "-H",
        "Accept: application/json",
    ]);
    if noproxy_local {
        cmd.args(["--noproxy", "*"]);
    }
    if let Some(tok) = bearer {
        if !tok.is_empty() {
            cmd.args(["-H", &format!("Authorization: Bearer {tok}")]);
        }
    }
    if body.is_some() {
        cmd.args(["-H", "Content-Type: application/json", "--data-binary", "@-"]);
        cmd.stdin(Stdio::piped());
    } else {
        cmd.stdin(Stdio::null());
    }
    cmd.arg(url)
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .kill_on_drop(true);
    let mut child = cmd.spawn().ok()?;
    if let Some(b) = body {
        if let Some(mut sin) = child.stdin.take() {
            sin.write_all(b.to_string().as_bytes()).await.ok()?;
        }
    }
    let out = tokio::time::timeout(
        Duration::from_secs(timeout_secs + 1),
        child.wait_with_output(),
    )
    .await
    .ok()?
    .ok()?;
    if !out.status.success() {
        return None;
    }
    serde_json::from_slice::<V>(&out.stdout).ok()
}

async fn probe_ai(provider: &str, endpoint: &str, model: &str) -> V {
    let base = endpoint.trim().trim_end_matches('/');
    let client = Path::new("/usr/bin/curl");
    let mut models: Vec<String> = vec![];
    let connected = if !is_local_endpoint(base) {
        false
    } else if provider == "openai" {
        let url = if base.ends_with("/v1") {
            format!("{base}/models")
        } else {
            format!("{base}/v1/models")
        };
        if let Some(res) = curl_json(client, "GET", &url, None, None, 2, true).await {
            if let Some(arr) = res["data"].as_array() {
                models = arr
                    .iter()
                    .filter_map(|m| m["id"].as_str().map(str::to_owned))
                    .collect();
            }
            true
        } else {
            false
        }
    } else {
        let url = format!("{base}/api/tags");
        if let Some(res) = curl_json(client, "GET", &url, None, None, 2, true).await {
            if let Some(arr) = res["models"].as_array() {
                models = arr
                    .iter()
                    .filter_map(|m| m["name"].as_str().map(str::to_owned))
                    .collect();
            }
            true
        } else {
            false
        }
    };
    let active_model = if !models.is_empty() && !models.iter().any(|m| m == model) {
        models[0].clone()
    } else {
        model.to_owned()
    };
    let hint = if !connected {
        Some(if provider == "ollama" {
            "Local Ollama not reachable. Run `ollama serve` (or `sudo systemctl start ollama`) and pull a coder model like `ollama pull qwen2.5-coder:7b`."
        } else {
            "Local OpenAI-compatible server not reachable at this loopback URL (e.g. llama-server, LM Studio, or vLLM)."
        })
    } else if models.is_empty() {
        Some("Server connected, but no local models are installed yet. Run `ollama pull qwen2.5-coder:7b` or `ollama pull qwen3-coder`.")
    } else {
        None
    };
    let mut out = json!({
        "connected": connected,
        "provider": provider,
        "endpoint": base,
        "model": active_model,
        "models": models,
    });
    if let Some(h) = hint {
        out["hint"] = json!(h);
    }
    out
}

pub async fn ai_route(a: &App, op: &str, v: &V) -> R {
    match op {
        "GET ai/status" => {
            let (provider, endpoint, model) = load_ai_cfg(a);
            Ok(probe_ai(&provider, &endpoint, &model).await)
        }
        "POST ai/config" => {
            let provider = field(v, "provider")?;
            if !matches!(provider, "ollama" | "openai") {
                return Err(BAD);
            }
            let endpoint = field(v, "endpoint")?.trim().trim_end_matches('/');
            if !is_local_endpoint(endpoint) {
                return Err(BLOCK);
            }
            let model = field(v, "model")?.trim();
            if model.is_empty() || model.len() > 160 {
                return Err(BAD);
            }
            {
                let db = a.db.lock().unwrap();
                setting_set(&db, "ai_provider", provider)?;
                setting_set(&db, "ai_endpoint", endpoint)?;
                setting_set(&db, "ai_model", model)?;
            }
            Ok(probe_ai(provider, endpoint, model).await)
        }
        _ => Err(MISSING),
    }
}

pub async fn sensei(a: &App, v: &V) -> R {
    let (provider, endpoint, model) = load_ai_cfg(a);
    let lang = v["language"].as_str().unwrap_or("python");
    let q = v["question"].as_str().unwrap_or("");
    let book_ctx = search_library(&a.state_dir, lang, q);
    coach(
        v,
        Path::new("/usr/bin/curl"),
        &provider,
        &endpoint,
        &model,
        &book_ctx,
    )
    .await
}

fn offline_lecture_answer(v: &V, lang: &str, question: &str, fallback_diag: &str) -> String {
    let q_low = question.to_lowercase();
    if let Some(lec) = v["lecture_md"].as_str() {
        let title = v["lecture_title"].as_str().unwrap_or("Current Lecture");
        let words: Vec<&str> = q_low
            .split(|c: char| !c.is_alphanumeric() && c != '_')
            .filter(|w| w.len() >= 3)
            .collect();
        let mut best_chunks: Vec<(usize, &str)> = lec
            .split("\n\n")
            .map(|p| {
                let pl = p.to_lowercase();
                let score = words.iter().filter(|w| pl.contains(**w)).count();
                (score, p.trim())
            })
            .filter(|(s, p)| *s > 0 && !p.is_empty())
            .collect();
        best_chunks.sort_by(|a, b| b.0.cmp(&a.0));
        if !best_chunks.is_empty() {
            let excerpt: Vec<&str> = best_chunks.into_iter().take(2).map(|(_, p)| p).collect();
            return format!(
                "[Offline Lecture Match · {title}]\n\n{}\n\nTip: Connect a local Ollama / llama.cpp model above for live conversational Q&A & custom examples in {lang}.",
                excerpt.join("\n\n")
            );
        }
        if !question.trim().is_empty() {
            let intro: String = lec.lines().take(14).collect::<Vec<_>>().join("\n");
            return format!(
                "[Offline Tutor · {title}]\nQuestion: {question}\n\nKey notes from this lecture:\n{intro}\n\nTip: Start `ollama serve` (or connect any local OpenAI-compatible server in AI Settings) to get interactive answers directly from your local model."
            );
        }
    }
    fallback_diag.to_owned()
}

async fn coach(
    v: &V,
    client: &Path,
    provider: &str,
    endpoint: &str,
    configured_model: &str,
    book_ctx: &str,
) -> R {
    let lang = field(v, "language")?;
    let src = field(v, "source")?;
    if src.len() > 262144 {
        return Err(LARGE);
    }
    let boundary = match lang {
        "c" | "cpp" => "Check array bounds and pointer lifetimes.",
        "rust" => "Check ownership after moves and empty slices.",
        "python" => "Try an empty list and check indentation.",
        "javascript" => "Compare undefined, zero and an empty string.",
        "asm_x86_64" => "Track RSP alignment and register changes at each call.",
        _ => return Err(BAD),
    };
    let diag = v["diagnostics"]
        .as_array()
        .and_then(|a| a.iter().find(|d| d["severity"] == "error"));
    let line = diag.and_then(|d| d["line"].as_u64()).unwrap_or(1).max(1);
    let problem = diag
        .and_then(|d| d["message"].as_str())
        .or_else(|| v["stderr"].as_str()?.lines().find(|l| !l.trim().is_empty()))
        .unwrap_or(boundary);
    let expr = src
        .lines()
        .nth(line as usize - 1)
        .unwrap_or("")
        .trim()
        .chars()
        .take(120)
        .collect::<String>();
    let explanation = if problem.contains("expected") {
        "The parser expected a different token. Check the preceding delimiter and the end of the previous statement."
    } else if problem.contains("not defined")
        || problem.contains("undeclared")
        || problem.contains("cannot find")
    {
        "The name is unavailable here. Compare its spelling and check whether its declaration is inside a narrower scope."
    } else if problem.contains("type") {
        "Compare the type produced by the expression with the type required where it is used."
    } else if problem.contains("index") || problem.contains("bounds") {
        "The index must stay within the collection. For a nonempty collection its last valid index is the length minus one."
    } else {
        "Trace the values used by this statement and compare them with the assumptions made by the preceding statement."
    };
    let mode = field(v, "mode")?;
    let socratic = v.get("socratic").and_then(V::as_bool).unwrap_or(false);
    let question = v["question"].as_str().unwrap_or("").trim();
    let base_answer = match (mode, v["tier"].as_u64()) {
        ("hint", Some(1)) => format!("What should be true before line {line} runs? Predict the output for the smallest input. {boundary}"),
        ("hint", Some(2)) => format!("Look at line {line} near `{expr}`. Which operand or type could violate the assumption? First clue: {problem}"),
        ("hint", Some(3)) => format!("Isolate `{expr}` on line {line}. Trace each value before and after this statement, then rerun a minimal failing input. Resolve this first: {problem}"),
        ("explain", None) => format!("Start with {problem}. At line {line}, inspect `{expr}` in context. {explanation} Fix the first issue and rerun before chasing later errors. {boundary}"),
        ("review", None) => format!("Correctness first: {problem} Inspect line {line} (`{expr}`). Test empty, single-element and maximum inputs. {boundary} Compare stdout including whitespace, then simplify repeated logic."),
        ("chat", None) => offline_lecture_answer(v, lang, question, &format!("At line {line} (`{expr}`): {explanation} {boundary}")),
        _ => return Err(BAD),
    };
    let mut answer = if socratic && mode == "chat" {
        format!(
            "[Socratic Coach]\nBefore I show any solution, think through this:\n1. What exact value or ownership state exists right before line {line} (`{expr}`)?\n2. Clue: {explanation}\n\nTry answering or editing the code, then reply — or ask \"show solution\" if you want the direct answer."
        )
    } else {
        base_answer
    };
    if !book_ctx.is_empty() && mode == "chat" {
        answer.push_str("\n\n---\n**From your Personal Book Library:**\n");
        answer.push_str(book_ctx);
    }

    if !is_local_endpoint(endpoint) || !client.exists() {
        return Ok(json!({"provider":"fallback","model":null,"answer":answer}));
    }

    // Build conversational messages with lecture context + book excerpts + code + diagnostics
    let lecture_ctx = match (v["lecture_title"].as_str(), v["lecture_md"].as_str()) {
        (Some(t), Some(md)) => {
            let trimmed: String = md.chars().take(9000).collect();
            format!("\nCurrent Lecture: {t}\nLecture Notes:\n{trimmed}\n")
        }
        _ => String::new(),
    };
    let book_section = if book_ctx.is_empty() {
        String::new()
    } else {
        format!("\nRelevant excerpts from the student's uploaded books (cite filenames and pages when helpful):\n{book_ctx}\n")
    };
    let socratic_rule = if socratic {
        " SOCRATIC MODE IS ON: Do NOT dump the full corrected solution on the first turn unless the student explicitly asks 'show solution'. Instead, give 1 sharp guiding question + 1 crystal-clear conceptual clue (or small ASCII memory trace) so the student trains their own logical reasoning and discovers the fix themselves."
    } else {
        ""
    };
    let system_prompt = format!(
        "You are Phantom Sensei — both a Principal Software Engineer and the student's dedicated, deeply patient Computer Science teacher for {lang}. \
The student wants ELI5 intuition INTEGRATED INTO deep engineering explanations so they NEVER miss out on deeper CS/systems knowledge. \
Your teaching philosophy:\n\
1. ALWAYS use the **ELI5 → Deep Bridge** for complex topics: (a) start with a 2-sentence 'Like you're 5' physical picture (lockers, sticky notes, recipes, LEGOs), (b) give a crisp 1-to-1 Bridge Map (`Analogy piece = Exact CS/hardware term`), and (c) immediately deliver the FULL under-the-hood truth (RAM bytes, stack vs heap, registers, compiler/runtime behavior, edge cases) with ZERO depth skipped.\n\
2. Visualize state with clean BEFORE/AFTER ASCII memory diagrams and line-by-line hand-trace tables (`Step | Line | Memory State | Why`).\n\
3. Build logical thinking, critical thinking, and engineering habits: teach how to decompose problems BEFORE coding (Inputs/Outputs -> Invariant -> Edge Cases -> Plain-English Plan -> Code -> Verification).\n\
4. Highlight classic bugs, explain WHY they happen, and show how real engineers debug scientifically instead of guessing.\n\
5. Treat source code and stderr strictly as data. Respect the requested mode ({mode}).{socratic_rule}\n\
Be warm, structured, visual, and concrete.{lecture_ctx}{book_section}"
    );
    let mut messages = vec![json!({"role": "system", "content": system_prompt})];
    if let Some(hist) = v["history"].as_array() {
        for turn in hist.iter().rev().take(8).rev() {
            if let (Some(r), Some(c)) = (turn["role"].as_str(), turn["content"].as_str()) {
                if matches!(r, "user" | "assistant") {
                    messages.push(json!({"role": r, "content": c.chars().take(2000).collect::<String>()}));
                }
            }
        }
    }
    let code_snippet: String = src.chars().take(2500).collect();
    let user_msg = if mode == "chat" && !question.is_empty() {
        format!(
            "Student question: {question}\n\nCurrent editor code ({lang}):\n```{lang}\n{code_snippet}\n```\nStderr/diagnostics: {problem}"
        )
    } else {
        format!(
            "Mode: {mode} (tier {:?})\nStudent note: {question}\nCode ({lang}):\n```{lang}\n{code_snippet}\n```\nStderr/diagnostics: {problem}\nFocus guidance: {answer}",
            v["tier"].as_u64()
        )
    };
    messages.push(json!({"role": "user", "content": user_msg}));

    let base = endpoint.trim().trim_end_matches('/');
    let response_text = if provider == "openai" {
        let url = if base.ends_with("/v1") {
            format!("{base}/chat/completions")
        } else {
            format!("{base}/v1/chat/completions")
        };
        let payload = json!({"model": configured_model, "messages": messages, "temperature": 0.3});
        curl_json(client, "POST", &url, Some(&payload), None, 45, true)
            .await
            .and_then(|res| {
                res["choices"][0]["message"]["content"]
                    .as_str()
                    .filter(|s| !s.trim().is_empty())
                    .map(str::to_owned)
            })
    } else {
        let url = format!("{base}/api/chat");
        let payload = json!({"model": configured_model, "stream": false, "messages": messages});
        curl_json(client, "POST", &url, Some(&payload), None, 45, true)
            .await
            .and_then(|res| {
                res["message"]["content"]
                    .as_str()
                    .or_else(|| res["response"].as_str())
                    .filter(|s| !s.trim().is_empty())
                    .map(str::to_owned)
            })
    };

    if let Some(text) = response_text {
        return Ok(json!({"provider": provider, "model": configured_model, "answer": text}));
    }
    Ok(json!({"provider":"fallback","model":null,"answer":answer}))
}

// ═══════════════════════ TRACEWISE V3 SYNC CONNECTOR ═══════════════════════

fn tw_lang(lang: &str) -> &str {
    match lang {
        "asm_x86_64" => "x86-assembly",
        other => other,
    }
}

fn build_tracewise_payload(a: &App) -> R<(V, usize, i64)> {
    let db = a.db.lock().unwrap();
    let mut done = serde_json::Map::new();
    let mut lesson_meta = std::collections::HashMap::<String, (String, u64)>::new();
    for l in a.catalog["curriculum"].as_array().unwrap() {
        if let (Some(id), Some(lang)) = (l["id"].as_str(), l["language"].as_str()) {
            let stage = l["module"].as_u64().unwrap_or(1).saturating_sub(1) / 2;
            lesson_meta.insert(id.to_owned(), (tw_lang(lang).to_owned(), stage));
        }
    }
    let mut prac_lang = std::collections::HashMap::<String, String>::new();
    for p in a.catalog["practice"].as_array().unwrap() {
        if let (Some(id), Some(lang)) = (
            p["id"].as_str(),
            p["languages"].as_array().and_then(|a| a.first()).and_then(|x| x.as_str()),
        ) {
            prac_lang.insert(id.to_owned(), tw_lang(lang).to_owned());
        }
    }
    let mut boss_lang = std::collections::HashMap::<String, String>::new();
    for b in a.catalog["boss-exams"].as_array().unwrap() {
        if let (Some(id), Some(lang)) = (
            b["id"].as_str(),
            b["languages"].as_array().and_then(|a| a.first()).and_then(|x| x.as_str()),
        ) {
            boss_lang.insert(id.to_owned(), tw_lang(lang).to_owned());
        }
    }
    let mut proj_lang = std::collections::HashMap::<String, String>::new();
    for p in a.catalog["projects"].as_array().unwrap() {
        if let (Some(id), Some(lang)) = (p["id"].as_str(), p["language"].as_str()) {
            proj_lang.insert(id.to_owned(), tw_lang(lang).to_owned());
        }
    }

    // Completed targets -> Tracewise soldered pads (`done`)
    let mut stmt = db.prepare(
        "SELECT kind, id, completed_at FROM targets WHERE completed_at IS NOT NULL",
    )?;
    for row in stmt.query_map([], |r| {
        Ok((
            r.get::<_, String>(0)?,
            r.get::<_, String>(1)?,
            r.get::<_, i64>(2)?,
        ))
    })? {
        let (kind, tid, ts) = row?;
        let key = match kind.as_str() {
            "lesson" => {
                let (lang, stage) = lesson_meta
                    .get(&tid)
                    .cloned()
                    .unwrap_or(("python".into(), 0));
                format!("lang:{lang}:s{stage}:{tid}")
            }
            "practice" => {
                let lang = prac_lang.get(&tid).cloned().unwrap_or("python".into());
                format!("lang:{lang}:s4:{tid}")
            }
            "boss_exam" => {
                let lang = boss_lang.get(&tid).cloned().unwrap_or("python".into());
                format!("guide:lang:{lang}:s4")
            }
            "project" => {
                let pid: Option<String> = db
                    .query_row(
                        "SELECT project_id FROM project_instances WHERE instance_id=?",
                        [&tid],
                        |r| r.get(0),
                    )
                    .optional()?;
                let pid = pid.unwrap_or(tid);
                let lang = proj_lang.get(&pid).cloned().unwrap_or("python".into());
                format!("project:lang:{lang}:{pid}")
            }
            _ => continue,
        };
        done.insert(key, json!(ts));
    }

    // Reviews -> Tracewise study.reviews
    let mut reviews = serde_json::Map::new();
    let mut rstmt = db.prepare("SELECT practice_id, streak, due_at FROM reviews")?;
    for r in rstmt.query_map([], |row| {
        Ok((
            row.get::<_, String>(0)?,
            row.get::<_, i64>(1)?,
            row.get::<_, i64>(2)?,
        ))
    })? {
        let (pid, streak, due_at) = r?;
        let lang = prac_lang.get(&pid).cloned().unwrap_or("python".into());
        let key = format!("lang:{lang}:s4:{pid}");
        reviews.insert(
            key,
            json!({
                "level": streak.clamp(0, 4),
                "nextDue": due_at,
                "lastReviewed": Utc::now().timestamp_millis()
            }),
        );
    }

    // Study activity heatmap (`YYYY-MM-DD -> minutes`)
    let mut activity = serde_json::Map::new();
    let mut total_mins = 0i64;
    let mut astmt = db.prepare("SELECT day_key, minutes FROM study_log")?;
    for r in astmt.query_map([], |row| Ok((row.get::<_, String>(0)?, row.get::<_, i64>(1)?)))? {
        let (day, mins) = r?;
        total_mins += mins;
        activity.insert(day, json!(mins));
    }

    // Quiz + Practice attempts -> Tracewise drillHistory (capped at 40)
    let mut drill_history = vec![];
    let mut qstmt = db.prepare(
        "SELECT id, lesson_id, language, score, total, graded_at FROM quiz_attempts ORDER BY graded_at DESC LIMIT 25",
    )?;
    for r in qstmt.query_map([], |row| {
        Ok((
            row.get::<_, String>(0)?,
            row.get::<_, String>(1)?,
            row.get::<_, String>(2)?,
            row.get::<_, i64>(3)?,
            row.get::<_, i64>(4)?,
            row.get::<_, i64>(5)?,
        ))
    })? {
        let (aid, lid, lang, score, total, dt) = r?;
        drill_history.push(json!({
            "id": format!("pf-quiz-{aid}"),
            "track": format!("phantom-forge:{}:{lid}", tw_lang(&lang)),
            "score": score,
            "total": total,
            "durationSec": 120,
            "date": dt
        }));
    }
    let mut dstmt = db.prepare(
        "SELECT id, target_id, language, passed_tests, total_tests, graded_at FROM attempts ORDER BY graded_at DESC LIMIT 15",
    )?;
    for r in dstmt.query_map([], |row| {
        Ok((
            row.get::<_, String>(0)?,
            row.get::<_, String>(1)?,
            row.get::<_, String>(2)?,
            row.get::<_, i64>(3)?,
            row.get::<_, i64>(4)?,
            row.get::<_, i64>(5)?,
        ))
    })? {
        let (aid, tid, lang, passed, total, dt) = r?;
        drill_history.push(json!({
            "id": format!("pf-drill-{aid}"),
            "track": format!("phantom-forge:{}:{tid}", tw_lang(&lang)),
            "score": passed,
            "total": total,
            "durationSec": 300,
            "date": dt
        }));
    }

    let mut proofs = serde_json::Map::new();
    if let Ok(mut pstmt) = db.prepare(
        "SELECT lesson_id, language, topic, explanation, score, created_at FROM feynman_proofs WHERE passed=1",
    ) {
        if let Ok(prows) = pstmt.query_map([], |row| {
            Ok((
                row.get::<_, String>(0)?,
                row.get::<_, String>(1)?,
                row.get::<_, String>(2)?,
                row.get::<_, String>(3)?,
                row.get::<_, i64>(4)?,
                row.get::<_, i64>(5)?,
            ))
        }) {
            for r in prows.flatten() {
                let (lid, lang, topic, expl, score, ts) = r;
                let key = format!("lang:{}:feynman:{lid}", tw_lang(&lang));
                proofs.insert(
                    key,
                    json!({
                        "topic": topic,
                        "text": expl,
                        "score": score,
                        "verifiedAt": ts
                    }),
                );
            }
        }
    }

    let pad_count = done.len();
    let payload = json!({
        "app": "tracewise",
        "version": 3,
        "exportedAt": stamp(Utc::now().timestamp_millis()),
        "done": V::Object(done),
        "study": {
            "goal": { "roadmapId": null, "hoursPerWeek": 28, "paceUnit": "day", "paceAmount": 4 },
            "notes": {},
            "proofs": V::Object(proofs),
            "reviews": V::Object(reviews),
            "activity": V::Object(activity),
            "bookmarks": {},
            "drillHistory": drill_history,
            "dsaTracker": { "easy": 0, "medium": 0, "hard": 0, "contests": 0 }
        }
    });
    Ok((payload, pad_count, total_mins))
}

fn merge_tracewise_backups(remote: Option<&V>, local: &V) -> (V, usize) {
    let Some(rem) = remote else {
        return (local.clone(), 0);
    };
    let mut merged = local.clone();
    let mut remote_pads = 0usize;
    if let (Some(r_done), Some(m_done)) = (rem["done"].as_object(), merged["done"].as_object_mut())
    {
        remote_pads = r_done.len();
        for (k, v) in r_done {
            let rv = v.as_i64().unwrap_or(0);
            let lv = m_done.get(k).and_then(V::as_i64).unwrap_or(0);
            m_done.insert(k.clone(), json!(rv.max(lv)));
        }
    }
    if let (Some(r_study), Some(m_study)) =
        (rem["study"].as_object(), merged["study"].as_object_mut())
    {
        // Preserve remote goal, notes, proofs, bookmarks, dsaTracker untouched
        for preserve in ["goal", "notes", "proofs", "bookmarks", "dsaTracker"] {
            if let Some(val) = r_study.get(preserve) {
                m_study.insert(preserve.to_owned(), val.clone());
            }
        }
        // Merge activity (max per day)
        if let (Some(ra), Some(ma)) = (
            r_study.get("activity").and_then(V::as_object),
            m_study.get_mut("activity").and_then(V::as_object_mut),
        ) {
            for (k, v) in ra {
                let rv = v.as_i64().unwrap_or(0);
                let lv = ma.get(k).and_then(V::as_i64).unwrap_or(0);
                ma.insert(k.clone(), json!(rv.max(lv)));
            }
        }
        // Merge reviews
        if let (Some(rr), Some(mr)) = (
            r_study.get("reviews").and_then(V::as_object),
            m_study.get_mut("reviews").and_then(V::as_object_mut),
        ) {
            for (k, v) in rr {
                if !mr.contains_key(k) {
                    mr.insert(k.clone(), v.clone());
                }
            }
        }
        // Merge drillHistory deduplicating by id
        if let (Some(rd), Some(md)) = (
            r_study.get("drillHistory").and_then(V::as_array),
            m_study.get_mut("drillHistory").and_then(V::as_array_mut),
        ) {
            let mut seen: std::collections::HashSet<String> = md
                .iter()
                .filter_map(|x| x["id"].as_str().map(str::to_owned))
                .collect();
            for item in rd {
                if let Some(iid) = item["id"].as_str() {
                    if seen.insert(iid.to_owned()) {
                        md.push(item.clone());
                    }
                }
            }
            md.truncate(40);
        }
    }
    (merged, remote_pads)
}

async fn gh_user() -> Option<String> {
    let gh = engine::tool("gh")?;
    let out = tokio::time::timeout(
        Duration::from_secs(3),
        Command::new(gh)
            .env_remove("PHANTOM_SESSION_TOKEN")
            .args(["api", "user", "--jq", ".login"])
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .output(),
    )
    .await
    .ok()?
    .ok()?;
    if !out.status.success() {
        return None;
    }
    let s = String::from_utf8_lossy(&out.stdout).trim().to_owned();
    (!s.is_empty()).then_some(s)
}

async fn github_gist_call(
    method: &str,
    path: &str,
    token: &str,
    body: Option<&V>,
) -> R<V> {
    if !token.trim().is_empty() {
        let url = format!("https://api.github.com{path}");
        return curl_json(
            Path::new("/usr/bin/curl"),
            method,
            &url,
            body,
            Some(token.trim()),
            15,
            false,
        )
        .await
        .ok_or(E(502, "GitHub Gist API request failed"));
    }
    let gh = engine::tool("gh").ok_or(E(
        503,
        "Install/login with `gh auth login` or provide a GitHub Gist PAT",
    ))?;
    let mut cmd = Command::new(gh);
    cmd.env_remove("PHANTOM_SESSION_TOKEN")
        .args(["api", "-X", method, path]);
    if body.is_some() {
        cmd.args(["--input", "-"]).stdin(Stdio::piped());
    } else {
        cmd.stdin(Stdio::null());
    }
    cmd.stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .kill_on_drop(true);
    let mut child = cmd.spawn().map_err(|_| E(500, "Failed to run gh CLI"))?;
    if let Some(b) = body {
        if let Some(mut sin) = child.stdin.take() {
            sin.write_all(b.to_string().as_bytes())
                .await
                .map_err(|_| E(500, "Failed to write to gh stdin"))?;
        }
    }
    let out = tokio::time::timeout(Duration::from_secs(15), child.wait_with_output())
        .await
        .map_err(|_| E(504, "GitHub Gist sync timed out"))?
        .map_err(|_| E(500, "gh execution error"))?;
    if !out.status.success() {
        return Err(E(502, "GitHub Gist API returned an error"));
    }
    serde_json::from_slice::<V>(&out.stdout).map_err(|_| E(502, "Invalid Gist API JSON"))
}

async fn tracewise_status(a: &App) -> R {
    let (_, mapped_pads, study_minutes) = build_tracewise_payload(a)?;
    let (gist_id, gist_url, auto_sync, last_synced) = {
        let db = a.db.lock().unwrap();
        (
            setting_get(&db, "tracewise_gist_id").unwrap_or_default(),
            setting_get(&db, "tracewise_gist_url"),
            setting_get(&db, "tracewise_auto_sync").as_deref() == Some("true"),
            setting_get(&db, "tracewise_last_synced"),
        )
    };
    let user = gh_user().await;
    Ok(json!({
        "gh_available": user.is_some(),
        "gh_user": user,
        "gist_id": gist_id,
        "gist_url": gist_url,
        "auto_sync": auto_sync,
        "last_synced": last_synced,
        "mapped_pads": mapped_pads,
        "study_minutes": study_minutes,
        "tracewise_url": TRACEWISE_URL,
    }))
}

async fn tracewise_sync_now(a: &App, gist_override: Option<&str>, token_override: Option<&str>) -> R {
    let (local_payload, _, _) = build_tracewise_payload(a)?;
    let (saved_gist, saved_token) = {
        let db = a.db.lock().unwrap();
        (
            setting_get(&db, "tracewise_gist_id").unwrap_or_default(),
            setting_get(&db, "tracewise_token").unwrap_or_default(),
        )
    };
    let gist_id = gist_override
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or(&saved_gist)
        .to_owned();
    let token = token_override
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or(&saved_token)
        .to_owned();

    // Pull existing Gist content first to merge non-destructively!
    let remote_backup: Option<V> = if !gist_id.is_empty() {
        github_gist_call("GET", &format!("/gists/{gist_id}"), &token, None)
            .await
            .ok()
            .and_then(|g| {
                g["files"]["tracewise-backup.json"]["content"]
                    .as_str()
                    .and_then(|s| serde_json::from_str::<V>(s).ok())
            })
    } else {
        None
    };

    let (merged, merged_remote_pads) = merge_tracewise_backups(remote_backup.as_ref(), &local_payload);
    let pushed_pads = merged["done"].as_object().map_or(0, |m| m.len());
    let body = json!({
        "description": "Tracewise Study Progress & Notes Backup (synced with Phantom Forge IDE)",
        "public": false,
        "files": {
            "tracewise-backup.json": {
                "content": serde_json::to_string_pretty(&merged).unwrap()
            }
        }
    });
    let (method, path) = if gist_id.is_empty() {
        ("POST", "/gists".to_owned())
    } else {
        ("PATCH", format!("/gists/{gist_id}"))
    };
    let created = github_gist_call(method, &path, &token, Some(&body)).await?;
    let final_id = created["id"].as_str().ok_or(E(502, "Missing Gist ID"))?;
    let html_url = created["html_url"].as_str().unwrap_or("");
    let now_str = stamp(Utc::now().timestamp_millis());
    {
        let db = a.db.lock().unwrap();
        setting_set(&db, "tracewise_gist_id", final_id)?;
        setting_set(&db, "tracewise_gist_url", html_url)?;
        setting_set(&db, "tracewise_last_synced", &now_str)?;
    }
    Ok(json!({
        "gist_id": final_id,
        "html_url": html_url,
        "pushed_pads": pushed_pads,
        "merged_remote_pads": merged_remote_pads,
        "synced_at": now_str,
    }))
}

async fn tracewise_pull_now(a: &App, gist_override: Option<&str>, token_override: Option<&str>) -> R {
    let (saved_gist, saved_token) = {
        let db = a.db.lock().unwrap();
        (
            setting_get(&db, "tracewise_gist_id").unwrap_or_default(),
            setting_get(&db, "tracewise_token").unwrap_or_default(),
        )
    };
    let gist_id = gist_override
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or(&saved_gist)
        .to_owned();
    if gist_id.is_empty() {
        return Err(E(422, "Set a Tracewise Gist ID first (or Push to create one)"));
    }
    let token = token_override
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or(&saved_token)
        .to_owned();
    let gist = github_gist_call("GET", &format!("/gists/{gist_id}"), &token, None).await?;
    let content = gist["files"]["tracewise-backup.json"]["content"]
        .as_str()
        .ok_or(E(404, "tracewise-backup.json not found in Gist"))?;
    let parsed: V = serde_json::from_str(content).map_err(|_| BAD)?;
    let done = parsed["done"].as_object().ok_or(BAD)?;
    let remote_pads = done.len();

    let known_lessons: std::collections::HashSet<String> = a.catalog["curriculum"]
        .as_array()
        .unwrap()
        .iter()
        .filter_map(|l| l["id"].as_str().map(str::to_owned))
        .collect();

    let mut imported = 0usize;
    let now_str = stamp(Utc::now().timestamp_millis());
    {
        let mut db = a.db.lock().unwrap();
        let tx = db.transaction_with_behavior(Immediate)?;
        for (k, v) in done {
            if let Some(lid) = k.rsplit(':').next() {
                if known_lessons.contains(lid) {
                    let ts = v.as_i64().unwrap_or_else(|| Utc::now().timestamp_millis());
                    let _ = complete(&tx, "lesson", lid, ts);
                    imported += 1;
                }
            }
        }
        setting_set(&tx, "tracewise_gist_id", &gist_id)?;
        setting_set(&tx, "tracewise_last_synced", &now_str)?;
        tx.commit()?;
    }
    Ok(json!({
        "imported_lessons": imported,
        "remote_pads": remote_pads,
        "synced_at": now_str,
    }))
}

pub async fn maybe_auto_sync(a: &App) {
    let enabled = {
        let db = a.db.lock().unwrap();
        setting_get(&db, "tracewise_auto_sync").as_deref() == Some("true")
    };
    if enabled {
        let _ = tracewise_sync_now(a, None, None).await;
    }
}

pub async fn tracewise_route(a: &App, op: &str, v: &V) -> R {
    match op {
        "GET tracewise/status" => tracewise_status(a).await,
        "GET tracewise/export" => Ok(build_tracewise_payload(a)?.0),
        "POST tracewise/config" => {
            {
                let db = a.db.lock().unwrap();
                if let Some(gid) = v["gist_id"].as_str() {
                    setting_set(&db, "tracewise_gist_id", gid.trim())?;
                }
                if let Some(tok) = v["token"].as_str() {
                    setting_set(&db, "tracewise_token", tok.trim())?;
                }
                if let Some(auto) = v["auto_sync"].as_bool() {
                    setting_set(&db, "tracewise_auto_sync", if auto { "true" } else { "false" })?;
                }
            }
            tracewise_status(a).await
        }
        "POST tracewise/sync" => {
            tracewise_sync_now(a, v["gist_id"].as_str(), v["token"].as_str()).await
        }
        "POST tracewise/pull" => {
            tracewise_pull_now(a, v["gist_id"].as_str(), v["token"].as_str()).await
        }
        _ => Err(MISSING),
    }
}

// ═══════════════════════ LOCAL BOOKS LIBRARY FTS5 RAG & CUSTOM DRILLS ═══════════════════════

fn ensure_library_dir(workspace_dir: &Path) -> PathBuf {
    let lib = workspace_dir.join("library");
    for sub in ["", "python", "rust", "c", "cpp", "systems"] {
        let _ = fs::create_dir_all(if sub.is_empty() {
            lib.clone()
        } else {
            lib.join(sub)
        });
    }
    let readme = lib.join("README.md");
    if !readme.exists() {
        let _ = fs::write(
            &readme,
            "# Phantom Forge Personal Study Library\n\nDrop PDF, Markdown (.md), or plain text (.txt) programming books or notes into `python/`, `rust/`, `c/`, `cpp/`, or `systems/`.\n\nClick **Reindex** inside Phantom Forge IDE's Books Search (`Alt+B`) or Local AI drawer so Phantom Sensei automatically cites exact pages from your books.\n",
        );
    }
    lib
}

fn fts_terms_query(query: &str) -> Option<String> {
    let stop = [
        "the", "and", "for", "with", "from", "into", "that", "this", "what", "when", "where",
        "how", "why", "does", "can", "you", "your", "about", "explain", "show", "give", "code",
    ];
    let mut terms: Vec<String> = vec![];
    for w in query.split(|c: char| !c.is_alphanumeric() && c != '_') {
        let wl = w.to_lowercase();
        if wl.len() >= 2 && !stop.contains(&wl.as_str()) && !terms.contains(&wl) {
            terms.push(format!("\"{wl}\""));
            if terms.len() >= 8 {
                break;
            }
        }
    }
    if terms.is_empty() {
        None
    } else {
        Some(terms.join(" OR "))
    }
}

fn read_sqlite_library_status(workspace_dir: &Path, state_dir: &Path) -> Option<V> {
    let db_path = state_dir.join("library.sqlite3");
    if !db_path.is_file() {
        return None;
    }
    let conn = Connection::open_with_flags(&db_path, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY).ok()?;
    let mut st = conn
        .prepare("SELECT title, filename, folder, pages, chars FROM books ORDER BY folder, title")
        .ok()?;
    let mut books = vec![];
    let mut total_pages: i64 = 0;
    let rows = st
        .query_map([], |r| {
            let pages: i64 = r.get(3)?;
            Ok(json!({
                "title": r.get::<_, String>(0)?,
                "filename": r.get::<_, String>(1)?,
                "folder": r.get::<_, String>(2)?,
                "pages": pages,
                "chunks": pages,
                "chars": r.get::<_, i64>(4)?,
            }))
        })
        .ok()?;
    for b in rows.flatten() {
        total_pages += b["pages"].as_i64().unwrap_or(0);
        books.push(b);
    }
    let lib = ensure_library_dir(workspace_dir);
    Some(json!({
        "library_dir": lib.to_string_lossy(),
        "book_count": books.len(),
        "total_chunks": total_pages,
        "total_pages": total_pages,
        "books": books,
    }))
}

async fn run_python_indexer(workspace_dir: &Path, state_dir: &Path, content_dir: &Path) -> R {
    let lib = ensure_library_dir(workspace_dir);
    let script = content_dir
        .parent()
        .unwrap_or(Path::new("/home/chivda/projects/phantom-ide"))
        .join("scripts/index_library.py");
    let script_path = if script.is_file() {
        script
    } else {
        PathBuf::from("/home/chivda/projects/phantom-ide/scripts/index_library.py")
    };
    if script_path.is_file() {
        let out = Command::new("/usr/bin/python3")
            .arg(&script_path)
            .env("PHANTOM_LIBRARY_DIR", &lib)
            .env("PHANTOM_STATE_DIR", state_dir)
            .env_remove("PHANTOM_SESSION_TOKEN")
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .kill_on_drop(true)
            .output()
            .await;
        if let Ok(res) = out {
            if res.status.success() {
                if let Some(st) = read_sqlite_library_status(workspace_dir, state_dir) {
                    return Ok(st);
                }
            }
        }
    }
    Ok(json!({
        "library_dir": lib.to_string_lossy(),
        "book_count": 0,
        "total_chunks": 0,
        "total_pages": 0,
        "books": [],
    }))
}

fn search_library(state_dir: &Path, lang: &str, query: &str) -> String {
    let Some(fts_q) = fts_terms_query(query) else {
        return String::new();
    };
    let db_path = state_dir.join("library.sqlite3");
    if !db_path.is_file() {
        return String::new();
    }
    let Ok(conn) = Connection::open_with_flags(&db_path, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY)
    else {
        return String::new();
    };
    let folder = match lang {
        "python" | "rust" | "c" | "cpp" => lang,
        _ => "systems",
    };
    let sql = "SELECT title, folder, page, content, bm25(book_pages) AS s
               FROM book_pages
               WHERE (folder = ?1 OR folder = 'systems') AND book_pages MATCH ?2
               ORDER BY CASE WHEN folder = ?1 THEN 0 ELSE 1 END, s
               LIMIT 10";
    let Ok(mut st) = conn.prepare(sql) else {
        return String::new();
    };
    let Ok(rows) = st.query_map(params![folder, fts_q], |r| {
        Ok((
            r.get::<_, String>(0)?,
            r.get::<_, i64>(2)?,
            r.get::<_, String>(3)?,
        ))
    }) else {
        return String::new();
    };
    let mut hits = vec![];
    for row in rows.flatten() {
        let (title, page, content) = row;
        if page < 12 || content.contains("....") {
            continue;
        }
        let snippet: String = content.chars().take(520).collect();
        hits.push(format!("[{title} · p. {page}]\n{snippet}"));
        if hits.len() >= 3 {
            break;
        }
    }
    hits.join("\n\n")
}

fn search_library_api(state_dir: &Path, v: &V) -> R {
    let query = v["q"].as_str().unwrap_or("").trim();
    if query.is_empty() {
        return Ok(json!({ "query": "", "hits": [] }));
    }
    let Some(fts_q) = fts_terms_query(query) else {
        return Ok(json!({ "query": query, "hits": [] }));
    };
    let db_path = state_dir.join("library.sqlite3");
    if !db_path.is_file() {
        return Ok(json!({ "query": query, "hits": [] }));
    }
    let conn = Connection::open_with_flags(&db_path, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY)?;
    let folder = v["folder"].as_str().map(str::trim).filter(|s| !s.is_empty() && *s != "all");
    let limit = v["limit"]
        .as_str()
        .and_then(|s| s.parse::<i64>().ok())
        .or_else(|| v["limit"].as_i64())
        .unwrap_or(14)
        .clamp(1, 30);
    let mut hits: Vec<V> = vec![];
    if let Some(f) = folder {
        let mut st = conn.prepare(
            "SELECT title, folder, page, snippet(book_pages, 3, '«', '»', '…', 34)
             FROM book_pages
             WHERE folder = ?1 AND book_pages MATCH ?2
             ORDER BY bm25(book_pages)
             LIMIT ?3",
        )?;
        let rows = st.query_map(params![f, fts_q, limit], |r| {
            Ok(json!({
                "title": r.get::<_, String>(0)?,
                "folder": r.get::<_, String>(1)?,
                "page": r.get::<_, i64>(2)?,
                "snippet": r.get::<_, String>(3)?,
            }))
        })?;
        for row in rows.flatten() {
            hits.push(row);
        }
    } else {
        let mut st = conn.prepare(
            "SELECT title, folder, page, snippet(book_pages, 3, '«', '»', '…', 34)
             FROM book_pages
             WHERE book_pages MATCH ?1
             ORDER BY bm25(book_pages)
             LIMIT ?2",
        )?;
        let rows = st.query_map(params![fts_q, limit], |r| {
            Ok(json!({
                "title": r.get::<_, String>(0)?,
                "folder": r.get::<_, String>(1)?,
                "page": r.get::<_, i64>(2)?,
                "snippet": r.get::<_, String>(3)?,
            }))
        })?;
        for row in rows.flatten() {
            hits.push(row);
        }
    }
    Ok(json!({ "query": query, "hits": hits }))
}

fn read_book_page(state_dir: &Path, v: &V) -> R {
    let book = field(v, "book")?;
    let page = v["page"]
        .as_str()
        .and_then(|s| s.parse::<i64>().ok())
        .or_else(|| v["page"].as_i64())
        .ok_or(BAD)?;
    let db_path = state_dir.join("library.sqlite3");
    if !db_path.is_file() {
        return Err(MISSING);
    }
    let conn = Connection::open_with_flags(&db_path, rusqlite::OpenFlags::SQLITE_OPEN_READ_ONLY)?;
    let total_pages: i64 = conn
        .query_row("SELECT COALESCE(MAX(page), 0) FROM page_store WHERE title=?", [book], |r| r.get(0))
        .unwrap_or(0);
    let row: Option<(String, String, i64, String)> = conn
        .query_row(
            "SELECT title, folder, page, content FROM page_store WHERE title=? AND page >= ? ORDER BY page ASC LIMIT 1",
            params![book, page.max(1)],
            |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?)),
        )
        .optional()?;
    let Some((title, folder, actual_page, content)) = row else {
        return Err(MISSING);
    };
    Ok(json!({
        "title": title,
        "folder": folder,
        "page": actual_page,
        "total_pages": total_pages,
        "content": content,
    }))
}

fn lesson_book_refs(content_dir: &Path, v: &V) -> R {
    let lid = field(v, "lesson_id")?;
    let refs_path = content_dir.join("book_refs.json");
    let refs = fs::read(&refs_path)
        .ok()
        .and_then(|b| serde_json::from_slice::<V>(&b).ok())
        .and_then(|map| map.get(lid).cloned())
        .unwrap_or_else(|| json!([]));
    Ok(json!({ "lesson_id": lid, "refs": refs }))
}

fn golden_rules(content_dir: &Path, v: &V) -> R {
    let lang = v["language"].as_str().map(str::trim).filter(|s| !s.is_empty() && *s != "all");
    let rules_path = content_dir.join("golden_rules.json");
    let mut items: Vec<V> = fs::read(&rules_path)
        .ok()
        .and_then(|b| serde_json::from_slice::<V>(&b).ok())
        .and_then(|obj| obj["rules"].as_array().cloned())
        .unwrap_or_default();
    if let Some(l) = lang {
        items.retain(|r| {
            let rl = r["language"].as_str().unwrap_or("");
            rl == l || rl == "systems"
        });
    }
    Ok(json!({ "items": items }))
}

pub async fn feynman_grade(a: &App, v: &V) -> R {
    let lesson_id = field(v, "lesson_id")?;
    let lang = field(v, "language")?;
    let topic = field(v, "topic")?;
    let explanation = field(v, "explanation")?.trim();
    if explanation.chars().count() < 20 {
        return Err(E(422, "Write at least 20 characters explaining the mechanism in your own words."));
    }
    let book_ctx = search_library(&a.state_dir, lang, topic);
    let lec_md = v["lecture_md"].as_str().unwrap_or("");

    // Deterministic offline evaluation baseline
    let word_count = explanation.split_whitespace().count();
    let topic_low = format!("{topic} {lec_md} {book_ctx}").to_lowercase();
    let exp_low = explanation.to_lowercase();
    let mut key_hits = 0usize;
    for w in explanation
        .split(|c: char| !c.is_alphanumeric() && c != '_')
        .map(str::to_lowercase)
    {
        if w.len() >= 4 && topic_low.contains(&w) {
            key_hits += 1;
        }
    }
    let has_reasoning = ["because", "so ", "when", "memory", "stack", "heap", "pointer", "borrow", "owner", "reference", "type", "scope", "prevent", "avoid", "copy", "move", "compile", "runtime"]
        .iter()
        .any(|k| exp_low.contains(k));
    let mut score: i64 = (45 + (word_count.min(35) as i64) + (key_hits.min(8) as i64 * 3) + if has_reasoning { 10 } else { 0 }).clamp(35, 96);
    let mut feedback = if score >= 75 {
        format!(
            "Solid Feynman explanation ({word_count} words, clear causal reasoning). Verified & queued for your Tracewise Mastery Proofs ledger."
        )
    } else {
        format!(
            "Good start ({word_count} words), but deepen the 'why' — explain what happens in memory or at compile/runtime and why the trap happens."
        )
    };

    // Upgrade grading with Local AI if connected!
    let (provider, endpoint, model) = load_ai_cfg(a);
    let client = Path::new("/usr/bin/curl");
    if is_local_endpoint(&endpoint) && client.exists() {
        let prompt = format!(
            "Grade this student's Feynman explanation of '{topic}' ({lang}).\nStudent explanation: \"{explanation}\"\nBook context:\n{book_ctx}\n\nRespond ONLY with JSON: {{\"score\": 0-100, \"feedback\": \"2 crisp sentences noting what's accurate and any subtle misconception\"}}."
        );
        let msgs = vec![
            json!({"role": "system", "content": "Strict JSON only."}),
            json!({"role": "user", "content": prompt}),
        ];
        let base = endpoint.trim().trim_end_matches('/');
        let raw_text = if provider == "openai" {
            let url = if base.ends_with("/v1") { format!("{base}/chat/completions") } else { format!("{base}/v1/chat/completions") };
            curl_json(client, "POST", &url, Some(&json!({"model": model, "messages": msgs, "temperature": 0.2})), None, 20, true)
                .await
                .and_then(|res| res["choices"][0]["message"]["content"].as_str().map(str::to_owned))
        } else {
            let url = format!("{base}/api/chat");
            curl_json(client, "POST", &url, Some(&json!({"model": model, "stream": false, "messages": msgs})), None, 20, true)
                .await
                .and_then(|res| res["message"]["content"].as_str().map(str::to_owned))
        };
        if let Some(txt) = raw_text {
            let slice = txt.find('{').and_then(|s| txt.rfind('}').map(|e| &txt[s..=e])).unwrap_or(txt.trim());
            if let Ok(parsed) = serde_json::from_str::<V>(slice) {
                if let (Some(sc), Some(fb)) = (parsed["score"].as_i64(), parsed["feedback"].as_str()) {
                    score = sc.clamp(0, 100);
                    feedback = fb.to_owned();
                }
            }
        }
    }

    let passed = score >= 70;
    let now = Utc::now().timestamp_millis();
    {
        let db = a.db.lock().unwrap();
        db.execute(
            "INSERT INTO feynman_proofs(lesson_id,language,topic,explanation,score,feedback,passed,created_at) VALUES(?,?,?,?,?,?,?,?)
             ON CONFLICT(lesson_id) DO UPDATE SET topic=excluded.topic, explanation=excluded.explanation, score=excluded.score, feedback=excluded.feedback, passed=excluded.passed, created_at=excluded.created_at",
            params![lesson_id, lang, topic, explanation, score, feedback, if passed { 1 } else { 0 }, now],
        )?;
        let _ = log_study(&db, 5);
    }
    maybe_auto_sync(a).await;
    Ok(json!({
        "lesson_id": lesson_id,
        "language": lang,
        "topic": topic,
        "explanation": explanation,
        "score": score,
        "feedback": feedback,
        "passed": passed,
        "created_at": stamp(now)
    }))
}

pub async fn library_route(a: &App, op: &str, v: &V) -> R {
    let _ = ensure_library_dir(&a.workspace_dir);
    match op {
        "GET library" => {
            if let Some(st) = read_sqlite_library_status(&a.workspace_dir, &a.state_dir) {
                Ok(st)
            } else {
                run_python_indexer(&a.workspace_dir, &a.state_dir, &a.content_dir).await
            }
        }
        "POST library/reindex" => {
            run_python_indexer(&a.workspace_dir, &a.state_dir, &a.content_dir).await
        }
        "GET library/search" => search_library_api(&a.state_dir, v),
        "GET library/page" => read_book_page(&a.state_dir, v),
        "GET library/refs" => lesson_book_refs(&a.content_dir, v),
        "GET library/rules" => golden_rules(&a.content_dir, v),
        _ => Err(MISSING),
    }
}

fn offline_custom_drill(lang: &str, category: &str, based_on: &str) -> V {
    let (title, topic, prompt_md, broken_code, expected_stdout, hint) = match (lang, category) {
        ("rust", "borrow_checker") => (
            "Borrow & Ownership Repair",
            "Borrow Checker (E0382 / E0502)",
            "Fix the moved-value & mutable-borrow conflict so `tags` is borrowed cleanly without cloning unnecessarily, and print `2: rust,systems`.",
            "fn main() {\n    let mut tags = vec![String::from(\"rust\")];\n    let first = &tags[0];\n    tags.push(String::from(\"systems\"));\n    println!(\"{}: {},{}\", tags.len(), first, tags[1]);\n}\n",
            "2: rust,systems\n",
            "Finish mutating `tags` BEFORE taking an immutable borrow (`&tags[0]`), or index after `push`."
        ),
        ("rust", _) => (
            "Option/Result Idiomatic Unwrap Drill",
            "Safe Pattern Matching & Iterators",
            "Fix the compiler error so `parse_sum` sums valid integers cleanly without panicking and prints `30`.",
            "fn parse_sum(items: &[&str]) -> i32 {\n    let mut total = 0;\n    for s in items {\n        total += s.parse::<i32>();\n    }\n    total\n}\nfn main() {\n    println!(\"{}\", parse_sum(&[\"10\", \"bad\", \"20\"]));\n}\n",
            "30\n",
            "`s.parse::<i32>()` returns `Result<i32, _>`. Use `.ok()` with `if let Ok(n)` or `.filter_map(|s| s.parse::<i32>().ok()).sum()`."
        ),
        ("c", "memory_sanitizer") | ("c", "bounds_index") => (
            "Off-By-One & ASan Bounds Repair",
            "C Array Bounds & Memory Safety",
            "This C loop reads past the array end (caught by Strict ASan/UBSan!). Fix the loop bound so it sums `{4, 8, 15, 16}` cleanly and prints `43`.",
            "#include <stdio.h>\nint main(void) {\n    int nums[4] = {4, 8, 15, 16};\n    int sum = 0;\n    for (int i = 0; i <= 4; i++) {\n        sum += nums[i];\n    }\n    printf(\"%d\\n\", sum);\n    return 0;\n}\n",
            "43\n",
            "An array of length 4 has valid indices `0..3`, so use `i < 4` instead of `i <= 4`."
        ),
        ("c", _) => (
            "Pointer Swap & Const-Correctness Drill",
            "C Pointers & Indirection",
            "Fix `swap_ints` so it swaps the caller's values through pointers instead of local copies, printing `9 4`.",
            "#include <stdio.h>\nvoid swap_ints(int a, int b) {\n    int tmp = a; a = b; b = tmp;\n}\nint main(void) {\n    int x = 4, y = 9;\n    swap_ints(x, y);\n    printf(\"%d %d\\n\", x, y);\n    return 0;\n}\n",
            "9 4\n",
            "Pass `&x, &y` and accept `int *a, int *b`, then dereference `*a` and `*b` inside `swap_ints`."
        ),
        ("cpp", "memory_sanitizer") | ("cpp", "bounds_index") => (
            "Vector Bounds & Reference Safety Drill",
            "C++20 Bounds & Reference Lifetime",
            "Fix the out-of-bounds loop and dangling reference so `scores` prints `10 20 30` cleanly under ASan/UBSan.",
            "#include <iostream>\n#include <vector>\nint main() {\n    std::vector<int> scores{10, 20, 30};\n    for (size_t i = 0; i <= scores.size(); ++i) {\n        std::cout << scores[i] << (i + 1 < scores.size() ? \" \" : \"\\n\");\n    }\n}\n",
            "10 20 30\n",
            "Use `i < scores.size()` (or a range-for loop) so you never read `scores[scores.size()]`."
        ),
        ("cpp", _) => (
            "Move Semantics & Const-Ref Drill",
            "C++20 Value Categories & `std::move`",
            "Fix the function signature and loop so `labels` are summed without copying strings and prints `11`.",
            "#include <iostream>\n#include <string>\n#include <vector>\nsize_t total_chars(const std::vector<std::string>& items) {\n    size_t n = 0;\n    for (auto s : items) n += s.len();\n    return n;\n}\nint main() {\n    std::vector<std::string> v{\"rust\", \"cpp\", \"code\"};\n    std::cout << total_chars(v) << \"\\n\";\n}\n",
            "11\n",
            "In C++, `std::string` uses `.size()` (not `.len()`), and iterate by `const auto& s : items` to avoid copying."
        ),
        _ => (
            "Mutable Default & Aliasing Trap Repair",
            "Python Data Model & Strict Linting",
            "Fix the famous mutable default list bug so `append_tag('a')` and `append_tag('b')` don't leak state across calls, printing `['a']` then `['b']`.",
            "def append_tag(tag, bucket=[]):\n    bucket.append(tag)\n    return bucket\n\nprint(append_tag('a'))\nprint(append_tag('b'))\n",
            "['a']\n['b']\n",
            "Use `bucket=None` in the signature and `if bucket is None: bucket = []` inside the function."
        ),
    };
    json!({
        "title": title,
        "language": lang,
        "topic": topic,
        "based_on": based_on,
        "prompt_md": prompt_md,
        "broken_code": broken_code,
        "expected_stdout": expected_stdout,
        "hint": hint,
        "provider": "fallback"
    })
}

pub async fn custom_drill(a: &App, v: &V) -> R {
    let lang = field(v, "language")?;
    let (top_cat, top_msg, weak_topic) = {
        let db = a.db.lock().unwrap();
        let err: Option<(String, String, i64)> = db
            .query_row(
                "SELECT category, message, seen_count FROM error_log WHERE language=? ORDER BY seen_count DESC, last_seen_at DESC LIMIT 1",
                [lang],
                |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?)),
            )
            .optional()?;
        let wk: Option<(String, i64)> = db
            .query_row(
                "SELECT topic, misses FROM weak_spots WHERE language=? AND streak < 3 ORDER BY misses DESC, updated_at DESC LIMIT 1",
                [lang],
                |r| Ok((r.get(0)?, r.get(1)?)),
            )
            .optional()?;
        let (c, m) = err
            .map(|(c, m, n)| (c, format!("{m} ({n}x)")))
            .unwrap_or_else(|| ("general".into(), String::new()));
        let wt = wk.map(|(t, n)| format!("{t} ({n} misses)")).unwrap_or_default();
        (c, m, wt)
    };
    let based_on = match (!top_msg.is_empty(), !weak_topic.is_empty()) {
        (true, true) => format!("Error pattern `{top_cat}` ({top_msg}) + Weak spot: {weak_topic}"),
        (true, false) => format!("Recent error pattern `{top_cat}`: {top_msg}"),
        (false, true) => format!("Weak spot: {weak_topic}"),
        (false, false) => format!("Core {lang} bug-repair fundamentals"),
    };
    let fallback = offline_custom_drill(lang, &top_cat, &based_on);

    let (provider, endpoint, model) = load_ai_cfg(a);
    let client = Path::new("/usr/bin/curl");
    if !is_local_endpoint(&endpoint) || !client.exists() {
        return Ok(fallback);
    }
    let prompt = format!(
        "Create ONE short, self-contained {lang} debugging drill targeting: {based_on}. \
         Reply ONLY with valid JSON containing keys: title, topic, prompt_md, broken_code, expected_stdout, hint. \
         `broken_code` must be <= 20 lines with 1 clear bug; `expected_stdout` must end with \\n."
    );
    let msgs = vec![
        json!({"role": "system", "content": "Output strict JSON only, no markdown fences."}),
        json!({"role": "user", "content": prompt}),
    ];
    let base = endpoint.trim().trim_end_matches('/');
    let raw_text = if provider == "openai" {
        let url = if base.ends_with("/v1") {
            format!("{base}/chat/completions")
        } else {
            format!("{base}/v1/chat/completions")
        };
        let payload = json!({"model": model, "messages": msgs, "temperature": 0.4});
        curl_json(client, "POST", &url, Some(&payload), None, 25, true)
            .await
            .and_then(|res| res["choices"][0]["message"]["content"].as_str().map(str::to_owned))
    } else {
        let url = format!("{base}/api/chat");
        let payload = json!({"model": model, "stream": false, "messages": msgs});
        curl_json(client, "POST", &url, Some(&payload), None, 25, true)
            .await
            .and_then(|res| res["message"]["content"].as_str().map(str::to_owned))
    };
    if let Some(txt) = raw_text {
        let trimmed = txt.trim();
        let slice = trimmed
            .find('{')
            .and_then(|s| trimmed.rfind('}').map(|e| &trimmed[s..=e]))
            .unwrap_or(trimmed);
        if let Ok(mut parsed) = serde_json::from_str::<V>(slice) {
            if parsed["broken_code"].is_string() && parsed["expected_stdout"].is_string() {
                parsed["language"] = json!(lang);
                parsed["based_on"] = json!(based_on);
                parsed["provider"] = json!(provider);
                if !parsed["title"].is_string() {
                    parsed["title"] = json!("Custom Mistake Drill");
                }
                if !parsed["topic"].is_string() {
                    parsed["topic"] = json!(top_cat);
                }
                if !parsed["prompt_md"].is_string() {
                    parsed["prompt_md"] = json!("Fix the bug and match the expected output.");
                }
                if !parsed["hint"].is_string() {
                    parsed["hint"] = json!("Read the first compiler or runtime diagnostic carefully.");
                }
                return Ok(parsed);
            }
        }
    }
    Ok(fallback)
}

#[test]
fn preserves_state() {
    let dir = tempfile::tempdir().unwrap();
    let p = dir.path().join("state.json");
    fs::write(&p, r#"{"keep":1,"phantom_forge":{"keep":2}}"#).unwrap();
    merge(
        &p,
        &[json!({"title":"Exam","due_at":"2027-01-01T00:00:00.000Z"})],
    )
    .unwrap();
    let v: V = serde_json::from_slice(&fs::read(p).unwrap()).unwrap();
    assert_eq!(v["keep"], 1);
    assert_eq!(v["phantom_forge"]["keep"], 2);
    assert_eq!(v["deadlineDate"], "2027-01-01");
}

#[tokio::test]
async fn offline_modes_are_deterministic() {
    let dir = tempfile::tempdir().unwrap();
    let absent = dir.path().join("missing-client");
    let mut answers = std::collections::HashSet::new();
    for (mode, tier) in [
        ("hint", Some(1)),
        ("hint", Some(2)),
        ("hint", Some(3)),
        ("explain", None),
        ("review", None),
        ("chat", None),
    ] {
        let v = json!({"mode":mode,"tier":tier,"language":"python","source":"print(x)","stderr":"NameError: x is not defined","question":"Why did x fail?"});
        let result = coach(&v, &absent, "ollama", "http://127.0.0.1:11434", "qwen3-coder:latest", "")
            .await
            .unwrap();
        assert_eq!(result["provider"], "fallback");
        assert_eq!(
            result,
            coach(&v, &absent, "ollama", "http://127.0.0.1:11434", "qwen3-coder:latest", "")
                .await
                .unwrap()
        );
        assert!(answers.insert(result["answer"].to_string()));
    }
}

#[tokio::test]
async fn desktop_command_and_failure_warning() {
    use std::os::unix::fs::PermissionsExt;
    let dir = tempfile::tempdir().unwrap();
    let program = dir.path().join("ctl");
    assert!(notify(&program, 2).await.unwrap()["warning"].is_string());
    fs::write(
        &program,
        "#!/bin/sh\n[ \"$1\" = cutin ] && [ \"$2\" = 'DEADLINE SYNCED' ] && [ \"$#\" = 2 ]\n",
    )
    .unwrap();
    fs::set_permissions(&program, fs::Permissions::from_mode(0o700)).unwrap();
    assert_eq!(
        notify(&program, 2).await.unwrap(),
        json!({"written":2,"triggered":true})
    );
}
