import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  QueryClientProvider,
  useQuery,
  useMutation,
} from "@tanstack/react-query";
import { Group, Panel, Separator } from "react-resizable-panels";
import {
  BookOpen,
  Code2,
  Crosshair,
  Layers,
  Play,
  Save,
  ScanLine,
  Cpu,
  MessageSquareCode,
  FileCode2,
  Swords,
  Zap,
  GitBranch,
  Maximize2,
  Minimize2,
  Search,
  BookMarked,
  ChevronDown,
  ChevronRight,
  Download,
  ShieldCheck,
  Brain,
  Eye,
} from "lucide-react";
import type {
  Language,
  LanguageInfo,
  Lesson,
  OptLevel,
  Grade,
  RunResult,
  WorkspaceFile,
} from "../../shared/api-types";
import { api, client, refresh, usePages } from "./api";
import { Editor } from "./Editor";
import { Files } from "./Files";
import { Stepper, useXray } from "./Inspect";
import {
  Reader,
  LectureCanvas,
  BuiltinsTable,
  FeynmanSection,
  SyntaxDrillSection,
  CheckpointQuiz,
  PopQuizModal,
  SprintLauncher,
  Pipeline,
  Clock,
  Sensei,
  useNow,
  Deadlines,
} from "./Learning";
import { Projects } from "./Projects";
import { TracewisePanel } from "./Tracewise";
import { CommandPalette } from "./CommandPalette";
import { SyntaxSheet } from "./SyntaxSheet";
import { DailyQueue } from "./DailyQueue";
import { BookSearchModal, BookRefsStrip } from "./BookSearch";
import { Eli5ChapterStrip, Eli5GuideModal } from "./Eli5Guide";
import "@fontsource-variable/doto";
import "@fontsource/space-grotesk/400.css";
import "@fontsource/space-grotesk/500.css";
import "@fontsource/space-grotesk/600.css";
import "@fontsource/space-grotesk/700.css";
import "@fontsource-variable/newsreader";
import "@fontsource/barlow-condensed/latin-800-italic.css";
import "@fontsource/jetbrains-mono/latin-400.css";
import "./style.css";
import { Console, type ConsoleTab } from "./Console";

const modes = {
  Learn: BookOpen,
  Code: Code2,
  Practice: Crosshair,
  Projects: Layers,
};

function App() {
  const registry = useQuery({
    queryKey: ["languages"],
    queryFn: ({ signal }) => api("GET /api/languages", undefined, signal),
  });
  if (!registry.data?.languages.length)
    return (
      <main className="pad-lg">
        <h1>Phantom Forge</h1>
        {registry.isPending ? (
          "Loading toolchains…"
        ) : (
          <>
            {registry.error?.message || "No languages available"}{" "}
            <button className="primary" onClick={() => registry.refetch()}>
              Retry
            </button>
          </>
        )}
      </main>
    );
  return <Studio languages={registry.data.languages} />;
}

function Studio({ languages }: { languages: LanguageInfo[] }) {
  const [mode, navigate] = useState<keyof typeof modes>("Learn"),
    [lab, setLab] = useState(false),
    [boss, setBoss] = useState(false);
  const [skin, theme] = useState(() => {
    const saved = localStorage.getItem("skin");
    if (saved === "NOTHING // OLED" || saved === "WASHI // PAPER") return saved;
    return "PHANTOM // NOIR";
  });
  const [pomodoroPrompt, setPomodoroPrompt] = useState(false);
  const [sensei, show] = useState(false),
    [tracewiseOpen, setTracewiseOpen] = useState(false),
    [popQuizOpen, setPopQuizOpen] = useState(false),
    [paletteOpen, setPaletteOpen] = useState(false),
    [syntaxOpen, setSyntaxOpen] = useState(false),
    [eli5Open, setEli5Open] = useState(false),
    [showEli5Bridges, setShowEli5Bridges] = useState(
      () => localStorage.getItem("eli5_bridges") !== "off",
    ),
    [booksModal, setBooksModal] = useState<{ open: boolean; book?: string; page?: number }>({ open: false }),
    [dailyRecall, setDailyRecall] = useState(false),
    [strictMode, setStrictMode] = useState(true),
    [predictMode, setPredictMode] = useState(false),
    [focusReader, setFocusReader] = useState(false),
    [highlightQuote, setHighlightQuote] = useState(""),
    [collapsedPhases, setCollapsedPhases] = useState<Record<string, boolean>>({});
  const [language, pick] = useState<Language>(
    languages.find((l) => l.id === "python")?.id ?? languages[0].id,
  );
  const [file, opened] = useState<WorkspaceFile>(),
    [drafts, update] = useState<Record<string, string>>({});
  const [selected, choose] = useState<Record<string, string>>({}),
    [timers, start] = useState<Record<string, number>>({});
  const [opt, level] = useState<OptLevel>("-O0"),
    [stdin, input] = useState("");
  const [ray, xray] = useState(false),
    [debug, step] = useState(false),
    [line, hover] = useState<number | null>(null);
  const [terminal, panel] = useState<ConsoleTab>("output");
  const now = useNow();

  const health = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => api("GET /api/health", undefined, signal),
  });
  const progress = useQuery({
    queryKey: ["GET /api/progress"],
    queryFn: ({ signal }) => api("GET /api/progress", undefined, signal),
  });
  const aiStatus = useQuery({
    queryKey: ["ai-status"],
    queryFn: ({ signal }) => api("GET /api/ai/status", undefined, signal),
  });
  const lessons = usePages("GET /api/curriculum"),
    practice = usePages("GET /api/practice"),
    exams = usePages("GET /api/boss-exams");

  const code = mode === "Code",
    learn = mode === "Learn",
    projects = mode === "Projects",
    exam = projects && boss,
    grading = exam || mode === "Practice";
  const gallery = projects && !boss,
    pipeline = learn && lab && !dailyRecall,
    recallView = learn && dailyRecall;
  const info = languages.find((l) => l.id === language) ?? languages[0];
  const slot = mode + language;
  const catalog = learn ? lessons : exam ? exams : practice;
  const list = catalog.data?.filter((item) =>
    "language" in item
      ? item.language === language
      : item.languages.includes(language),
  );
  const item =
    code || gallery || pipeline
      ? undefined
      : (list?.find((i) => i.id === selected[slot]) ?? list?.[0]);
  const lessonItem: Lesson | undefined =
    item && "body_md" in item ? item : undefined;
  const challenge = item && "prompt_md" in item ? item : undefined;
  const key = JSON.stringify([
    gallery || pipeline ? "Code" : mode,
    code || gallery || pipeline ? file?.path : item?.id,
    (code || gallery || pipeline) && file ? null : language,
  ]);
  const source =
    drafts[key] ??
    (code || gallery || pipeline
      ? (file?.content ?? info.example)
      : (challenge?.starter[language] ?? lessonItem?.starter ?? ""));
  const end = timers[key],
    locked = exam && (!end || end <= now);
  const opt_level = info.opt_levels.includes(opt) ? opt : "-O0";

  const output = useMutation({
    mutationFn: async (request: {
      key: string;
      source: string;
      grade: boolean;
      language: Language;
      opt_level: OptLevel;
      stdin: string;
      strict: boolean;
    }): Promise<Grade | RunResult> => {
      const submission = { language: request.language, source: request.source };
      if (!request.grade)
        return api("POST /api/run", {
          ...submission,
          opt_level: request.opt_level,
          stdin: request.stdin,
          strict: request.strict,
        });
      if (!challenge || (exam && Date.now() >= end))
        throw Error("Start the exam first");
      const result = exam
        ? await api("POST /api/boss-exams/grade", {
            ...submission,
            exam_id: challenge.id,
          })
        : await api("POST /api/practice/grade", {
            ...submission,
            practice_id: challenge.id,
          });
      refresh();
      return result;
    },
  });

  const current =
    output.variables?.key === key &&
    output.variables.source === source &&
    output.variables.language === language &&
    output.variables.opt_level === opt_level &&
    output.variables.stdin === stdin;
  const result = current ? output.data : undefined;

  function run(grade = false) {
    if (focusReader) setFocusReader(false);
    panel("output");
    output.mutate({
      key,
      source,
      language,
      grade,
      opt_level,
      stdin,
      strict: strictMode,
    });
  }
  function edit(text: string) {
    update((old) => ({ ...old, [key]: text }));
  }
  function loadSnippetIntoEditor(snippet: string) {
    if (focusReader) setFocusReader(false);
    edit(snippet);
  }
  function askAboutHighlight(quote: string) {
    setHighlightQuote(quote);
    setTracewiseOpen(false);
    show(true);
  }

  const scanning = code && ray && info.xray;
  const scan = useXray(scanning, { source, language, edit }, opt_level);
  const draft = {
    source,
    language,
    edit,
    diagnostics:
      result?.diagnostics ?? (scanning ? scan.data?.diagnostics : undefined),
    stderr: result && ("stderr" in result ? result.stderr : result.feedback),
  };

  const task = useMutation({
    mutationFn: (fn: () => Promise<string>) => fn(),
    onSuccess: refresh,
  });

  function activate(next: WorkspaceFile) {
    opened(next);
    name("");
    const detected = languages.find((l) =>
      l.extensions.some((ext) =>
        next.path.endsWith("." + ext.replace(/^\./, "")),
      ),
    );
    if (detected) pick(detected.id);
  }
  function open(path: string) {
    if (task.isPending) return;
    task.mutate(async () => {
      activate(await api("GET /api/file", { path }));
      return "";
    });
  }
  function save(path: string, content: string, create = false) {
    if (task.isPending) return;
    task.mutate(async () => {
      if (create || !file) {
        try {
          await api("GET /api/file", { path });
          throw Error("Path exists. Open the file to edit it.");
        } catch (error) {
          if ((error as { status?: number }).status !== 404) throw error;
        }
      }
      const saved = await api("PUT /api/file", { path, content });
      if (create || !file) activate(saved);
      else opened(saved);
      if (!create) {
        update((old) => {
          if (old[key] !== saved.content) return old;
          const next = { ...old };
          delete next[key];
          return next;
        });
      }
      return "Saved " + path;
    });
  }

  const dirty = !!file && file.content !== source;
  useEffect(() => {
    if (!Object.keys(drafts).length) return;
    function protect(event: BeforeUnloadEvent) {
      event.preventDefault();
      event.returnValue = true;
    }
    window.addEventListener("beforeunload", protect);
    return () => window.removeEventListener("beforeunload", protect);
  }, [drafts]);

  const [removePath, remove] = useState("");
  const [saveAs, name] = useState("");
  const due = progress.data?.reviews.filter((r) => Date.parse(r.due_at) <= now);
  function selectItem(id: string, lang = language) {
    pick(lang);
    choose({ ...selected, [mode + lang]: id });
  }

  const langCompletedCount = learn
    ? (list?.filter((entry) =>
        progress.data?.completed.some(
          (c) => c.kind === "lesson" && c.id === entry.id,
        ),
      ).length ?? 0)
    : 0;
  const langLessons = (lessons.data ?? []).filter((l) => l.language === language);
  const completedLessonIds = new Set(
    (progress.data?.completed ?? [])
      .filter((c) => c.kind === "lesson")
      .map((c) => c.id),
  );
  const langDoneCount = langLessons.filter((l) => completedLessonIds.has(l.id)).length;
  const langPct = Math.round((langDoneCount / Math.max(1, langLessons.length)) * 100);
  const remainingMins = langLessons
    .filter((l) => !completedLessonIds.has(l.id))
    .reduce((sum, l) => sum + (l.sprint_minutes ?? 30), 0);
  const remHours = Math.floor(remainingMins / 60);
  const remRemMins = remainingMins % 60;
  const langWeakSpots =
    progress.data?.weak_spots?.filter((w) => w.language === language) ?? [];

  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if (e.altKey && e.key.toLowerCase() === "s") {
        e.preventDefault();
        setSyntaxOpen((v) => !v);
        return;
      }
      if (e.altKey && e.key.toLowerCase() === "b") {
        e.preventDefault();
        setBooksModal((v) => ({ open: !v.open }));
        return;
      }
      if (e.altKey && e.key.toLowerCase() === "e") {
        e.preventDefault();
        setEli5Open((v) => !v);
        return;
      }
      if (e.altKey && e.key.toLowerCase() === "r") {
        e.preventDefault();
        navigate("Learn");
        setLab(false);
        setDailyRecall((v) => !v);
        return;
      }
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
        return;
      }
      if (!(e.ctrlKey || e.metaKey)) return;
      if (e.key === "s" && code) {
        e.preventDefault();
        if (file && !task.isPending) save(file.path, source);
        else document.querySelector<HTMLInputElement>("#filename")?.focus();
      }
      if (e.key === "Enter" && !output.isPending && info.available && !gallery && !pipeline) {
        e.preventDefault();
        run();
      }
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  });

  const editorAndConsole = (
    <section className="column grow editor-shell">
      <div className="split grow">
        <section className="column grow">
          <div className="sub-bar">
            <FileCode2 />
            <span className="fill sub-title">
              {code ? (file?.path ?? "Scratch") : item?.title}
              {code && dirty ? " ●" : ""}
            </span>
            {code && (
              <>
                {file ? (
                  <button
                    className="ghost micro"
                    onClick={() => opened(undefined)}
                    disabled={task.isPending}
                  >
                    Scratch
                  </button>
                ) : (
                  <input
                    id="filename"
                    className="line-input sm-input"
                    placeholder="Save as…"
                    value={saveAs}
                    onChange={(e) => name(e.target.value)}
                  />
                )}
                <button
                  className="ghost micro"
                  disabled={task.isPending || (!file && !saveAs)}
                  onClick={() => save(file?.path ?? saveAs, source)}
                >
                  <Save /> Save
                </button>
              </>
            )}
          </div>
          <Editor
            key={key}
            {...draft}
            line={scanning ? line : null}
            hover={scanning ? hover : undefined}
            locked={locked}
          />
        </section>
        {scanning && (
          <section
            className="inspect scroll"
            onMouseLeave={() => hover(null)}
          >
            <div className="sub-bar">
              <span className="sub-title">X-Ray · Intel x86-64</span>
              {scan.isFetching && <small>Compiling…</small>}
            </div>
            {scan.error?.message}
            {scan.data?.diagnostics.map((d, i) => (
              <p key={i} className="bad">{d.message}</p>
            ))}
            {scan.data?.assembly.map((row, i) => (
              <div
                key={i}
                className={"asm " + (line && row.source_line === line ? "linked" : "")}
                onMouseEnter={() => hover(row.source_line)}
              >
                <small>{row.source_line ?? "·"}</small>
                {row.text}
              </div>
            ))}
          </section>
        )}
        {code && debug && info.debug && (
          <Stepper
            key={JSON.stringify([language, source, stdin])}
            source={source}
            stdin={stdin}
            language={language as "c" | "asm_x86_64"}
          />
        )}
      </div>
      <Console
        key={mode}
        terminal={terminal}
        panel={panel}
        stdin={stdin}
        input={input}
        code={code}
        language={info.name}
        langId={language}
        source={source}
        result={result}
        pending={!!current && output.isPending}
        error={current ? output.error : null}
      />
    </section>
  );

  const currentListIdx = item && list ? list.findIndex((i) => i.id === item.id) : -1;
  const prevItem = currentListIdx > 0 && list ? list[currentListIdx - 1] : undefined;
  const nextItem =
    currentListIdx >= 0 && list && currentListIdx < list.length - 1
      ? list[currentListIdx + 1]
      : undefined;

  const readerNode = item && (
    <LectureCanvas
      resetKey={`${mode}:${language}:${item.id}`}
      onAskSelection={askAboutHighlight}
    >
      <header className="chapter-masthead">
        {lessonItem && (
          <div className="lecture-kicker">
            <span className="mono gold-text">
              {lessonItem.phase_title
                ? `${lessonItem.phase_title.toUpperCase()} · `
                : ""}
              {lessonItem.sprint_minutes ?? 30}M SPRINT
            </span>
            <span className="fill" />
            <button
              className="ghost micro tab-word"
              onClick={() => {
                setTracewiseOpen(false);
                show(true);
              }}
            >
              ASK LOCAL AI
            </button>
          </div>
        )}
        <div className="masthead-row">
          {lessonItem && (
            <span className="doto masthead-folio" aria-hidden="true">
              {String(lessonItem.module ?? 1).padStart(2, "0")}
            </span>
          )}
          <div className="fill">
            <h1 className="lecture-h1">{item.title}</h1>
            {lessonItem?.summary && (
              <p className="lecture-lead">{lessonItem.summary}</p>
            )}
          </div>
        </div>
      </header>
      {lessonItem && (
        <Eli5ChapterStrip
          lessonId={lessonItem.id}
          title={lessonItem.title}
          showBridges={showEli5Bridges}
          onToggleBridges={() =>
            setShowEli5Bridges((prev) => {
              const next = !prev;
              localStorage.setItem("eli5_bridges", next ? "on" : "off");
              return next;
            })
          }
          onOpenGuide={() => setEli5Open(true)}
          onAskEli5={(q) => askAboutHighlight(q)}
        />
      )}
      <Reader
        text={"body_md" in item ? item.body_md : item.prompt_md}
        onLoadCode={loadSnippetIntoEditor}
        predictDefault={predictMode}
        lessonId={lessonItem?.id}
        showEli5Bridges={showEli5Bridges}
        onAskSection={(heading) =>
          askAboutHighlight(
            `Explain the section "${heading}" in "${item.title}" using the ELI5 -> Deep Bridge: first give a crystal-clear 5-year-old analogy, then a 1-to-1 table mapping each analogy piece to the real CS/compiler/hardware term, and then walk through the deep mechanics so I do not miss a single technical detail.`,
          )
        }
      />
      {lessonItem && (
        <>
          <BuiltinsTable builtins={lessonItem.builtins} />
          <BookRefsStrip
            lessonId={lessonItem.id}
            onOpenPage={(book, page) => setBooksModal({ open: true, book, page })}
          />
          <SyntaxDrillSection
            lessonId={lessonItem.id}
            language={lessonItem.language}
            drill={lessonItem.syntax_drill}
            currentSource={source}
            onLoadBroken={loadSnippetIntoEditor}
          />
          <CheckpointQuiz
            lessonId={lessonItem.id}
            language={lessonItem.language}
            questions={lessonItem.quiz}
          />
          <FeynmanSection
            lessonId={lessonItem.id}
            language={lessonItem.language}
            topic={lessonItem.title}
            lectureMd={lessonItem.body_md}
            existing={progress.data?.feynman_proofs?.find(
              (p) => p.lesson_id === lessonItem.id,
            )}
          />
          <div className="lecture-foot row gap-sm wrap">
            {prevItem && (
              <button
                className="ghost tab-word"
                onClick={() => selectItem(prevItem.id)}
              >
                ← PREV
              </button>
            )}
            <button
              className="primary"
              disabled={task.isPending}
              onClick={() =>
                task.mutate(async () => {
                  await api("POST /api/progress", { lesson_id: item.id });
                  if (nextItem) selectItem(nextItem.id);
                  return nextItem ? "Chapter mastered · opened next chapter" : "Chapter mastered";
                })
              }
            >
              {nextItem ? "COMPLETE & NEXT CHAPTER →" : "MARK CHAPTER COMPLETE"}
            </button>
            {nextItem && (
              <button
                className="subtle tab-word"
                onClick={() => selectItem(nextItem.id)}
              >
                NEXT →
              </button>
            )}
            <span className="fill" />
            <button className="ghost tab-word" onClick={() => setPopQuizOpen(true)}>
              RAPID POP-QUIZ
            </button>
          </div>
        </>
      )}
      {challenge && (
        <div className="lecture-section">
          <small className="gold-text mono">
            DIFFICULTY · {challenge.difficulty.toUpperCase()}
          </small>
          {challenge.examples.map((ex, i) => (
            <div key={i} className="ex-block">
              <h3 className="section-eyebrow">Example {i + 1} · Input</h3>
              <pre className="diagram-pre">{ex.stdin || "(empty)"}</pre>
              <h3 className="section-eyebrow">Expected Output</h3>
              <pre className="diagram-pre">{ex.stdout}</pre>
            </div>
          ))}
          <button
            className="ghost"
            onClick={() => {
              setTracewiseOpen(false);
              show(true);
            }}
          >
            <MessageSquareCode /> Socratic Hints / Local AI
          </button>
        </div>
      )}
    </LectureCanvas>
  );

  const skinClass =
    skin === "NOTHING // OLED"
      ? "nothing"
      : skin === "WASHI // PAPER"
        ? "washi"
        : "phantom";

  return (
    <main className={skinClass}>
      <header className="top-header">
        <div className="brand">
          <svg viewBox="0 0 44 40" aria-hidden="true">
            <path
              fill="currentColor"
              d="M1 2h42L31 12H15l3 5h14L21 27l-6-1 6 13L2 23l7-1z"
            />
            <path fill="white" d="M23 32l14-16h6z" />
          </svg>
          PHANTOM <em>FORGE</em>
        </div>
        <span className="sep-v" />
        <nav className="mode-nav" aria-label="Workspace modes">
          {(Object.keys(modes) as (keyof typeof modes)[]).map((m) => (
            <button
              key={m}
              className="mode-tab tab-word"
              aria-pressed={mode === m}
              onClick={() => {
                navigate(m);
                setFocusReader(false);
                panel("output");
              }}
            >
              {m.toUpperCase()}
            </button>
          ))}
        </nav>
        <span className="fill" />
        <button
          className="ghost cmd-trigger tab-word"
          title="Command Palette (Ctrl+K)"
          onClick={() => setPaletteOpen(true)}
        >
          <span>CMD</span> <kbd>⌃K</kbd>
        </button>
        <select
          className="ghost-select tab-word"
          aria-label="Visual skin"
          value={skin}
          onChange={(e) => {
            theme(e.target.value);
            localStorage.setItem("skin", e.target.value);
          }}
        >
          <option>PHANTOM // NOIR</option>
          <option>NOTHING // OLED</option>
          <option>WASHI // PAPER</option>
        </select>
        <button
          className="ghost tab-word"
          aria-pressed={tracewiseOpen}
          onClick={() => {
            setTracewiseOpen(!tracewiseOpen);
            if (!tracewiseOpen) show(false);
          }}
        >
          TRACEWISE
          {progress.data?.completed.length ? (
            <span className="count-tag">{progress.data.completed.length}</span>
          ) : null}
        </button>
        <button
          className="ghost tab-word"
          aria-pressed={sensei}
          onClick={() => {
            show(!sensei);
            if (!sensei) setTracewiseOpen(false);
          }}
        >
          AI TUTOR
          <span className={"status-dot " + (aiStatus.data?.connected ? "ok" : "muted")} />
        </button>
      </header>

      {pomodoroPrompt && (
        <div role="status" className="notice pomodoro-notice">
          <span className="mono">
            SPRINT BLOCK COMPLETE — Lock in retention with a 2-minute Weak-Spot Recall Quiz?
          </span>
          <div className="row gap-sm">
            <button
              className="primary micro"
              onClick={() => {
                setPomodoroPrompt(false);
                setPopQuizOpen(true);
              }}
            >
              START RECALL QUIZ
            </button>
            <button
              className="ghost micro"
              onClick={() => setPomodoroPrompt(false)}
            >
              DISMISS
            </button>
          </div>
        </div>
      )}

      {(task.error || task.data || progress.error || task.isPending) && (
        <div role="status" className="notice">
          <span>
            {task.isPending
              ? "Working…"
              : task.error?.message || task.data || progress.error?.message}
          </span>
          <button
            className="ghost micro"
            disabled={task.isPending}
            onClick={() => {
              task.reset();
              if (progress.error) progress.refetch();
            }}
          >
            {progress.error ? "Retry" : "Dismiss"}
          </button>
        </div>
      )}

      {removePath && (
        <div className="notice">
          <span>Delete {removePath} and discard its draft?</span>
          <div className="row gap-sm">
            <button className="ghost micro" onClick={() => remove("")}>
              Cancel
            </button>
            <button
              className="primary micro"
              onClick={() => {
                remove("");
                task.mutate(async () => {
                  await api("DELETE /api/file", { path: removePath });
                  if (file?.path === removePath) opened(undefined);
                  update((old) => {
                    const next = { ...old };
                    delete next[JSON.stringify(["Code", removePath, null])];
                    return next;
                  });
                  return "Deleted " + removePath;
                });
              }}
            >
              Delete
            </button>
          </div>
        </div>
      )}

      <div className="toolbar">
        {learn && (
          <>
            <button
              className="ghost tab-word"
              aria-pressed={!lab && !dailyRecall}
              onClick={() => {
                setLab(false);
                setDailyRecall(false);
              }}
              title="5-Phase Mastery Curriculum Track"
            >
              TRACK
            </button>
            <button
              className="ghost tab-word"
              aria-pressed={dailyRecall}
              onClick={() => {
                setLab(false);
                setDailyRecall(true);
              }}
              title="FSRS Katas, Port-This, 108 Book Rules & Telemetry (Alt+R)"
            >
              RECALL
              {(progress.data?.due_katas_count ?? 0) > 0 && (
                <span className="count-tag">{progress.data?.due_katas_count}</span>
              )}
            </button>
            <button
              className="ghost tab-word"
              aria-pressed={lab && !dailyRecall}
              onClick={() => {
                setDailyRecall(false);
                setLab(true);
              }}
              title="Interactive Compiler Pipeline Lab"
            >
              PIPELINE
            </button>
            <span className="sep-v" />
          </>
        )}
        {projects && (
          <>
            <button className="ghost tab-word" aria-pressed={!boss} onClick={() => setBoss(false)}>
              BLUEPRINTS
            </button>
            <button className="ghost tab-word" aria-pressed={boss} onClick={() => setBoss(true)}>
              BOSS EXAMS
            </button>
            <span className="sep-v" />
          </>
        )}
        {!gallery && !pipeline && (
          <>
            <select
              className="ghost-select lang-select tab-word"
              aria-label="Language"
              value={language}
              onChange={(e) => pick(e.target.value as Language)}
            >
              {languages.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name.toUpperCase()}
                </option>
              ))}
            </select>
            <span className="sep-v" />
            <button
              className="ghost tab-word"
              onClick={() => setSyntaxOpen(true)}
              title="Syntax Cheat-Sheet & 4-Language Rosetta Bridge (Alt+S)"
            >
              SYNTAX
            </button>
            <button
              className="ghost tab-word"
              onClick={() => setBooksModal({ open: true })}
              title="Search & Read Your 13 Uploaded Books — 8,179 Pages (Alt+B)"
            >
              BOOKS
            </button>
            <button
              className="ghost tab-word gold-text"
              aria-pressed={eli5Open}
              onClick={() => setEli5Open(true)}
              title="Explain Like I'm 5 — Complete 100-Chapter CS Teacher Map (Alt+E)"
            >
              ELI5
            </button>
            {learn && !recallView && (
              <button
                className="ghost tab-word"
                aria-pressed={predictMode}
                onClick={() => setPredictMode((v) => !v)}
                title="PRIMM Predict-Before-Run: require output prediction before inline Run reveals stdout"
              >
                PREDICT
              </button>
            )}
            {(learn || mode === "Practice") && (
              <button
                className="ghost tab-word"
                onClick={() => setPopQuizOpen(true)}
                title="Timed 5-question rapid-fire quiz (Weak Spots prioritized)"
              >
                QUIZ
                {langWeakSpots.length > 0 && (
                  <span className="count-tag">{langWeakSpots.length}</span>
                )}
              </button>
            )}
            {code && (
              <>
                <span className="sep-v" />
                <select
                  className="ghost-select tab-word"
                  aria-label="Optimization"
                  value={opt_level}
                  disabled={info.opt_levels.length < 2}
                  onChange={(e) => level(e.target.value as OptLevel)}
                >
                  {(info.opt_levels.length ? info.opt_levels : ["-O0"]).map((o) => (
                    <option key={o}>{o}</option>
                  ))}
                </select>
                <button
                  className="ghost tab-word"
                  aria-pressed={scanning}
                  disabled={!info.xray}
                  onClick={() => {
                    hover(null);
                    xray(!ray);
                  }}
                >
                  X-RAY
                </button>
                <button
                  className="ghost tab-word"
                  aria-pressed={debug && info.debug}
                  disabled={!info.debug}
                  onClick={() => step(!debug)}
                >
                  STEPPER
                </button>
              </>
            )}
            {!code && (
              <>
                <span className="sep-v" />
                <Clock
                  now={now}
                  minutes={
                    challenge?.time_limit_minutes ??
                    lessonItem?.sprint_minutes ??
                    (exam ? 30 : 7)
                  }
                  exam={exam}
                  end={end}
                  start={(value) => start({ ...timers, [key]: value })}
                  onExpire={() => setPomodoroPrompt(true)}
                />
              </>
            )}
            <span className="fill" />
            {learn && !recallView && (
              <button
                className="ghost tab-word"
                aria-pressed={focusReader}
                onClick={() => setFocusReader((v) => !v)}
                title="Expand lecture reader for distraction-free study"
              >
                {focusReader ? "SPLIT" : "FOCUS"}
              </button>
            )}
            {!info.available && (
              <small className="bad">Missing {info.missing_tools.join(", ")}</small>
            )}
            <button
              className={"ghost tab-word " + (strictMode ? "gold-text" : "")}
              aria-pressed={strictMode}
              onClick={() => setStrictMode((v) => !v)}
              title="Strict Coach Mode: C/C++ ASan+UBSan+-Wall, Rust Clippy, Python AST trap lint"
            >
              STRICT
            </button>
            {!recallView && (
              <button
                className={(grading ? "subtle" : "primary") + " hw-run-btn"}
                disabled={
                  !info.available ||
                  locked ||
                  output.isPending ||
                  (!code && !item)
                }
                onClick={() => run()}
              >
                <span className={"run-led " + (output.isPending ? "busy" : "")} />
                {output.isPending
                  ? "RUNNING"
                  : info.mode === "assemble"
                    ? "ASSEMBLE"
                    : "RUN"}
              </button>
            )}
            {grading && (
              <button
                className="primary tab-word"
                disabled={
                  !challenge || locked || output.isPending || !info.available
                }
                onClick={() => run(true)}
              >
                {exam ? "SUBMIT EXAM" : "GRADE"}
              </button>
            )}
          </>
        )}
      </div>

      {!gallery && !pipeline && langLessons.length > 0 && (
        <div className="master-progress-bar" aria-label="Course mastery progress">
          <span className="doto mp-label">
            {info.name.toUpperCase()} // {String(langDoneCount).padStart(2, "0")}/
            {String(langLessons.length).padStart(2, "0")}
          </span>
          <div className="seg-bar fill">
            {langLessons.map((l) => {
              const isDone = completedLessonIds.has(l.id);
              const isCur = item?.id === l.id;
              return (
                <button
                  key={l.id}
                  type="button"
                  title={`Ch ${String(l.module ?? 1).padStart(2, "0")}: ${l.title}${isDone ? " (Mastered)" : ""}`}
                  className={
                    "seg-cell " +
                    (isCur ? "current " : "") +
                    (isDone ? "done" : "")
                  }
                  onClick={() => {
                    navigate("Learn");
                    setLab(false);
                    setDailyRecall(false);
                    selectItem(l.id, l.language);
                  }}
                />
              );
            })}
          </div>
          <span className="doto mp-pct">{langPct}%</span>
          <span className="mono mp-eta">
            {remainingMins > 0
              ? `${remHours}H ${String(remRemMins).padStart(2, "0")}M LEFT`
              : "MASTERED"}
          </span>
        </div>
      )}

      <div className="work">
        {recallView ? (
          <DailyQueue
            language={language}
            strict={strictMode}
            progress={progress.data}
            lessons={lessons.data}
            onOpenBookPage={(book, page) => setBooksModal({ open: true, book, page })}
            onJumpLesson={(l) => {
              navigate("Learn");
              setLab(false);
              setDailyRecall(false);
              selectItem(l.id, l.language);
            }}
          />
        ) : pipeline ? (
          <Pipeline />
        ) : gallery ? (
          <Projects languages={languages} progress={progress.data} now={now} />
        ) : (
          <>
            {code ? (
              <Files
                active={file?.path ?? ""}
                open={open}
                remove={remove}
                create={(path) => save(path, "", true)}
              />
            ) : (
              <aside className="syllabus-rail scroll">
                <div className="rail-head row gap-sm">
                  <span className="mono fill">
                    {learn
                      ? `${info.name.toUpperCase()} · ${langCompletedCount}/${list?.length ?? 0}`
                      : exam
                        ? "BOSS FIGHTS"
                        : "PRACTICE DRILLS"}
                  </span>
                  {learn && language === "python" && langCompletedCount < 8 && (
                    <button
                      className="ghost micro"
                      title="Pre-mark Python Chapters 1–8 from your conversation_export.md progress"
                      disabled={task.isPending}
                      onClick={() =>
                        task.mutate(async () => {
                          const r = await api("POST /api/progress/import-python-notes", {});
                          return `Imported ${r.imported} Python notes chapters (1A–2B)`;
                        })
                      }
                    >
                      <Download /> Notes
                    </button>
                  )}
                </div>
                {learn && (
                  <SprintLauncher
                    language={language}
                    languageName={info.name}
                    progress={progress.data}
                    now={now}
                  />
                )}
                {catalog.error?.message}
                {catalog.isPending
                  ? <div className="pad-sm"><small>Loading…</small></div>
                  : !list?.length && <div className="pad-sm"><small>No entries for this language</small></div>}
                {learn
                  ? (() => {
                      const phaseMap = new Map<number, { title: string; items: Lesson[] }>();
                      for (const l of (list as Lesson[] | undefined) ?? []) {
                        const p = l.phase ?? 1;
                        const entry = phaseMap.get(p) ?? {
                          title: l.phase_title ?? `Phase ${p}`,
                          items: [],
                        };
                        entry.items.push(l);
                        phaseMap.set(p, entry);
                      }
                      return [...phaseMap.entries()]
                        .sort((a, b) => a[0] - b[0])
                        .map(([pNum, group]) => {
                          const pKey = `${language}:${pNum}`;
                          const isCollapsed = !!collapsedPhases[pKey];
                          const doneInPhase = group.items.filter((e) =>
                            progress.data?.completed.some(
                              (c) => c.id === e.id && c.kind === "lesson",
                            ),
                          ).length;
                          const pct = Math.round((doneInPhase / Math.max(1, group.items.length)) * 100);
                          return (
                            <div key={pKey} className="phase-group">
                              <button
                                type="button"
                                className="phase-toggle"
                                onClick={() =>
                                  setCollapsedPhases((prev) => ({
                                    ...prev,
                                    [pKey]: !prev[pKey],
                                  }))
                                }
                              >
                                {isCollapsed ? <ChevronRight /> : <ChevronDown />}
                                <span className="fill phase-name">{group.title}</span>
                                <span className="mono phase-cnt">
                                  {doneInPhase}/{group.items.length}
                                </span>
                              </button>
                              <div className="phase-segs" aria-hidden="true">
                                {group.items.map((e) => {
                                  const isDone = progress.data?.completed.some(
                                    (c) => c.id === e.id && c.kind === "lesson",
                                  );
                                  return (
                                    <span
                                      key={e.id}
                                      className={
                                        "phase-seg " +
                                        (item?.id === e.id ? "current " : "") +
                                        (isDone ? "done" : "")
                                      }
                                    />
                                  );
                                })}
                              </div>
                              {!isCollapsed &&
                                group.items.map((entry, idx) => {
                                  const done = progress.data?.completed.some(
                                    (c) => c.id === entry.id && c.kind === "lesson",
                                  );
                                  const qScore = progress.data?.quiz_scores?.[entry.id];
                                  return (
                                    <button
                                      key={entry.id}
                                      className="rail-item"
                                      aria-pressed={item?.id === entry.id}
                                      onClick={() => selectItem(entry.id)}
                                    >
                                      <span className={"rail-idx mono " + (done ? "ok" : "")}>
                                        {done
                                          ? "✓"
                                          : String(entry.module ?? idx + 1).padStart(2, "0")}
                                      </span>
                                      <span className="fill rail-title">{entry.title}</span>
                                      {qScore && (
                                        <span className="rail-score mono">
                                          {qScore.best}/{qScore.total}
                                        </span>
                                      )}
                                    </button>
                                  );
                                })}
                            </div>
                          );
                        });
                    })()
                  : list?.map((entry, i) => (
                      <button
                        key={entry.id}
                        className="rail-item"
                        aria-pressed={item?.id === entry.id}
                        onClick={() => selectItem(entry.id)}
                      >
                        <span className="rail-idx mono">
                          {progress.data?.completed.some(
                            (c) =>
                              c.id === entry.id &&
                              c.kind === (exam ? "boss_exam" : "practice"),
                          )
                            ? "✓"
                            : String(i + 1).padStart(2, "0")}
                        </span>
                        <span className="fill rail-title">{entry.title}</span>
                      </button>
                    ))}
                {mode === "Practice" && (
                  <div className="rail-extra col-gap">
                    <SprintLauncher
                      language={language}
                      languageName={info.name}
                      progress={progress.data}
                      now={now}
                    />
                    <div className="day-label">DUE REVIEWS · {due?.length ?? 0}</div>
                    {due?.map((r) => {
                      const ch = practice.data?.find((c) => c.id === r.practice_id);
                      return (
                        ch && (
                          <button
                            key={r.practice_id}
                            className="rail-item"
                            onClick={() =>
                              selectItem(
                                ch.id,
                                ch.languages.includes(language) ? language : ch.languages[0],
                              )
                            }
                          >
                            <span className="fill">{ch.title}</span>
                            <span className="rail-score mono">{r.streak}×</span>
                          </button>
                        )
                      );
                    })}
                    <div className="day-label">HARDCORE DEADLINES</div>
                    <div className="pad-h">
                      <Deadlines progress={progress.data} now={now} />
                    </div>
                  </div>
                )}
              </aside>
            )}

            {item ? (
              focusReader ? (
                <div className="grow column">{readerNode}</div>
              ) : (
                <Group orientation="horizontal" className="grow">
                  <Panel defaultSize={54} minSize={30} className="column">
                    {readerNode}
                  </Panel>
                  <Separator className="resize-handle" />
                  <Panel defaultSize={46} minSize={26} className="column">
                    {editorAndConsole}
                  </Panel>
                </Group>
              )
            ) : (
              editorAndConsole
            )}
          </>
        )}

        {sensei && (
          <Sensei
            key={key}
            draft={draft}
            prompt={challenge?.prompt_md}
            lectureTitle={lessonItem?.title}
            lectureMd={lessonItem?.body_md}
            highlightQuote={highlightQuote}
            clearHighlight={() => setHighlightQuote("")}
            onLoadCode={loadSnippetIntoEditor}
            close={() => show(false)}
          />
        )}
        {tracewiseOpen && (
          <TracewisePanel close={() => setTracewiseOpen(false)} />
        )}
      </div>

      {popQuizOpen && (
        <PopQuizModal
          language={language}
          languageName={info.name}
          weakSpotCount={langWeakSpots.length}
          close={() => setPopQuizOpen(false)}
        />
      )}

      {syntaxOpen && (
        <SyntaxSheet
          language={language}
          close={() => setSyntaxOpen(false)}
          onLoadCode={loadSnippetIntoEditor}
        />
      )}

      {eli5Open && (
        <Eli5GuideModal
          lessons={lessons.data ?? []}
          currentLanguage={language}
          onJumpLesson={(l) => {
            navigate("Learn");
            setLab(false);
            setDailyRecall(false);
            pick(l.language);
            choose((prev) => ({ ...prev, ["Learn" + l.language]: l.id }));
          }}
          close={() => setEli5Open(false)}
        />
      )}

      {booksModal.open && (
        <BookSearchModal
          initialBook={booksModal.book}
          initialPage={booksModal.page}
          defaultFolder={
            ["python", "rust", "c", "cpp"].includes(language) ? language : "all"
          }
          close={() => setBooksModal({ open: false })}
          onAskAi={(quote) => askAboutHighlight(quote)}
        />
      )}

      <CommandPalette
        open={paletteOpen}
        close={() => setPaletteOpen(false)}
        lessons={lessons.data ?? []}
        languages={languages}
        onPickLesson={(l) => {
          navigate("Learn");
          setLab(false);
          setDailyRecall(false);
          pick(l.language);
          choose((prev) => ({ ...prev, ["Learn" + l.language]: l.id }));
        }}
        onAction={(act) => {
          if (act === "pop-quiz") setPopQuizOpen(true);
          else if (act === "syntax") setSyntaxOpen(true);
          else if (act === "eli5") setEli5Open(true);
          else if (act === "books") setBooksModal({ open: true });
          else if (act === "daily-recall") { navigate("Learn"); setLab(false); setDailyRecall(true); }
          else if (act === "strict") setStrictMode((v) => !v);
          else if (act === "predict") setPredictMode((v) => !v);
          else if (act === "ai") { setTracewiseOpen(false); show((v) => !v); }
          else if (act === "tracewise") { show(false); setTracewiseOpen((v) => !v); }
          else if (act === "focus") { navigate("Learn"); setLab(false); setDailyRecall(false); setFocusReader((v) => !v); }
          else if (act === "sprint-2d" || act === "sprint-3d" || act === "sprint-5d") {
            const d = act === "sprint-2d" ? 2 : act === "sprint-3d" ? 3 : 5;
            void api("POST /api/sprints/start", {
              language,
              days: d,
              sync_desktop: true,
            }).then(refresh);
          }
        }}
      />

      <footer className="status-footer">
        <span className="footer-mode">{mode}</span>
        <span>{info.name}</span>
        <span className="dot-sep">·</span>
        <span>{source.split("\n").length} lines</span>
        {progress.data?.study_minutes_today ? (
          <>
            <span className="dot-sep">·</span>
            <span>{progress.data.study_minutes_today}m studied today</span>
          </>
        ) : null}
        <span className="fill" />
        <span>{health.data?.status ?? health.error?.message}</span>
        <span className="dot-sep">·</span>
        <span>UTF-8</span>
      </footer>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <App />
  </QueryClientProvider>,
);
