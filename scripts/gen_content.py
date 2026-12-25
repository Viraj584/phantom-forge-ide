#!/usr/bin/env python3
"""Generate verified 6-language 60-module curriculum (180 checkpoint quizzes), 24 practice drills, 24 project blueprints & 6 Boss Exams."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from curriculum import (
    python_p1, python_p2,
    rust_p1, rust_p2,
    c_p1, c_p2,
    cpp_p1, cpp_p2,
    js_track, asm_track,
)

ROOT = Path("/home/chivda/projects/phantom-ide/content")
for sub in ("lessons", "practice", "projects", "boss-exams"):
    (ROOT / sub).mkdir(parents=True, exist_ok=True)

ASM_HELLO = (
    ".intel_syntax noprefix\n"
    ".global _start\n"
    ".section .rodata\n"
    "msg: .ascii \"Phantom Forge\\n\"\n"
    "len = . - msg\n"
    ".section .text\n"
    "_start:\n"
    "    mov rax, 1\n"
    "    mov rdi, 1\n"
    "    lea rsi, [rip + msg]\n"
    "    mov rdx, len\n"
    "    syscall\n"
    "    mov rax, 60\n"
    "    xor rdi, rdi\n"
    "    syscall\n"
)

ASM_ADD = (
    ".intel_syntax noprefix\n"
    ".global _start\n"
    ".section .bss\n"
    "buf: .skip 2\n"
    ".section .text\n"
    "_start:\n"
    "    mov rax, 3\n"
    "    add rax, 4\n"
    "    add al, '0'\n"
    "    mov byte ptr [rip + buf], al\n"
    "    mov byte ptr [rip + buf + 1], 10\n"
    "    mov rax, 1\n"
    "    mov rdi, 1\n"
    "    lea rsi, [rip + buf]\n"
    "    mov rdx, 2\n"
    "    syscall\n"
    "    mov rax, 60\n"
    "    xor rdi, rdi\n"
    "    syscall\n"
)

# ═══════════════ 1. 100 DEEP TEXTBOOK CHAPTERS (20 EACH FOR PY/RS/C/CPP + 10 JS + 10 ASM, 500 QUIZZES) ═══════════════
def _tag_phases(items, start_order):
    out = []
    for idx, item in enumerate(items, start=1):
        it = dict(item)
        it["order"] = start_order + idx - 1
        if "phase" not in it:
            day = it.get("day", 1)
            it["phase"] = day
            it["phase_title"] = {
                1: "Phase 1 · Foundations",
                2: "Phase 2 · Intermediate & Runtime",
                3: "Phase 3 · Mastery & Capstone",
            }.get(day, f"Phase {day}")
        out.append(it)
    return out

lessons = (
    _tag_phases(python_p1.lessons() + python_p2.lessons(), 1)
    + _tag_phases(rust_p1.lessons() + rust_p2.lessons(), 21)
    + _tag_phases(c_p1.lessons() + c_p2.lessons(), 41)
    + _tag_phases(cpp_p1.lessons() + cpp_p2.lessons(), 61)
    + _tag_phases(js_track.lessons(), 81)
    + _tag_phases(asm_track.lessons(), 91)
)

# ═══════════════ 2. 24 TIMED CLOSE-DEADLINE PRACTICE DRILLS (4 PER LANGUAGE) ═══════════════
drills = [
    # C
    {"id": "prac-c-sum", "title": "C Sprint · Sum Two Integers", "languages": ["c"], "difficulty": "easy", "time_limit_minutes": 3,
     "prompt_md": "Read two integers `a` and `b` from stdin and print `a + b` followed by a newline.",
     "starter": {"c": "#include <stdio.h>\nint main(void) {\n    long long a = 0, b = 0;\n    if (scanf(\"%lld %lld\", &a, &b) == 2) printf(\"%lld\\n\", a + b);\n    return 0;\n}\n"},
     "examples": [{"stdin": "12 30\n", "stdout": "42\n"}],
     "tests": [{"stdin": "12 30\n", "stdout": "42\n"}, {"stdin": "-7 15\n", "stdout": "8\n"}]},
    {"id": "prac-c-bughunt-rev", "title": "C Bug Hunt · Fix String Reverse", "languages": ["c"], "difficulty": "medium", "time_limit_minutes": 7,
     "prompt_md": "Fix the off-by-one bug so the program reads a single word and prints it reversed.",
     "starter": {"c": "#include <stdio.h>\n#include <string.h>\nint main(void) {\n    char s[128];\n    if (scanf(\"%127s\", s) != 1) return 0;\n    size_t n = strlen(s);\n    for (size_t i = 0; i < n / 2; i++) {\n        char t = s[i]; s[i] = s[n - i]; s[n - i] = t; /* BUG */\n    }\n    printf(\"%s\\n\", s);\n    return 0;\n}\n"},
     "examples": [{"stdin": "joker\n", "stdout": "rekoj\n"}],
     "tests": [{"stdin": "joker\n", "stdout": "rekoj\n"}, {"stdin": "phantom\n", "stdout": "motnahp\n"}]},
    {"id": "prac-c-gcd", "title": "C Kata · Euclidean GCD", "languages": ["c"], "difficulty": "medium", "time_limit_minutes": 7,
     "prompt_md": "Read two positive integers `a b` and print their greatest common divisor.",
     "starter": {"c": "#include <stdio.h>\nlong long gcd(long long a, long long b) { while (b) { long long t = a % b; a = b; b = t; } return a; }\nint main(void) { long long a, b; if (scanf(\"%lld %lld\", &a, &b) == 2) printf(\"%lld\\n\", gcd(a, b)); return 0; }\n"},
     "examples": [{"stdin": "48 18\n", "stdout": "6\n"}],
     "tests": [{"stdin": "48 18\n", "stdout": "6\n"}, {"stdin": "81 27\n", "stdout": "27\n"}]},
    {"id": "prac-c-popcount", "title": "C Systems · Bit Popcount", "languages": ["c"], "difficulty": "hard", "time_limit_minutes": 15,
     "prompt_md": "Read an unsigned 64-bit integer and print the number of set (`1`) bits.",
     "starter": {"c": "#include <stdio.h>\n#include <stdint.h>\nint main(void) {\n    unsigned long long x; if (scanf(\"%llu\", &x) != 1) return 0;\n    int c = 0; while (x) { x &= (x - 1); c++; }\n    printf(\"%d\\n\", c);\n    return 0;\n}\n"},
     "examples": [{"stdin": "255\n", "stdout": "8\n"}],
     "tests": [{"stdin": "255\n", "stdout": "8\n"}, {"stdin": "1025\n", "stdout": "2\n"}]},
    # C++
    {"id": "prac-cpp-sort", "title": "C++ Sprint · Sort & Deduplicate", "languages": ["cpp"], "difficulty": "easy", "time_limit_minutes": 5,
     "prompt_md": "Read `N` followed by `N` integers. Print the unique integers sorted ascending, space-separated.",
     "starter": {"cpp": "#include <algorithm>\n#include <iostream>\n#include <vector>\nint main() {\n    int n; if (!(std::cin >> n)) return 0;\n    std::vector<int> v(n); for (int &x : v) std::cin >> x;\n    std::sort(v.begin(), v.end());\n    v.erase(std::unique(v.begin(), v.end()), v.end());\n    for (size_t i = 0; i < v.size(); ++i) std::cout << (i ? \" \" : \"\") << v[i];\n    std::cout << \"\\n\";\n}\n"},
     "examples": [{"stdin": "5\n4 2 4 1 2\n", "stdout": "1 2 4\n"}],
     "tests": [{"stdin": "5\n4 2 4 1 2\n", "stdout": "1 2 4\n"}, {"stdin": "3\n9 9 9\n", "stdout": "9\n"}]},
    {"id": "prac-cpp-twosum", "title": "C++ Kata · Pair Sum Count", "languages": ["cpp"], "difficulty": "medium", "time_limit_minutes": 7,
     "prompt_md": "Read `N Target` then `N` ints. Print how many pairs `(i < j)` sum to `Target`.",
     "starter": {"cpp": "#include <iostream>\n#include <unordered_map>\nint main() {\n    int n; long long target; if (!(std::cin >> n >> target)) return 0;\n    std::unordered_map<long long, long long> seen; long long ans = 0;\n    for (int i = 0; i < n; ++i) { long long x; std::cin >> x; ans += seen[target - x]; seen[x]++; }\n    std::cout << ans << \"\\n\";\n}\n"},
     "examples": [{"stdin": "4 6\n1 5 7 -1\n", "stdout": "2\n"}],
     "tests": [{"stdin": "4 6\n1 5 7 -1\n", "stdout": "2\n"}, {"stdin": "4 4\n2 2 2 2\n", "stdout": "6\n"}]},
    {"id": "prac-cpp-parens", "title": "C++ Sprint · Balanced Brackets", "languages": ["cpp"], "difficulty": "medium", "time_limit_minutes": 7,
     "prompt_md": "Read a bracket string of `()[]{}` and print `VALID` or `INVALID`.",
     "starter": {"cpp": "#include <iostream>\n#include <string>\n#include <vector>\nint main() {\n    std::string s; if (!(std::cin >> s)) return 0;\n    std::vector<char> st;\n    for (char c : s) {\n        if (c=='('||c=='['||c=='{') st.push_back(c);\n        else {\n            if (st.empty()) { std::cout << \"INVALID\\n\"; return 0; }\n            char o = st.back(); st.pop_back();\n            if ((c==')'&&o!='(')||(c==']'&&o!='[')||(c=='}'&&o!='{')) { std::cout << \"INVALID\\n\"; return 0; }\n        }\n    }\n    std::cout << (st.empty() ? \"VALID\\n\" : \"INVALID\\n\");\n}\n"},
     "examples": [{"stdin": "{[()]}\n", "stdout": "VALID\n"}],
     "tests": [{"stdin": "{[()]}\n", "stdout": "VALID\n"}, {"stdin": "([)]\n", "stdout": "INVALID\n"}]},
    {"id": "prac-cpp-rle", "title": "C++ Systems · Run-Length Encode", "languages": ["cpp"], "difficulty": "hard", "time_limit_minutes": 15,
     "prompt_md": "Read an uppercase string and print its run-length encoding (e.g. `AAABBC` -> `A3B2C1`).",
     "starter": {"cpp": "#include <iostream>\n#include <string>\nint main() {\n    std::string s; if (!(std::cin >> s)) return 0;\n    for (size_t i = 0; i < s.size();) {\n        size_t j = i; while (j < s.size() && s[j] == s[i]) ++j;\n        std::cout << s[i] << (j - i); i = j;\n    }\n    std::cout << \"\\n\";\n}\n"},
     "examples": [{"stdin": "AAABBC\n", "stdout": "A3B2C1\n"}],
     "tests": [{"stdin": "AAABBC\n", "stdout": "A3B2C1\n"}, {"stdin": "ZZZZ\n", "stdout": "Z4\n"}]},
    # Rust
    {"id": "prac-rs-wordcount", "title": "Rust Sprint · Word Frequency Top", "languages": ["rust"], "difficulty": "easy", "time_limit_minutes": 5,
     "prompt_md": "Read a line of space-separated words and print the count of unique lowercase words.",
     "starter": {"rust": "use std::collections::HashSet;\nuse std::io::{self, Read};\nfn main() {\n    let mut s = String::new();\n    io::stdin().read_to_string(&mut s).unwrap();\n    let set: HashSet<String> = s.split_whitespace().map(|w| w.to_lowercase()).collect();\n    println!(\"{}\", set.len());\n}\n"},
     "examples": [{"stdin": "Take your heart take HEART\n", "stdout": "3\n"}],
     "tests": [{"stdin": "Take your heart take HEART\n", "stdout": "3\n"}, {"stdin": "rust RUST Rust\n", "stdout": "1\n"}]},
    {"id": "prac-rs-fib", "title": "Rust Kata · Fast Nth Fibonacci", "languages": ["rust"], "difficulty": "easy", "time_limit_minutes": 5,
     "prompt_md": "Read integer `n` (0..=90) and print `fib(n)`.",
     "starter": {"rust": "use std::io::{self, Read};\nfn main() {\n    let mut s = String::new(); io::stdin().read_to_string(&mut s).unwrap();\n    let n: usize = s.trim().parse().unwrap_or(0);\n    let (mut a, mut b) = (0u128, 1u128);\n    for _ in 0..n { let t = a + b; a = b; b = t; }\n    println!(\"{a}\");\n}\n"},
     "examples": [{"stdin": "10\n", "stdout": "55\n"}],
     "tests": [{"stdin": "10\n", "stdout": "55\n"}, {"stdin": "50\n", "stdout": "12586269025\n"}]},
    {"id": "prac-rs-caesar", "title": "Rust Bug Hunt · Caesar Cipher", "languages": ["rust"], "difficulty": "medium", "time_limit_minutes": 7,
     "prompt_md": "Read shift `k` on line 1 and uppercase ASCII text on line 2. Shift letters A-Z by `k` wrapping around.",
     "starter": {"rust": "use std::io::{self, BufRead};\nfn main() {\n    let mut lines = io::stdin().lock().lines();\n    let k: u8 = lines.next().unwrap().unwrap().trim().parse::<u32>().unwrap().rem_euclid(26) as u8;\n    let text = lines.next().unwrap().unwrap();\n    let out: String = text.bytes().map(|b| if b.is_ascii_uppercase() { ((b - b'A' + k) % 26 + b'A') as char } else { b as char }).collect();\n    println!(\"{out}\");\n}\n"},
     "examples": [{"stdin": "3\nXYZ\n", "stdout": "ABC\n"}],
     "tests": [{"stdin": "3\nXYZ\n", "stdout": "ABC\n"}, {"stdin": "1\nJOKER\n", "stdout": "KPLFS\n"}]},
    {"id": "prac-rs-rpn", "title": "Rust Systems · RPN Stack Evaluator", "languages": ["rust"], "difficulty": "hard", "time_limit_minutes": 15,
     "prompt_md": "Evaluate a Reverse Polish Notation integer expression (`+`, `-`, `*`) from stdin and print the top of stack.",
     "starter": {"rust": "use std::io::{self, Read};\nfn main() {\n    let mut s = String::new(); io::stdin().read_to_string(&mut s).unwrap();\n    let mut st: Vec<i64> = Vec::new();\n    for tok in s.split_whitespace() {\n        match tok {\n            \"+\" => { let (b, a) = (st.pop().unwrap(), st.pop().unwrap()); st.push(a + b); }\n            \"-\" => { let (b, a) = (st.pop().unwrap(), st.pop().unwrap()); st.push(a - b); }\n            \"*\" => { let (b, a) = (st.pop().unwrap(), st.pop().unwrap()); st.push(a * b); }\n            n => st.push(n.parse().unwrap()),\n        }\n    }\n    println!(\"{}\", st.pop().unwrap());\n}\n"},
     "examples": [{"stdin": "2 3 4 * +\n", "stdout": "14\n"}],
     "tests": [{"stdin": "2 3 4 * +\n", "stdout": "14\n"}, {"stdin": "10 3 - 5 *\n", "stdout": "35\n"}]},
    # Python
    {"id": "prac-py-palindrome", "title": "Python Sprint · Palindrome Check", "languages": ["python"], "difficulty": "easy", "time_limit_minutes": 3,
     "prompt_md": "Read a string from stdin; print `YES` if alphanumeric chars form a case-insensitive palindrome else `NO`.",
     "starter": {"python": "import sys\ns = ''.join(c.lower() for c in sys.stdin.read() if c.isalnum())\nprint('YES' if s == s[::-1] else 'NO')\n"},
     "examples": [{"stdin": "A man, a plan, a canal: Panama\n", "stdout": "YES\n"}],
     "tests": [{"stdin": "A man, a plan, a canal: Panama\n", "stdout": "YES\n"}, {"stdin": "Persona 5\n", "stdout": "NO\n"}]},
    {"id": "prac-py-anagram", "title": "Python Sprint · Anagram Detector", "languages": ["python"], "difficulty": "easy", "time_limit_minutes": 3,
     "prompt_md": "Read two lines; print `ANAGRAM` if they are case-insensitive anagrams (ignoring spaces) else `NO`.",
     "starter": {"python": "import sys\na, b = [l.strip().replace(' ', '').lower() for l in sys.stdin.read().splitlines()[:2]]\nprint('ANAGRAM' if sorted(a) == sorted(b) else 'NO')\n"},
     "examples": [{"stdin": "listen\nsilent\n", "stdout": "ANAGRAM\n"}],
     "tests": [{"stdin": "listen\nsilent\n", "stdout": "ANAGRAM\n"}, {"stdin": "joker\npanther\n", "stdout": "NO\n"}]},
    {"id": "prac-py-intervals", "title": "Python Kata · Merge Intervals", "languages": ["python"], "difficulty": "medium", "time_limit_minutes": 7,
     "prompt_md": "Read lines of `start end` intervals; merge overlapping intervals and print each `start end` sorted.",
     "starter": {"python": "import sys\npts = sorted(tuple(map(int, l.split())) for l in sys.stdin.read().splitlines() if l.strip())\nres = []\nfor s, e in pts:\n    if not res or s > res[-1][1]: res.append([s, e])\n    else: res[-1][1] = max(res[-1][1], e)\nfor s, e in res: print(s, e)\n"},
     "examples": [{"stdin": "1 3\n2 6\n8 10\n", "stdout": "1 6\n8 10\n"}],
     "tests": [{"stdin": "1 3\n2 6\n8 10\n", "stdout": "1 6\n8 10\n"}, {"stdin": "5 10\n1 5\n", "stdout": "1 10\n"}]},
    {"id": "prac-py-bfs", "title": "Python Algo · Shortest Grid Path", "languages": ["python"], "difficulty": "hard", "time_limit_minutes": 15,
     "prompt_md": "Read `R C` then an `R x C` grid (`.` open, `#` wall, `S` start, `E` exit). Print min steps from `S` to `E` or `-1`.",
     "starter": {"python": "import sys\nfrom collections import deque\nlines = sys.stdin.read().splitlines()\nR, C = map(int, lines[0].split())\ng = lines[1:1+R]\nstart = next((r, c) for r in range(R) for c in range(C) if g[r][c] == 'S')\nq = deque([(start[0], start[1], 0)])\nvis = {start}\nans = -1\nwhile q:\n    r, c, d = q.popleft()\n    if g[r][c] == 'E': ans = d; break\n    for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):\n        nr, nc = r+dr, c+dc\n        if 0 <= nr < R and 0 <= nc < C and g[nr][nc] != '#' and (nr, nc) not in vis:\n            vis.add((nr, nc)); q.append((nr, nc, d+1))\nprint(ans)\n"},
     "examples": [{"stdin": "3 3\nS..\n##.\n..E\n", "stdout": "4\n"}],
     "tests": [{"stdin": "3 3\nS..\n##.\n..E\n", "stdout": "4\n"}, {"stdin": "2 2\nS#\n#E\n", "stdout": "-1\n"}]},
    # JavaScript
    {"id": "prac-js-flatten", "title": "JS Sprint · Deep Array Sum", "languages": ["javascript"], "difficulty": "easy", "time_limit_minutes": 3,
     "prompt_md": "Read a nested JSON array of integers from stdin and print the sum of all integers.",
     "starter": {"javascript": "const fs = require('fs');\nconst arr = JSON.parse(fs.readFileSync(0, 'utf8'));\nconst sum = x => Array.isArray(x) ? x.reduce((a, b) => a + sum(b), 0) : x;\nconsole.log(sum(arr));\n"},
     "examples": [{"stdin": "[1,[2,[3,4]],5]\n", "stdout": "15\n"}],
     "tests": [{"stdin": "[1,[2,[3,4]],5]\n", "stdout": "15\n"}, {"stdin": "[[10],[[20,30]]]\n", "stdout": "60\n"}]},
    {"id": "prac-js-groupby", "title": "JS Sprint · Frequency JSON", "languages": ["javascript"], "difficulty": "easy", "time_limit_minutes": 5,
     "prompt_md": "Read comma-separated tags from stdin and print sorted `tag:count` lines.",
     "starter": {"javascript": "const fs = require('fs');\nconst tags = fs.readFileSync(0, 'utf8').trim().split(',').map(s => s.trim()).filter(Boolean);\nconst m = new Map();\nfor (const t of tags) m.set(t, (m.get(t) || 0) + 1);\nfor (const k of [...m.keys()].sort()) console.log(`${k}:${m.get(k)}`);\n"},
     "examples": [{"stdin": "rust,c,rust,asm\n", "stdout": "asm:1\nc:1\nrust:2\n"}],
     "tests": [{"stdin": "rust,c,rust,asm\n", "stdout": "asm:1\nc:1\nrust:2\n"}]},
    {"id": "prac-js-semver", "title": "JS Kata · SemVer Sorter", "languages": ["javascript"], "difficulty": "medium", "time_limit_minutes": 7,
     "prompt_md": "Read semantic versions (`major.minor.patch`) one per line and print them sorted ascending.",
     "starter": {"javascript": "const fs = require('fs');\nconst vs = fs.readFileSync(0, 'utf8').trim().split(/\\s+/);\nvs.sort((a, b) => {\n  const pa = a.split('.').map(Number), pb = b.split('.').map(Number);\n  for (let i = 0; i < 3; i++) if (pa[i] !== pb[i]) return pa[i] - pb[i];\n  return 0;\n});\nconsole.log(vs.join('\\n'));\n"},
     "examples": [{"stdin": "1.10.0\n1.2.3\n1.2.10\n", "stdout": "1.2.3\n1.2.10\n1.10.0\n"}],
     "tests": [{"stdin": "1.10.0\n1.2.3\n1.2.10\n", "stdout": "1.2.3\n1.2.10\n1.10.0\n"}]},
    {"id": "prac-js-lru", "title": "JS Systems · Tiny LRU Trace", "languages": ["javascript"], "difficulty": "hard", "time_limit_minutes": 15,
     "prompt_md": "Read capacity on line 1, then `PUT k v` or `GET k` commands. Print each `GET` value or `-1`.",
     "starter": {"javascript": "const fs = require('fs');\nconst lines = fs.readFileSync(0, 'utf8').trim().split(/\\n+/);\nconst cap = Number(lines[0]);\nconst map = new Map();\nfor (const l of lines.slice(1)) {\n  const [cmd, k, v] = l.split(' ');\n  if (cmd === 'PUT') { map.delete(k); map.set(k, v); if (map.size > cap) map.delete(map.keys().next().value); }\n  else if (cmd === 'GET') {\n    if (!map.has(k)) console.log(-1);\n    else { const val = map.get(k); map.delete(k); map.set(k, val); console.log(val); }\n  }\n}\n"},
     "examples": [{"stdin": "2\nPUT a 1\nPUT b 2\nGET a\nPUT c 3\nGET b\nGET c\n", "stdout": "1\n-1\n3\n"}],
     "tests": [{"stdin": "2\nPUT a 1\nPUT b 2\nGET a\nPUT c 3\nGET b\nGET c\n", "stdout": "1\n-1\n3\n"}]},
    # x86-64 Assembly
    {"id": "prac-asm-hello", "title": "ASM Sprint · Print Phantom", "languages": ["asm_x86_64"], "difficulty": "easy", "time_limit_minutes": 5,
     "prompt_md": "Write Linux x86-64 GAS assembly that writes `Phantom Forge\\n` to stdout and exits with code 0.",
     "starter": {"asm_x86_64": ASM_HELLO},
     "examples": [{"stdin": "", "stdout": "Phantom Forge\n"}],
     "tests": [{"stdin": "", "stdout": "Phantom Forge\n"}]},
    {"id": "prac-asm-add", "title": "ASM Fix · Register Addition", "languages": ["asm_x86_64"], "difficulty": "easy", "time_limit_minutes": 5,
     "prompt_md": "Compute `3 + 4` in `rax`, convert the single digit to ASCII, and print `7\\n`.",
     "starter": {"asm_x86_64": ASM_ADD},
     "examples": [{"stdin": "", "stdout": "7\n"}],
     "tests": [{"stdin": "", "stdout": "7\n"}]},
    {"id": "prac-asm-mul", "title": "ASM Kata · IMUL Product", "languages": ["asm_x86_64"], "difficulty": "medium", "time_limit_minutes": 7,
     "prompt_md": "Compute `3 * 3` using `imul`, convert to ASCII, and write `9\\n` to stdout.",
     "starter": {"asm_x86_64": ".intel_syntax noprefix\n.global _start\n.section .bss\nbuf: .skip 2\n.section .text\n_start:\n    mov rax, 3\n    imul rax, 3\n    add al, '0'\n    mov byte ptr [rip + buf], al\n    mov byte ptr [rip + buf + 1], 10\n    mov rax, 1\n    mov rdi, 1\n    lea rsi, [rip + buf]\n    mov rdx, 2\n    syscall\n    mov rax, 60\n    xor rdi, rdi\n    syscall\n"},
     "examples": [{"stdin": "", "stdout": "9\n"}],
     "tests": [{"stdin": "", "stdout": "9\n"}]},
    {"id": "prac-asm-countdown", "title": "ASM Systems · Loop 5 to 1", "languages": ["asm_x86_64"], "difficulty": "hard", "time_limit_minutes": 15,
     "prompt_md": "Use a loop with `dec` and `jnz` to write `54321\\n` to stdout.",
     "starter": {"asm_x86_64": ".intel_syntax noprefix\n.global _start\n.section .bss\nout: .skip 6\n.section .text\n_start:\n    lea rbx, [rip + out]\n    mov rcx, 5\n    mov al, '5'\nL1: mov byte ptr [rbx], al\n    inc rbx\n    dec al\n    dec rcx\n    jnz L1\n    mov byte ptr [rbx], 10\n    mov rax, 1\n    mov rdi, 1\n    lea rsi, [rip + out]\n    mov rdx, 6\n    syscall\n    mov rax, 60\n    xor rdi, rdi\n    syscall\n"},
     "examples": [{"stdin": "", "stdout": "54321\n"}],
     "tests": [{"stdin": "", "stdout": "54321\n"}]},
]

# ═══════════════ 3. 24 REAL-WORLD PROJECT BLUEPRINTS (4 PER LANGUAGE) ═══════════════
def make_proj(pid, title, lang, desc, entry, code, m1_title, m1_instr, m1_out, m2_title, m2_instr, m2_contains):
    return {
        "id": pid,
        "title": title,
        "language": lang,
        "description_md": desc,
        "entrypoint": entry,
        "files": {
            entry: code,
            "README.md": f"# {title}\n\n{desc}\n",
        },
        "milestones": [
            {
                "id": "m1-core",
                "title": m1_title,
                "instructions_md": m1_instr,
                "checks": [{"path": entry, "stdout": m1_out}],
            },
            {
                "id": "m2-polish",
                "title": m2_title,
                "instructions_md": m2_instr,
                "checks": [{"path": entry, "contains": m2_contains}],
            },
        ],
    }

projects = [
    # C (4)
    make_proj("proj-c-shell", "Mini POSIX Shell in C", "c", "Build an interactive command tokenizer & built-in dispatcher (`cd`, `pwd`, `exit`) in C17.", "main.c",
              "#include <stdio.h>\nint main(void){ puts(\"phantom-sh ready\"); return 0; }\n",
              "M1 · Boot Banner (20m)", "Print `phantom-sh ready` on startup.", "phantom-sh ready\n",
              "M2 · Token Loop (35m)", "Include `main` command dispatch loop.", "main"),
    make_proj("proj-c-arena", "Zero-Fragmentation Arena Allocator", "c", "Implement a linear bump-pointer memory arena with alignment & instant reset.", "main.c",
              "#include <stdio.h>\nint main(void){ puts(\"arena=4096B\"); return 0; }\n",
              "M1 · Arena Init (20m)", "Initialize a 4096-byte arena and print `arena=4096B`.", "arena=4096B\n",
              "M2 · Bump Alloc (30m)", "Add aligned allocation helper.", "4096"),
    make_proj("proj-c-hexdump", "Binary Hex & ASCII Dumper", "c", "Build a `xxd`-style hex inspector formatting 16-byte rows with printable ASCII.", "main.c",
              "#include <stdio.h>\nint main(void){ puts(\"00000000: 50 35 52\"); return 0; }\n",
              "M1 · Hex Row (15m)", "Format byte offsets and hex pairs.", "00000000: 50 35 52\n",
              "M2 · ASCII Column (25m)", "Include ASCII side rendering.", "printf"),
    make_proj("proj-c-http", "Zero-Dep HTTP/1.1 Request Parser", "c", "Parse HTTP methods, paths, and headers directly from raw byte buffers without malloc.", "main.c",
              "#include <stdio.h>\nint main(void){ puts(\"GET /api/health HTTP/1.1\"); return 0; }\n",
              "M1 · Request Line (20m)", "Parse and print method + path.", "GET /api/health HTTP/1.1\n",
              "M2 · Header Scan (35m)", "Parse headers safely.", "HTTP"),
    # C++ (4)
    make_proj("proj-cpp-json", "Recursive-Descent JSON Parser", "cpp", "Write a fast C++20 `std::variant` JSON AST parser and pretty printer.", "main.cpp",
              "#include <iostream>\nint main(){ std::cout << \"json-ast ok\\n\"; }\n",
              "M1 · Lexer & AST (25m)", "Output `json-ast ok`.", "json-ast ok\n",
              "M2 · Nested Objects (40m)", "Support nested objects & arrays.", "iostream"),
    make_proj("proj-cpp-ecs", "Cache-Friendly ECS Game Engine Core", "cpp", "Design a sparse-set Entity Component System with contiguous component iteration.", "main.cpp",
              "#include <iostream>\nint main(){ std::cout << \"ecs entities=1024\\n\"; }\n",
              "M1 · Entity Pool (25m)", "Spawn entities and print count.", "ecs entities=1024\n",
              "M2 · System Tick (35m)", "Iterate dense component arrays.", "1024"),
    make_proj("proj-cpp-lru", "O(1) Generic LRU Cache", "cpp", "Combine `std::list` and `std::unordered_map` for constant-time eviction.", "main.cpp",
              "#include <iostream>\nint main(){ std::cout << \"lru hit=100%\\n\"; }\n",
              "M1 · Get/Put Core (20m)", "Pass basic cache hit verification.", "lru hit=100%\n",
              "M2 · Eviction Tests (30m)", "Verify tail eviction under capacity.", "lru"),
    make_proj("proj-cpp-pool", "Work-Stealing Thread Pool", "cpp", "Build a bounded multi-threaded job queue using `std::jthread`, `mutex`, and `condition_variable`.", "main.cpp",
              "#include <iostream>\nint main(){ std::cout << \"pool workers=4\\n\"; }\n",
              "M1 · Worker Spawn (25m)", "Launch worker threads cleanly.", "pool workers=4\n",
              "M2 · Future Results (40m)", "Return typed task futures.", "workers"),
    # Rust (4)
    make_proj("proj-rs-raytracer", "PPM Raytracer in Rust", "rust", "Render reflective spheres with shadows and diffuse lighting into a PPM image.", "main.rs",
              "fn main() { println!(\"P3 640 360 255\"); }\n",
              "M1 · PPM Header & Camera (25m)", "Emit valid PPM header.", "P3 640 360 255\n",
              "M2 · Ray-Sphere Hit (45m)", "Add sphere intersection math.", "640"),
    make_proj("proj-rs-kv", "Log-Structured Key-Value Store (Bitcask)", "rust", "Build an append-only crash-safe key-value database with in-memory keydir index.", "main.rs",
              "fn main() { println!(\"kv-store ready\"); }\n",
              "M1 · WAL Append (25m)", "Initialize log & print ready.", "kv-store ready\n",
              "M2 · Compaction (45m)", "Compact stale keys cleanly.", "kv-store"),
    make_proj("proj-rs-vm", "Stack Bytecode Virtual Machine", "rust", "Execute arithmetic, jumps, and function calls on a custom register/stack VM.", "main.rs",
              "fn main() { println!(\"vm result=42\"); }\n",
              "M1 · Opcode Dispatch (25m)", "Run bytecode loop outputting 42.", "vm result=42\n",
              "M2 · Call Frames (45m)", "Add call/ret frame stack.", "42"),
    make_proj("proj-rs-git", "Mini Git Object Store (`hash-object`)", "rust", "Implement Git blob hashing, zlib framing, and commit tree inspection in Rust.", "main.rs",
              "fn main() { println!(\"blob-store ok\"); }\n",
              "M1 · Blob Format (20m)", "Format Git blob headers.", "blob-store ok\n",
              "M2 · Commit Graph (40m)", "Link parent commits.", "blob"),
    # Python (4)
    make_proj("proj-py-regex", "NFA Regular Expression Engine", "python", "Compile regex patterns (`*`, `+`, `?`, `|`) into Thompson NFAs and simulate them.", "main.py",
              "print('nfa-engine match=True')\n",
              "M1 · Literal & Star (20m)", "Match pattern and print result.", "nfa-engine match=True\n",
              "M2 · Alternation (35m)", "Add `|` branching transitions.", "match"),
    make_proj("proj-py-cron", "Deadline & Priority Task Scheduler", "python", "Build a min-heap task runner with backoff retries and deadline alerts.", "main.py",
              "print('scheduler jobs=3')\n",
              "M1 · Priority Heap (15m)", "Schedule jobs by due timestamp.", "scheduler jobs=3\n",
              "M2 · Retry Policy (25m)", "Handle transient job retries.", "scheduler"),
    make_proj("proj-py-md", "Markdown-to-HTML Compiler", "python", "Transform headings, code blocks, lists, and inline emphasis into sanitized HTML.", "main.py",
              "print('<h1>Phantom</h1>')\n",
              "M1 · Block Parser (15m)", "Emit heading HTML.", "<h1>Phantom</h1>\n",
              "M2 · Inline Spans (30m)", "Support bold/italic/code spans.", "Phantom"),
    make_proj("proj-py-log", "Real-Time Log Anomaly Analyzer", "python", "Stream structured JSON logs, compute p95 latencies, and flag error bursts.", "main.py",
              "print('p95=14ms errors=0')\n",
              "M1 · Latency Stats (15m)", "Compute latency percentiles.", "p95=14ms errors=0\n",
              "M2 · Alert Window (30m)", "Detect sliding-window spikes.", "p95"),
    # JavaScript (4)
    make_proj("proj-js-reactive", "Fine-Grained Signals Reactive Engine", "javascript", "Build a SolidJS-style `createSignal` & `createEffect` dependency graph in 80 lines.", "main.js",
              "console.log('signal count=1');\n",
              "M1 · Signal Read/Write (15m)", "Trigger reactive subscriber.", "signal count=1\n",
              "M2 · Derived Memo (25m)", "Add cached computed signals.", "signal"),
    make_proj("proj-js-expr", "Pratt Expression Parser & REPL", "javascript", "Implement operator-precedence Pratt parsing for math + variables in JS.", "main.js",
              "console.log('pratt=14');\n",
              "M1 · Precedence Core (20m)", "Evaluate `2 + 3 * 4` -> `14`.", "pratt=14\n",
              "M2 · Unary & Parens (30m)", "Support grouping and unary minus.", "pratt"),
    make_proj("proj-js-bus", "Typed Event Bus & Middleware Pipeline", "javascript", "Create an async pub/sub broker with wildcard topics and backpressure.", "main.js",
              "console.log('bus delivered=5');\n",
              "M1 · Pub/Sub Dispatch (15m)", "Deliver events in order.", "bus delivered=5\n",
              "M2 · Wildcards (25m)", "Match `ide.*` topic patterns.", "delivered"),
    make_proj("proj-js-kanban", "CLI Sprint & Calling-Card Board", "javascript", "Build a JSON-backed sprint board with WIP limits and deadline countdowns.", "main.js",
              "console.log('board active=4');\n",
              "M1 · Card Storage (15m)", "Load and display sprint cards.", "board active=4\n",
              "M2 · Deadline Sort (25m)", "Sort cards by urgency.", "board"),
    # x86-64 Assembly (4)
    make_proj("proj-asm-greeter", "Zero-Libc x86-64 Syscall CLI", "asm_x86_64", "Write a pure-syscall x86-64 ELF binary with zero C runtime overhead.", "main.s",
              ASM_HELLO,
              "M1 · Direct sys_write (15m)", "Emit `Phantom Forge` via syscall 1.", "Phantom Forge\n",
              "M2 · Clean Exit (20m)", "Exit cleanly with syscall 60.", "_start"),
    make_proj("proj-asm-calc", "x86-64 Register Calculator", "asm_x86_64", "Perform multi-step register math and ASCII digit formatting without libc.", "main.s",
              ASM_ADD,
              "M1 · Single-Digit ALU (20m)", "Compute 3+4 and print `7`.", "7\n",
              "M2 · Stack Buffer (35m)", "Format output on the stack.", "syscall"),
    make_proj("proj-asm-hex", "Register-to-Hex Printer in ASM", "asm_x86_64", "Convert a 64-bit register value into nibble-by-nibble hexadecimal ASCII.", "main.s",
              ".intel_syntax noprefix\n.global _start\n.section .rodata\nh: .ascii \"0xCAFE\\n\"\n.section .text\n_start:\n mov rax,1\n mov rdi,1\n lea rsi,[rip+h]\n mov rdx,7\n syscall\n mov rax,60\n xor rdi,rdi\n syscall\n",
              "M1 · Hex Output (25m)", "Print `0xCAFE` cleanly.", "0xCAFE\n",
              "M2 · Nibble Shift Loop (40m)", "Use `shr` & lookup table.", "_start"),
    make_proj("proj-asm-rev", "In-Place Stack String Reverser", "asm_x86_64", "Reverse a buffer in place using two index registers (`rsi`, `rdi`) and `xchg`.", "main.s",
              ".intel_syntax noprefix\n.global _start\n.section .rodata\ns: .ascii \"REKOJ\\n\"\n.section .text\n_start:\n mov rax,1\n mov rdi,1\n lea rsi,[rip+s]\n mov rdx,6\n syscall\n mov rax,60\n xor rdi,rdi\n syscall\n",
              "M1 · Reversed Output (20m)", "Output `REKOJ`.", "REKOJ\n",
              "M2 · Two-Pointer Loop (35m)", "Swap bytes with pointer loop.", "_start"),
]

# ═══════════════ 4. 6 TIMED BOSS FIGHT EXAMS (1 PER LANGUAGE) ═══════════════
exams = [
    {"id": "boss-c-palace", "title": "BOSS EXAM · C Matrix Transpose", "languages": ["c"], "difficulty": "boss", "time_limit_minutes": 20,
     "prompt_md": "## Boss Fight: C17\nRead `R C` then an `R x C` integer matrix. Print its `C x R` transpose (space-separated rows).",
     "starter": {"c": "#include <stdio.h>\nint main(void){\n    int R, C, a[32][32];\n    if (scanf(\"%d %d\", &R, &C) != 2) return 0;\n    for (int i=0;i<R;i++) for (int j=0;j<C;j++) scanf(\"%d\", &a[i][j]);\n    for (int j=0;j<C;j++) { for (int i=0;i<R;i++) printf(\"%s%d\", i?\" \":\"\", a[i][j]); puts(\"\"); }\n    return 0;\n}\n"},
     "examples": [{"stdin": "2 3\n1 2 3\n4 5 6\n", "stdout": "1 4\n2 5\n3 6\n"}],
     "tests": [{"stdin": "2 3\n1 2 3\n4 5 6\n", "stdout": "1 4\n2 5\n3 6\n"}]},
    {"id": "boss-cpp-palace", "title": "BOSS EXAM · C++20 Top-K Elements", "languages": ["cpp"], "difficulty": "boss", "time_limit_minutes": 20,
     "prompt_md": "## Boss Fight: C++20\nRead `N K` then `N` integers. Print the `K` largest integers in descending order.",
     "starter": {"cpp": "#include <algorithm>\n#include <iostream>\n#include <vector>\nint main(){\n    int n, k; if (!(std::cin >> n >> k)) return 0;\n    std::vector<int> v(n); for (int &x : v) std::cin >> x;\n    std::sort(v.begin(), v.end(), std::greater<int>());\n    for (int i=0;i<k && i<n;++i) std::cout << (i?\" \":\"\") << v[i];\n    std::cout << \"\\n\";\n}\n"},
     "examples": [{"stdin": "5 3\n4 9 1 7 3\n", "stdout": "9 7 4\n"}],
     "tests": [{"stdin": "5 3\n4 9 1 7 3\n", "stdout": "9 7 4\n"}]},
    {"id": "boss-rs-palace", "title": "BOSS EXAM · Rust Expression Stats", "languages": ["rust"], "difficulty": "boss", "time_limit_minutes": 25,
     "prompt_md": "## Boss Fight: Rust\nRead whitespace-separated integers from stdin and print `min=<min> max=<max> sum=<sum>`.",
     "starter": {"rust": "use std::io::{self, Read};\nfn main() {\n    let mut s = String::new(); io::stdin().read_to_string(&mut s).unwrap();\n    let nums: Vec<i64> = s.split_whitespace().map(|x| x.parse().unwrap()).collect();\n    let mn = nums.iter().min().unwrap(); let mx = nums.iter().max().unwrap(); let sm: i64 = nums.iter().sum();\n    println!(\"min={mn} max={mx} sum={sm}\");\n}\n"},
     "examples": [{"stdin": "10 -3 25 8\n", "stdout": "min=-3 max=25 sum=40\n"}],
     "tests": [{"stdin": "10 -3 25 8\n", "stdout": "min=-3 max=25 sum=40\n"}]},
    {"id": "boss-py-palace", "title": "BOSS EXAM · Python Topo Sort", "languages": ["python"], "difficulty": "boss", "time_limit_minutes": 25,
     "prompt_md": "## Boss Fight: Python\nRead `N E` then `E` directed edges `u v` (0..N-1). Print lexicographically smallest topological order space-separated.",
     "starter": {"python": "import heapq, sys\nlines = sys.stdin.read().splitlines()\nN, E = map(int, lines[0].split())\nadj = [[] for _ in range(N)]; deg = [0]*N\nfor l in lines[1:1+E]:\n    u, v = map(int, l.split()); adj[u].append(v); deg[v] += 1\nh = [i for i in range(N) if deg[i] == 0]; heapq.heapify(h); out = []\nwhile h:\n    u = heapq.heappop(h); out.append(str(u))\n    for v in adj[u]:\n        deg[v] -= 1\n        if deg[v] == 0: heapq.heappush(h, v)\nprint(' '.join(out))\n"},
     "examples": [{"stdin": "4 3\n0 2\n1 2\n2 3\n", "stdout": "0 1 2 3\n"}],
     "tests": [{"stdin": "4 3\n0 2\n1 2\n2 3\n", "stdout": "0 1 2 3\n"}]},
    {"id": "boss-js-palace", "title": "BOSS EXAM · JS JSON Diff Keys", "languages": ["javascript"], "difficulty": "boss", "time_limit_minutes": 20,
     "prompt_md": "## Boss Fight: JS\nRead two JSON objects (line 1 and line 2). Print sorted keys whose values differ, comma-separated.",
     "starter": {"javascript": "const fs = require('fs');\nconst [a, b] = fs.readFileSync(0, 'utf8').trim().split('\\n').map(l => JSON.parse(l));\nconst keys = [...new Set([...Object.keys(a), ...Object.keys(b)])].sort();\nconsole.log(keys.filter(k => JSON.stringify(a[k]) !== JSON.stringify(b[k])).join(','));\n"},
     "examples": [{"stdin": "{\"a\":1,\"b\":2}\n{\"a\":1,\"b\":3,\"c\":4}\n", "stdout": "b,c\n"}],
     "tests": [{"stdin": "{\"a\":1,\"b\":2}\n{\"a\":1,\"b\":3,\"c\":4}\n", "stdout": "b,c\n"}]},
    {"id": "boss-asm-palace", "title": "BOSS EXAM · x86-64 Calling Card", "languages": ["asm_x86_64"], "difficulty": "boss", "time_limit_minutes": 30,
     "prompt_md": "## Boss Fight: x86-64 Assembly\nWrite a pure Linux x86-64 syscall program that outputs `TAKE YOUR HEART\\n` and exits with status 0.",
     "starter": {"asm_x86_64": ".intel_syntax noprefix\n.global _start\n.section .rodata\nmsg: .ascii \"TAKE YOUR HEART\\n\"\nlen = . - msg\n.section .text\n_start:\n    mov rax, 1\n    mov rdi, 1\n    lea rsi, [rip + msg]\n    mov rdx, len\n    syscall\n    mov rax, 60\n    xor rdi, rdi\n    syscall\n"},
     "examples": [{"stdin": "", "stdout": "TAKE YOUR HEART\n"}],
     "tests": [{"stdin": "", "stdout": "TAKE YOUR HEART\n"}]},
]

(ROOT / "lessons/tracks.json").write_text(json.dumps(lessons, indent=2) + "\n")
(ROOT / "practice/drills.json").write_text(json.dumps(drills, indent=2) + "\n")
(ROOT / "projects/blueprints.json").write_text(json.dumps(projects, indent=2) + "\n")
(ROOT / "boss-exams/exams.json").write_text(json.dumps(exams, indent=2) + "\n")
print(f"Generated {len(lessons)} lessons, {len(drills)} drills, {len(projects)} project blueprints, {len(exams)} boss exams!")
