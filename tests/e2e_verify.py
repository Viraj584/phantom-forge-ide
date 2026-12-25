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
    print("== V2: 60-Module Curriculum, Quizzes, Hardcore Sprints, Local AI & Tracewise ==")
    # 1. Curriculum has 60 modules (10 per language), rich builtins, sanitized quizzes (no answer leaked)
    status, body, _, _ = request("GET", "/api/curriculum?limit=100")
    if expect_status("v2:curriculum-100", status, {200}):
        items = body.get("items", [])
        if len(items) == 60:
            ok("v2:curriculum: 60 total modules (10 per language)")
        else:
            fail(f"v2:curriculum: expected 60 modules, got {len(items)}")
        first = items[0]
        if first.get("builtins") and first.get("quiz") and "answer" not in first["quiz"][0]:
            ok("v2:curriculum: builtins present and quiz answers stripped")
        else:
            fail("v2:curriculum: missing builtins/quiz or leaked answer")

    # 2. Pop-Quiz generator
    status, pop, _, _ = request("GET", "/api/quiz/pop?language=python&count=5")
    if expect_status("v2:quiz-pop", status, {200}) and len(pop.get("questions", [])) == 5:
        ok("v2:quiz-pop: returned 5 randomized python questions")
    else:
        fail("v2:quiz-pop: unexpected response")

    # 3. Grade Checkpoint Quiz & verify lesson auto-completion
    status, graded, _, _ = request("POST", "/api/quiz/grade", {
        "lesson_id": "py-m01-data-model",
        "language": "python",
        "answers": [
            {"question_id": "py-m01-q1", "selected": 1},
            {"question_id": "py-m01-q2", "selected": 0},
            {"question_id": "py-m01-q3", "selected": 2},
        ],
    })
    if expect_status("v2:quiz-grade", status, {200}) and graded.get("score") == 3 and graded.get("lesson_completed"):
        ok("v2:quiz-grade: 3/3 scored and lesson auto-completed")
    else:
        fail(f"v2:quiz-grade: unexpected {graded!r}")

    # 4. Hardcore 2-day Sprint Deadline Engine + delete
    status, sp, _, _ = request("POST", "/api/sprints/start", {
        "language": "python", "days": 2, "sync_desktop": False
    })
    if expect_status("v2:sprint-2d", status, {201}) and sp.get("created") == 6:
        ok("v2:sprint-2d: created 6 hardcore 48h deadlines")
        first_dl_id = sp["deadlines"][0]["id"]
        d_status, _, _, _ = request("DELETE", "/api/deadlines?" + urllib.parse.urlencode({"id": first_dl_id}))
        expect_status("v2:deadline-delete", d_status, {204})
    else:
        fail(f"v2:sprint-2d: unexpected {sp!r}")

    # 5. Local AI status, config validation (rejects non-loopback!), and lecture Q&A chat
    status, ai, _, _ = request("GET", "/api/ai/status")
    if expect_status("v2:ai-status", status, {200}) and "connected" in ai and "endpoint" in ai:
        ok(f"v2:ai-status: provider={ai['provider']} connected={ai['connected']}")
    else:
        fail("v2:ai-status: invalid payload")

    bad_st, _, _, _ = request("POST", "/api/ai/config", {
        "provider": "openai", "endpoint": "https://evil.example.com/v1", "model": "x"
    })
    if bad_st == 403:
        ok("v2:ai-config: rejected non-loopback endpoint (HTTP 403)")
    else:
        fail(f"v2:ai-config: expected 403 for non-loopback, got {bad_st}")

    status, chat, _, _ = request("POST", "/api/sensei", {
        "language": "python",
        "source": "a = [1, 2]; b = a; b.append(3)",
        "mode": "chat",
        "question": "Why did a change when I appended to b?",
        "lecture_title": "M1 · Data Model",
        "lecture_md": "Variables are sticky notes. Mutable lists edit in place when you call .append().",
        "history": [],
    })
    if expect_status("v2:sensei-chat", status, {200}) and chat.get("answer"):
        ok(f"v2:sensei-chat: answered via {chat.get('provider')}")
    else:
        fail("v2:sensei-chat: missing answer")

    # 6. Tracewise status & v3 backup export schema
    status, tw, _, _ = request("GET", "/api/tracewise/status")
    if expect_status("v2:tracewise-status", status, {200}) and tw.get("mapped_pads", 0) >= 1:
        ok(f"v2:tracewise-status: mapped_pads={tw['mapped_pads']} gh_user={tw.get('gh_user')}")
    else:
        fail(f"v2:tracewise-status: unexpected {tw!r}")

    status, exp, _, _ = request("GET", "/api/tracewise/export")
    if (expect_status("v2:tracewise-export", status, {200})
            and exp.get("app") == "tracewise"
            and exp.get("version") == 3
            and "lang:python:s0:py-m01-data-model" in exp.get("done", {})):
        ok("v2:tracewise-export: valid Tracewise v3 JSON with mapped Python M1 pad!")
    else:
        fail(f"v2:tracewise-export: unexpected export {exp!r}")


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
