import { useEffect, useRef, useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  BookOpen,
  Search,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  MessageSquareCode,
  X,
} from "lucide-react";
import { api, client } from "./api";
import type { BookRef } from "../../shared/api-types";

export function BookRefsStrip({
  lessonId,
  onOpenPage,
}: {
  lessonId: string;
  onOpenPage: (book: string, page: number) => void;
}) {
  const refsQ = useQuery({
    queryKey: ["book-refs", lessonId],
    queryFn: ({ signal }) =>
      api("GET /api/library/refs", { lesson_id: lessonId }, signal),
  });
  const refs: BookRef[] = refsQ.data?.refs ?? [];
  if (!refs.length) return null;

  return (
    <section className="lecture-section">
      <div className="row gap-sm" style={{ marginBottom: 8 }}>
        <h3 className="section-eyebrow fill" style={{ margin: 0 }}>
          From Your 13 Books · Deep Reading
        </h3>
        <small className="muted-copy mono">Click any page to read · Alt+B to search all 8,179 pages</small>
      </div>
      <div className="book-refs-list">
        {refs.map((r, i) => (
          <button
            key={`${r.book}-${r.page}-${i}`}
            type="button"
            className="book-ref-row"
            onClick={() => onOpenPage(r.book, r.page)}
          >
            <div className="row gap-sm">
              <BookOpen className="gold-icon" />
              <strong className="book-ref-title">{r.book}</strong>
              <span className="mono gold-text">p. {r.page}</span>
              <span className="fill" />
              <small className="muted-copy mono">{r.folder.toUpperCase()}</small>
            </div>
            <p className="book-ref-excerpt">{r.excerpt}</p>
          </button>
        ))}
      </div>
    </section>
  );
}

export function BookSearchModal({
  initialBook,
  initialPage,
  defaultFolder,
  close,
  onAskAi,
}: {
  initialBook?: string;
  initialPage?: number;
  defaultFolder?: string;
  close: () => void;
  onAskAi: (quote: string) => void;
}) {
  const [query, setQuery] = useState("");
  const [debouncedQ, setDebouncedQ] = useState("");
  const [folder, setFolder] = useState<string>(defaultFolder || "all");
  const [activeBook, setActiveBook] = useState<string>(initialBook || "");
  const [activePage, setActivePage] = useState<number>(initialPage || 1);
  const pageScrollRef = useRef<HTMLPreElement>(null);

  useEffect(() => {
    if (pageScrollRef.current) pageScrollRef.current.scrollTop = 0;
  }, [activeBook, activePage]);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedQ(query.trim()), 180);
    return () => clearTimeout(t);
  }, [query]);

  const libQ = useQuery({
    queryKey: ["library-status"],
    queryFn: ({ signal }) => api("GET /api/library", undefined, signal),
  });

  const reindexMut = useMutation({
    mutationFn: () => api("POST /api/library/reindex", {}),
    onSuccess: (res) => client.setQueryData(["library-status"], res),
  });

  const searchQ = useQuery({
    queryKey: ["library-search", debouncedQ, folder],
    enabled: debouncedQ.length >= 2,
    queryFn: ({ signal }) =>
      api(
        "GET /api/library/search",
        { q: debouncedQ, folder: folder === "all" ? undefined : folder, limit: 18 },
        signal,
      ),
  });

  const pageQ = useQuery({
    queryKey: ["library-page", activeBook, activePage],
    enabled: !!activeBook,
    queryFn: ({ signal }) =>
      api("GET /api/library/page", { book: activeBook, page: activePage }, signal),
  });

  const hits = searchQ.data?.hits ?? [];
  const books = libQ.data?.books ?? [];
  const pageData = pageQ.data;

  function renderSnippet(raw: string) {
    return raw.split(/(«[^»]+»)/g).map((part, idx) =>
      part.startsWith("«") && part.endsWith("»") ? (
        <mark key={idx} className="book-mark">
          {part.slice(1, -1)}
        </mark>
      ) : (
        <span key={idx}>{part}</span>
      ),
    );
  }

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label="Personal 13-Book FTS5 Library"
      onClick={close}
    >
      <div className="modal-sheet wide-sheet book-modal" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-head">
          <BookOpen className="gold-icon" />
          <span className="drawer-title fill">
            Personal Library · {libQ.data?.book_count ?? 0} Books ·{" "}
            {(libQ.data?.total_pages ?? libQ.data?.total_chunks ?? 0).toLocaleString()} Pages
          </span>
          <button
            className="ghost micro"
            disabled={reindexMut.isPending}
            onClick={() => reindexMut.mutate()}
            title="Re-scan ~/PhantomForge/library/ for newly added PDFs/MD/TXT"
          >
            <RefreshCw /> {reindexMut.isPending ? "Indexing…" : "Reindex"}
          </button>
          <kbd>Alt+B</kbd>
          <button className="ghost icon-only" onClick={close}>
            <X />
          </button>
        </div>

        <div className="cmd-search">
          <Search />
          <input
            autoFocus={!initialBook}
            placeholder="Search across all 13 books (e.g. borrow checker, walrus, virtual memory, std::move, realloc, Pin)…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Escape" && close()}
          />
          <div className="row gap-xs">
            {(["all", "python", "rust", "c", "cpp", "systems"] as const).map((f) => (
              <button
                key={f}
                className="ghost micro"
                aria-pressed={folder === f}
                onClick={() => setFolder(f)}
              >
                {f === "cpp" ? "C++" : f.toUpperCase()}
              </button>
            ))}
          </div>
        </div>

        <div className="book-split grow">
          <aside className="book-results scroll">
            {debouncedQ.length >= 2 ? (
              <>
                {searchQ.isFetching && (
                  <small className="gold-text mono pad-sm">Searching 8,179 pages…</small>
                )}
                {!searchQ.isFetching && !hits.length && (
                  <p className="muted-copy pad-sm">No matching pages found.</p>
                )}
                {hits.map((h, idx) => (
                  <button
                    key={`${h.title}-${h.page}-${idx}`}
                    type="button"
                    className={
                      "book-hit " +
                      (activeBook === h.title && activePage === h.page ? "active" : "")
                    }
                    onClick={() => {
                      setActiveBook(h.title);
                      setActivePage(h.page);
                    }}
                  >
                    <div className="row gap-sm">
                      <strong className="fill">{h.title}</strong>
                      <span className="mono gold-text">p. {h.page}</span>
                    </div>
                    <p className="book-snippet">{renderSnippet(h.snippet)}</p>
                  </button>
                ))}
              </>
            ) : (
              <>
                <div className="day-label">ALL INDEXED BOOKS ({books.length})</div>
                {books
                  .filter((b) => folder === "all" || b.folder === folder)
                  .map((b) => {
                    const title = b.title || b.filename;
                    return (
                      <button
                        key={b.folder + b.filename}
                        type="button"
                        className={"book-hit " + (activeBook === title ? "active" : "")}
                        onClick={() => {
                          setActiveBook(title);
                          setActivePage(15);
                        }}
                      >
                        <div className="row gap-sm">
                          <strong className="fill">{title}</strong>
                          <span className="mono muted-copy">{b.pages ?? b.chunks}p</span>
                        </div>
                        <small className="muted-copy mono">{b.folder.toUpperCase()}</small>
                      </button>
                    );
                  })}
              </>
            )}
          </aside>

          <section className="book-reader column grow">
            {activeBook && pageData ? (
              <>
                <div className="sub-bar">
                  <strong className="fill sub-title">
                    {pageData.title} · Page {pageData.page} / {pageData.total_pages}
                  </strong>
                  <button
                    className="ghost micro"
                    disabled={pageData.page <= 1}
                    onClick={() => setActivePage(Math.max(1, pageData.page - 1))}
                  >
                    <ChevronLeft /> Prev
                  </button>
                  <button
                    className="ghost micro"
                    disabled={pageData.page >= pageData.total_pages}
                    onClick={() => setActivePage(pageData.page + 1)}
                  >
                    Next <ChevronRight />
                  </button>
                  <button
                    className="ghost micro accent-text"
                    onClick={() => {
                      onAskAi(
                        `From [${pageData.title} · p. ${pageData.page}]:\n${pageData.content.slice(0, 1200)}`,
                      );
                      close();
                    }}
                  >
                    <MessageSquareCode /> Ask Local AI
                  </button>
                </div>
                <pre ref={pageScrollRef} className="book-page-text scroll">{pageData.content}</pre>
              </>
            ) : (
              <div className="book-empty">
                <BookOpen className="gold-icon" />
                <p>
                  Search any topic across your 13 uploaded books (Fluent Python, Effective Python,
                  Programming Rust, Rust for Rustaceans, Rust Atomics &amp; Locks, King C, Modern C,
                  Deep C Secrets, Tour of C++, Effective Modern C++, C++23 Guide, CS:APP, OSTEP) —
                  or click any book on the left to start reading.
                </p>
              </div>
            )}
          </section>
        </div>
      </div>
    </div>
  );
}
