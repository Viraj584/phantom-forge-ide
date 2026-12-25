#!/usr/bin/env python3
"""Extracts high-signal Golden Rules & Idioms directly from the user's 13 uploaded
books in ~/.local/state/phantom-forge/library.sqlite3 into content/golden_rules.json.

Every rule links directly back to the exact [Book Title · p. N] page in the Book Reader!
"""
import json
import os
import re
import sqlite3
from pathlib import Path

STATE_DIR = Path(os.environ.get("PHANTOM_STATE_DIR", Path.home() / ".local" / "state" / "phantom-forge"))
DB_PATH = STATE_DIR / "library.sqlite3"
OUT_PATH = Path("/home/chivda/projects/phantom-ide/content/golden_rules.json")


def clean_line(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def extract_items(conn, title: str, folder: str, lang: str, max_items: int = 35):
    rows = conn.execute(
        "SELECT page, content FROM page_store WHERE title=? AND page > 18 ORDER BY page",
        (title,),
    ).fetchall()
    out = []
    seen_nums = set()
    for page, content in rows:
        # Match actual item headings (not TOC lines with dots)
        if content.count("....") >= 2:
            continue
        for m in re.finditer(r"(?:^|\n)(Item\s+(\d+):\s+([^\n]{10,110}))", content):
            num = int(m.group(2))
            if num in seen_nums:
                continue
            heading = clean_line(m.group(1))
            if "...." in heading or heading.endswith(","):
                continue
            # Grab the following substantive paragraph as the concise takeaway
            after = content[m.end() : m.end() + 700]
            paras = [clean_line(p) for p in after.split("\n\n") if len(clean_line(p)) >= 45]
            summary = paras[0][:280] if paras else clean_line(after)[:240]
            if len(summary) < 35:
                continue
            seen_nums.add(num)
            out.append(
                {
                    "id": f"rule-{lang}-item-{num:03d}",
                    "language": lang,
                    "book": title,
                    "folder": folder,
                    "page": int(page),
                    "rule": heading,
                    "takeaway": summary + ("…" if len(summary) >= 278 else ""),
                }
            )
            if len(out) >= max_items:
                return out
    return out


def extract_fts_rules(conn, queries: list[tuple[str, str, str, str, str]]):
    """For books without numbered 'Item N:' headers, pull high-signal curated topic pages
    directly from the user's actual PDF copies using FTS5 BM25."""
    out = []
    for idx, (lang, folder, title, topic_label, fts_q) in enumerate(queries, 1):
        safe_q = " OR ".join(f'"{w}"' for w in re.findall(r"[A-Za-z0-9_]+", fts_q))
        rows = conn.execute(
            """SELECT page, content FROM book_pages
               WHERE title=? AND book_pages MATCH ?
               ORDER BY bm25(book_pages) LIMIT 12""",
            (title, safe_q),
        ).fetchall()
        for page, content in rows:
            if int(page) < 16 or content.count("....") >= 2:
                continue
            paras = [
                clean_line(p)
                for p in content.split("\n\n")
                if 80 <= len(clean_line(p)) <= 520 and not clean_line(p).startswith(("Figure ", "Table ", "Listing "))
            ]
            takeaway = paras[0][:280] if paras else clean_line(content)[:260]
            out.append(
                {
                    "id": f"rule-{lang}-cur-{idx:02d}",
                    "language": lang,
                    "book": title,
                    "folder": folder,
                    "page": int(page),
                    "rule": topic_label,
                    "takeaway": takeaway + ("…" if len(takeaway) >= 278 else ""),
                }
            )
            break
    return out


def main():
    if not DB_PATH.exists():
        raise SystemExit(f"Missing {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    rules = []

    # 1. Effective Python (3e) — 30 real Items extracted directly from the PDF
    rules.extend(extract_items(conn, "Effective Python (3e)", "python", "python", max_items=30))

    # 2. Effective Modern C++ — 30 real Items extracted directly from the PDF
    rules.extend(extract_items(conn, "Effective Modern C++", "cpp", "cpp", max_items=30))

    # 3. High-signal Rust, C17, Python Fluent & Systems rules linked to exact PDF pages
    curated_queries = [
        # Rust (Rust for Rustaceans + Rust Atomics & Locks + Programming Rust)
        ("rust", "rust", "Rust for Rustaceans", "Memory Layout: Alignment, Padding & repr(C)", "alignment padding repr"),
        ("rust", "rust", "Rust for Rustaceans", "Interior Mutability: Cell vs RefCell vs Mutex", "interior mutability RefCell Cell"),
        ("rust", "rust", "Rust for Rustaceans", "Lifetimes, Variance & Subtyping Rules", "variance covariant contravariant lifetime"),
        ("rust", "rust", "Rust for Rustaceans", "Trait Coherence & the Orphan Rule", "orphan rule coherence trait"),
        ("rust", "rust", "Rust for Rustaceans", "Static Dispatch (impl Trait) vs Trait Objects (dyn)", "monomorphization trait object vtable"),
        ("rust", "rust", "Rust for Rustaceans", "Zero-Cost Abstractions & Borrow Checker Desugaring", "borrow checker exclusive reference"),
        ("rust", "rust", "Rust for Rustaceans", "Error Handling: Enum Errors vs Erased Box<dyn Error>", "error enum opaque erased"),
        ("rust", "rust", "Rust for Rustaceans", "Pin<P> & Self-Referential Async Futures", "Pin Unpin self-referential future"),
        ("rust", "rust", "Rust for Rustaceans", "Writing Sound Unsafe Code & Safety Invariants", "unsafe soundness invariant safety"),
        ("rust", "rust", "Rust Atomics & Locks", "Memory Ordering: Relaxed vs Acquire-Release", "Acquire Release Relaxed ordering"),
        ("rust", "rust", "Rust Atomics & Locks", "Compare-and-Exchange (CAS) vs compare_exchange_weak", "compare_exchange compare_exchange_weak"),
        ("rust", "rust", "Rust Atomics & Locks", "Scoped Threads: Borrowing Stack Data Safely", "thread scope borrow stack"),
        ("rust", "rust", "Rust Atomics & Locks", "Send & Sync Auto-Traits Explained", "Send Sync thread safety"),
        ("rust", "rust", "Rust Atomics & Locks", "Building a Spin Lock Without Data Races", "spin lock atomic swap"),
        ("rust", "rust", "Programming Rust (2e)", "Ownership Moves vs Copy Types on the Stack", "Copy trait move ownership"),
        ("rust", "rust", "Programming Rust (2e)", "Closures: Fn, FnMut, and FnOnce Captures", "FnOnce FnMut closure capture"),
        ("rust", "rust", "Programming Rust (2e)", "Iterator Adapters & Zero-Allocation Pipelines", "iterator adapter lazy fold"),
        ("rust", "rust", "Programming Rust (2e)", "Smart Pointers: Box, Rc, Arc, and Cow", "Cow Rc Arc reference count"),
        # C17 (C: A Modern Approach + Modern C + Deep C Secrets)
        ("c", "c", "C: A Modern Approach (King 2e)", "Pointer Arithmetic & Array Decay Rules", "array decay pointer arithmetic"),
        ("c", "c", "C: A Modern Approach (King 2e)", "Undefined Behavior & Sequence Points", "undefined behavior sequence point"),
        ("c", "c", "C: A Modern Approach (King 2e)", "const Pointers: Read Right-to-Left", "const pointer modifies"),
        ("c", "c", "C: A Modern Approach (King 2e)", "malloc, calloc, realloc & Preventing Memory Leaks", "realloc malloc free null"),
        ("c", "c", "C: A Modern Approach (King 2e)", "Function Pointers & qsort Comparators", "function pointer qsort comparator"),
        ("c", "c", "C: A Modern Approach (King 2e)", "Bit Fields, Masks & Portable Fixed-Width Types", "bitwise mask shift unsigned"),
        ("c", "c", "Modern C (Gustedt)", "restrict Pointers & Aliasing Optimization", "restrict aliasing pointer"),
        ("c", "c", "Modern C (Gustedt)", "Struct Padding, Alignment & offsetof", "alignment padding struct offsetof"),
        ("c", "c", "Modern C (Gustedt)", "Integer Promotion & Signed Overflow Traps", "signed overflow promotion unsigned"),
        ("c", "c", "Modern C (Gustedt)", "Atomic Operations & Signal Safety in C17", "atomic volatile signal"),
        ("c", "c", "Expert C: Deep C Secrets", "Pointers Are NOT Arrays (Linkage vs Definition)", "arrays pointers extern definition"),
        ("c", "c", "Expert C: Deep C Secrets", "The Clockwise/Spiral Rule for C Declarations", "declaration precedence spiral clockwise"),
        ("c", "c", "Expert C: Deep C Secrets", "Stack Frames, Activation Records & setjmp", "stack frame activation record"),
        ("c", "c", "Expert C: Deep C Secrets", "Why C Switch Fallthrough & Precedence Bite", "switch fallthrough precedence"),
        # Fluent Python + C++23 + Tour of C++
        ("python", "python", "Fluent Python (2e)", "Variables Are Sticky-Note Labels, Not Boxes", "Variables Are Not Boxes"),
        ("python", "python", "Fluent Python (2e)", "The Python Data Model & Special Dunder Methods", "special methods dunder data model"),
        ("python", "python", "Fluent Python (2e)", "Shallow vs Deep Copy & Mutable Default Trap", "deepcopy shallow copy mutable"),
        ("python", "python", "Fluent Python (2e)", "Descriptors: How Properties & Methods Really Work", "descriptor __get__ __set__"),
        ("python", "python", "Fluent Python (2e)", "Closures, Free Variables & nonlocal Binding", "closure free variable nonlocal"),
        ("python", "python", "Fluent Python (2e)", "Asyncio Event Loop & Native Coroutines", "asyncio coroutine event loop await"),
        ("cpp", "cpp", "A Tour of C++ (3e)", "RAII: Resource Acquisition Is Initialization", "RAII destructor resource"),
        ("cpp", "cpp", "A Tour of C++ (3e)", "Concepts & Constraining C++20 Templates", "concept requires template constraint"),
        ("cpp", "cpp", "C++23: The Complete Guide", "std::expected<T, E> Monadic Error Handling", "expected unexpected and_then"),
        ("cpp", "cpp", "C++23: The Complete Guide", "Ranges, Views & Lazy Pipelines", "views ranges pipeline filter"),
        # Systems Bridge (CS:APP + OSTEP)
        ("systems", "systems", "CS:APP (3e)", "CPU Caches, Spatial Locality & Stride-1 Loops", "spatial locality cache line"),
        ("systems", "systems", "CS:APP (3e)", "x86-64 Calling Convention & Stack Frame Layout", "stack frame caller callee registers"),
        ("systems", "systems", "CS:APP (3e)", "Virtual Memory, Page Tables & TLB Hits", "virtual memory page table TLB"),
        ("systems", "systems", "CS:APP (3e)", "Dynamic Memory Allocation & Heap Fragmentation", "allocator fragmentation free list"),
        ("systems", "systems", "OSTEP (Operating Systems)", "Locks, Condition Variables & Spurious Wakeups", "condition variable mutex spurious"),
        ("systems", "systems", "OSTEP (Operating Systems)", "Deadlock: The 4 Necessary Conditions & Ordering", "deadlock circular wait hold"),
    ]
    rules.extend(extract_fts_rules(conn, curated_queries))

    OUT_PATH.write_text(json.dumps({"rules": rules}, indent=2))
    by_lang = {}
    for r in rules:
        by_lang[r["language"]] = by_lang.get(r["language"], 0) + 1
    print(f"Extracted {len(rules)} book-backed Golden Rules -> {OUT_PATH}")
    print("By language:", by_lang)


if __name__ == "__main__":
    main()
