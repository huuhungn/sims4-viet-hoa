-- AUTOINCREMENT: ids are never reused after old rows are deleted, so lay-bao-cao.mjs can ask for "newer than the last id".
CREATE TABLE reports (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, -- UTC
  kind TEXT NOT NULL CHECK (kind IN ('dich', 'cai-dat')),
  seen TEXT NOT NULL,
  fix TEXT NOT NULL,
  place TEXT NOT NULL,
  english TEXT NOT NULL,
  release TEXT NOT NULL,
  details TEXT NOT NULL
);
CREATE INDEX reports_created_at ON reports (created_at);
