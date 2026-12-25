#!/usr/bin/env python3
"""E2E verification suite for the Phantom Forge IDE v1 API.

Runs against a live backend.  Configure the target with PHANTOM_BASE_URL
(default http://127.0.0.1:4317).  If PHANTOM_SESSION_TOKEN is set it is
sent as the phantom_session HttpOnly cookie so mutation routes that
require a session are reachable.

Uses only the Python 3 standard library.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = os.environ.get("PHANTOM_BASE_URL", "http://127.0.0.1:4317").rstrip("/")
SESSION_TOKEN = os.environ.get("PHANTOM_SESSION_TOKEN", "")

LANGUAGES = ["python", "javascript", "c", "cpp", "rust", "asm_x86_64"]

_pass = 0
_fail = 0
_results = []


def fail(msg):
    global _fail
    _fail += 1
    _results.append(("FAIL", msg))
    print(f"  FAIL: {msg}")


def ok(msg):
    global _pass
    _pass += 1
    _results.append(("PASS", msg))
    print(f"  ok: {msg}")


def request(method, path, body=None, extra_headers=None):
    url = BASE_URL + path
    data = None
    headers = {"Accept": "application/json"}
    if SESSION_TOKEN:
        headers["Cookie"] = f"phantom_session={SESSION_TOKEN}"
        headers["Origin"] = BASE_URL
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8", "replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        status = exc.code
    except Exception as exc:  # noqa: BLE001
        return None, None, f"request error: {exc}", ""
    parsed = None
    if raw.strip():
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = None
    return status, parsed, raw, None


def expect_status(label, status, wanted):
    if status in wanted:
        ok(f"{label}: HTTP {status}")
        return True
    fail(f"{label}: expected HTTP {sorted(wanted)}, got {status}")
    return False


def _source_for(language):
    return {
        "python": "print(2 + 2)\n",
        "javascript": "console.log(2 + 2);\n",
        "c": '#include <stdio.h>\nint main(void) { printf("4\\n"); return 0; }\n',
        "cpp": '#include <iostream>\nint main() { std::cout << 4 << "\\n"; }\n',
        "rust": 'fn main() { println!("4"); }\n',
        "asm_x86_64": ".intel_syntax noprefix\n.global _start\n.section .text\n_start:\n    mov rax, 60\n    xor rdi, rdi\n    syscall\n",
    }[language]


# ----------------------------------------------------------------------
# Tests
# ----------------------------------------------------------------------
def test_health():
    print("== GET /api/health ==")
    status, body, _, _ = request("GET", "/api/health")
    if not expect_status("health", status, {200}):
        return
    if not isinstance(body, dict):
        fail("health: body is not an object")
        return
    if body.get("api_version") == 1:
        ok("health: api_version == 1")
    else:
        fail(f"health: api_version != 1 ({body.get('api_version')!r})")
    if body.get("status") in ("ok", "degraded"):
        ok(f"health: status={body.get('status')}")
    else:
        fail(f"health: unexpected status {body.get('status')!r}")
    if "version" in body:
        ok("health: version present")
    else:
        fail("health: version missing")


def test_languages():
    print("== GET /api/languages ==")
    status, body, _, _ = request("GET", "/api/languages")
    if not expect_status("languages", status, {200}):
        return
    langs = body.get("languages") if isinstance(body, dict) else None
    if not isinstance(langs, list):
        fail("languages: 'languages' is not a list")
        return
    ids = {l.get("id") for l in langs if isinstance(l, dict)}
    missing = set(LANGUAGES) - ids
    if missing:
        fail(f"languages: missing ids {sorted(missing)}")
    else:
        ok("languages: all 6 language ids present")
    ok(f"languages: {len(langs)} entries")
    for item in langs:
        if not isinstance(item, dict):
            continue
        for key in ("id", "name", "extensions", "mode", "available", "missing_tools",
                     "opt_levels", "xray", "debug", "example"):
            if key not in item:
                fail(f"languages[{item.get('id')!r}]: missing field {key}")


def test_run_all_languages():
    print("== POST /api/run (all 6 languages) ==")
    for lang in LANGUAGES:
        status, body, _, _ = request("POST", "/api/run",
                                     {"language": lang, "source": _source_for(lang)})
        if not expect_status(f"run:{lang}", status, {200}):
            continue
        if not isinstance(body, dict):
            fail(f"run:{lang}: body is not an object")
            continue
        for key in ("stage", "stdout", "stderr", "exit_code", "duration_ms",
                     "timed_out", "truncated", "diagnostics"):
            if key not in body:
                fail(f"run:{lang}: missing field {key}")
        ok(f"run:{lang}: HTTP 200 valid RunResult (stage={body.get('stage')!r}, "
           f"timed_out={body.get('timed_out')})")


def test_xray():
    print("== POST /api/xray (C & Rust assembly mapping) ==")
    for lang in ("c", "rust"):
        status, body, _, _ = request("POST", "/api/xray",
                                     {"language": lang, "source": _source_for(lang)})
        if not expect_status(f"xray:{lang}", status, {200}):
            continue
        if not isinstance(body, dict):
            fail(f"xray:{lang}: body is not an object")
            continue
        asm = body.get("assembly")
        if isinstance(asm, list) and asm:
            ok(f"xray:{lang}: assembly has {len(asm)} line(s)")
            for item in asm:
                if not isinstance(item, dict) or "text" not in item:
                    fail(f"xray:{lang}: assembly item missing 'text'")
                    break
        else:
            fail(f"xray:{lang}: assembly missing or empty")
        if not isinstance(body.get("diagnostics"), list):
            fail(f"xray:{lang}: diagnostics is not a list")


def test_debug_step():
    print("== POST /api/debug/step (C & ASM register snapshots) ==")
    c_source = "int main(void) { return 0; }\n"
    asm_source = ".intel_syntax noprefix\n.global _start\n.section .text\n_start:\n    mov rax, 60\n    xor rdi, rdi\n    syscall\n"
    for lang, source in (("c", c_source), ("asm_x86_64", asm_source)):
        status, body, _, _ = request("POST", "/api/debug/step",
                                     {"language": lang, "source": source, "steps": 1})
        if not expect_status(f"debug:{lang}", status, {200}):
            continue
        if not isinstance(body, dict):
            fail(f"debug:{lang}: body is not an object")
            continue
        snapshots = body.get("snapshots")
        lower_hex = False
        if isinstance(snapshots, list) and snapshots:
            regs = snapshots[0].get("registers", {}) if isinstance(snapshots[0], dict) else {}
            lower_hex = all(
                k == k.lower() and (v is None or (isinstance(v, str) and v.startswith("0x")))
                for k, v in regs.items()
            )
            ok(f"debug:{lang}: {len(snapshots)} snapshot(s), registers "
               f"lowercase-hex={lower_hex}")
        else:
            fail(f"debug:{lang}: snapshots missing or empty")
        if body.get("stop") in ("limit", "exited", "signal", "timeout", "build_error"):
            ok(f"debug:{lang}: stop={body.get('stop')}")
        else:
            fail(f"debug:{lang}: unexpected stop {body.get('stop')!r}")


def test_pipeline():
    print("== POST /api/pipeline ==")
    source = "let x = 2 + 3 * 4; print x;"
    status, body, _, _ = request("POST", "/api/pipeline", {"source": source})
    if not expect_status("pipeline", status, {200}):
        return
    if not isinstance(body, dict):
        fail("pipeline: body is not an object")
        return
    if body.get("stdout") == "14\n":
        ok("pipeline: stdout == '14\\n'")
    else:
        fail(f"pipeline: stdout {body.get('stdout')!r} != '14\\n'")
    for key in ("tokens", "ast", "bytecode", "trace", "assembly", "diagnostics"):
        if key not in body:
            fail(f"pipeline: missing field {key}")


def test_workspace_crud():
    print("== workspace file CRUD ==")
    path = "e2e_verify/hello.txt"
    content = "hello e2e"
    q = urllib.parse.urlencode({"path": path})
    status, _, _, _ = request("PUT", f"/api/file?{q}",
                              {"path": path, "content": content})
    if not expect_status(f"PUT /api/file {path}", status, {200, 201}):
        return
    status, body, _, _ = request("GET", f"/api/file?{q}")
    if not expect_status(f"GET /api/file {path}", status, {200}):
        return
    if isinstance(body, dict) and body.get("content") == content:
        ok("GET /api/file returns stored content")
    else:
        fail(f"GET /api/file content mismatch {body.get('content')!r}")
    content2 = "updated e2e"
    status, _, _, _ = request("PUT", f"/api/file?{q}",
                              {"path": path, "content": content2})
    if not expect_status("PUT /api/file update", status, {200, 201}):
        return
    status, body, _, _ = request("GET", f"/api/file?{q}")
    if isinstance(body, dict) and body.get("content") == content2:
        ok("PUT /api/file update reflected on GET")
    else:
        fail("PUT /api/file update not reflected")
    status, body, _, _ = request("GET", "/api/files?" + urllib.parse.urlencode({"path": "e2e_verify"}))
    if expect_status("GET /api/files", status, {200}):
        if isinstance(body, dict) and isinstance(body.get("items"), list):
            paths = {it.get("path") for it in body["items"] if isinstance(it, dict)}
            if path in paths:
                ok("GET /api/files lists the created file")
            else:
                fail(f"GET /api/files does not list {path} (paths={paths})")
        else:
            fail("GET /api/files: items is not a list")
    status, _, _, _ = request("DELETE", f"/api/file?{q}")
    expect_status(f"DELETE /api/file {path}", status, {200, 204})


def test_traversal_rejection():
    print("== workspace traversal rejection ==")
    q = urllib.parse.urlencode({"path": "../etc/passwd"})
    status, _, _, _ = request("GET", f"/api/file?{q}")
    if status in (400, 403):
        ok(f"GET /api/file?path=../etc/passwd -> HTTP {status}")
    else:
        fail(f"GET /api/file?path=../etc/passwd -> HTTP {status} (expected 400/403)")
    status, _, _, _ = request("PUT", f"/api/file?{q}",
                              {"path": "../etc/passwd", "content": "x"})
    if status in (400, 403):
        ok(f"PUT /api/file?path=../etc/passwd -> HTTP {status}")
    else:
        fail(f"PUT /api/file?path=../etc/passwd -> HTTP {status} (expected 400/403)")


def test_catalogs():
    print("== catalog endpoints ==")
    for endpoint in ("/api/curriculum", "/api/practice", "/api/projects", "/api/boss-exams"):
        status, body, _, _ = request("GET", endpoint)
        if not expect_status(f"GET {endpoint}", status, {200}):
            continue
        if (isinstance(body, dict) and isinstance(body.get("items"), list)
                and "next_cursor" in body):
            ok(f"GET {endpoint}: Page shape ({len(body['items'])} items)")
        else:
            fail(f"GET {endpoint}: not a Page{{items, next_cursor}}")


def test_sensei():
    print("== POST /api/sensei ==")
    status, body, _, _ = request("POST", "/api/sensei", {
        "language": "python",
        "source": "print(1",
        "mode": "hint",
        "tier": 1,
    })
    if not expect_status("sensei", status, {200}):
        return
    if not isinstance(body, dict):
        fail("sensei: body is not an object")
        return
    if all(k in body for k in ("provider", "answer", "model")):
        ok(f"sensei: provider={body.get('provider')} model={body.get('model')}")
    else:
        fail("sensei: missing provider/answer/model")


def test_deadlines_sync():
    print("== POST /api/deadlines/sync-desktop ==")
    status, body, _, _ = request("POST", "/api/deadlines/sync-desktop", {})
    if not expect_status("sync-desktop", status, {200}):
        return
    if not isinstance(body, dict):
        fail("sync-desktop: body is not an object")
        return
    if "written" in body and "triggered" in body:
        ok(f"sync-desktop: written={body.get('written')} triggered={body.get('triggered')}")
    else:
        fail("sync-desktop: missing written/triggered")


def test_v2_curriculum_quizzes_sprints_ai_tracewise():
    print("== V4: 100-Chapter Mastery Curriculum, Weak-Spots, 5d Sprints, Python Notes Import, Local AI & Tracewise ==")
    # 1. Curriculum has 100 chapters (20 each for Python/Rust/C/C++, 10 each for JS/ASM), phases, syntax_drill, builtins, sanitized quizzes
    status, body, _, _ = request("GET", "/api/curriculum?limit=100")
    if expect_status("v4:curriculum-100", status, {200}):
        items = body.get("items", [])
        if len(items) == 100:
            ok("v4:curriculum: 100 total chapters")
        else:
            fail(f"v4:curriculum: expected 100 chapters, got {len(items)}")
        counts = {}
        for it in items:
            counts[it.get("language")] = counts.get(it.get("language"), 0) + 1
        expected_counts = {"python": 20, "rust": 20, "c": 20, "cpp": 20, "javascript": 10, "asm_x86_64": 10}
        if counts == expected_counts:
            ok(f"v4:curriculum: exact per-language counts {counts}")
        else:
            fail(f"v4:curriculum: unexpected counts {counts}")
        first = items[0]
        if (first.get("id") == "py-01-syntax-vars"
                and first.get("phase") == 0
                and first.get("phase_title")
                and first.get("syntax_drill")
                and first.get("builtins")
                and first.get("quiz")
                and len(first["quiz"]) == 5
                and "answer" not in first["quiz"][0]):
            ok("v4:curriculum: phase, syntax_drill, builtins, and sanitized 5-Q quiz verified")
        else:
            fail(f"v4:curriculum: missing v4 fields or leaked answer in {first.get('id')!r}")

    # 2. Grade Checkpoint Quiz with 1 intentional miss (4/5 -> 80% pass + triggers weak-spot!)
    status, graded, _, _ = request("POST", "/api/quiz/grade", {
        "lesson_id": "py-01-syntax-vars",
        "language": "python",
        "answers": [
            {"question_id": "py-01-syntax-vars-q1", "selected": 0},  # intentional miss (actual: 1)
            {"question_id": "py-01-syntax-vars-q2", "selected": 2},
            {"question_id": "py-01-syntax-vars-q3", "selected": 0},
            {"question_id": "py-01-syntax-vars-q4", "selected": 1},
            {"question_id": "py-01-syntax-vars-q5", "selected": 3},
        ],
    })
    if expect_status("v4:quiz-grade", status, {200}) and graded.get("score") == 4 and graded.get("lesson_completed"):
        ok("v4:quiz-grade: 4/5 scored (80%) and lesson auto-completed")
    else:
        fail(f"v4:quiz-grade: unexpected {graded!r}")

    # 3. Verify Weak-Spot recorded in GET /api/progress AND prioritized first in GET /api/quiz/pop
    status, prog, _, _ = request("GET", "/api/progress")
    weak_ids = [w.get("question_id") for w in (prog or {}).get("weak_spots", [])]
    if expect_status("v4:progress-weak-spots", status, {200}) and "py-01-syntax-vars-q1" in weak_ids:
        ok("v4:weak-spots: missed question recorded in SQLite weak_spots")
    else:
        fail(f"v4:weak-spots: py-01-syntax-vars-q1 missing from {weak_ids!r}")

    status, pop, _, _ = request("GET", "/api/quiz/pop?language=python&count=5")
    pop_qs = (pop or {}).get("questions", [])
    if expect_status("v4:quiz-pop", status, {200}) and len(pop_qs) == 5 and pop_qs[0].get("id") == "py-01-syntax-vars-q1":
        ok("v4:quiz-pop: prioritized missed weak-spot question first!")
    else:
        fail(f"v4:quiz-pop: expected weak spot first, got {[q.get('id') for q in pop_qs]!r}")

    # 4. Hardcore 5-day Complete Encyclopedia Sprint + deadline delete
    status, sp, _, _ = request("POST", "/api/sprints/start", {
        "language": "python", "days": 5, "sync_desktop": False
    })
    if expect_status("v4:sprint-5d", status, {201}) and sp.get("created") == 6:
        ok("v4:sprint-5d: created 6 hardcore 5-day encyclopedia deadlines")
        first_dl_id = sp["deadlines"][0]["id"]
        d_status, _, _, _ = request("DELETE", "/api/deadlines?" + urllib.parse.urlencode({"id": first_dl_id}))
        expect_status("v4:deadline-delete", d_status, {204})
    else:
        fail(f"v4:sprint-5d: unexpected {sp!r}")

    # 5. Python Notes Import (Ch 1-8)
    status, imp, _, _ = request("POST", "/api/progress/import-python-notes", {})
    if expect_status("v4:import-python-notes", status, {200}) and imp.get("imported") == 8:
        ok("v4:import-python-notes: imported 8 Python chapters (Ch 1-8)")
    else:
        fail(f"v4:import-python-notes: unexpected {imp!r}")

    # 6. Local AI status, config validation (rejects non-loopback!), and lecture Q&A chat
    status, ai, _, _ = request("GET", "/api/ai/status")
    if expect_status("v4:ai-status", status, {200}) and "connected" in ai and "endpoint" in ai:
        ok(f"v4:ai-status: provider={ai['provider']} connected={ai['connected']}")
    else:
        fail("v4:ai-status: invalid payload")

    bad_st, _, _, _ = request("POST", "/api/ai/config", {
        "provider": "openai", "endpoint": "https://evil.example.com/v1", "model": "x"
    })
    if bad_st == 403:
        ok("v4:ai-config: rejected non-loopback endpoint (HTTP 403)")
    else:
        fail(f"v4:ai-config: expected 403 for non-loopback, got {bad_st}")

    status, chat, _, _ = request("POST", "/api/sensei", {
        "language": "python",
        "source": "a = [1, 2]; b = a; b.append(3)",
        "mode": "chat",
        "question": "Why did a change when I appended to b?",
        "lecture_title": "Ch 5 · Data Model",
        "lecture_md": "Variables are sticky notes. Mutable lists edit in place when you call .append().",
        "history": [],
    })
    if expect_status("v4:sensei-chat", status, {200}) and chat.get("answer"):
        ok(f"v4:sensei-chat: answered via {chat.get('provider')}")
    else:
        fail("v4:sensei-chat: missing answer")

    # 7. Tracewise status & v3 backup export schema
    status, tw, _, _ = request("GET", "/api/tracewise/status")
    if expect_status("v4:tracewise-status", status, {200}) and tw.get("mapped_pads", 0) >= 8:
        ok(f"v4:tracewise-status: mapped_pads={tw['mapped_pads']} gh_user={tw.get('gh_user')}")
    else:
        fail(f"v4:tracewise-status: unexpected {tw!r}")

    status, exp, _, _ = request("GET", "/api/tracewise/export")
    if (expect_status("v4:tracewise-export", status, {200})
            and exp.get("app") == "tracewise"
            and exp.get("version") == 3
            and "lang:python:s0:py-01-syntax-vars" in exp.get("done", {})):
        ok("v4:tracewise-export: valid Tracewise v3 JSON with mapped Python Ch 1 pad!")
    else:
        fail(f"v4:tracewise-export: unexpected export {exp!r}")


def test_v5_learning_accelerator():
    print("== V5: Strict Coach (ASan/UBSan/Clippy/AST), FSRS Katas, Predict Log, Socratic AI, Custom Drills & Books Library ==")
    # 1. Strict Coach: C OOB caught by UBSan/ASan & logged to error_log
    status, res, _, _ = request("POST", "/api/run", {
        "language": "c",
        "strict": True,
        "source": "#include <stdio.h>\nint main(void){int a[2]={1,2}; volatile int i=5; printf(\"%d\\n\", a[i]); return 0;}\n",
    })
    if expect_status("v5:strict-c-asan", status, {200}) and res.get("exit_code") != 0 and "out of bounds" in res.get("stderr", ""):
        ok("v5:strict-c-asan: caught array OOB via ASan/UBSan inside bwrap")
    else:
        fail(f"v5:strict-c-asan: unexpected {res!r}")

    # 2. Strict Coach: Rust Clippy catches v.len() == 0
    status, res, _, _ = request("POST", "/api/run", {
        "language": "rust",
        "strict": True,
        "source": "fn main(){ let v = vec![1]; println!(\"{}\", v.len() == 0); }\n",
    })
    if expect_status("v5:strict-rust-clippy", status, {200}) and "is_empty" in res.get("stderr", ""):
        ok("v5:strict-rust-clippy: clippy-driver caught v.len() == 0 -> is_empty()")
    else:
        fail(f"v5:strict-rust-clippy: unexpected {res!r}")

    # 3. Strict Coach: Python AST catches mutable default arg
    status, res, _, _ = request("POST", "/api/run", {
        "language": "python",
        "strict": True,
        "source": "def f(x=[]):\n    x.append(1)\n    return x\nprint(f())\n",
    })
    if expect_status("v5:strict-py-ast", status, {200}) and "mutable default" in res.get("stderr", ""):
        ok("v5:strict-py-ast: Python AST coach caught mutable default arg")
    else:
        fail(f"v5:strict-py-ast: unexpected {res!r}")

    # 4. Error telemetry logged & powers Custom Mistake Drill
    status, errs, _, _ = request("GET", "/api/errors?language=c")
    if expect_status("v5:errors-log", status, {200}) and errs.get("items"):
        ok(f"v5:errors-log: recorded C error category={errs['items'][0]['category']}")
    else:
        fail(f"v5:errors-log: unexpected {errs!r}")

    status, drill, _, _ = request("POST", "/api/ai/custom-drill", {"language": "c"})
    if expect_status("v5:custom-drill", status, {200}) and drill.get("broken_code") and drill.get("expected_stdout"):
        ok(f"v5:custom-drill: generated '{drill['title']}' based on {drill['based_on'][:50]}")
    else:
        fail(f"v5:custom-drill: unexpected {drill!r}")

    # 5. FSRS Write-From-Memory Katas: due queue, grade, explicit FSRS rating
    status, due, _, _ = request("GET", "/api/katas/due?language=python&limit=20")
    if expect_status("v5:katas-due", status, {200}) and due.get("total_count") == 10:
        ok("v5:katas-due: 10 Python FSRS katas available")
    else:
        fail(f"v5:katas-due: unexpected {due!r}")

    status, kg, _, _ = request("POST", "/api/katas/grade", {
        "kata_id": "kata-py-01-unpack-slice",
        "language": "python",
        "source": "first, *mid, last = input().split()\nprint(first)\nprint('-'.join(mid[::-1]))\nprint(last)\n",
    })
    if expect_status("v5:katas-grade", status, {200}) and kg.get("passed") and kg["fsrs"]["reps"] == 1:
        ok(f"v5:katas-grade: 2/2 tests passed, FSRS interval={kg['fsrs']['interval_days']}d")
    else:
        fail(f"v5:katas-grade: unexpected {kg!r}")

    status, kr, _, _ = request("POST", "/api/katas/rate", {
        "kata_id": "kata-py-01-unpack-slice",
        "rating": 4,
    })
    if expect_status("v5:katas-rate", status, {200}) and kr["fsrs"]["reps"] == 2:
        ok(f"v5:katas-rate: FSRS Easy updated interval={kr['fsrs']['interval_days']}d")
    else:
        fail(f"v5:katas-rate: unexpected {kr!r}")

    # 6. PRIMM Predict-Before-Run weak-spot logging + Socratic AI + Books Library RAG
    status, wl, _, _ = request("POST", "/api/weak-spots/log", {
        "id": "predict:py-01:demo",
        "lesson_id": "py-01-syntax-vars",
        "language": "python",
        "topic": "Predict-Before-Run Output",
    })
    if expect_status("v5:predict-weak-log", status, {200}) and wl.get("ok"):
        ok("v5:predict-weak-log: logged missed prediction to weak_spots")
    else:
        fail(f"v5:predict-weak-log: unexpected {wl!r}")

    status, soc, _, _ = request("POST", "/api/sensei", {
        "language": "rust",
        "source": "fn main() { let s = String::from(\"hi\"); let t = s; println!(\"{s}\"); }",
        "mode": "chat",
        "socratic": True,
        "question": "Why does s fail to print?",
    })
    if expect_status("v5:socratic-ai", status, {200}) and "Socratic" in soc.get("answer", ""):
        ok("v5:socratic-ai: Socratic Coach responded with guiding question first")
    else:
        fail(f"v5:socratic-ai: unexpected {soc!r}")

    status, lib, _, _ = request("GET", "/api/library")
    if expect_status("v5:library-status", status, {200}) and lib.get("library_dir"):
        ok(f"v5:library-status: library_dir={lib['library_dir']} books={lib['book_count']}")
    else:
        fail(f"v5:library-status: unexpected {lib!r}")

    status, refs, _, _ = request("GET", "/api/library/refs?lesson_id=py-05-data-model")
    if expect_status("v5:library-refs", status, {200}) and len(refs.get("refs", [])) >= 3:
        ok(f"v5:library-refs: {len(refs['refs'])} mapped book pages for py-05-data-model (top: {refs['refs'][0]['book']} p.{refs['refs'][0]['page']})")
    else:
        fail(f"v5:library-refs: unexpected {refs!r}")

    # 7. V6: Book Golden Rules, Visual Memory & Ownership Trace, Feynman Proofs -> Tracewise
    status, gr, _, _ = request("GET", "/api/library/rules?language=python")
    if expect_status("v6:golden-rules", status, {200}) and len(gr.get("items", [])) >= 30:
        ok(f"v6:golden-rules: {len(gr['items'])} Python+Systems book rules loaded")
    else:
        fail(f"v6:golden-rules: unexpected {gr!r}")

    status, mt, _, _ = request("POST", "/api/memory/trace", {
        "language": "python",
        "source": "a = [1, 2]\nb = a\nb.append(3)\nprint(a)\n",
    })
    if expect_status("v6:memory-trace-py", status, {200}) and len(mt.get("steps", [])) >= 3 and any(s.get("heap") for s in mt["steps"]):
        ok(f"v6:memory-trace-py: traced {len(mt['steps'])} steps with live heap aliasing")
    else:
        fail(f"v6:memory-trace-py: unexpected {mt!r}")

    status, mt_rs, _, _ = request("POST", "/api/memory/trace", {
        "language": "rust",
        "source": "fn main() {\n    let s = String::from(\"hi\");\n    let t = s;\n    println!(\"{t}\");\n}\n",
    })
    if expect_status("v6:memory-trace-rust", status, {200}) and len(mt_rs.get("steps", [])) >= 2:
        ok(f"v6:memory-trace-rust: traced {len(mt_rs['steps'])} Rust ownership/move steps")
    else:
        fail(f"v6:memory-trace-rust: unexpected {mt_rs!r}")

    status, fp, _, _ = request("POST", "/api/feynman/grade", {
        "lesson_id": "py-05-data-model",
        "language": "python",
        "topic": "Sticky-note references and mutable aliasing",
        "explanation": "In Python variables are sticky-note references pointing to heap objects rather than boxes, so assigning b = a makes both names point to the same mutable list in memory and mutating through b changes a too.",
    })
    if expect_status("v6:feynman-grade", status, {200}) and fp.get("passed") and fp.get("score", 0) >= 70:
        ok(f"v6:feynman-grade: verified Feynman proof (score={fp['score']}/100)")
    else:
        fail(f"v6:feynman-grade: unexpected {fp!r}")

    status, exp2, _, _ = request("GET", "/api/tracewise/export")
    if expect_status("v6:tracewise-proofs", status, {200}) and "lang:python:feynman:py-05-data-model" in (exp2 or {}).get("study", {}).get("proofs", {}):
        ok("v6:tracewise-proofs: verified Feynman proof exported into Tracewise v3 study.proofs!")
    else:
        fail(f"v6:tracewise-proofs: missing proof in export {exp2!r}")


TESTS = [
    test_health,
    test_languages,
    test_run_all_languages,
    test_xray,
    test_debug_step,
    test_pipeline,
    test_workspace_crud,
    test_traversal_rejection,
    test_catalogs,
    test_sensei,
    test_deadlines_sync,
    test_v2_curriculum_quizzes_sprints_ai_tracewise,
    test_v5_learning_accelerator,
]


def main():
    print(f"Phantom Forge IDE E2E verification against {BASE_URL}")
    if SESSION_TOKEN:
        print("  session cookie: enabled (PHANTOM_SESSION_TOKEN set)")
    else:
        print("  session cookie: disabled (set PHANTOM_SESSION_TOKEN for secured backends)")
    print()
    for test in TESTS:
        try:
            test()
        except Exception as exc:  # noqa: BLE001
            fail(f"{test.__name__}: raised {exc!r}")
        print()
    print(f"Results: {_pass} passed, {_fail} failed out of {_pass + _fail}")
    for status, msg in _results:
        if status == "FAIL":
            print(f"  FAIL: {msg}")
    return 1 if _fail else 0


if __name__ == "__main__":
    sys.exit(main())
