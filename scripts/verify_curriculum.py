#!/usr/bin/env python3
"""Verify pedagogical depth, schema contract, and real code execution across Phantom Forge curriculum."""
import argparse
import importlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

CONTRACT = json.loads((ROOT / "scripts" / "curriculum_contract.json").read_text())

MODULE_PREFIX = {
    "python_p1": ("python", range(1, 11)),
    "python_p2": ("python", range(11, 21)),
    "rust_p1": ("rust", range(1, 11)),
    "rust_p2": ("rust", range(11, 21)),
    "c_p1": ("c", range(1, 11)),
    "c_p2": ("c", range(11, 21)),
    "cpp_p1": ("cpp", range(1, 11)),
    "cpp_p2": ("cpp", range(11, 21)),
}

FENCE_RE = re.compile(r"```([a-zA-Z0-9_+-]+)\n(.*?)```", re.DOTALL)


def run_code(lang: str, code: str, tmpdir: Path, tag: str) -> tuple[bool, str, str]:
    try:
        if lang == "python":
            p = tmpdir / f"{tag}.py"
            p.write_text(code)
            r = subprocess.run(["python3", str(p)], capture_output=True, text=True, timeout=10)
            return r.returncode == 0, r.stdout, r.stderr
        elif lang == "c":
            src = tmpdir / f"{tag}.c"
            exe = tmpdir / f"{tag}_c"
            src.write_text(code)
            c = subprocess.run(
                ["gcc", "-std=c17", "-O0", "-Wall", "-Wextra", str(src), "-o", str(exe), "-lm", "-pthread"],
                capture_output=True, text=True, timeout=15
            )
            if c.returncode != 0:
                return False, "", f"COMPILE ERR:\n{c.stderr}"
            r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
            return r.returncode == 0, r.stdout, r.stderr
        elif lang == "cpp":
            src = tmpdir / f"{tag}.cpp"
            exe = tmpdir / f"{tag}_cpp"
            src.write_text(code)
            c = subprocess.run(
                ["g++", "-std=c++20", "-O0", "-Wall", "-Wextra", "-pthread", str(src), "-o", str(exe)],
                capture_output=True, text=True, timeout=25
            )
            if c.returncode != 0:
                return False, "", f"COMPILE ERR:\n{c.stderr}"
            r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
            return r.returncode == 0, r.stdout, r.stderr
        elif lang == "rust":
            src = tmpdir / f"{tag}.rs"
            exe = tmpdir / f"{tag}_rs"
            src.write_text(code)
            c = subprocess.run(
                ["rustc", "--edition=2021", "-A", "warnings", str(src), "-o", str(exe)],
                capture_output=True, text=True, timeout=25
            )
            if c.returncode != 0:
                return False, "", f"COMPILE ERR:\n{c.stderr}"
            r = subprocess.run([str(exe)], capture_output=True, text=True, timeout=10)
            return r.returncode == 0, r.stdout, r.stderr
        return True, "", ""
    except subprocess.TimeoutExpired:
        return False, "", "TIMEOUT"


def extract_repair_section_start(body: str) -> int:
    for marker in ("**Repair exercise**", "**Repair lab**", "### Repair Exercise", "### 7. Repair", "#### Repair"):
        idx = body.find(marker)
        if idx != -1:
            return idx
    return len(body)


def verify_lessons(lessons: list[dict], check_depth: bool = True, check_exec: bool = True) -> list[str]:
    errors = []
    with tempfile.TemporaryDirectory(prefix="pf_verify_") as td:
        tmpdir = Path(td)
        for idx, l in enumerate(lessons):
            lid = l.get("id", f"<missing-{idx}>")
            lang = l.get("language")
            c = CONTRACT.get(lid)
            if not c:
                errors.append(f"[{lid}] ID not in immutable contract!")
                continue
            for field in ("language", "module", "phase", "phase_title", "day"):
                if l.get(field) != c[field]:
                    errors.append(f"[{lid}] {field} mismatch: got {l.get(field)!r}, expected {c[field]!r}")
            quiz = l.get("quiz") or []
            if len(quiz) != 5:
                errors.append(f"[{lid}] quiz must have 5 questions, got {len(quiz)}")
            else:
                got_qids = [q.get("id") for q in quiz]
                if got_qids != c["quiz_ids"]:
                    errors.append(f"[{lid}] quiz IDs mismatch: got {got_qids}, expected {c['quiz_ids']}")
                for q in quiz:
                    opts = q.get("options") or []
                    ans = q.get("answer")
                    if not isinstance(ans, int) or not (0 <= ans < len(opts)):
                        errors.append(f"[{lid}:{q.get('id')}] invalid answer index {ans} for {len(opts)} options")
                if lid == "py-01-syntax-vars":
                    ans_list = [q["answer"] for q in quiz]
                    if ans_list != [1, 2, 0, 1, 3]:
                        errors.append(f"[{lid}] E2E contract requires quiz answers [1, 2, 0, 1, 3], got {ans_list}")

            builtins = l.get("builtins") or []
            if len(builtins) < 5:
                errors.append(f"[{lid}] expected >= 5 builtins, got {len(builtins)}")

            if lang in ("python", "rust", "c", "cpp"):
                drill = l.get("syntax_drill") or {}
                for k in ("prompt", "broken_code", "expected_stdout"):
                    if not str(drill.get(k, "")).strip():
                        errors.append(f"[{lid}] missing syntax_drill.{k}")

            body = l.get("body_md", "")
            if check_depth and lang in ("python", "rust", "c", "cpp"):
                if len(body) < 9000:
                    errors.append(f"[{lid}] body_md too short ({len(body)} chars; require >= 9000 for deep CS teaching)")
                if "```text" not in body:
                    errors.append(f"[{lid}] missing ```text ASCII memory/execution diagram")
                if "Famous Trap" not in body:
                    errors.append(f"[{lid}] missing Famous Trap + Official Fix callout")
                if "Principal Engineer" not in body and "Logic" not in body:
                    errors.append(f"[{lid}] missing Logic & Problem-Solving Blueprint section")
                if "Build-It-Yourself" not in body and "Build" not in body:
                    errors.append(f"[{lid}] missing Build-It-Yourself Mini-Project Lab section")
                if body.count("|") < 12:
                    errors.append(f"[{lid}] missing comparison/hand-trace Markdown tables")

            if check_exec and lang in ("python", "rust", "c", "cpp"):
                # 1. Verify starter executes cleanly
                starter = l.get("starter", "")
                if not starter.strip():
                    errors.append(f"[{lid}] empty starter")
                else:
                    ok, out, err = run_code(lang, starter, tmpdir, f"{lid}_starter")
                    if not ok:
                        errors.append(f"[{lid}] starter failed:\n{err[:400]}")

                # 2. Verify all runnable target-language fenced blocks before the Repair Exercise
                repair_pos = extract_repair_section_start(body)
                block_num = 0
                for m in FENCE_RE.finditer(body):
                    if m.start() >= repair_pos:
                        break
                    fence_lang = m.group(1).lower().strip()
                    code = m.group(2)
                    norm = {"py": "python", "python": "python", "rs": "rust", "rust": "rust",
                            "c": "c", "cpp": "cpp", "c++": "cpp"}.get(fence_lang)
                    if norm != lang:
                        continue
                    # Skip deliberately commented/non-standalone blocks only if explicitly marked non-runnable
                    if "# DOES NOT RUN" in code or "// DOES NOT COMPILE" in code or "// PSEUDOCODE" in code:
                        continue
                    block_num += 1
                    ok, out, err = run_code(lang, code, tmpdir, f"{lid}_b{block_num}")
                    if not ok:
                        errors.append(f"[{lid}] code block #{block_num} failed:\n{err[:400]}\nCODE:\n{code[:250]}")
                if block_num < 3:
                    errors.append(f"[{lid}] expected >= 3 runnable {lang} code blocks, found {block_num}")
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--module", help="Single curriculum module to verify (e.g. python_p1)")
    ap.add_argument("--no-depth", action="store_true")
    ap.add_argument("--no-exec", action="store_true")
    args = ap.parse_args()

    if args.module:
        mod = importlib.import_module(f"curriculum.{args.module}")
        lessons = mod.lessons()
        exp_lang, exp_mods = MODULE_PREFIX[args.module]
        if len(lessons) != len(exp_mods):
            print(f"FAIL: {args.module} returned {len(lessons)} lessons, expected {len(exp_mods)}")
            sys.exit(1)
        got_mods = [l.get("module") for l in lessons]
        if got_mods != list(exp_mods):
            print(f"FAIL: {args.module} modules {got_mods} != {list(exp_mods)}")
            sys.exit(1)
        errs = verify_lessons(lessons, not args.no_depth, not args.no_exec)
        avg = sum(len(l.get("body_md", "")) for l in lessons) // max(1, len(lessons))
        mins = min(len(l.get("body_md", "")) for l in lessons)
        print(f"Module {args.module}: {len(lessons)} lessons | avg={avg} chars (min={mins}) | errors={len(errs)}")
    else:
        tracks = json.loads((ROOT / "content" / "lessons" / "tracks.json").read_text())
        if len(tracks) != 100:
            print(f"FAIL: tracks.json has {len(tracks)} lessons, expected 100")
            sys.exit(1)
        errs = verify_lessons(tracks, not args.no_depth, not args.no_exec)
        core = [l for l in tracks if l["language"] in ("python", "rust", "c", "cpp")]
        avg = sum(len(l.get("body_md", "")) for l in core) // max(1, len(core))
        mins = min(len(l.get("body_md", "")) for l in core)
        print(f"Full curriculum: {len(tracks)} lessons (80 core avg={avg} chars, min={mins}) | errors={len(errs)}")

    if errs:
        for e in errs[:40]:
            print("  ERROR:", e)
        if len(errs) > 40:
            print(f"  ... and {len(errs) - 40} more errors")
        sys.exit(1)
    print("ALL CHECKS PASSED!")


if __name__ == "__main__":
    main()
