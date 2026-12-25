#!/usr/bin/env python3
"""Maps every Phantom Forge curriculum chapter to the top real pages from the
user's 13 uploaded books in ~/.local/state/phantom-forge/library.sqlite3."""
import json
import os
import re
import sqlite3
from pathlib import Path

STATE_DIR = Path(os.environ.get("PHANTOM_STATE_DIR", Path.home() / ".local" / "state" / "phantom-forge"))
DB_PATH = STATE_DIR / "library.sqlite3"
TRACKS_PATH = Path("/home/chivda/projects/phantom-ide/content/lessons/tracks.json")
OUT_PATH = Path("/home/chivda/projects/phantom-ide/content/book_refs.json")

STOP = {
    "the", "and", "for", "with", "from", "into", "that", "this", "your", "how",
    "what", "when", "where", "using", "complete", "phase", "bootcamp", "core",
    "stdlib", "first", "lines", "read", "write", "data", "code", "work", "real",
    "modern", "safe", "fast", "clean", "chapter", "module", "guide", "build",
    "system", "systems", "language", "programming", "python", "rust", "cpp",
    "without", "under", "hood", "inside", "deep", "dive", "mastery", "basics",
}


def is_junk_page(text: str, page: int) -> bool:
    if page < 14:
        return True
    if text.count("....") >= 3 or text.count(". . .") >= 3:
        return True
    head = text[:260].lower()
    if any(k in head for k in ("table of contents", "contents\n", "\nindex\n", "copyright ©", "all rights reserved")):
        return True
    # Avoid index pages with tons of comma-separated page numbers
    if len(re.findall(r",\s*\d{2,4}\b", text)) > 18:
        return True
    return False


def extract_terms(lesson: dict) -> list[str]:
    bag = f"{lesson.get('title', '')} {lesson.get('summary', '')}"
    for b in lesson.get("builtins", [])[:4]:
        bag += " " + b.get("name", "")
    raw = re.findall(r"[A-Za-z][A-Za-z0-9_]{2,}", bag)
    seen = set()
    out = []
    for w in raw:
        wl = w.lower().strip("_")
        if len(wl) < 3 or wl in STOP or wl in seen:
            continue
        seen.add(wl)
        out.append(wl)
    return out[:8]


def make_excerpt(text: str, terms: list[str]) -> str:
    paras = [p.strip() for p in text.split("\n\n") if len(p.strip()) >= 50]
    if not paras:
        return text[:220].replace("\n", " ").strip()
    best = max(
        paras,
        key=lambda p: sum(1 for t in terms if t in p.lower()) + (0.2 if len(p) < 420 else 0),
    )
    clean = re.sub(r"\s+", " ", best).strip()
    return clean[:240] + ("…" if len(clean) > 240 else "")


def main():
    if not DB_PATH.exists():
        raise SystemExit(f"Missing {DB_PATH} — run scripts/index_library.py first")
    conn = sqlite3.connect(DB_PATH)
    tracks = json.loads(TRACKS_PATH.read_text())

    refs: dict[str, list[dict]] = {}
    for lesson in tracks:
        lid = lesson["id"]
        lang = lesson["language"]
        folders = {
            "python": ("python", "systems"),
            "rust": ("rust", "systems"),
            "c": ("c", "systems"),
            "cpp": ("cpp", "systems"),
            "asm_x86_64": ("systems", "c"),
            "javascript": ("systems",),
        }.get(lang, ("systems",))

        terms = extract_terms(lesson)
        if not terms:
            continue
        fts_query = " OR ".join(f'"{t}"' for t in terms)
        placeholders = ",".join("?" for _ in folders)
        sql = f"""
            SELECT title, folder, page, content, bm25(book_pages) AS score
            FROM book_pages
            WHERE folder IN ({placeholders}) AND book_pages MATCH ?
            ORDER BY score
            LIMIT 36
        """
        rows = conn.execute(sql, (*folders, fts_query)).fetchall()

        picked = []
        per_book: dict[str, int] = {}
        # Prioritize language-native books first, then at most 1 systems bridge ref
        sorted_rows = sorted(
            rows,
            key=lambda r: (0 if r[1] == lang else 1, r[4]),
        )
        for title, folder, page, content, _score in sorted_rows:
            if is_junk_page(content, int(page)):
                continue
            if per_book.get(title, 0) >= 2:
                continue
            if folder == "systems" and lang in ("python", "rust", "c", "cpp") and sum(1 for x in picked if x["folder"] == "systems") >= 1:
                continue
            per_book[title] = per_book.get(title, 0) + 1
            picked.append(
                {
                    "book": title,
                    "folder": folder,
                    "page": int(page),
                    "excerpt": make_excerpt(content, terms),
                }
            )
            if len(picked) >= 4:
                break
        if picked:
            refs[lid] = picked

    OUT_PATH.write_text(json.dumps(refs, indent=2))
    print(f"Mapped {len(refs)}/{len(tracks)} lessons -> {OUT_PATH}")
    # Print 4 sample mappings to inspect quality
    for sample_id in ("py-05-data-model", "rs-05-ownership-moves", "c-05-pointers-addresses", "cpp-07-move-semantics"):
        if sample_id in refs:
            print(f"\n[{sample_id}]")
            for r in refs[sample_id]:
                print(f"  - {r['book']} p.{r['page']}: {r['excerpt'][:100]}...")


if __name__ == "__main__":
    main()
