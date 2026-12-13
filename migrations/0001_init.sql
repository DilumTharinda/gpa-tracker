-- migrations/0001_init.sql
CREATE TABLE IF NOT EXISTS settings (
  id                    INTEGER PRIMARY KEY CHECK (id = 1),
  degree_track          TEXT NOT NULL DEFAULT 'HONS_IT' CHECK (degree_track IN ('BSC_IT','HONS_IT')),
  entry_academic_year   INTEGER,
  count_nongpa_credits  INTEGER NOT NULL DEFAULT 0 CHECK (count_nongpa_credits IN (0,1)),
  updated_at            TEXT NOT NULL DEFAULT (datetime('now'))
);
INSERT OR IGNORE INTO settings (id) VALUES (1);

CREATE TABLE IF NOT EXISTS courses (
  code        TEXT PRIMARY KEY,
  title       TEXT NOT NULL,
  level       INTEGER NOT NULL CHECK (level BETWEEN 1 AND 4),
  sem_digit   INTEGER NOT NULL CHECK (sem_digit BETWEEN 1 AND 4),
  credits     INTEGER NOT NULL CHECK (credits > 0),
  status      TEXT NOT NULL CHECK (status IN ('C','O','A')),
  counts_gpa  INTEGER NOT NULL DEFAULT 1 CHECK (counts_gpa IN (0,1)),
  is_custom   INTEGER NOT NULL DEFAULT 0 CHECK (is_custom IN (0,1))
);

CREATE TABLE IF NOT EXISTS results (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  course_code    TEXT NOT NULL REFERENCES courses(code),
  grade          TEXT NOT NULL CHECK (grade IN ('A+','A','A-','B+','B','B-','C+','C','C-','D+','D','E')),
  attempt        INTEGER NOT NULL DEFAULT 1 CHECK (attempt >= 1),
  academic_year  TEXT,
  semester_taken INTEGER CHECK (semester_taken BETWEEN 1 AND 8),
  created_at     TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (course_code, attempt)
);
CREATE INDEX IF NOT EXISTS idx_results_course ON results(course_code);

