
PRAGMA foreign_keys = ON;

-- 1. User table
CREATE TABLE IF NOT EXISTS User (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (
        role IN ('PARTICIPANT', 'CHECKER', 'ORGANIZER')
    ),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 2. Event table
CREATE TABLE IF NOT EXISTS Event (
    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT,
    event_date DATE NOT NULL,
    location TEXT,
    created_by INTEGER NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES User(user_id)
);

-- 3. Session table
CREATE TABLE IF NOT EXISTS Session (
    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id INTEGER NOT NULL,
    session_name TEXT NOT NULL,
    start_time DATETIME NOT NULL,
    end_time DATETIME NOT NULL,
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    FOREIGN KEY (event_id) REFERENCES Event(event_id)
);

-- 4. Registration table
CREATE TABLE IF NOT EXISTS Registration (
    registration_id INTEGER PRIMARY KEY AUTOINCREMENT,
    participant_id INTEGER NOT NULL,
    session_id INTEGER NOT NULL,
    registered_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'REGISTERED'
        CHECK (status IN ('REGISTERED', 'CANCELLED')),
    UNIQUE (participant_id, session_id),
    FOREIGN KEY (participant_id) REFERENCES User(user_id),
    FOREIGN KEY (session_id) REFERENCES Session(session_id)
);

-- 5. Participant Code table
CREATE TABLE IF NOT EXISTS Participant_Code (
    code_id INTEGER PRIMARY KEY AUTOINCREMENT,
    participant_id INTEGER NOT NULL,
    session_id INTEGER NOT NULL,
    code TEXT NOT NULL UNIQUE,
    expires_at DATETIME NOT NULL,
    is_revoked INTEGER NOT NULL DEFAULT 0
        CHECK (is_revoked IN (0, 1)),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (participant_id) REFERENCES User(user_id),
    FOREIGN KEY (session_id) REFERENCES Session(session_id)
);

-- 6. Checkin table
CREATE TABLE IF NOT EXISTS Checkin (
    checkin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    participant_id INTEGER NOT NULL,
    session_id INTEGER NOT NULL,
    checked_in_by INTEGER NOT NULL,
    checkin_time DATETIME DEFAULT CURRENT_TIMESTAMP,
    code_id INTEGER,
    UNIQUE (participant_id, session_id),
    FOREIGN KEY (participant_id) REFERENCES User(user_id),
    FOREIGN KEY (session_id) REFERENCES Session(session_id),
    FOREIGN KEY (checked_in_by) REFERENCES User(user_id),
    FOREIGN KEY (code_id) REFERENCES Participant_Code(code_id)
);

-- 7. Audit Entry table
CREATE TABLE IF NOT EXISTS Audit_Entry (
    audit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id INTEGER,
    action TEXT NOT NULL,
    entity_type TEXT NOT NULL,
    entity_id INTEGER,
    old_value TEXT,
    new_value TEXT,
    result TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (actor_id) REFERENCES User(user_id)
);

-- Indexes for faster lookups
CREATE INDEX IF NOT EXISTS idx_registration_session
ON Registration(session_id);

CREATE INDEX IF NOT EXISTS idx_checkin_session
ON Checkin(session_id);

CREATE INDEX IF NOT EXISTS idx_audit_created_at
ON Audit_Entry(created_at);
