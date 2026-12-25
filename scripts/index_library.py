#!/usr/bin/env python3
"""Full-book page-aware SQLite FTS5 indexer for Phantom Forge IDE.

Extracts every page of every PDF, Markdown, and text file under
~/PhantomForge/library/ in parallel and builds a BM25 FTS5 index at
~/.local/state/phantom-forge/library.sqlite3.
"""
import concurrent.futures
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

LIB_DIR = Path(os.environ.get("PHANTOM_LIBRARY_DIR", Path.home() / "PhantomForge" / "library"))
STATE_DIR = Path(os.environ.get("PHANTOM_STATE_DIR", Path.home() / ".local" / "state" / "phantom-forge"))
DB_PATH = STATE_DIR / "library.sqlite3"

KNOWN_TITLES = [
    ("fluent python", "Fluent Python (2e)"),
    ("effective python", "Effective Python (3e)"),
    ("programming rust", "Programming Rust (2e)"),
    ("rust for rustaceans", "Rust for Rustaceans"),
    ("rust_atomics", "Rust Atomics & Locks"),
    ("atomics and locks", "Rust Atomics & Locks"),
    ("modern approach", "C: A Modern Approach (King 2e)"),
    ("modern c", "Modern C (Gustedt)"),
    ("deep c secrets", "Expert C: Deep C Secrets"),
    ("tour_of_c", "A Tour of C++ (3e)"),
    ("effective_modern_c", "Effective Modern C++"),
    ("c23", "C++23: The Complete Guide"),
    ("computer_systems", "CS:APP (3e)"),
    ("operating_systems", "OSTEP (Operating Systems)"),
]


def clean_title(filename: str) -> str:
    low = filename.lower()
    for needle, nice in KNOWN_TITLES:
        if needle in low:
            return nice
    stem = Path(filename).stem
    stem = re.sub(r"^_?oceanofpdf\.com_", "", stem, flags=re.I)
    stem = re.sub(r"\(.*?z-lib.*?\)", "", stem, flags=re.I)
    stem = re.sub(r"--.*?welib.*", "", stem, flags=re.I)
    stem = stem.replace("_", " ")
    stem = re.sub(r"\s+", " ", stem).strip(" -_")
    return stem[:80] or filename


def clean_page_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_one(args: tuple[str, str]):
    filepath, root_str = args
    p = Path(filepath)
    root = Path(root_str)
    rel_folder = str(p.parent.relative_to(root)) if p.parent != root else ""
    if rel_folder == ".":
        rel_folder = ""
    title = clean_title(p.name)
    ext = p.suffix.lower()
    pages: list[tuple[int, str]] = []
    if ext == ".pdf":
        proc = subprocess.run(
            ["pdftotext", "-q", str(p), "-"],
            capture_output=True,
            text=True,
            errors="replace",
        )
        if proc.returncode == 0 and proc.stdout:
            raw_pages = proc.stdout.split("\x0c")
            for idx, raw in enumerate(raw_pages, 1):
                cleaned = clean_page_text(raw)
                if len(cleaned) >= 20:
                    pages.append((idx, cleaned))
    elif ext in (".md", ".txt"):
        raw = p.read_text(encoding="utf-8", errors="replace")
        # Split long markdown/txt into ~2200-char virtual pages
        chunk = []
        size = 0
        pno = 1
        for para in raw.split("\n\n"):
            if size + len(para) > 2200 and chunk:
                pages.append((pno, "\n\n".join(chunk).strip()))
                pno += 1
                chunk = []
                size = 0
            chunk.append(para)
            size += len(para)
        if chunk:
            pages.append((pno, "\n\n".join(chunk).strip()))
    total_chars = sum(len(t) for _, t in pages)
    return {
        "title": title,
        "filename": p.name,
        "folder": rel_folder,
        "pages": pages,
        "page_count": len(pages),
        "chars": total_chars,
    }


def build_index():
    t0 = time.time()
    for sub in ("", "python", "rust", "c", "cpp", "systems"):
        (LIB_DIR / sub if sub else LIB_DIR).mkdir(parents=True, exist_ok=True)
    STATE_DIR.mkdir(parents=True, exist_ok=True)

    targets = []
    for root, _dirs, files in os.walk(LIB_DIR):
        for fn in sorted(files):
            if fn.lower() == "readme.md":
                continue
            ext = Path(fn).suffix.lower()
            if ext in (".pdf", ".md", ".txt"):
                targets.append((str(Path(root) / fn), str(LIB_DIR)))

    results = []
    if targets:
        workers = min(len(targets), max(2, os.cpu_count() or 4))
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(extract_one, targets))

    tmp_db = STATE_DIR / "library.sqlite3.tmp"
    if tmp_db.exists():
        tmp_db.unlink()

    conn = sqlite3.connect(tmp_db)
    conn.execute("PRAGMA journal_mode = OFF;")
    conn.execute("PRAGMA synchronous = OFF;")
    conn.execute(
        """CREATE TABLE books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            filename TEXT NOT NULL,
            folder TEXT NOT NULL,
            pages INTEGER NOT NULL,
            chars INTEGER NOT NULL
        )"""
    )
    conn.execute(
        """CREATE VIRTUAL TABLE book_pages USING fts5(
            title,
            folder,
            page UNINDEXED,
            content,
            tokenize='porter unicode61'
        )"""
    )
    conn.execute(
        """CREATE TABLE page_store (
            title TEXT NOT NULL,
            folder TEXT NOT NULL,
            page INTEGER NOT NULL,
            content TEXT NOT NULL,
            PRIMARY KEY (title, page)
        )"""
    )

    total_pages = 0
    books_meta = []
    for r in sorted(results, key=lambda x: (x["folder"], x["title"])):
        conn.execute(
            "INSERT INTO books(title, filename, folder, pages, chars) VALUES(?,?,?,?,?)",
            (r["title"], r["filename"], r["folder"], r["page_count"], r["chars"]),
        )
        conn.executemany(
            "INSERT INTO book_pages(title, folder, page, content) VALUES(?,?,?,?)",
            [(r["title"], r["folder"], pno, txt) for pno, txt in r["pages"]],
        )
        conn.executemany(
            "INSERT OR REPLACE INTO page_store(title, folder, page, content) VALUES(?,?,?,?)",
            [(r["title"], r["folder"], pno, txt) for pno, txt in r["pages"]],
        )
        total_pages += r["page_count"]
        books_meta.append(
            {
                "title": r["title"],
                "filename": r["filename"],
                "folder": r["folder"],
                "pages": r["page_count"],
                "chunks": r["page_count"],
                "chars": r["chars"],
            }
        )

    conn.execute("INSERT INTO book_pages(book_pages) VALUES('optimize');")
    conn.commit()
    conn.close()
    os.replace(tmp_db, DB_PATH)

    summary = {
        "library_dir": str(LIB_DIR),
        "db_path": str(DB_PATH),
        "book_count": len(books_meta),
        "total_chunks": total_pages,
        "total_pages": total_pages,
        "elapsed_sec": round(time.time() - t0, 2),
        "books": books_meta,
    }
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    build_index()
