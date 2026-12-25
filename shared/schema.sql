-- SQLite 3.37+. Bootstrap an empty database before accepting requests.
-- Apply foreign_keys and busy_timeout on every connection. Times are Unix ms UTC.
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 2000;
PRAGMA journal_mode = WAL;
BEGIN IMMEDIATE;

-- Durable identities. Keep retired IDs so content upgrades preserve history.
CREATE TABLE IF NOT EXISTS targets (
    kind TEXT NOT NULL CHECK (kind IN ('lesson','practice','boss_exam','project')),
    id TEXT NOT NULL CHECK (length(id) > 0),
    completed_at INTEGER,
    PRIMARY KEY (kind, id)
) STRICT, WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS attempts (
    id TEXT PRIMARY KEY,
    kind TEXT NOT NULL CHECK (kind IN ('practice','boss_exam')),
    target_id TEXT NOT NULL,
    language TEXT NOT NULL,
    passed_tests INTEGER NOT NULL CHECK (passed_tests BETWEEN 0 AND total_tests),
    total_tests INTEGER NOT NULL CHECK (total_tests > 0),
    graded_at INTEGER NOT NULL,
    FOREIGN KEY (kind, target_id) REFERENCES targets(kind, id)
) STRICT;
CREATE INDEX IF NOT EXISTS attempts_history
    ON attempts(kind, target_id, graded_at DESC, id DESC);

CREATE TABLE IF NOT EXISTS reviews (
    practice_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL DEFAULT 'practice' CHECK (kind = 'practice'),
    streak INTEGER NOT NULL CHECK (streak >= 0),
    interval_days INTEGER NOT NULL CHECK (interval_days BETWEEN 1 AND 30),
    due_at INTEGER NOT NULL,
    FOREIGN KEY (kind, practice_id) REFERENCES targets(kind, id)
) STRICT;
CREATE INDEX IF NOT EXISTS reviews_due ON reviews(due_at, practice_id);

-- project targets are instance IDs. project_id identifies the catalog blueprint.
CREATE TABLE IF NOT EXISTS project_instances (
    instance_id TEXT PRIMARY KEY,
    kind TEXT NOT NULL DEFAULT 'project' CHECK (kind = 'project'),
    project_id TEXT NOT NULL CHECK (length(project_id) > 0),
    path TEXT NOT NULL UNIQUE CHECK (length(path) > 0 AND substr(path,1,1) <> '/'),
    created_at INTEGER NOT NULL,
    FOREIGN KEY (kind, instance_id) REFERENCES targets(kind, id)
) STRICT;

CREATE TABLE IF NOT EXISTS milestone_passes (
    instance_id TEXT NOT NULL REFERENCES project_instances(instance_id),
    milestone_id TEXT NOT NULL,
    verified_at INTEGER NOT NULL,
    PRIMARY KEY (instance_id, milestone_id)
) STRICT, WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS deadlines (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 1 AND 200),
    due_at INTEGER NOT NULL,
    created_at INTEGER NOT NULL,
    target_kind TEXT,
    target_id TEXT,
    CHECK ((target_kind IS NULL) = (target_id IS NULL)),
    FOREIGN KEY (target_kind, target_id) REFERENCES targets(kind, id)
) STRICT;
CREATE INDEX IF NOT EXISTS deadlines_due ON deadlines(due_at, id);
CREATE INDEX IF NOT EXISTS deadlines_target ON deadlines(target_kind, target_id);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id TEXT PRIMARY KEY,
    lesson_id TEXT NOT NULL,
    language TEXT NOT NULL,
    score INTEGER NOT NULL CHECK (score >= 0),
    total INTEGER NOT NULL CHECK (total > 0),
    graded_at INTEGER NOT NULL
) STRICT;
CREATE INDEX IF NOT EXISTS quiz_attempts_lesson ON quiz_attempts(lesson_id, graded_at DESC);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
) STRICT, WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS study_log (
    day_key TEXT PRIMARY KEY,
    minutes INTEGER NOT NULL CHECK (minutes >= 0)
) STRICT, WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS weak_spots (
    question_id TEXT PRIMARY KEY,
    lesson_id TEXT NOT NULL,
    language TEXT NOT NULL,
    topic TEXT NOT NULL,
    misses INTEGER NOT NULL CHECK (misses >= 0),
    streak INTEGER NOT NULL CHECK (streak >= 0),
    updated_at INTEGER NOT NULL
) STRICT;
CREATE INDEX IF NOT EXISTS weak_spots_lang ON weak_spots(language, streak, misses DESC);

CREATE TABLE IF NOT EXISTS kata_reviews (
    kata_id TEXT PRIMARY KEY,
    language TEXT NOT NULL,
    stability REAL NOT NULL CHECK (stability > 0),
    difficulty REAL NOT NULL CHECK (difficulty BETWEEN 1.0 AND 10.0),
    reps INTEGER NOT NULL CHECK (reps >= 0),
    lapses INTEGER NOT NULL CHECK (lapses >= 0),
    due_at INTEGER NOT NULL,
    last_reviewed_at INTEGER NOT NULL
) STRICT;
CREATE INDEX IF NOT EXISTS kata_reviews_due ON kata_reviews(language, due_at);

CREATE TABLE IF NOT EXISTS error_log (
    language TEXT NOT NULL,
    category TEXT NOT NULL,
    message TEXT NOT NULL,
    seen_count INTEGER NOT NULL CHECK (seen_count >= 1),
    last_seen_at INTEGER NOT NULL,
    PRIMARY KEY (language, category)
) STRICT, WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS feynman_proofs (
    lesson_id TEXT PRIMARY KEY,
    language TEXT NOT NULL,
    topic TEXT NOT NULL,
    explanation TEXT NOT NULL,
    score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
    feedback TEXT NOT NULL,
    passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
    created_at INTEGER NOT NULL
) STRICT;

PRAGMA user_version = 5;
COMMIT;
