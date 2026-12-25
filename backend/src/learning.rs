use super::*;
use rusqlite::{params, OptionalExtension, TransactionBehavior::Immediate};
mod bridge;
pub use bridge::{ai_route, custom_drill, feynman_grade, library_route, sensei, tracewise_route};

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
    let mut katas = vec![];
    for p in [dir.join("katas"), dir.join("katas.json")] {
        load(&p, "katas", &mut katas);
    }
    let mut seen_k = std::collections::HashSet::new();
    katas.retain(|v| {
        v["title"].is_string()
            && v["id"]
                .as_str()
                .is_some_and(|s| !s.is_empty() && seen_k.insert(s.to_owned()))
    });
    catalog["katas"] = V::Array(katas);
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
             CREATE TABLE IF NOT EXISTS kata_reviews (
                 kata_id TEXT PRIMARY KEY,
                 language TEXT NOT NULL,
                 stability REAL NOT NULL CHECK (stability > 0),
                 difficulty REAL NOT NULL CHECK (difficulty BETWEEN 1.0 AND 10.0),
                 reps INTEGER NOT NULL CHECK (reps >= 0),
                 lapses INTEGER NOT NULL CHECK (lapses >= 0),
                 due_at INTEGER NOT NULL,
                 last_reviewed_at INTEGER NOT NULL
             ) STRICT;
             CREATE INDEX IF NOT EXISTS kata_reviews_due ON kata_reviews(language, due_at);
             CREATE TABLE IF NOT EXISTS error_log (
                 language TEXT NOT NULL,
                 category TEXT NOT NULL,
                 message TEXT NOT NULL,
                 seen_count INTEGER NOT NULL CHECK (seen_count >= 1),
                 last_seen_at INTEGER NOT NULL,
                 PRIMARY KEY (language, category)
             ) STRICT, WITHOUT ROWID;
             CREATE TABLE IF NOT EXISTS feynman_proofs (
                 lesson_id TEXT PRIMARY KEY,
                 language TEXT NOT NULL,
                 topic TEXT NOT NULL,
                 explanation TEXT NOT NULL,
                 score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
                 feedback TEXT NOT NULL,
                 passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
                 created_at INTEGER NOT NULL
             ) STRICT;
             PRAGMA user_version = 5;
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
             CREATE TABLE IF NOT EXISTS kata_reviews (
                 kata_id TEXT PRIMARY KEY,
                 language TEXT NOT NULL,
                 stability REAL NOT NULL CHECK (stability > 0),
                 difficulty REAL NOT NULL CHECK (difficulty BETWEEN 1.0 AND 10.0),
                 reps INTEGER NOT NULL CHECK (reps >= 0),
                 lapses INTEGER NOT NULL CHECK (lapses >= 0),
                 due_at INTEGER NOT NULL,
                 last_reviewed_at INTEGER NOT NULL
             ) STRICT;
             CREATE INDEX IF NOT EXISTS kata_reviews_due ON kata_reviews(language, due_at);
             CREATE TABLE IF NOT EXISTS error_log (
                 language TEXT NOT NULL,
                 category TEXT NOT NULL,
                 message TEXT NOT NULL,
                 seen_count INTEGER NOT NULL CHECK (seen_count >= 1),
                 last_seen_at INTEGER NOT NULL,
                 PRIMARY KEY (language, category)
             ) STRICT, WITHOUT ROWID;
             CREATE TABLE IF NOT EXISTS feynman_proofs (
                 lesson_id TEXT PRIMARY KEY,
                 language TEXT NOT NULL,
                 topic TEXT NOT NULL,
                 explanation TEXT NOT NULL,
                 score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
                 feedback TEXT NOT NULL,
                 passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
                 created_at INTEGER NOT NULL
             ) STRICT;
             PRAGMA user_version = 5;
             COMMIT;",
        )?,
        3 => db.execute_batch(
            "BEGIN IMMEDIATE;
             CREATE TABLE IF NOT EXISTS kata_reviews (
                 kata_id TEXT PRIMARY KEY,
                 language TEXT NOT NULL,
                 stability REAL NOT NULL CHECK (stability > 0),
                 difficulty REAL NOT NULL CHECK (difficulty BETWEEN 1.0 AND 10.0),
                 reps INTEGER NOT NULL CHECK (reps >= 0),
                 lapses INTEGER NOT NULL CHECK (lapses >= 0),
                 due_at INTEGER NOT NULL,
                 last_reviewed_at INTEGER NOT NULL
             ) STRICT;
             CREATE INDEX IF NOT EXISTS kata_reviews_due ON kata_reviews(language, due_at);
             CREATE TABLE IF NOT EXISTS error_log (
                 language TEXT NOT NULL,
                 category TEXT NOT NULL,
                 message TEXT NOT NULL,
                 seen_count INTEGER NOT NULL CHECK (seen_count >= 1),
                 last_seen_at INTEGER NOT NULL,
                 PRIMARY KEY (language, category)
             ) STRICT, WITHOUT ROWID;
             CREATE TABLE IF NOT EXISTS feynman_proofs (
                 lesson_id TEXT PRIMARY KEY,
                 language TEXT NOT NULL,
                 topic TEXT NOT NULL,
                 explanation TEXT NOT NULL,
                 score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
                 feedback TEXT NOT NULL,
                 passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
                 created_at INTEGER NOT NULL
             ) STRICT;
             PRAGMA user_version = 5;
             COMMIT;",
        )?,
        4 => db.execute_batch(
            "BEGIN IMMEDIATE;
             CREATE TABLE IF NOT EXISTS feynman_proofs (
                 lesson_id TEXT PRIMARY KEY,
                 language TEXT NOT NULL,
                 topic TEXT NOT NULL,
                 explanation TEXT NOT NULL,
                 score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
                 feedback TEXT NOT NULL,
                 passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
                 created_at INTEGER NOT NULL
             ) STRICT;
             PRAGMA user_version = 5;
             COMMIT;",
        )?,
        5 => (),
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
    let top_errors: Vec<V> = {
        let mut st = db.prepare(
            "SELECT language, category, message, seen_count, last_seen_at FROM error_log ORDER BY seen_count DESC, last_seen_at DESC LIMIT 20",
        )?;
        let out = st
            .query_map([], |r| {
                let ts: i64 = r.get(4)?;
                Ok(json!({
                    "language": r.get::<_, String>(0)?,
                    "category": r.get::<_, String>(1)?,
                    "message": r.get::<_, String>(2)?,
                    "seen_count": r.get::<_, i64>(3)?,
                    "last_seen_at": stamp(ts),
                }))
            })?
            .collect::<Result<Vec<_>, _>>()?;
        out
    };
    let feynman_proofs: Vec<V> = {
        let mut st = db.prepare(
            "SELECT lesson_id, language, topic, explanation, score, feedback, passed, created_at FROM feynman_proofs ORDER BY created_at DESC LIMIT 60",
        )?;
        let out = st
            .query_map([], |r| {
                let ts: i64 = r.get(7)?;
                Ok(json!({
                    "lesson_id": r.get::<_, String>(0)?,
                    "language": r.get::<_, String>(1)?,
                    "topic": r.get::<_, String>(2)?,
                    "explanation": r.get::<_, String>(3)?,
                    "score": r.get::<_, i64>(4)?,
                    "feedback": r.get::<_, String>(5)?,
                    "passed": r.get::<_, i64>(6)? != 0,
                    "created_at": stamp(ts),
                }))
            })?
            .collect::<Result<Vec<_>, _>>()?;
        out
    };
    let now_ms = Utc::now().timestamp_millis();
    let due_katas_count: i64 = db
        .query_row(
            "SELECT COUNT(*) FROM kata_reviews WHERE due_at <= ?",
            [now_ms],
            |r| r.get(0),
        )
        .unwrap_or(0);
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
        "top_errors": top_errors,
        "feynman_proofs": feynman_proofs,
        "due_katas_count": due_katas_count,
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
        "GET katas/due" => katas_due(a, v),
        "POST katas/grade" => grade_kata(a, v).await,
        "POST katas/rate" => rate_kata(a, v),
        "POST weak-spots/log" => log_weak_spot(a, v),
        "GET errors" => list_errors(a, v),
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

// ═══════════════════════ FSRS-4.5 KATAS & ERROR TELEMETRY ═══════════════════════

fn classify_error(stderr: &str) -> (&'static str, String) {
    let low = stderr.to_lowercase();
    let first_line = stderr
        .lines()
        .find(|l| !l.trim().is_empty())
        .unwrap_or("runtime or compile failure")
        .trim()
        .chars()
        .take(220)
        .collect::<String>();
    let cat = if low.contains("borrow")
        || low.contains("moved")
        || low.contains("e0382")
        || low.contains("e0502")
        || low.contains("e0499")
        || low.contains("lifetime")
    {
        "borrow_checker"
    } else if low.contains("addresssanitizer")
        || low.contains("runtime error:")
        || low.contains("heap-use-after-free")
        || low.contains("buffer-overflow")
        || low.contains("segmentation fault")
    {
        "memory_sanitizer"
    } else if low.contains("mismatched types")
        || low.contains("typeerror")
        || low.contains("cannot convert")
        || low.contains("incompatible")
    {
        "type_mismatch"
    } else if low.contains("indexerror")
        || low.contains("keyerror")
        || low.contains("out of bounds")
        || low.contains("index out of")
    {
        "bounds_index"
    } else if low.contains("nameerror")
        || low.contains("undeclared")
        || low.contains("cannot find")
        || low.contains("not declared")
    {
        "undefined_name"
    } else if low.contains("syntaxerror")
        || low.contains("indentationerror")
        || low.contains("expected ")
    {
        "syntax_error"
    } else if low.contains("warning:") || low.contains("clippy") {
        "warning_lint"
    } else {
        "runtime_exception"
    };
    (cat, first_line)
}

pub fn record_run_error(a: &App, req: &V, res: &V) {
    let Some(lang) = req["language"].as_str() else {
        return;
    };
    let exit_nonzero = res["exit_code"].as_i64().is_some_and(|c| c != 0)
        || !res["signal"].is_null()
        || res["stage"].as_str().is_some_and(|s| s != "execute");
    let stderr = res["stderr"].as_str().unwrap_or("");
    let has_warn = res["diagnostics"]
        .as_array()
        .is_some_and(|d| !d.is_empty());
    if (!exit_nonzero && !has_warn) || stderr.trim().is_empty() {
        return;
    }
    let (cat, msg) = classify_error(stderr);
    let now = Utc::now().timestamp_millis();
    if let Ok(db) = a.db.lock() {
        let _ = db.execute(
            "INSERT INTO error_log(language,category,message,seen_count,last_seen_at) VALUES(?,?,?,1,?)
             ON CONFLICT(language,category) DO UPDATE SET
               message=excluded.message,
               seen_count=seen_count+1,
               last_seen_at=excluded.last_seen_at",
            params![lang, cat, msg, now],
        );
    }
}

fn list_errors(a: &App, v: &V) -> R {
    let db = a.db.lock().unwrap();
    let lang = v.get("language").and_then(V::as_str);
    let items: Vec<V> = if let Some(l) = lang {
        let mut st = db.prepare(
            "SELECT language, category, message, seen_count, last_seen_at FROM error_log WHERE language=? ORDER BY seen_count DESC, last_seen_at DESC LIMIT 20",
        )?;
        let out = st
            .query_map([l], |r| {
                let ts: i64 = r.get(4)?;
                Ok(json!({
                    "language": r.get::<_, String>(0)?,
                    "category": r.get::<_, String>(1)?,
                    "message": r.get::<_, String>(2)?,
                    "seen_count": r.get::<_, i64>(3)?,
                    "last_seen_at": stamp(ts),
                }))
            })?
            .collect::<Result<Vec<_>, _>>()?;
        out
    } else {
        let mut st = db.prepare(
            "SELECT language, category, message, seen_count, last_seen_at FROM error_log ORDER BY seen_count DESC, last_seen_at DESC LIMIT 30",
        )?;
        let out = st
            .query_map([], |r| {
                let ts: i64 = r.get(4)?;
                Ok(json!({
                    "language": r.get::<_, String>(0)?,
                    "category": r.get::<_, String>(1)?,
                    "message": r.get::<_, String>(2)?,
                    "seen_count": r.get::<_, i64>(3)?,
                    "last_seen_at": stamp(ts),
                }))
            })?
            .collect::<Result<Vec<_>, _>>()?;
        out
    };
    Ok(json!({ "items": items }))
}

fn log_weak_spot(a: &App, v: &V) -> R {
    let qid = field(v, "id")?;
    let lid = field(v, "lesson_id")?;
    let lang = field(v, "language")?;
    let topic = field(v, "topic")?;
    let now = Utc::now().timestamp_millis();
    let db = a.db.lock().unwrap();
    db.execute(
        "INSERT INTO weak_spots(question_id,lesson_id,language,topic,misses,streak,updated_at) VALUES(?,?,?,?,1,0,?)
         ON CONFLICT(question_id) DO UPDATE SET misses=misses+1, streak=0, updated_at=excluded.updated_at",
        params![qid, lid, lang, topic, now],
    )?;
    Ok(json!({ "ok": true }))
}

/// FSRS-4.5 simplified scheduler: rating 1=Again, 2=Hard, 3=Good, 4=Easy
fn fsrs_next(
    prev: Option<(f64, f64, i64, i64, i64)>,
    rating: u8,
    now_ms: i64,
) -> (f64, f64, i64, i64, f64, i64) {
    let day_ms: f64 = 86_400_000.0;
    let init_s = [0.4_f64, 1.2, 3.0, 8.0];
    let init_d = [7.2_f64, 6.1, 5.0, 3.6];
    let idx = (rating.clamp(1, 4) - 1) as usize;
    let (s, d, reps, lapses) = match prev {
        None => (
            init_s[idx],
            init_d[idx],
            1,
            if rating == 1 { 1 } else { 0 },
        ),
        Some((ps, pd, preps, plapses, plast)) => {
            let elapsed = ((now_ms - plast).max(0) as f64) / day_ms;
            let r = (1.0 + elapsed / (9.0 * ps.max(0.1))).powf(-1.0);
            let next_d = (pd - 0.55 * ((rating as f64) - 3.0))
                .mul_add(0.9, 5.0 * 0.1)
                .clamp(1.0, 10.0);
            let next_s = if rating == 1 {
                (ps * 0.35).max(0.25)
            } else {
                let hard_pen = if rating == 2 { 0.82 } else { 1.0 };
                let easy_bonus = if rating == 4 { 1.35 } else { 1.0 };
                let factor = 1.0
                    + (11.0 - next_d)
                        * ps.powf(-0.18)
                        * (((1.0 - r) * 9.0).exp() - 1.0).max(0.25)
                        * hard_pen
                        * easy_bonus
                        * 0.18;
                (ps * factor).clamp(0.4, 365.0)
            };
            (
                next_s,
                next_d,
                preps + 1,
                plapses + if rating == 1 { 1 } else { 0 },
            )
        }
    };
    let interval_days = if rating == 1 {
        0.04 // ~1 hour re-learning step on Again
    } else {
        s.round().clamp(1.0, 365.0)
    };
    let due_at = now_ms + (interval_days * day_ms) as i64;
    (s, d, reps, lapses, interval_days, due_at)
}

fn kata_fsrs_json(
    row: Option<(f64, f64, i64, i64, i64, i64)>,
    now_ms: i64,
) -> V {
    match row {
        None => json!({
            "status": "new",
            "stability": 0.0,
            "difficulty": 5.0,
            "reps": 0,
            "lapses": 0,
            "due_at": null,
            "interval_days": 0
        }),
        Some((s, d, reps, lapses, due_at, last_at)) => {
            let status = if due_at <= now_ms { "due" } else { "scheduled" };
            let iv = (((due_at - last_at).max(0) as f64) / 86_400_000.0 * 10.0).round() / 10.0;
            json!({
                "status": status,
                "stability": (s * 100.0).round() / 100.0,
                "difficulty": (d * 100.0).round() / 100.0,
                "reps": reps,
                "lapses": lapses,
                "due_at": stamp(due_at),
                "interval_days": iv
            })
        }
    }
}

fn katas_due(a: &App, v: &V) -> R {
    let lang = v.get("language").and_then(V::as_str);
    let limit = v
        .get("limit")
        .and_then(|x| x.as_u64().or_else(|| x.as_str()?.parse().ok()))
        .unwrap_or(15)
        .clamp(1, 50) as usize;
    let now = Utc::now().timestamp_millis();
    let db = a.db.lock().unwrap();
    let mut rev_map = std::collections::HashMap::<String, (f64, f64, i64, i64, i64, i64)>::new();
    {
        let mut st = db.prepare(
            "SELECT kata_id, stability, difficulty, reps, lapses, due_at, last_reviewed_at FROM kata_reviews",
        )?;
        for row in st.query_map([], |r| {
            Ok((
                r.get::<_, String>(0)?,
                (
                    r.get::<_, f64>(1)?,
                    r.get::<_, f64>(2)?,
                    r.get::<_, i64>(3)?,
                    r.get::<_, i64>(4)?,
                    r.get::<_, i64>(5)?,
                    r.get::<_, i64>(6)?,
                ),
            ))
        })? {
            if let Ok((kid, state)) = row {
                rev_map.insert(kid, state);
            }
        }
    }
    let all = a.catalog["katas"].as_array().cloned().unwrap_or_default();
    let mut scored: Vec<(u8, i64, V)> = vec![];
    let mut due_count = 0usize;
    let mut total_count = 0usize;
    for k in all {
        if let Some(l) = lang {
            if k["language"].as_str() != Some(l) {
                continue;
            }
        }
        total_count += 1;
        let kid = k["id"].as_str().unwrap_or("");
        let state = rev_map.get(kid).copied();
        let (prio, sort_ts) = match state {
            Some((_, _, _, _, due_at, _)) if due_at <= now => {
                due_count += 1;
                (0u8, due_at)
            }
            None => (1u8, k["phase"].as_i64().unwrap_or(0)),
            Some((_, _, _, _, due_at, _)) => (2u8, due_at),
        };
        let pub_kata = json!({
            "id": k["id"],
            "title": k["title"],
            "language": k["language"],
            "phase": k["phase"],
            "topic": k["topic"],
            "prompt_md": k["prompt_md"],
            "signature_hint": k["signature_hint"],
            "starter": k["starter"],
            "target_seconds": k["target_seconds"].as_u64().unwrap_or(90),
            "examples": k["examples"],
            "fsrs": kata_fsrs_json(state, now),
        });
        scored.push((prio, sort_ts, pub_kata));
    }
    scored.sort_by(|a, b| a.0.cmp(&b.0).then(a.1.cmp(&b.1)));
    let items: Vec<V> = scored.into_iter().take(limit).map(|x| x.2).collect();
    Ok(json!({
        "due_count": due_count,
        "total_count": total_count,
        "items": items
    }))
}

fn save_kata_rating(db: &Connection, kid: &str, lang: &str, rating: u8, now: i64) -> R<V> {
    let prev: Option<(f64, f64, i64, i64, i64)> = db
        .query_row(
            "SELECT stability, difficulty, reps, lapses, last_reviewed_at FROM kata_reviews WHERE kata_id=?",
            [kid],
            |r| Ok((r.get(0)?, r.get(1)?, r.get(2)?, r.get(3)?, r.get(4)?)),
        )
        .optional()?;
    let (s, d, reps, lapses, _iv, due_at) = fsrs_next(prev, rating, now);
    db.execute(
        "INSERT INTO kata_reviews(kata_id,language,stability,difficulty,reps,lapses,due_at,last_reviewed_at) VALUES(?,?,?,?,?,?,?,?)
         ON CONFLICT(kata_id) DO UPDATE SET stability=excluded.stability, difficulty=excluded.difficulty, reps=excluded.reps, lapses=excluded.lapses, due_at=excluded.due_at, last_reviewed_at=excluded.last_reviewed_at",
        params![kid, lang, s, d, reps, lapses, due_at, now],
    )?;
    let _ = log_study(db, 3);
    Ok(kata_fsrs_json(Some((s, d, reps, lapses, due_at, now)), now))
}

async fn grade_kata(a: &App, v: &V) -> R {
    let kid = field(v, "kata_id")?;
    let kata = a.catalog["katas"]
        .as_array()
        .and_then(|arr| arr.iter().find(|k| k["id"].as_str() == Some(kid)))
        .ok_or(MISSING)?;
    let lang = field(v, "language")?;
    if kata["language"].as_str() != Some(lang) {
        return Err(BAD);
    }
    let tests = cases(kata);
    if tests.is_empty() {
        return Err(BAD);
    }
    let mut passed_tests = 0usize;
    let mut diag = json!([]);
    for t in &tests {
        let (ok, build, d) = check(v, t).await?;
        if build {
            diag = d;
            break;
        }
        if ok {
            passed_tests += 1;
        }
    }
    let total_tests = tests.len();
    let passed = passed_tests == total_tests;
    let rating = v
        .get("rating")
        .and_then(V::as_u64)
        .map(|r| r.clamp(1, 4) as u8)
        .unwrap_or(if passed { 3 } else { 1 });
    let now = Utc::now().timestamp_millis();
    let fsrs = {
        let db = a.db.lock().unwrap();
        save_kata_rating(&db, kid, lang, rating, now)?
    };
    let feedback = if passed {
        format!(
            "Recall verified ({passed_tests}/{total_tests} tests passed). Rate Again/Hard/Good/Easy to tune FSRS interval."
        )
    } else {
        format!(
            "Passed {passed_tests}/{total_tests} tests — scheduled for rapid re-recall."
        )
    };
    Ok(json!({
        "kata_id": kid,
        "passed": passed,
        "passed_tests": passed_tests,
        "total_tests": total_tests,
        "feedback": feedback,
        "diagnostics": diag,
        "fsrs": fsrs
    }))
}

fn rate_kata(a: &App, v: &V) -> R {
    let kid = field(v, "kata_id")?;
    let kata = a.catalog["katas"]
        .as_array()
        .and_then(|arr| arr.iter().find(|k| k["id"].as_str() == Some(kid)))
        .ok_or(MISSING)?;
    let lang = kata["language"].as_str().unwrap_or("python");
    let rating = v
        .get("rating")
        .and_then(V::as_u64)
        .filter(|r| (1..=4).contains(r))
        .ok_or(BAD)? as u8;
    let now = Utc::now().timestamp_millis();
    let db = a.db.lock().unwrap();
    let fsrs = save_kata_rating(&db, kid, lang, rating, now)?;
    Ok(json!({ "kata_id": kid, "fsrs": fsrs }))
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
