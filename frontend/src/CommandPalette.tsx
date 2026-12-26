import { useEffect, useMemo, useRef, useState } from "react";
import { Search, BookOpen, Zap, Flame, MessageSquareCode, GitBranch, Maximize2 } from "lucide-react";
import type { Language, LanguageInfo, Lesson } from "../../shared/api-types";

export interface PaletteProps {
  open: boolean;
  close: () => void;
  lessons: Lesson[];
  languages: LanguageInfo[];
  onPickLesson: (lesson: Lesson) => void;
  onAction: (action: "pop-quiz" | "ai" | "tracewise" | "focus" | "syntax" | "books" | "eli5" | "daily-recall" | "strict" | "predict" | "sprint-2d" | "sprint-3d" | "sprint-5d" | "mode-code" | "mode-practice" | "mode-projects") => void;
}

export function CommandPalette({
  open,
  close,
  lessons,
  languages,
  onPickLesson,
  onAction,
}: PaletteProps) {
  const [q, setQ] = useState("");
  const [idx, setIdx] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      setQ("");
      setIdx(0);
      setTimeout(() => inputRef.current?.focus(), 10);
    }
  }, [open]);

  const langMap = useMemo(
    () => Object.fromEntries(languages.map((l) => [l.id, l.name])) as Record<Language, string>,
    [languages],
  );

  const items = useMemo(() => {
    const query = q.trim().toLowerCase();
    const actions: { id: string; group: string; label: string; meta: string; icon: "zap" | "flame" | "ai" | "tw" | "focus" | "book"; run: () => void }[] = [
      { id: "act-eli5", group: "Quick Actions", label: "Open ELI5 Complete 100-Chapter CS Teacher Map (Alt+E)", meta: "ELI5 Map", icon: "book", run: () => onAction("eli5") },
      { id: "act-books", group: "Quick Actions", label: "Search Your 13 Uploaded Books — 8,179 Pages (Alt+B)", meta: "Books FTS5", icon: "book", run: () => onAction("books") },
      { id: "act-recall", group: "Quick Actions", label: "Open FSRS Daily Recall Katas & Port-This (Alt+R)", meta: "FSRS", icon: "zap", run: () => onAction("daily-recall") },
      { id: "act-syntax", group: "Quick Actions", label: "Open Syntax Cheat-Sheet & 4-Lang Rosetta (Alt+S)", meta: "Rosetta", icon: "book", run: () => onAction("syntax") },
      { id: "act-strict", group: "Quick Actions", label: "Toggle Strict Coach Mode (ASan / UBSan / Clippy / AST Lint)", meta: "Coach", icon: "flame", run: () => onAction("strict") },
      { id: "act-predict", group: "Quick Actions", label: "Toggle PRIMM Predict-Before-Run Mode", meta: "PRIMM", icon: "focus", run: () => onAction("predict") },
      { id: "act-quiz", group: "Quick Actions", label: "Start Rapid Pop-Quiz (Weak Spots Prioritized)", meta: "Test Me", icon: "zap", run: () => onAction("pop-quiz") },
      { id: "act-ai", group: "Quick Actions", label: "Toggle Local AI Socratic Tutor & Books Library", meta: "AI Sensei", icon: "ai", run: () => onAction("ai") },
      { id: "act-tw", group: "Quick Actions", label: "Open Tracewise Progress Sync", meta: "Gist v3", icon: "tw", run: () => onAction("tracewise") },
      { id: "act-focus", group: "Quick Actions", label: "Toggle Focus Reader Mode", meta: "Wide Reading", icon: "focus", run: () => onAction("focus") },
      { id: "act-s2", group: "Quick Actions", label: "Arm 48h Hardcore Blitz Sprint (2 Days)", meta: "Deadlines", icon: "flame", run: () => onAction("sprint-2d") },
      { id: "act-s3", group: "Quick Actions", label: "Arm 72h Hardcore Mastery Sprint (3 Days)", meta: "Deadlines", icon: "flame", run: () => onAction("sprint-3d") },
      { id: "act-s5", group: "Quick Actions", label: "Arm 5-Day Complete Encyclopedia Sprint (5 Days)", meta: "Deadlines", icon: "flame", run: () => onAction("sprint-5d") },
    ];
    const lessonItems = lessons.map((l) => ({
      id: l.id,
      group: langMap[l.language] ?? l.language,
      label: l.title,
      meta: `Day ${l.day ?? 1} · ${langMap[l.language] ?? l.language}`,
      icon: "book" as const,
      run: () => onPickLesson(l),
    }));
    const all = [...actions, ...lessonItems];
    if (!query) return all.slice(0, 14);
    return all
      .filter((it) => `${it.label} ${it.meta} ${it.group}`.toLowerCase().includes(query))
      .slice(0, 16);
  }, [q, lessons, langMap, onAction, onPickLesson]);

  useEffect(() => {
    setIdx(0);
  }, [q]);

  if (!open) return null;

  const renderIcon = (kind: string) => {
    switch (kind) {
      case "zap": return <Zap />;
      case "flame": return <Flame />;
      case "ai": return <MessageSquareCode />;
      case "tw": return <GitBranch />;
      case "focus": return <Maximize2 />;
      default: return <BookOpen />;
    }
  };

  return (
    <div className="modal-backdrop" role="dialog" aria-modal="true" aria-label="Command Palette" onClick={close}>
      <div className="cmd-palette" onClick={(e) => e.stopPropagation()}>
        <div className="cmd-search">
          <Search />
          <input
            ref={inputRef}
            placeholder="Jump to any of 100 chapters, Daily Recall katas, Rosetta, or Strict Coach…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") close();
              else if (e.key === "ArrowDown") {
                e.preventDefault();
                setIdx((i) => Math.min(items.length - 1, i + 1));
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                setIdx((i) => Math.max(0, i - 1));
              } else if (e.key === "Enter" && items[idx]) {
                e.preventDefault();
                items[idx].run();
                close();
              }
            }}
          />
          <kbd>ESC</kbd>
        </div>
        <div className="cmd-list scroll">
          {!items.length && <div className="cmd-empty">No matching lectures or commands</div>}
          {items.map((it, i) => (
            <button
              key={it.id}
              type="button"
              className={"cmd-row " + (i === idx ? "active" : "")}
              onMouseEnter={() => setIdx(i)}
              onClick={() => {
                it.run();
                close();
              }}
            >
              {renderIcon(it.icon)}
              <span className="fill">{it.label}</span>
              <small>{it.meta}</small>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
