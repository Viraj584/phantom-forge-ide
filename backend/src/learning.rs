use super::*;
use rusqlite::{params, OptionalExtension, TransactionBehavior::Immediate};
mod bridge;
pub use bridge::{ai_route, sensei, tracewise_route};

fn load(path: &Path, key: &str, out: &mut Vec<V>) {
    if path.is_symlink() {
        return;
    }
    if path.is_dir() {
        if let Ok(entries) = fs::read_dir(path) {
            for ent in entries.flatten() {
                load(&ent.path(), key, out)
            }
        }
        return;
    }
    if !path.extension().is_some_and(|e| e == "json") {
        return;
    }
    if let Some(v) = fs::read(path)
        .ok()
        .and_then(|b| serde_json::from_slice::<V>(&b).ok())
    {
        let data = [
            key,
            &key.replace('-', "_"),
            "items",
            "lessons",
            "challenges",
            "exams",
            "blueprints",
        ]
        .iter()
        .find_map(|k| v.get(*k))
        .unwrap_or(&v);
        if let Some(arr) = data.as_array() {
            out.extend(arr.iter().cloned())
        } else if data["id"].is_string() {
            out.push(data.clone())
        }
    }
}

pub fn catalog(dir: &Path) -> V {
    let mut catalog = json!({});
    let exercise = json!({"id":"hello","title":"Hello","languages":["python","c","cpp","rust","javascript","asm_x86_64"],"prompt_md":"Print Hello followed by a newline.","examples":[{"stdin":"","stdout":"Hello\n"}],"starter":{"python":"print('Hello')\n"},"difficulty":"easy"});
    for (key, alias, fallback) in [
        (
            "curriculum",
            "lessons",
            json!({"id":"first","title":"First program","language":"python","body_md":"Run print to write a line to standard output.","starter":"print('Hello')","order":1}),
        ),
        ("practice", "drills", exercise.clone()),
        ("boss-exams", "boss_exams", exercise),
        (
            "projects",
            "blueprints",
            json!({"id":"greeter","title":"Greeter","language":"python","description_md":"Build a greeting program.","files":{"main.py":"print('Hello')\n"},"milestones":[{"id":"hello","title":"Hello","instructions_md":"Print Hello","checks":[{"path":"main.py","stdout":"Hello\n"}]}]}),
        ),
    ] {
        let mut rows = vec![];
        for name in [key, alias] {
            for p in [dir.join(name), dir.join(format!("{name}.json"))] {
                load(&p, key, &mut rows)
            }
        }
        let mut seen = std::collections::HashSet::new();
        rows.retain(|v| {
            v["title"].is_string()
                && v["id"]
                    .as_str()
                    .is_some_and(|s| !s.is_empty() && seen.insert(s.to_owned()))
        });
        if rows.is_empty() {
            rows.push(fallback)
        }
        catalog[key] = V::Array(rows);
    }
    catalog
}

fn sanitize_quiz(arr: &[V]) -> Vec<V> {
    arr.iter()
        .map(|q| {
            let mut o = json!({
                "id": q["id"],
                "kind": q["kind"],
                "question": q["question"],
                "options": q["options"],
            });
            if q["code"].is_string() {
                o["code"] = q["code"].clone();
            }
            o
        })
        .collect()
}

fn public(key: &str, v: &V) -> V {
    let keys = match key {
        "curriculum" => "id title language body_md starter order module phase phase_title day sprint_minutes summary builtins syntax_drill",
        "projects" => "id title language description_md milestones",
        _ => "id title prompt_md languages starter examples difficulty time_limit_minutes",
    };
    let mut out = json!({});
    for k in keys.split_whitespace() {
        if !v[k].is_null() {
            out[k] = v[k].clone()
        }
    }
    if key == "curriculum" {
        if let Some(quiz) = v["quiz"].as_array() {
            out["quiz"] = V::Array(sanitize_quiz(quiz));
        }
    }
    if let Some(arr) = out["milestones"].as_array_mut() {
        for m in arr {
            *m = json!({"id":m["id"],"title":m["title"],"instructions_md":m["instructions_md"]})
        }
    }
    out
}

pub fn open(state: &Path, c: &V) -> R<Connection> {
    let mut db = Connection::open(state.join("progress.sqlite3"))?;
    db.execute_batch("PRAGMA foreign_keys=ON; PRAGMA busy_timeout=2000;")?;
    match db.query_row("PRAGMA user_version", [], |r| r.get::<_, i64>(0))? {
        0 => db.execute_batch(include_str!("../../shared/schema.sql"))?,
        1 => db.execute_batch(
            "BEGIN IMMEDIATE;
             CREATE TABLE IF NOT EXISTS quiz_attempts (
                 id TEXT PRIMARY KEY,
                 lesson_id TEXT NOT NULL,
                 language TEXT NOT NULL,
                 score INTEGER NOT NULL CHECK (score >= 0),
                 total INTEGER NOT NULL CHECK (total > 0),
                 graded_at INTEGER NOT NULL
             ) STRICT;
             CREATE INDEX IF NOT EXISTS quiz_attempts_lesson ON quiz_attempts(lesson_id, graded_at DESC);
             CREATE TABLE IF NOT EXISTS settings (
                 key TEXT PRIMARY KEY,
                 value TEXT NOT NULL
             ) STRICT, WITHOUT ROWID;
             CREATE TABLE IF NOT EXISTS study_log (
                 day_key TEXT PRIMARY KEY,
                 minutes INTEGER NOT NULL CHECK (minutes >= 0)
             ) STRICT, WITHOUT ROWID;
             CREATE TABLE IF NOT EXISTS weak_spots (
                 question_id TEXT PRIMARY KEY,
                 lesson_id TEXT NOT NULL,
                 language TEXT NOT NULL,
                 topic TEXT NOT NULL,
                 misses INTEGER NOT NULL CHECK (misses >= 0),
                 streak INTEGER NOT NULL CHECK (streak >= 0),
                 updated_at INTEGER NOT NULL
             ) STRICT;
             CREATE INDEX IF NOT EXISTS weak_spots_lang ON weak_spots(language, streak, misses DESC);
             PRAGMA user_version = 3;
             COMMIT;",
        )?,
        2 => db.execute_batch(
            "BEGIN IMMEDIATE;
             CREATE TABLE IF NOT EXISTS weak_spots (
                 question_id TEXT PRIMARY KEY,
                 lesson_id TEXT NOT NULL,
                 language TEXT NOT NULL,
                 topic TEXT NOT NULL,
                 misses INTEGER NOT NULL CHECK (misses >= 0),
                 streak INTEGER NOT NULL CHECK (streak >= 0),
                 updated_at INTEGER NOT NULL
             ) STRICT;
             CREATE INDEX IF NOT EXISTS weak_spots_lang ON weak_spots(language, streak, misses DESC);
             PRAGMA user_version = 3;
             COMMIT;",
        )?,
        3 => (),
        _ => return Err(E(500, "Unsupported schema")),
    }
    let tx = db.transaction_with_behavior(Immediate)?;
    for (key, kind) in [
        ("curriculum", "lesson"),
        ("practice", "practice"),
        ("boss-exams", "boss_exam"),
    ] {
        for row in c[key].as_array().unwrap() {
            tx.execute(
                "INSERT INTO targets(kind,id) VALUES(?,?) ON CONFLICT DO NOTHING",
                params![kind, field(row, "id")?],
            )?;
        }
    }
    tx.commit()?;
    Ok(db)
}

pub(crate) fn setting_get(db: &Connection, key: &str) -> Option<String> {
    db.query_row("SELECT value FROM settings WHERE key=?", [key], |r| r.get(0))
        .optional()
        .ok()
        .flatten()
}

pub(crate) fn setting_set(db: &Connection, key: &str, value: &str) -> R<()> {
    db.execute(
        "INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        params![key, value],
    )?;
    Ok(())
}

pub(crate) fn today_key() -> String {
    Utc::now().format("%Y-%m-%d").to_string()
}

pub(crate) fn log_study(db: &Connection, add_minutes: i64) -> R<()> {
    let day = today_key();
    db.execute(
        "INSERT INTO study_log(day_key,minutes) VALUES(?,?) ON CONFLICT(day_key) DO UPDATE SET minutes=min(960, minutes + excluded.minutes)",
        params![day, add_minutes.max(1)],
    )?;
    Ok(())
}

fn get<'a>(a: &'a App, key: &str, id: &str) -> R<&'a V> {
    a.catalog[key]
        .as_array()
        .unwrap()
        .iter()
        .find(|v| v["id"] == id)
        .ok_or(MISSING)
}

fn rows(db: &Connection, sql: &str) -> R<Vec<V>> {
    let mut stmt = db.prepare(sql)?;
    let mut out = vec![];
    for row in stmt.query_map([], |r| r.get::<_, String>(0))? {
        let mut item: V = serde_json::from_str(&row?).map_err(|_| BAD)?;
        for k in ["due_at", "completed_at"] {
            if let Some(ms) = item[k].as_i64() {
                item[k] = json!(stamp(ms))
            }
        }
        if item["target"].is_null() {
            item.as_object_mut().unwrap().remove("target");
        }
        out.push(item);
    }
    Ok(out)
}

fn deadlines(db: &Connection) -> R<Vec<V>> {
    rows(db,"SELECT json_object('id',d.id,'title',title,'due_at',due_at,'completed_at',completed_at,'target',CASE WHEN target_kind IS NOT NULL THEN json_object('kind',target_kind,'id',target_id) END) FROM deadlines d LEFT JOIN targets t ON t.kind=target_kind AND t.id=target_id ORDER BY due_at,d.id")
}

fn quiz_scores(db: &Connection) -> R<V> {
    let mut stmt = db.prepare(
        "SELECT lesson_id, MAX(score), MAX(total), COUNT(*) FROM quiz_attempts GROUP BY lesson_id",
    )?;
    let mut map = serde_json::Map::new();
    for r in stmt.query_map([], |row| {
        Ok((
            row.get::<_, String>(0)?,
            row.get::<_, i64>(1)?,
            row.get::<_, i64>(2)?,
            row.get::<_, i64>(3)?,
        ))
    })? {
        let (lid, best, total, attempts) = r?;
        map.insert(
            lid,
            json!({"best": best, "total": total, "attempts": attempts}),
        );
    }
    Ok(V::Object(map))
}

fn progress(db: &Connection) -> R {
    let completed=rows(db,"SELECT json_object('kind',kind,'id',id,'completed_at',completed_at) FROM targets WHERE completed_at IS NOT NULL ORDER BY kind,id")?;
    let reviews=rows(db,"SELECT json_object('practice_id',practice_id,'streak',streak,'interval_days',interval_days,'due_at',due_at) FROM reviews ORDER BY due_at,practice_id")?;
    let projects=rows(db,"SELECT json_object('project_id',project_id,'path',path,'instance_id',instance_id,'verified_milestones',(SELECT json_group_array(milestone_id) FROM milestone_passes m WHERE m.instance_id=p.instance_id)) FROM project_instances p ORDER BY instance_id")?;
    let weak_spots = rows(
        db,
        "SELECT json_object('question_id',question_id,'lesson_id',lesson_id,'language',language,'topic',topic,'misses',misses,'streak',streak) FROM weak_spots WHERE streak < 3 ORDER BY misses DESC, updated_at DESC LIMIT 50",
    )?;
    let mins: i64 = db
        .query_row(
            "SELECT minutes FROM study_log WHERE day_key=?",
            [today_key()],
            |r| r.get(0),
        )
        .optional()?
        .unwrap_or(0);
    let active_sprint = setting_get(db, "active_sprint")
        .and_then(|s| serde_json::from_str::<V>(&s).ok())
        .unwrap_or(V::Null);
    Ok(json!({
        "completed": completed,
        "reviews": reviews,
        "projects": projects,
        "deadlines": deadlines(db)?,
        "quiz_scores": quiz_scores(db)?,
        "weak_spots": weak_spots,
        "study_minutes_today": mins,
        "active_sprint": active_sprint
    }))
}

pub(crate) fn complete(db: &Connection, kind: &str, key: &str, now: i64) -> R<i64> {
    Ok(db.query_row("UPDATE targets SET completed_at=coalesce(completed_at,?) WHERE kind=? AND id=? RETURNING completed_at",params![now,kind,key],|r|r.get(0))?)
}

fn cases(item: &V) -> Vec<&V> {
    let mut tests = vec![];
    for key in [
        "tests",
        "test_cases",
        "hidden_tests",
        "private_tests",
        "cases",
        "public_tests",
    ] {
        if let Some(arr) = item[key].as_array() {
            tests.extend(arr)
        } else if let Some(obj) = item[key].as_object() {
            for v in obj.values() {
                if let Some(arr) = v.as_array() {
                    tests.extend(arr)
                }
            }
        }
    }
    if tests.is_empty() {
        if let Some(arr) = item["examples"].as_array() {
            tests.extend(arr)
        }
    }
    tests
}

async fn check(submission: &V, test: &V) -> R<(bool, bool, V)> {
    let expected = test["stdout"]
        .as_str()
        .or(test["expected_stdout"].as_str())
        .or(test["expected"].as_str())
        .or(test["output"].as_str())
        .ok_or(BAD)?;
    let res=engine::run("POST run",&json!({"language":submission["language"],"source":submission["source"],"stdin":test["stdin"].as_str().or(test["input"].as_str()).unwrap_or("")})).await?;
    let build = res["stage"] != "execute";
    let ok = !build
        && res["exit_code"] == 0
        && res["truncated"] == false
        && field(&res, "stdout")?.replace("\r\n", "\n") == expected.replace("\r\n", "\n");
    Ok((
        ok,
        build,
        if build {
            res["diagnostics"].clone()
        } else {
            json!([])
        },
    ))
}

async fn grade(a: &App, v: &V, practice: bool) -> R {
    let (key, kind, param) = if practice {
        ("practice", "practice", "practice_id")
    } else {
        ("boss-exams", "boss_exam", "exam_id")
    };
    let target = field(v, param)?;
    let item = get(a, key, target)?;
    let language = field(v, "language")?;
    if !item["languages"]
        .as_array()
        .is_some_and(|arr| arr.contains(&v["language"]))
    {
        return Err(BAD);
    }
    let tests = cases(item);
    let total = tests.len();
    if total == 0 {
        return Err(BAD);
    }
    let mut count = 0;
    let mut diag = json!([]);
    for t in tests {
        let (pass, build, d) = check(v, t).await?;
        if build {
            diag = d;
            count = 0;
            break;
        }
        count += pass as usize;
    }
    let passed = count == total;
    let now = Utc::now().timestamp_millis();
    let attempt = id();
    let result = {
        let mut db = a.db.lock().unwrap();
        let tx = db.transaction_with_behavior(Immediate)?;
        tx.execute(
            "INSERT INTO attempts VALUES(?,?,?,?,?,?,?)",
            params![attempt, kind, target, language, count, total, now],
        )?;
        log_study(&tx, if practice { 5 } else { 15 })?;
        if passed {
            complete(&tx, kind, target, now)?;
        }
        let mut res = json!({"attempt_id":attempt,"passed":passed,"passed_tests":count,"total_tests":total,"feedback":if passed{"All tests passed."}else{"Check compilation, boundary cases and exact output including newlines."},"diagnostics":diag});
        if practice {
            let streak = if passed {
                tx.query_row(
                    "SELECT streak FROM reviews WHERE practice_id=?",
                    [target],
                    |r| r.get::<_, usize>(0),
                )
                .optional()?
                .unwrap_or(0)
                    + 1
            } else {
                0
            };
            let days = [1i64, 1, 3, 7, 14, 30][streak.min(5)];
            let due = now + days * 86400000;
            tx.execute("INSERT INTO reviews(practice_id,streak,interval_days,due_at) VALUES(?,?,?,?) ON CONFLICT(practice_id) DO UPDATE SET streak=excluded.streak,interval_days=excluded.interval_days,due_at=excluded.due_at",params![target,streak,days,due])?;
            res["review"] =
                json!({"practice_id":target,"streak":streak,"interval_days":days,"due_at":stamp(due)});
        }
        tx.commit()?;
        res
    };
    if passed {
        bridge::maybe_auto_sync(a).await;
    }
    Ok(result)
}

fn instance(db: &Connection, key: &str) -> R<(String, String)> {
    db.query_row(
        "SELECT project_id,path FROM project_instances WHERE instance_id=?",
        [key],
        |r| Ok((r.get(0)?, r.get(1)?)),
    )
    .optional()?
    .ok_or(MISSING)
}

async fn verify(a: &App, v: &V) -> R {
    let key = field(v, "instance_id")?;
    let mid = field(v, "milestone_id")?;
    let (pid, path) = instance(&a.db.lock().unwrap(), key)?;
    let project = get(a, "projects", &pid)?;
    let milestones = project["milestones"].as_array().ok_or(BAD)?;
    let m = milestones.iter().find(|m| m["id"] == mid).ok_or(MISSING)?;
    let rules = m
        .get("checks")
        .or(m.get("verify"))
        .or(m.get("tests"))
        .or(project["checks"].get(mid))
        .ok_or(BAD)?;
    let checks = rules
        .as_array()
        .map(Vec::as_slice)
        .unwrap_or(std::slice::from_ref(rules));
    let mut passed = !checks.is_empty();
    for rule in checks {
        let file = rule["path"]
            .as_str()
            .or(rule["file"].as_str())
            .or(project["entrypoint"].as_str())
            .ok_or(BAD)?;
        let src = match files::read(&a.root, &format!("{path}/{file}")) {
            Ok(s) => s,
            Err(E(404, _)) => {
                passed = false;
                break;
            }
            Err(e) => return Err(e),
        };
        let mut tests = cases(rule);
        if rule.get("stdout").is_some() || rule.get("expected_stdout").is_some() {
            tests.push(rule)
        }
        if !tests.is_empty() {
            for test in tests {
                passed &= check(&json!({"language":project["language"],"source":src}), test)
                    .await?
                    .0
            }
        } else if let Some(s) = rule["contains"].as_str().or(rule["text"].as_str()) {
            passed &= src.contains(s)
        } else if let Some(arr) = rule["contains"].as_array() {
            passed &= arr
                .iter()
                .all(|s| s.as_str().is_some_and(|x| src.contains(x)))
        } else {
            passed &= matches!(rule["type"].as_str(), Some("exists" | "file_exists"))
        }
    }
    if passed {
        {
            let mut db = a.db.lock().unwrap();
            let tx = db.transaction_with_behavior(Immediate)?;
            let now = Utc::now().timestamp_millis();
            tx.execute(
                "INSERT INTO milestone_passes VALUES(?,?,?) ON CONFLICT DO NOTHING",
                params![key, mid, now],
            )?;
            log_study(&tx, 10)?;
            if tx.query_row(
                "SELECT count(*) FROM milestone_passes WHERE instance_id=?",
                [key],
                |r| r.get::<_, usize>(0),
            )? == milestones.len()
            {
                complete(&tx, "project", key, now)?;
            }
            tx.commit()?;
        }
        bridge::maybe_auto_sync(a).await;
    }
    Ok(
        json!({"passed":passed,"feedback":if passed{"Milestone verified."}else{"Review the milestone requirements and try again."}}),
    )
}

fn pop_quiz(a: &App, q: &V) -> R {
    let lang = field(q, "language")?;
    let count = q
        .get("count")
        .and_then(|v| v.as_str().and_then(|s| s.parse::<usize>().ok()).or_else(|| v.as_u64().map(|n| n as usize)))
        .unwrap_or(5)
        .clamp(1, 15);
    let (completed_lessons, weak_qids): (
        std::collections::HashSet<String>,
        std::collections::HashSet<String>,
    ) = {
        let db = a.db.lock().unwrap();
        let mut s1 = db.prepare("SELECT id FROM targets WHERE kind='lesson' AND completed_at IS NOT NULL")?;
        let cset = s1.query_map([], |r| r.get::<_, String>(0))?.filter_map(Result::ok).collect();
        let mut s2 = db.prepare("SELECT question_id FROM weak_spots WHERE language=? AND streak < 3")?;
        let wset = s2.query_map([lang], |r| r.get::<_, String>(0))?.filter_map(Result::ok).collect();
        (cset, wset)
    };
    let mut pool: Vec<(u8, u64, V)> = vec![];
    let seed = Utc::now().timestamp_nanos_opt().unwrap_or(42) as u64;
    for lesson in a.catalog["curriculum"].as_array().unwrap() {
        if lesson["language"].as_str() != Some(lang) {
            continue;
        }
        let lid = lesson["id"].as_str().unwrap_or("");
        let ltitle = lesson["title"].as_str().unwrap_or("");
        let module = lesson["module"].as_u64().unwrap_or(1);
        let base_prio = if completed_lessons.contains(lid) { 2u8 } else { 1u8 };
        if let Some(arr) = lesson["quiz"].as_array() {
            for (idx, qitem) in arr.iter().enumerate() {
                let qid = qitem["id"].as_str().unwrap_or("");
                let priority = if weak_qids.contains(qid) { 0u8 } else { base_prio };
                let mut sanitized = sanitize_quiz(std::slice::from_ref(qitem)).pop().unwrap();
                sanitized["lesson_id"] = json!(lid);
                sanitized["lesson_title"] = json!(ltitle);
                sanitized["module"] = json!(module);
                let mut h = seed.wrapping_add((module * 131) + idx as u64);
                h ^= h >> 12;
                h ^= h << 25;
                h ^= h >> 27;
                pool.push((priority, h.wrapping_mul(0x2545F4914F6CDD1D), sanitized));
            }
        }
    }
    pool.sort_by_key(|(prio, h, _)| (*prio, *h));
    let questions: Vec<V> = pool.into_iter().take(count).map(|(_, _, q)| q).collect();
    Ok(json!({ "questions": questions }))
}

async fn grade_quiz(a: &App, v: &V) -> R {
    let lang = field(v, "language")?;
    let lesson_id = v["lesson_id"].as_str();
    let answers = v["answers"].as_array().ok_or(BAD)?;
    if answers.is_empty() || answers.len() > 30 {
        return Err(BAD);
    }
    // Index every quiz question for this language (or specific lesson)
    let mut lookup = std::collections::HashMap::<String, (String, String, &V)>::new();
    for lesson in a.catalog["curriculum"].as_array().unwrap() {
        if lesson["language"].as_str() != Some(lang) {
            continue;
        }
        let lid = lesson["id"].as_str().unwrap_or("").to_owned();
        let ltitle = lesson["title"].as_str().unwrap_or("").to_owned();
        if let Some(arr) = lesson["quiz"].as_array() {
            for q in arr {
                if let Some(qid) = q["id"].as_str() {
                    lookup.insert(qid.to_owned(), (lid.clone(), ltitle.clone(), q));
                }
            }
        }
    }
    let mut score = 0usize;
    let mut results = vec![];
    let mut ws_updates: Vec<(String, String, String, bool)> = vec![];
    for ans in answers {
        let qid = field(ans, "question_id")?;
        let selected = ans["selected"].as_u64().ok_or(BAD)? as usize;
        let (lid, ltitle, q) = lookup.get(qid).ok_or(MISSING)?;
        let expected = q["answer"].as_u64().ok_or(BAD)? as usize;
        let correct = selected == expected;
        if correct {
            score += 1;
        }
        ws_updates.push((qid.to_owned(), lid.clone(), ltitle.clone(), correct));
        results.push(json!({
            "question_id": qid,
            "correct": correct,
            "expected": expected,
            "explanation": q["explanation"].as_str().unwrap_or("")
        }));
    }
    let total = answers.len();
    let passed = score * 3 >= total * 2; // >= 67% pass threshold
    let now = Utc::now().timestamp_millis();
    let mut lesson_completed = false;
    {
        let mut db = a.db.lock().unwrap();
        let tx = db.transaction_with_behavior(Immediate)?;
        let target_lesson = lesson_id.unwrap_or("pop-quiz");
        tx.execute(
            "INSERT INTO quiz_attempts VALUES(?,?,?,?,?,?)",
            params![id(), target_lesson, lang, score, total, now],
        )?;
        for (qid, lid, topic, correct) in &ws_updates {
            if *correct {
                tx.execute(
                    "UPDATE weak_spots SET streak = streak + 1, updated_at = ? WHERE question_id = ?",
                    params![now, qid],
                )?;
            } else {
                tx.execute(
                    "INSERT INTO weak_spots(question_id,lesson_id,language,topic,misses,streak,updated_at) VALUES(?,?,?,?,1,0,?)
                     ON CONFLICT(question_id) DO UPDATE SET misses = misses + 1, streak = 0, updated_at = excluded.updated_at",
                    params![qid, lid, lang, topic, now],
                )?;
            }
        }
        log_study(&tx, 5)?;
        if passed {
            if let Some(lid) = lesson_id {
                if tx.query_row(
                    "SELECT EXISTS(SELECT 1 FROM targets WHERE kind='lesson' AND id=?)",
                    [lid],
                    |r| r.get::<_, bool>(0),
                )? {
                    complete(&tx, "lesson", lid, now)?;
                    lesson_completed = true;
                }
            }
        }
        tx.commit()?;
    }
    if passed {
        bridge::maybe_auto_sync(a).await;
    }
    Ok(json!({
        "score": score,
        "total": total,
        "passed": passed,
        "lesson_completed": lesson_completed,
        "results": results
    }))
}

async fn start_sprint(a: &App, v: &V) -> R {
    let lang = field(v, "language")?;
    let days = v["days"].as_u64().ok_or(BAD)?;
    if !matches!(days, 2 | 3 | 5) {
        return Err(BAD);
    }
    let sync_desktop = v["sync_desktop"].as_bool().unwrap_or(true);
    let label = match lang {
        "python" => "PYTHON",
        "c" => "C17",
        "cpp" => "C++20",
        "rust" => "RUST",
        "javascript" => "JS",
        "asm_x86_64" => "x86-64 ASM",
        _ => return Err(BAD),
    };
    let lang_lessons: Vec<String> = a.catalog["curriculum"]
        .as_array()
        .unwrap()
        .iter()
        .filter(|l| l["language"].as_str() == Some(lang))
        .filter_map(|l| l["id"].as_str().map(str::to_owned))
        .collect();
    let boss_id = a.catalog["boss-exams"]
        .as_array()
        .unwrap()
        .iter()
        .find(|b| b["languages"].as_array().is_some_and(|arr| arr.iter().any(|x| x.as_str() == Some(lang))))
        .and_then(|b| b["id"].as_str().map(str::to_owned));

    let now = Utc::now().timestamp_millis();
    let hr = 3600_000i64;
    let pick = |idx: usize| {
        lang_lessons
            .get(idx.min(lang_lessons.len().saturating_sub(1)))
            .map(|id| ("lesson", id.clone()))
    };
    let plan: Vec<(i64, String, Option<(&str, String)>)> = if days == 2 {
        vec![
            (6, format!("[48h BLITZ] {label} · Phase 0: Complete Syntax Bootcamp"), pick(3)),
            (14, format!("[48h BLITZ] {label} · Phase 1: Data Model & Memory"), pick(7)),
            (24, format!("[48h BLITZ] {label} · Day 1 HARD CUTOFF (50%)"), pick(9)),
            (34, format!("[48h BLITZ] {label} · Phase 2: Collections & Stdlib"), pick(13)),
            (44, format!("[48h BLITZ] {label} · Phase 3: Concurrency & Drills"), pick(16)),
            (48, format!("[48h BLITZ] {label} · FINAL BOSS EXAM"), boss_id.map(|id| ("boss_exam", id))),
        ]
    } else if days == 3 {
        vec![
            (10, format!("[72h MASTERY] {label} · Phase 0: Syntax Bootcamp"), pick(3)),
            (22, format!("[72h MASTERY] {label} · Day 1 Cutoff: Phase 1 Core"), pick(7)),
            (38, format!("[72h MASTERY] {label} · Phase 2: Stdlib & Abstractions"), pick(12)),
            (48, format!("[72h MASTERY] {label} · Day 2 Cutoff: Phase 3 Async/Perf"), pick(15)),
            (64, format!("[72h MASTERY] {label} · Phase 4: Expert Internals"), pick(19)),
            (72, format!("[72h MASTERY] {label} · FINAL BOSS EXAM"), boss_id.map(|id| ("boss_exam", id))),
        ]
    } else {
        vec![
            (16, format!("[5d COMPLETE] {label} · Day 1: Phase 0 Syntax Bootcamp"), pick(3)),
            (40, format!("[5d COMPLETE] {label} · Day 2: Phase 1 Memory & Data Model"), pick(8)),
            (68, format!("[5d COMPLETE] {label} · Day 3: Phase 2 Stdlib & Idioms"), pick(13)),
            (92, format!("[5d COMPLETE] {label} · Day 4: Phase 3 Concurrency & Perf"), pick(16)),
            (112, format!("[5d COMPLETE] {label} · Day 5: Phase 4 Expert & Capstone"), pick(19)),
            (120, format!("[5d COMPLETE] {label} · FINAL BOSS EXAM"), boss_id.map(|id| ("boss_exam", id))),
        ]
    };

    let active_sprint = json!({
        "language": lang,
        "days": days,
        "started_at": stamp(now),
        "ends_at": stamp(now + (days as i64) * 24 * hr),
    });

    let (created, all_deadlines) = {
        let mut db = a.db.lock().unwrap();
        let tx = db.transaction_with_behavior(Immediate)?;
        let like_blitz = format!("[48h BLITZ] {label}%");
        let like_mastery = format!("[72h MASTERY] {label}%");
        let like_complete = format!("[5d COMPLETE] {label}%");
        tx.execute(
            "DELETE FROM deadlines WHERE title LIKE ? OR title LIKE ? OR title LIKE ?",
            params![like_blitz, like_mastery, like_complete],
        )?;
        for (hours, title, target) in &plan {
            let (tk, ti) = match target {
                Some((k, i)) => (Some(*k), Some(i.as_str())),
                None => (None, None),
            };
            tx.execute(
                "INSERT INTO deadlines VALUES(?,?,?,?,?,?)",
                params![id(), title, now + hours * hr, now, tk, ti],
            )?;
        }
        setting_set(&tx, "active_sprint", &active_sprint.to_string())?;
        tx.commit()?;
        (plan.len(), deadlines(&db)?)
    };

    let desktop_synced = if sync_desktop {
        bridge::sync(a).await.is_ok()
    } else {
        false
    };

    Ok(json!({
        "language": lang,
        "days": days,
        "created": created,
        "deadlines": all_deadlines,
        "desktop_synced": desktop_synced,
        "active_sprint": active_sprint
    }))
}

pub async fn handle(a: &App, op: &str, v: &V, status: &mut u16) -> R {
    let now = Utc::now().timestamp_millis();
    match op {
        "GET curriculum" | "GET practice" | "GET boss-exams" | "GET projects" => {
            let key = &op[4..];
            page(
                a.catalog[key]
                    .as_array()
                    .unwrap()
                    .iter()
                    .map(|x| public(key, x))
                    .collect(),
                v,
                key,
            )
        }
        "GET progress" => progress(&a.db.lock().unwrap()),
        "POST progress" => {
            let key = field(v, "lesson_id")?;
            get(a, "curriculum", key)?;
            let ts = {
                let db = a.db.lock().unwrap();
                log_study(&db, 10)?;
                complete(&db, "lesson", key, now)?
            };
            bridge::maybe_auto_sync(a).await;
            Ok(json!({"completed_at": stamp(ts)}))
        }
        "POST progress/import-python-notes" => {
            // Marks Python chapters up to Module 2B (Phases 0 & 1 foundations already completed in conversation_export.md)
            let py_done: Vec<String> = a.catalog["curriculum"]
                .as_array()
                .unwrap()
                .iter()
                .filter(|l| l["language"].as_str() == Some("python"))
                .filter(|l| l["module"].as_u64().unwrap_or(99) <= 8)
                .filter_map(|l| l["id"].as_str().map(str::to_owned))
                .collect();
            let imported = {
                let mut db = a.db.lock().unwrap();
                let tx = db.transaction_with_behavior(Immediate)?;
                for lid in &py_done {
                    let _ = complete(&tx, "lesson", lid, now);
                }
                log_study(&tx, 30)?;
                tx.commit()?;
                py_done.len()
            };
            bridge::maybe_auto_sync(a).await;
            Ok(json!({ "imported": imported }))
        }
        "POST practice/grade" | "POST boss-exams/grade" => {
            grade(a, v, op == "POST practice/grade").await
        }
        "GET quiz/pop" => pop_quiz(a, v),
        "POST quiz/grade" => grade_quiz(a, v).await,
        "POST sprints/start" => {
            *status = 201;
            start_sprint(a, v).await
        }
        "POST projects/scaffold" => {
            let pid = field(v, "project_id")?;
            let path = field(v, "path")?;
            let key = id();
            files::scaffold(a, path, get(a, "projects", pid)?)?;
            let mut db = a.db.lock().unwrap();
            let tx = db.transaction_with_behavior(Immediate)?;
            tx.execute("INSERT INTO targets(kind,id) VALUES('project',?)", [&key])?;
            tx.execute("INSERT INTO project_instances(instance_id,project_id,path,created_at) VALUES(?,?,?,?)",params![key,pid,path,now])?;
            tx.commit()?;
            *status = 201;
            Ok(json!({"instance_id":key,"project_id":pid,"path":path}))
        }
        "POST projects/milestone/verify" => verify(a, v).await,
        "POST projects/export-git" => {
            let (_, path) = instance(&a.db.lock().unwrap(), field(v, "instance_id")?)?;
            files::export(a, &path)
        }
        "POST deadlines" => {
            let title = field(v, "title")?.trim();
            if !(1..=200).contains(&title.chars().count()) {
                return Err(BAD);
            }
            let due = DateTime::parse_from_rfc3339(field(v, "due_at")?)
                .map_err(|_| BAD)?
                .timestamp_millis();
            let key = id();
            let db = a.db.lock().unwrap();
            let (kind, target) = if let Some(t) = v.get("target") {
                let k = field(t, "kind")?;
                let i = field(t, "id")?;
                if !db.query_row(
                    "SELECT EXISTS(SELECT 1 FROM targets WHERE kind=? AND id=?)",
                    [k, i],
                    |r| r.get::<_, bool>(0),
                )? {
                    return Err(MISSING);
                }
                (Some(k), Some(i))
            } else {
                (None, None)
            };
            db.execute(
                "INSERT INTO deadlines VALUES(?,?,?,?,?,?)",
                params![key, title, due, now, kind, target],
            )?;
            *status = 201;
            deadlines(&db)?
                .into_iter()
                .find(|v| v["id"] == key)
                .ok_or(MISSING)
        }
        "DELETE deadlines" => {
            let db = a.db.lock().unwrap();
            if v.get("all").and_then(|x| x.as_str()) == Some("true") {
                db.execute("DELETE FROM deadlines", [])?;
            } else if let Some(did) = v.get("id").and_then(|x| x.as_str()) {
                db.execute("DELETE FROM deadlines WHERE id=?", [did])?;
            } else {
                return Err(BAD);
            }
            *status = 204;
            Ok(V::Null)
        }
        "POST deadlines/sync-desktop" => bridge::sync(a).await,
        _ => Err(MISSING),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn storage_survives_restart_and_retirement() {
        let tmp = tempfile::tempdir().unwrap();
        let data = catalog(tmp.path());
        let db = open(tmp.path(), &data).unwrap();
        complete(&db, "lesson", "first", 1000).unwrap();
        db.execute(
            "INSERT INTO deadlines VALUES('1','Read',2000,0,'lesson','first')",
            [],
        )
        .unwrap();
        drop(db);
        let db = open(tmp.path(), &data).unwrap();
        assert_eq!(complete(&db, "lesson", "first", 3000).unwrap(), 1000);
        assert_eq!(
            progress(&db).unwrap()["deadlines"][0]["completed_at"],
            stamp(1000)
        );
    }

    #[test]
    fn catalog_hides_grading_data_and_templates() {
        let tmp = tempfile::tempdir().unwrap();
        let practice =
            json!({"items":[{"id":"one","title":"One","hidden_tests":[{"stdout":"SECRET"}]}]});
        fs::write(tmp.path().join("practice.json"), practice.to_string()).unwrap();
        let data = catalog(tmp.path());
        let item = &data["practice"][0];
        assert_eq!(cases(item).len(), 1);
        assert!(!public("practice", item).to_string().contains("SECRET"));
        let project = public("projects", &data["projects"][0]);
        assert!(project.get("files").is_none());
        assert!(project["milestones"][0].get("checks").is_none());
    }
}
