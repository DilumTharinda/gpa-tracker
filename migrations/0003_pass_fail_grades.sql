-- migrations/0003_pass_fail_grades.sql
-- Support PASS and FAIL grades for Pass/Fail GNCT units (e.g. GNCT 13212, GNCT 23212)

CREATE TABLE results_new (
  id             INTEGER PRIMARY KEY AUTOINCREMENT,
  course_code    TEXT NOT NULL REFERENCES courses(code),
  grade          TEXT NOT NULL CHECK (grade IN ('A+','A','A-','B+','B','B-','C+','C','C-','D+','D','E','PASS','FAIL')),
  attempt        INTEGER NOT NULL DEFAULT 1 CHECK (attempt >= 1),
  academic_year  TEXT,
  semester_taken INTEGER CHECK (semester_taken BETWEEN 1 AND 8),
  created_at     TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (course_code, attempt)
);

INSERT INTO results_new (id, course_code, grade, attempt, academic_year, semester_taken, created_at)
  SELECT id, course_code, grade, attempt, academic_year, semester_taken, created_at FROM results;

DROP TABLE results;
ALTER TABLE results_new RENAME TO results;
CREATE INDEX idx_results_course ON results(course_code);
