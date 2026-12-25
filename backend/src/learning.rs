use super::*;
use rusqlite::{params, OptionalExtension, TransactionBehavior::Immediate};
mod bridge;
pub use bridge::sensei;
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
fn public(key: &str, v: &V) -> V {
    let keys = match key {
        "curriculum" => "id title language body_md starter order",
        "projects" => "id title language description_md milestones",
        _ => "id title prompt_md languages starter examples difficulty time_limit_minutes",
    };
    let mut out = json!({});
    for k in keys.split_whitespace() {
        if !v[k].is_null() {
            out[k] = v[k].clone()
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
        1 => (),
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
fn progress(db: &Connection) -> R {
    let completed=rows(db,"SELECT json_object('kind',kind,'id',id,'completed_at',completed_at) FROM targets WHERE completed_at IS NOT NULL ORDER BY kind,id")?;
    let reviews=rows(db,"SELECT json_object('practice_id',practice_id,'streak',streak,'interval_days',interval_days,'due_at',due_at) FROM reviews ORDER BY due_at,practice_id")?;
    let projects=rows(db,"SELECT json_object('project_id',project_id,'path',path,'instance_id',instance_id,'verified_milestones',(SELECT json_group_array(milestone_id) FROM milestone_passes m WHERE m.instance_id=p.instance_id)) FROM project_instances p ORDER BY instance_id")?;
    Ok(
        json!({"completed":completed,"reviews":reviews,"projects":projects,"deadlines":deadlines(db)?}),
    )
}
fn complete(db: &Connection, kind: &str, key: &str, now: i64) -> R<i64> {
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
    let mut db = a.db.lock().unwrap();
    let tx = db.transaction_with_behavior(Immediate)?;
    tx.execute(
        "INSERT INTO attempts VALUES(?,?,?,?,?,?,?)",
        params![attempt, kind, target, language, count, total, now],
    )?;
    if passed {
        complete(&tx, kind, target, now)?;
    }
    let mut result = json!({"attempt_id":attempt,"passed":passed,"passed_tests":count,"total_tests":total,"feedback":if passed{"All tests passed."}else{"Check compilation, boundary cases and exact output including newlines."},"diagnostics":diag});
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
        result["review"] =
            json!({"practice_id":target,"streak":streak,"interval_days":days,"due_at":stamp(due)});
    }
    tx.commit()?;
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
        let mut db = a.db.lock().unwrap();
        let tx = db.transaction_with_behavior(Immediate)?;
        let now = Utc::now().timestamp_millis();
        tx.execute(
            "INSERT INTO milestone_passes VALUES(?,?,?) ON CONFLICT DO NOTHING",
            params![key, mid, now],
        )?;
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
    Ok(
        json!({"passed":passed,"feedback":if passed{"Milestone verified."}else{"Review the milestone requirements and try again."}}),
    )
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
            Ok(json!({"completed_at":stamp(complete(&a.db.lock().unwrap(),"lesson",key,now)?)}))
        }
        "POST practice/grade" | "POST boss-exams/grade" => {
            grade(a, v, op == "POST practice/grade").await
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
