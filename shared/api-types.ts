// Phantom Forge v1. JSON wire types. Optional fields may be omitted.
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
export interface Lesson {
  id: string
  title: string
  language: Language
  body_md: string
  starter: string
  order: number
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
export interface Progress {
  completed: (Target & { completed_at: Timestamp })[]
  reviews: Review[]
  projects: (ProjectInstance & { verified_milestones: string[] })[]
  deadlines: Deadline[]
}
export type SenseiRequest = {
  language: Language
  source: string
  question?: string
  stderr?: string
  diagnostics?: Diagnostic[]
} & (
  | { mode: "hint"; tier: 1 | 2 | 3 }
  | { mode: "explain" | "review"; tier?: never }
)
export interface SenseiResult {
  provider: "ollama" | "fallback"
  model: "qwen3-coder:latest" | null
  answer: string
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
  "POST /api/deadlines": Endpoint<DeadlineInput, Deadline>
  "POST /api/deadlines/sync-desktop": Endpoint<Record<string, never>, {
    written: number; triggered: boolean; warning?: string
  }>
  "POST /api/sensei": Endpoint<SenseiRequest, SenseiResult>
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
