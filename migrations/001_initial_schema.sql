CREATE TABLE IF NOT EXISTS person (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS category (
    id   INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS period (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    start_datetime TEXT NOT NULL,
    end_datetime   TEXT NOT NULL,
    salary_a       REAL NOT NULL,
    salary_b       REAL NOT NULL,
    share_a        REAL NOT NULL,
    share_b        REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS template (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    description      TEXT NOT NULL,
    amount           REAL NOT NULL,
    category_id      INTEGER NOT NULL REFERENCES category(id),
    notes            TEXT,
    split_mode       TEXT NOT NULL DEFAULT 'draagkracht',
    override_share_a REAL,
    override_share_b REAL,
    active           INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS period_line (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    period_id        INTEGER NOT NULL REFERENCES period(id),
    template_id      INTEGER REFERENCES template(id),
    description      TEXT NOT NULL,
    amount           REAL NOT NULL,
    category_id      INTEGER NOT NULL REFERENCES category(id),
    notes            TEXT,
    split_mode       TEXT NOT NULL DEFAULT 'draagkracht',
    override_share_a REAL,
    override_share_b REAL,
    payer_person_id  INTEGER REFERENCES person(id),
    paid_status      INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS schema_migration (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    filename   TEXT NOT NULL UNIQUE,
    applied_at TEXT NOT NULL
);
