// Phantom Forge v2. JSON wire types. Optional fields may be omitted.
export type Language = "c" | "cpp" | "rust" | "python" | "javascript" | "asm_x86_64"
export type OptLevel = "-O0" | "-O2" | "-O3"
export type Timestamp = string // RFC 3339 UTC with milliseconds
export type Hex = `0x${string}`
export interface Problem {
  type: string
  title: string
  status: number
  detail: string
  instance: string
  request_id: string
  errors?: { field: string; code: string; message: string }[]
}
export interface Health {
  status: "ok" | "degraded"
  api_version: 1
  version: string
}
export interface LanguageInfo {
  id: Language
  name: string
  extensions: string[]
  mode: "interpret" | "compile" | "assemble"
  available: boolean
  missing_tools: string[]
  opt_levels: OptLevel[]
  xray: boolean
  debug: boolean
  example: string
}
export interface Diagnostic {
  severity: "error" | "warning" | "note"
  message: string
  line: number | null
  col: number | null
}
export interface Submission {
  language: Language
  source: string
}
export interface RunRequest extends Submission {
  opt_level?: OptLevel
  stdin?: string
  timeout_ms?: number
  strict?: boolean
}
export interface RunResult {
  stage: "compile" | "assemble" | "link" | "execute"
  stdout: string
  stderr: string
  exit_code: number | null
  signal: number | null
  duration_ms: number
  timed_out: boolean
  truncated: boolean
  strict?: boolean
  diagnostics: Diagnostic[]
}
export interface XrayRequest extends Submission {
  language: "c" | "cpp" | "rust"
  opt_level?: OptLevel
}
export interface XrayResult {
  assembly: { text: string; source_line: number | null }[]
  diagnostics: Diagnostic[]
}
export interface DebugRequest extends Submission {
  language: "c" | "asm_x86_64"
  stdin?: string
  steps?: number
}
export type Register =
  | "rax" | "rbx" | "rcx" | "rdx" | "rsi" | "rdi" | "rbp" | "rsp"
  | "r8" | "r9" | "r10" | "r11" | "r12" | "r13" | "r14" | "r15"
  | "rip" | "eflags"
export interface Snapshot {
  step: number
  line: number | null
  instruction: string
  registers: Record<Register, Hex | null>
  stack: { address: Hex; value: Hex | null }[]
}
export interface DebugResult {
  snapshots: Snapshot[]
  stop: "limit" | "exited" | "signal" | "timeout" | "build_error"
  exit_code: number | null
  diagnostics: Diagnostic[]
}
export interface Token {
  kind: string
  text: string
  line: number
  col: number
}
export interface AstNode {
  kind: string
  value?: string
  children: AstNode[]
  line: number
  col: number
}
export interface PipelineResult {
  tokens: Token[]
  ast: AstNode | null
  bytecode: { op: "push" | "load" | "store" | "add" | "sub" | "mul" | "print"; arg?: string }[]
  trace: { pc: number; stack: number[]; locals: Record<string, number> }[]
  stdout: string
  assembly: string
  diagnostics: Diagnostic[]
}
export interface PageQuery { cursor?: string; limit?: number }
export interface Page<T> { items: T[]; next_cursor: string | null }
export interface FileEntry {
  path: string
  kind: "file" | "directory"
  size_bytes: number | null
  modified_at: Timestamp
}
export interface WorkspaceFile { path: string; content: string }
export interface BuiltinRef {
  name: string
  signature: string
  summary: string
}
export interface QuizQuestion {
  id: string
  kind: "predict" | "bug" | "concept"
  question: string
  code?: string
  options: string[]
}
export interface PopQuizQuestion extends QuizQuestion {
  lesson_id: string
  lesson_title: string
  module: number
}
export interface QuizGradeRequest {
  lesson_id?: string
  language: Language
  answers: { question_id: string; selected: number }[]
}
export interface QuizGradeResult {
  score: number
  total: number
  passed: boolean
  lesson_completed: boolean
  results: {
    question_id: string
    correct: boolean
    expected: number
    explanation: string
  }[]
}
export interface SyntaxDrill {
  prompt: string
  broken_code: string
  expected_stdout: string
}
export interface WeakSpot {
  question_id: string
  lesson_id: string
  language: Language
  topic: string
  misses: number
  streak: number
}
export interface KataFsrsState {
  status: "new" | "due" | "scheduled"
  stability: number
  difficulty: number
  reps: number
  lapses: number
  due_at: Timestamp | null
  interval_days: number
}
export interface Kata {
  id: string
  title: string
  language: Language
  phase: number
  topic: string
  prompt_md: string
  signature_hint: string
  starter: string
  target_seconds: number
  examples: { stdin: string; stdout: string }[]
  fsrs: KataFsrsState
}
export interface KataGradeResult {
  kata_id: string
  passed: boolean
  passed_tests: number
  total_tests: number
  feedback: string
  diagnostics: Diagnostic[]
  fsrs: KataFsrsState
}
export interface ErrorPattern {
  language: Language
  category: string
  message: string
  seen_count: number
  last_seen_at: Timestamp
}
export interface CustomDrill {
  title: string
  language: Language
  topic: string
  based_on: string
  prompt_md: string
  broken_code: string
  expected_stdout: string
  hint: string
  provider: "ollama" | "openai" | "fallback"
}
export interface BookEntry {
  title?: string
  filename: string
  folder: string
  pages?: number
  chunks: number
  chars: number
}
export interface LibraryStatus {
  library_dir: string
  book_count: number
  total_chunks: number
  total_pages?: number
  books: BookEntry[]
}
export interface BookSearchHit {
  title: string
  folder: string
  page: number
  snippet: string
}
export interface BookPageData {
  title: string
  folder: string
  page: number
  total_pages: number
  content: string
}
export interface BookRef {
  book: string
  folder: string
  page: number
  excerpt: string
}
export interface GoldenRule {
  id: string
  language: string
  book: string
  folder: string
  page: number
  rule: string
  takeaway: string
}
export interface FeynmanProof {
  lesson_id: string
  language: Language
  topic: string
  explanation: string
  score: number
  feedback: string
  passed: boolean
  created_at: Timestamp
}
export interface MemoryBinding {
  name: string
  value: string
  type_name: string
  addr: string
  mut_kind: "owned" | "shared_ref" | "mut_ref" | "moved" | "heap_ptr" | "value"
  shared_with?: string[]
}
export interface MemoryStep {
  step: number
  line: number
  code: string
  stack: MemoryBinding[]
  heap: { addr: string; label: string; value: string; refs: number }[]
  note?: string
}
export interface MemoryTraceResult {
  language: Language
  mode: "python_trace" | "rust_ownership" | "c_stack"
  steps: MemoryStep[]
  stdout: string
  stderr: string
}
export interface Lesson {
  id: string
  title: string
  language: Language
  body_md: string
  starter: string
  order: number
  module?: number
  phase?: number
  phase_title?: string
  day?: 1 | 2 | 3 | 4 | 5
  sprint_minutes?: number
  summary?: string
  builtins?: BuiltinRef[]
  syntax_drill?: SyntaxDrill
  quiz?: QuizQuestion[]
}
export interface Challenge {
  id: string
  title: string
  prompt_md: string
  languages: Language[]
  starter: Partial<Record<Language, string>>
  examples: { stdin: string; stdout: string }[]
  difficulty: string
  time_limit_minutes?: number
}
export interface Grade {
  attempt_id: string
  passed: boolean
  passed_tests: number
  total_tests: number
  feedback: string
  diagnostics: Diagnostic[]
}
export interface Review {
  practice_id: string
  streak: number
  interval_days: number
  due_at: Timestamp
}
export interface Project {
  id: string
  title: string
  description_md: string
  language: Language
  milestones: { id: string; title: string; instructions_md: string }[]
}
export interface ProjectInstance {
  instance_id: string
  project_id: string
  path: string
}
export interface Target { kind: "lesson" | "practice" | "boss_exam" | "project"; id: string }
export interface DeadlineInput {
  title: string
  due_at: Timestamp
  target?: Target
}
export interface Deadline extends DeadlineInput {
  id: string
  completed_at: Timestamp | null
}
export interface ActiveSprint {
  language: Language
  days: 2 | 3 | 5
  started_at: Timestamp
  ends_at: Timestamp
}
export interface Progress {
  completed: (Target & { completed_at: Timestamp })[]
  reviews: Review[]
  projects: (ProjectInstance & { verified_milestones: string[] })[]
  deadlines: Deadline[]
  quiz_scores?: Record<string, { best: number; total: number; attempts: number }>
  weak_spots?: WeakSpot[]
  top_errors?: ErrorPattern[]
  feynman_proofs?: FeynmanProof[]
  due_katas_count?: number
  study_minutes_today?: number
  active_sprint?: ActiveSprint | null
}
export interface SprintStartRequest {
  language: Language
  days: 2 | 3 | 5
  sync_desktop?: boolean
}
export interface SprintStartResult {
  language: Language
  days: 2 | 3 | 5
  created: number
  deadlines: Deadline[]
  desktop_synced: boolean
  active_sprint: ActiveSprint
}
export interface ChatTurn {
  role: "user" | "assistant"
  content: string
}
export interface AiStatus {
  connected: boolean
  provider: "ollama" | "openai"
  endpoint: string
  model: string
  models: string[]
  hint?: string
}
export interface AiConfigRequest {
  provider: "ollama" | "openai"
  endpoint: string
  model: string
}
export type SenseiRequest = {
  language: Language
  source: string
  question?: string
  stderr?: string
  diagnostics?: Diagnostic[]
  lecture_title?: string
  lecture_md?: string
  history?: ChatTurn[]
  socratic?: boolean
} & (
  | { mode: "hint"; tier: 1 | 2 | 3 }
  | { mode: "explain" | "review" | "chat"; tier?: never }
)
export interface SenseiResult {
  provider: "ollama" | "openai" | "fallback"
  model: string | null
  answer: string
}
export interface TracewiseStatus {
  gh_available: boolean
  gh_user: string | null
  gist_id: string
  gist_url: string | null
  auto_sync: boolean
  last_synced: Timestamp | null
  mapped_pads: number
  study_minutes: number
  tracewise_url: string
}
export interface TracewiseConfigRequest {
  gist_id?: string
  token?: string
  auto_sync?: boolean
}
export interface TracewiseSyncResult {
  gist_id: string
  html_url: string
  pushed_pads: number
  merged_remote_pads: number
  synced_at: Timestamp
}
export interface TracewisePullResult {
  imported_lessons: number
  remote_pads: number
  synced_at: Timestamp
}

// Input is GET/DELETE query parameters or PUT/POST JSON. void means absent.
type Endpoint<Input, Output> = { input: Input; output: Output }
export interface Api {
  "GET /api/health": Endpoint<void, Health>
  "GET /api/languages": Endpoint<void, { languages: LanguageInfo[] }>
  "POST /api/run": Endpoint<RunRequest, RunResult>
  "POST /api/xray": Endpoint<XrayRequest, XrayResult>
  "POST /api/debug/step": Endpoint<DebugRequest, DebugResult>
  "POST /api/pipeline": Endpoint<{ source: string }, PipelineResult>
  "GET /api/files": Endpoint<PageQuery & { path?: string }, Page<FileEntry>>
  "GET /api/file": Endpoint<{ path: string }, WorkspaceFile>
  "PUT /api/file": Endpoint<WorkspaceFile, WorkspaceFile>
  "DELETE /api/file": Endpoint<{ path: string }, void>
  "GET /api/curriculum": Endpoint<PageQuery, Page<Lesson>>
  "GET /api/practice": Endpoint<PageQuery, Page<Challenge>>
  "POST /api/practice/grade": Endpoint<Submission & { practice_id: string }, Grade & { review: Review }>
  "GET /api/projects": Endpoint<PageQuery, Page<Project>>
  "POST /api/projects/scaffold": Endpoint<{ project_id: string; path: string }, ProjectInstance>
  "POST /api/projects/milestone/verify": Endpoint<
    { instance_id: string; milestone_id: string }, { passed: boolean; feedback: string }>
  "POST /api/projects/export-git": Endpoint<{ instance_id: string }, { path: string; commit: string }>
  "GET /api/boss-exams": Endpoint<PageQuery, Page<Challenge>>
  "POST /api/boss-exams/grade": Endpoint<Submission & { exam_id: string }, Grade>
  "GET /api/progress": Endpoint<void, Progress>
  "POST /api/progress": Endpoint<{ lesson_id: string }, { completed_at: Timestamp }>
  "POST /api/progress/import-python-notes": Endpoint<Record<string, never>, { imported: number }>
  "POST /api/deadlines": Endpoint<DeadlineInput, Deadline>
  "DELETE /api/deadlines": Endpoint<{ id?: string; all?: boolean }, void>
  "POST /api/deadlines/sync-desktop": Endpoint<Record<string, never>, {
    written: number; triggered: boolean; warning?: string
  }>
  "POST /api/sprints/start": Endpoint<SprintStartRequest, SprintStartResult>
  "GET /api/quiz/pop": Endpoint<{ language: Language; count?: number }, { questions: PopQuizQuestion[] }>
  "POST /api/quiz/grade": Endpoint<QuizGradeRequest, QuizGradeResult>
  "POST /api/weak-spots/log": Endpoint<{ id: string; lesson_id: string; language: Language; topic: string }, { ok: boolean }>
  "GET /api/katas/due": Endpoint<{ language?: Language; limit?: number }, { due_count: number; total_count: number; items: Kata[] }>
  "POST /api/katas/grade": Endpoint<Submission & { kata_id: string; rating?: 1 | 2 | 3 | 4 }, KataGradeResult>
  "POST /api/katas/rate": Endpoint<{ kata_id: string; rating: 1 | 2 | 3 | 4 }, { kata_id: string; fsrs: KataFsrsState }>
  "GET /api/errors": Endpoint<{ language?: Language }, { items: ErrorPattern[] }>
  "POST /api/ai/custom-drill": Endpoint<{ language: Language }, CustomDrill>
  "GET /api/library": Endpoint<void, LibraryStatus>
  "POST /api/library/reindex": Endpoint<Record<string, never>, LibraryStatus>
  "GET /api/library/search": Endpoint<{ q: string; folder?: string; limit?: number }, { query: string; hits: BookSearchHit[] }>
  "GET /api/library/page": Endpoint<{ book: string; page: number }, BookPageData>
  "GET /api/library/refs": Endpoint<{ lesson_id: string }, { lesson_id: string; refs: BookRef[] }>
  "GET /api/library/rules": Endpoint<{ language?: string }, { items: GoldenRule[] }>
  "POST /api/feynman/grade": Endpoint<{ lesson_id: string; language: Language; topic: string; explanation: string; lecture_md?: string }, FeynmanProof>
  "POST /api/memory/trace": Endpoint<{ language: Language; source: string; stdin?: string }, MemoryTraceResult>
  "GET /api/ai/status": Endpoint<void, AiStatus>
  "POST /api/ai/config": Endpoint<AiConfigRequest, AiStatus>
  "POST /api/sensei": Endpoint<SenseiRequest, SenseiResult>
  "GET /api/tracewise/status": Endpoint<void, TracewiseStatus>
  "POST /api/tracewise/config": Endpoint<TracewiseConfigRequest, TracewiseStatus>
  "GET /api/tracewise/export": Endpoint<void, Record<string, unknown>>
  "POST /api/tracewise/sync": Endpoint<{ gist_id?: string; token?: string }, TracewiseSyncResult>
  "POST /api/tracewise/pull": Endpoint<{ gist_id?: string; token?: string }, TracewisePullResult>
}
export type Route = keyof Api
export type Input<R extends Route> = Api[R]["input"]
export type Output<R extends Route> = Api[R]["output"]

export const PTY_PATH = "/ws/pty"
export type PtyClient =
  | { type: "input"; data: string }
  | { type: "resize"; cols: number; rows: number }
  | { type: "close" }
export type PtyServer =
  | { type: "ready" }
  | { type: "output"; data: string }
  | { type: "exit"; exit_code: number | null }
  | { type: "error"; message: string }
