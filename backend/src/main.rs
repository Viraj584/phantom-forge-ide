mod engine;
mod files;
mod learning;
mod pipeline;
mod terminal;
use axum::{
    extract::{Query, Request, State},
    http::StatusCode,
    response::{IntoResponse, Response},
    routing::{any, get},
    Json, Router,
};
use chrono::{DateTime, SecondsFormat, Utc};
use rusqlite::Connection;
use serde_json::{json, Value as V};
use std::{
    env, fs, io,
    path::{Path, PathBuf},
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};
type R<T = V> = Result<T, E>;
#[derive(Debug)]
struct E(u16, &'static str);
const BAD: E = E(422, "Invalid or missing field");
const MISSING: E = E(404, "Resource not found");
const BLOCK: E = E(403, "Forbidden path or origin");
const BUSY: E = E(429, "Capacity exceeded");
const LARGE: E = E(413, "Size limit exceeded");
const UNAVAILABLE: E = E(503, "Required tool or isolation unavailable");
impl From<io::Error> for E {
    fn from(e: io::Error) -> Self {
        match e.kind() {
            io::ErrorKind::NotFound => MISSING,
            io::ErrorKind::AlreadyExists => E(409, "Already exists"),
            _ => E(500, "File operation failed"),
        }
    }
}
impl From<rusqlite::Error> for E {
    fn from(_: rusqlite::Error) -> Self {
        E(500, "Storage operation failed")
    }
}
fn field<'a>(v: &'a V, k: &str) -> R<&'a str> {
    v[k].as_str().ok_or(BAD)
}
fn id() -> String {
    fs::read_to_string("/proc/sys/kernel/random/uuid")
        .unwrap()
        .trim()
        .into()
}
fn stamp(ms: i64) -> String {
    DateTime::from_timestamp_millis(ms)
        .unwrap()
        .to_rfc3339_opts(SecondsFormat::Millis, true)
}
struct App {
    root: fs::File,
    workspace_dir: PathBuf,
    state_dir: PathBuf,
    content_dir: PathBuf,
    writes: Mutex<()>,
    db: Mutex<Connection>,
    catalog: V,
    langs: V,
    host: String,
    token: Option<String>,
    rate: Mutex<(Instant, u32)>,
    jobs: tokio::sync::Semaphore,
}
type Shared = Arc<App>;
fn problem(e: E, path: &str) -> Response {
    let status = StatusCode::from_u16(e.0).unwrap();
    let mut res=(status,Json(json!({"status":e.0,"title":status.canonical_reason(),"detail":e.1,"type":format!("urn:phantom:{}",e.0),"instance":path}))).into_response();
    res.headers_mut()
        .insert("content-type", "application/problem+json".parse().unwrap());
    res
}
async fn guard(State(a): State<Shared>, req: Request, next: axum::middleware::Next) -> Response {
    let path = req.uri().path().to_owned();
    let protected = path.starts_with("/ws/")
        || path.starts_with("/api/") && !(path == "/api/health" && req.method() == "GET");
    let (remaining, reset) = {
        let mut rate = a.rate.lock().unwrap();
        if rate.0.elapsed().as_secs() >= 60 {
            *rate = (Instant::now(), 0)
        }
        if protected {
            rate.1 += 1
        }
        (120i64 - rate.1 as i64, 60 - rate.0.elapsed().as_secs())
    };
    let is_mutation_or_ws =
        !matches!(req.method().as_str(), "GET" | "HEAD") || path.starts_with("/ws/");
    let error = {
        let header = |k: &str| req.headers().get(k).and_then(|x| x.to_str().ok());
        if !protected {
            None
        } else if header("host") != Some(&a.host) {
            Some(BLOCK)
        } else if a.token.as_ref().is_some_and(|t| {
            !header("cookie")
                .unwrap_or("")
                .split(';')
                .any(|s| s.trim().strip_prefix("phantom_session=") == Some(t))
        }) {
            Some(E(401, "Session required"))
        } else if (header("origin").is_some() || (a.token.is_some() && is_mutation_or_ws))
            && header("origin") != Some(&format!("http://{}", a.host))
        {
            Some(BLOCK)
        } else if remaining < 0 {
            Some(BUSY)
        } else {
            None
        }
    };
    let mut res = if let Some(e) = error {
        problem(e, &path)
    } else {
        next.run(req).await
    };
    let rid = id();
    if res.status().as_u16() >= 400 {
        let code = res.status().as_u16();
        let mut val = if res
            .headers()
            .get("content-type")
            .is_some_and(|s| s == "application/problem+json")
        {
            serde_json::from_slice::<V>(&axum::body::to_bytes(res.into_body(), 8192).await.unwrap())
                .unwrap()
        } else {
            json!({"type":format!("urn:phantom:{code}"),"title":res.status().canonical_reason(),"detail":"Request failed","instance":path,"status":code})
        };
        val["request_id"] = json!(rid);
        res = (StatusCode::from_u16(code).unwrap(), Json(val)).into_response();
        res.headers_mut()
            .insert("content-type", "application/problem+json".parse().unwrap());
        if code == 429 {
            res.headers_mut()
                .insert("retry-after", "1".parse().unwrap());
        }
    }
    let h = res.headers_mut();
    h.insert("x-request-id", rid.parse().unwrap());
    h.insert("ratelimit-limit", "120".parse().unwrap());
    h.insert("ratelimit-remaining", remaining.max(0).into());
    h.insert("ratelimit-reset", reset.into());
    h.insert("content-security-policy",format!("default-src 'self'; img-src 'self' data:; font-src 'self' data:; style-src 'self' 'unsafe-inline'; connect-src 'self' ws://{}/ws/pty; frame-ancestors 'none'; object-src 'none'",a.host).parse().unwrap());
    res
}
fn page(mut rows: Vec<V>, q: &V, key: &str) -> R {
    let limit = q.get("limit").map_or(Ok(50), |v| {
        v.as_str()
            .and_then(|s| s.parse::<usize>().ok())
            .filter(|n| (1..=100).contains(n))
            .ok_or(BAD)
    })?;
    let sort = |v: &V| {
        (
            v["order"].as_i64().unwrap_or_default(),
            v.get("id")
                .unwrap_or(&v["path"])
                .as_str()
                .unwrap_or_default()
                .to_owned(),
        )
    };
    rows.sort_by_key(&sort);
    let cursor = |v: &V| {
        use std::hash::{DefaultHasher, Hash, Hasher};
        let mut h = DefaultHasher::new();
        (key, sort(v)).hash(&mut h);
        format!("{:x}", h.finish())
    };
    if let Some(c) = q.get("cursor") {
        let pos = rows.iter().position(|v| c == &cursor(v)).ok_or(BAD)?;
        rows.drain(..=pos);
    }
    let next = (rows.len() > limit).then(|| cursor(&rows[limit - 1]));
    rows.truncate(limit);
    Ok(json!({"items":rows,"next_cursor":next}))
}
async fn api(State(a): State<Shared>, Query(q): Query<V>, req: Request) -> Response {
    let path = req.uri().path().to_owned();
    let op = format!("{} {}", req.method(), &path[5..]);
    dispatch(&a, &op, q, req)
        .await
        .unwrap_or_else(|e| problem(e, &path))
}

async fn dispatch(a: &App, op: &str, q: V, req: Request) -> R<Response> {
    let v = if matches!(req.method().as_str(), "POST" | "PUT") {
        if !req
            .headers()
            .get("content-type")
            .is_some_and(|s| s.as_bytes().starts_with(b"application/json"))
        {
            return Err(E(415, "Expected JSON"));
        }
        let bytes = axum::body::to_bytes(req.into_body(), 7 << 20)
            .await
            .map_err(|_| LARGE)?;
        serde_json::from_slice(&bytes).map_err(|_| E(400, "Invalid JSON"))?
    } else {
        q
    };
    let _slot = if matches!(
        op,
        "POST run"
            | "POST xray"
            | "POST debug/step"
            | "POST practice/grade"
            | "POST boss-exams/grade"
            | "POST katas/grade"
            | "POST memory/trace"
            | "POST projects/milestone/verify"
    ) {
        Some(a.jobs.try_acquire().map_err(|_| BUSY)?)
    } else {
        None
    };
    let mut status = 200;
    let body = match op {
        "GET health" => {
            let ready = a
                .langs
                .as_array()
                .unwrap()
                .iter()
                .all(|l| l["available"] == true)
                && engine::tool("gdb").is_some();
            json!({"api_version":1,"version":env!("CARGO_PKG_VERSION"),"status":if ready{"ok"}else{"degraded"}})
        }
        "GET languages" => json!({"languages":a.langs}),
        "POST pipeline" => pipeline::run(field(&v, "source")?)?,
        "POST run" => {
            let res = engine::run(op, &v).await?;
            learning::record_run_error(a, &v, &res);
            res
        }
        "POST xray" | "POST debug/step" => engine::run(op, &v).await?,
        "POST sensei" => learning::sensei(a, &v).await?,
        "POST ai/custom-drill" => learning::custom_drill(a, &v).await?,
        "GET ai/status" | "POST ai/config" => learning::ai_route(a, op, &v).await?,
        "GET library"
        | "POST library/reindex"
        | "GET library/search"
        | "GET library/page"
        | "GET library/refs"
        | "GET library/rules" => learning::library_route(a, op, &v).await?,
        "POST feynman/grade" => learning::feynman_grade(a, &v).await?,
        "POST memory/trace" => engine::memory_trace(&v).await?,
        "GET tracewise/status"
        | "POST tracewise/config"
        | "GET tracewise/export"
        | "POST tracewise/sync"
        | "POST tracewise/pull" => learning::tracewise_route(a, op, &v).await?,
        "GET files" | "GET file" | "PUT file" | "DELETE file" => {
            files::handle(a, op, &v, &mut status)?
        }
        _ => learning::handle(a, op, &v, &mut status).await?,
    };
    if status == 204 {
        return Ok(StatusCode::NO_CONTENT.into_response());
    }
    let mut response = (StatusCode::from_u16(status).unwrap(), Json(body)).into_response();
    if status == 201 {
        let location = if op == "PUT file" {
            let path = field(&v, "path")?
                .bytes()
                .map(|b| format!("%{b:02X}"))
                .collect::<String>();
            format!("/api/file?path={path}")
        } else {
            "/api/progress".into()
        };
        response
            .headers_mut()
            .insert("location", location.parse().unwrap());
    }
    Ok(response)
}
fn configured(key: &str, default: PathBuf) -> PathBuf {
    env::var_os(format!("PHANTOM_{key}"))
        .map(PathBuf::from)
        .unwrap_or(default)
}
#[tokio::main]
async fn main() {
    unsafe {
        libc::umask(0o077);
    }
    let home = PathBuf::from(env::var_os("HOME").unwrap());
    let root = configured("WORKSPACE", home.join("PhantomForge"));
    let state = configured("STATE_DIR", home.join(".local/state/phantom-forge"));
    let local = |p: &str| {
        if Path::new("shared").exists() || Path::new(p).exists() {
            PathBuf::from(p)
        } else {
            Path::new("..").join(p)
        }
    };
    let dist = configured("DIST_DIR", local("frontend/dist"));
    let content = configured("CONTENT_DIR", local("content"));
    for p in [&root, &state] {
        fs::create_dir_all(p).unwrap();
        assert!(!p.is_symlink());
    }
    for p in [&state, &dist, &content] {
        if let Ok(x) = p.canonicalize() {
            let y = root.canonicalize().unwrap();
            assert!(!x.starts_with(&y) && !y.starts_with(x));
        }
    }
    let catalog = learning::catalog(&content);
    let db = learning::open(&state, &catalog).unwrap();
    let host = format!(
        "127.0.0.1:{}",
        env::var("PHANTOM_PORT")
            .unwrap_or("4317".into())
            .parse::<u16>()
            .unwrap()
    );
    let listener = tokio::net::TcpListener::bind(&host).await.unwrap();
    let token = env::var("PHANTOM_SESSION_TOKEN").ok();
    assert!(token.as_deref() != Some(""));
    let a = Arc::new(App {
        root: fs::File::open(&root).unwrap(),
        workspace_dir: root,
        state_dir: state,
        content_dir: content,
        writes: Mutex::new(()),
        db: Mutex::new(db),
        catalog,
        langs: engine::languages(),
        host,
        token,
        rate: Mutex::new((Instant::now(), 0)),
        jobs: tokio::sync::Semaphore::new(2),
    });
    let router = Router::new()
        .route("/api/{*path}", any(api))
        .route("/ws/pty", get(terminal::ws))
        .fallback_service(tower_http::services::ServeDir::new(dist))
        .layer(axum::middleware::from_fn_with_state(a.clone(), guard))
        .with_state(a);
    axum::serve(listener, router)
        .with_graceful_shutdown(async {
            tokio::signal::unix::signal(tokio::signal::unix::SignalKind::terminate())
                .unwrap()
                .recv()
                .await;
            tokio::spawn(async {
                tokio::time::sleep(Duration::from_secs(5)).await;
                std::process::exit(0);
            });
        })
        .await
        .unwrap();
}
