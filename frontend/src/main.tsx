import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import {
  QueryClientProvider,
  useQuery,
  useMutation,
} from "@tanstack/react-query";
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
  BuiltinsTable,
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
import "@fontsource/barlow-condensed/latin-800-italic.css";
import "@fontsource/jetbrains-mono/latin-400.css";
import "./style.css";
import { Console } from "./Console";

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
      <main className="pad">
        <h1>Phantom Forge</h1>
        {registry.isPending ? (
          "Loading toolchains…"
        ) : (
          <>
            {registry.error?.message || "No languages available"}{" "}
            <button onClick={() => registry.refetch()}>Retry</button>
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
  const [skin, theme] = useState(localStorage.getItem("skin") || "P5R Phantom");
  const [sensei, show] = useState(false),
    [tracewiseOpen, setTracewiseOpen] = useState(false),
    [popQuizOpen, setPopQuizOpen] = useState(false);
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
  const [terminal, panel] = useState<"output" | "shell" | "stdin">("output");
  const now = useNow();

  const health = useQuery({
    queryKey: ["health"],
    queryFn: ({ signal }) => api("GET /api/health", undefined, signal),
  });
  const progress = useQuery({
    queryKey: ["GET /api/progress"],
    queryFn: ({ signal }) => api("GET /api/progress", undefined, signal),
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
    pipeline = learn && lab;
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
    }): Promise<Grade | RunResult> => {
      const submission = { language: request.language, source: request.source };
      if (!request.grade)
        return api("POST /api/run", {
          ...submission,
          opt_level: request.opt_level,
          stdin: request.stdin,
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
    panel("output");
    output.mutate({ key, source, language, grade, opt_level, stdin });
  }
  function edit(text: string) {
    update((old) => ({ ...old, [key]: text }));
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
  const nextDeadline = progress.data?.deadlines.find(
    (d) => !d.completed_at && Date.parse(d.due_at) - now <= 86400000,
  );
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

  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if (!(e.ctrlKey || e.metaKey) || !code) return;
      if (e.key === "s") {
        e.preventDefault();
        if (file && !task.isPending) save(file.path, source);
        else document.querySelector<HTMLInputElement>("#filename")?.focus();
      }
      if (e.key === "Enter" && !output.isPending && info.available) run();
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  });

  return (
    <main className={skin === "P5R Phantom" ? "phantom" : "obsidian"}>
      <header>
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
        <nav>
          {(Object.keys(modes) as (keyof typeof modes)[]).map((m) => {
            const Icon = modes[m];
            return (
              <button
                key={m}
                aria-pressed={mode === m}
                onClick={() => {
                  navigate(m);
                  panel("output");
                }}
              >
                <Icon />
                {m}
              </button>
            );
          })}
        </nav>
        <select
          aria-label="Visual skin"
          value={skin}
          onChange={(e) => {
            theme(e.target.value);
            localStorage.setItem("skin", e.target.value);
          }}
        >
          <option>P5R Phantom</option>
          <option>Obsidian Precision</option>
        </select>
        <button
          aria-pressed={tracewiseOpen}
          onClick={() => {
            setTracewiseOpen(!tracewiseOpen);
            if (!tracewiseOpen) show(false);
          }}
        >
          <GitBranch /> Tracewise
          {progress.data?.completed.length ? (
            <span className="pill">{progress.data.completed.length}</span>
          ) : null}
        </button>
        <button
          aria-pressed={sensei}
          onClick={() => {
            show(!sensei);
            if (!sensei) setTracewiseOpen(false);
          }}
        >
          <MessageSquareCode /> Local AI
        </button>
      </header>
      {(task.error || task.data || progress.error || task.isPending) && (
        <div role="status" className="notice">
          {task.isPending
            ? "Working…"
            : task.error?.message || task.data || progress.error?.message}
          <button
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
          Delete {removePath} and discard its draft?
          <button onClick={() => remove("")}>Cancel</button>
          <button
            className="primary"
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
      )}
      <div className="bar tools">
        {learn && (
          <>
            <button aria-pressed={!lab} onClick={() => setLab(false)}>
              10-Module Track
            </button>
            <button aria-pressed={lab} onClick={() => setLab(true)}>
              Pipeline Lab
            </button>
          </>
        )}
        {projects && (
          <>
            <button aria-pressed={!boss} onClick={() => setBoss(false)}>
              Blueprints
            </button>
            <button aria-pressed={boss} onClick={() => setBoss(true)}>
              <Swords /> Boss Exams
            </button>
          </>
        )}
        {!gallery && !pipeline && (
          <>
            <select
              aria-label="Language"
              value={language}
              onChange={(e) => pick(e.target.value as Language)}
            >
              {languages.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name}
                </option>
              ))}
            </select>
            {(learn || mode === "Practice") && (
              <button
                onClick={() => setPopQuizOpen(true)}
                title="Timed 5-question rapid-fire quiz across all 10 modules"
              >
                <Zap /> Rapid Test Me
              </button>
            )}
            {code && (
              <>
                <select
                  aria-label="Optimization"
                  value={opt_level}
                  disabled={info.opt_levels.length < 2}
                  onChange={(e) => level(e.target.value as OptLevel)}
                >
                  {(info.opt_levels.length ? info.opt_levels : ["-O0"]).map(
                    (o) => (
                      <option key={o}>{o}</option>
                    ),
                  )}
                </select>
                <button
                  aria-pressed={scanning}
                  disabled={!info.xray}
                  onClick={() => {
                    hover(null);
                    xray(!ray);
                  }}
                >
                  <ScanLine /> X-Ray
                </button>
                <button
                  aria-pressed={debug && info.debug}
                  disabled={!info.debug}
                  onClick={() => step(!debug)}
                >
                  <Cpu /> CPU Stepper
                </button>
              </>
            )}
            {!code && (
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
              />
            )}
            <span className="fill" />
            {nextDeadline && (
              <button
                className="calling"
                title={nextDeadline.title}
                onClick={() => {
                  navigate("Practice");
                  panel("output");
                }}
              >
                {Date.parse(nextDeadline.due_at) < now ? "Overdue" : "Due soon"}{" "}
                · {nextDeadline.title}
              </button>
            )}
            {!info.available && "Missing " + info.missing_tools.join(", ")}
            <button
              className={grading ? "" : "primary"}
              disabled={
                !info.available ||
                locked ||
                output.isPending ||
                (!code && !item)
              }
              onClick={() => run()}
            >
              <Play />
              {output.isPending
                ? "Running…"
                : info.mode === "compile"
                  ? "Compile & Run"
                  : info.mode === "assemble"
                    ? "Assemble & Run"
                    : "Run"}
            </button>
            {grading && (
              <button
                className="primary"
                disabled={
                  !challenge || locked || output.isPending || !info.available
                }
                onClick={() => run(true)}
              >
                {exam ? "Submit exam" : "Grade"}
              </button>
            )}
          </>
        )}
      </div>
      <div className="work">
        {pipeline ? (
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
              <aside>
                <div className="bar">
                  <h3 className="fill">
                    {learn
                      ? `${info.name} · ${langCompletedCount}/${list?.length ?? 0}`
                      : exam
                        ? "Boss Fight"
                        : "Practice drills"}
                  </h3>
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
                  ? "Loading…"
                  : !list?.length && "No entries for this language"}
                {learn
                  ? ([1, 2, 3] as const).map((dayNum) => {
                      const dayLessons = (list as Lesson[] | undefined)?.filter(
                        (l) => (l.day ?? 1) === dayNum,
                      );
                      if (!dayLessons?.length) return null;
                      return (
                        <div key={dayNum}>
                          <div className="day-head">
                            DAY {dayNum} ·{" "}
                            {dayNum === 1
                              ? "FOUNDATIONS"
                              : dayNum === 2
                                ? "INTERMEDIATE"
                                : "MASTERY & CAPSTONE"}
                          </div>
                          {dayLessons.map((entry, idx) => {
                            const done = progress.data?.completed.some(
                              (c) => c.id === entry.id && c.kind === "lesson",
                            );
                            const qScore = progress.data?.quiz_scores?.[entry.id];
                            return (
                              <button
                                key={entry.id}
                                className="entry"
                                aria-pressed={item?.id === entry.id}
                                onClick={() => selectItem(entry.id)}
                              >
                                <small>
                                  {done
                                    ? "✓"
                                    : String(entry.module ?? idx + 1).padStart(
                                        2,
                                        "0",
                                      )}
                                </small>
                                <span className="fill">{entry.title}</span>
                                {qScore && (
                                  <span className="pill">
                                    {qScore.best}/{qScore.total}
                                  </span>
                                )}
                              </button>
                            );
                          })}
                        </div>
                      );
                    })
                  : list?.map((entry, i) => (
                      <button
                        key={entry.id}
                        className="entry"
                        aria-pressed={item?.id === entry.id}
                        onClick={() => selectItem(entry.id)}
                      >
                        <small>
                          {progress.data?.completed.some(
                            (c) =>
                              c.id === entry.id &&
                              c.kind === (exam ? "boss_exam" : "practice"),
                          )
                            ? "✓"
                            : String(i + 1).padStart(2, "0")}
                        </small>
                        {entry.title}
                      </button>
                    ))}
                {mode === "Practice" && (
                  <div className="pad col-gap">
                    <SprintLauncher
                      language={language}
                      languageName={info.name}
                      progress={progress.data}
                      now={now}
                    />
                    <h3>Due reviews / {due?.length ?? 0}</h3>
                    {due?.map((r) => {
                      const ch = practice.data?.find(
                        (c) => c.id === r.practice_id,
                      );
                      return (
                        ch && (
                          <button
                            key={r.practice_id}
                            onClick={() =>
                              selectItem(
                                ch.id,
                                ch.languages.includes(language)
                                  ? language
                                  : ch.languages[0],
                              )
                            }
                          >
                            {ch.title} · {r.streak} streak
                          </button>
                        )
                      );
                    })}
                    <h3>Hardcore Deadlines</h3>
                    <Deadlines progress={progress.data} now={now} />
                  </div>
                )}
              </aside>
            )}
            {item && (
              <section className="reader scroll pad">
                {lessonItem && (
                  <div className="row gap-sm wrap lecture-meta">
                    <span className="pill">
                      MODULE {lessonItem.module ?? 1}
                    </span>
                    <span className="pill">DAY {lessonItem.day ?? 1}</span>
                    {lessonItem.sprint_minutes && (
                      <span className="pill">
                        {lessonItem.sprint_minutes}m SPRINT
                      </span>
                    )}
                    <button
                      onClick={() => {
                        setTracewiseOpen(false);
                        show(true);
                      }}
                    >
                      <MessageSquareCode /> Ask Local AI about this lecture
                    </button>
                  </div>
                )}
                <h1>{item.title}</h1>
                {lessonItem?.summary && (
                  <p className="lecture-summary">{lessonItem.summary}</p>
                )}
                <Reader
                  text={"body_md" in item ? item.body_md : item.prompt_md}
                />
                {lessonItem && (
                  <>
                    <BuiltinsTable builtins={lessonItem.builtins} />
                    <CheckpointQuiz
                      lessonId={lessonItem.id}
                      language={lessonItem.language}
                      questions={lessonItem.quiz}
                    />
                    <div className="row gap-sm pad-top">
                      <button
                        className="primary"
                        disabled={task.isPending}
                        onClick={() =>
                          task.mutate(async () => {
                            await api("POST /api/progress", {
                              lesson_id: item.id,
                            });
                            return "Lesson complete · Synced";
                          })
                        }
                      >
                        Mark Complete
                      </button>
                      <button onClick={() => setPopQuizOpen(true)}>
                        <Zap /> Keep Testing Me (Pop-Quiz)
                      </button>
                    </div>
                  </>
                )}
                {challenge && (
                  <>
                    <b>{challenge.difficulty}</b>
                    {challenge.examples.map((ex, i) => (
                      <div key={i}>
                        <h3>Input</h3>
                        <pre>{ex.stdin}</pre>
                        <h3>Expected output</h3>
                        <pre>{ex.stdout}</pre>
                      </div>
                    ))}
                    <button
                      onClick={() => {
                        setTracewiseOpen(false);
                        show(true);
                      }}
                    >
                      Socratic hints / Local AI
                    </button>
                  </>
                )}
              </section>
            )}
            <section className="column grow">
              <div className="split grow">
                <section className="column grow">
                  <div className="bar tab">
                    <FileCode2 />
                    <span className="fill">
                      {code ? (file?.path ?? "Scratch") : item?.title}
                      {code && dirty ? " ●" : ""}
                    </span>
                    {code && (
                      <>
                        {file ? (
                          <button
                            onClick={() => opened(undefined)}
                            disabled={task.isPending}
                          >
                            Scratch
                          </button>
                        ) : (
                          <input
                            id="filename"
                            placeholder="Save as…"
                            value={saveAs}
                            onChange={(e) => name(e.target.value)}
                          />
                        )}
                        <button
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
                    <div className="bar">
                      <h3>X-Ray / Intel x86-64</h3>
                      {scan.isFetching && "Compiling…"}
                    </div>
                    {scan.error?.message}
                    {scan.data?.diagnostics.map((d, i) => (
                      <p key={i}>{d.message}</p>
                    ))}
                    {scan.data?.assembly.map((row, i) => (
                      <div
                        key={i}
                        className={
                          "asm " +
                          (line && row.source_line === line ? "linked" : "")
                        }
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
                result={result}
                pending={!!current && output.isPending}
                error={current ? output.error : null}
              />
            </section>
          </>
        )}
        {sensei && (
          <Sensei
            key={key}
            draft={draft}
            prompt={challenge?.prompt_md}
            lectureTitle={lessonItem?.title}
            lectureMd={lessonItem?.body_md}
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
          close={() => setPopQuizOpen(false)}
        />
      )}
      <footer>
        <strong>{mode}</strong>
        {(gallery || pipeline) && "Code draft · "}
        {info.name}　/　{source.split("\n").length} lines
        {progress.data?.study_minutes_today ? (
          <>　·　{progress.data.study_minutes_today}m studied today</>
        ) : null}
        <span className="fill" />
        {health.data?.status ?? health.error?.message}　 UTF-8　 LF
      </footer>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <App />
  </QueryClientProvider>,
);
