-- =============================================================================
-- schema.sql — Raw SQL Database Schema
-- University Events Management System
-- =============================================================================
-- This file provides the raw SQL equivalent of the SQLAlchemy ORM models.
-- Use with MySQL or SQLite. For MySQL, remove "AUTOINCREMENT" → AUTO_INCREMENT.
-- =============================================================================

-- Drop in safe order (children before parents)
DROP TABLE IF EXISTS feedback;
DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS waitlists;
DROP TABLE IF EXISTS registrations;
DROP TABLE IF EXISTS events;
DROP TABLE IF EXISTS associations;
DROP TABLE IF EXISTS administrators;
DROP TABLE IF EXISTS association_representatives;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS notifications;
DROP TABLE IF EXISTS users;

-- ---------------------------------------------------------------------------
-- 1. users (base table — SQLAlchemy joined-table inheritance)
-- ---------------------------------------------------------------------------
CREATE TABLE users (
    id              INTEGER     PRIMARY KEY AUTO_INCREMENT,
    type            VARCHAR(50) NOT NULL DEFAULT 'user',           -- discriminator
    username        VARCHAR(80) NOT NULL UNIQUE,
    email           VARCHAR(120) NOT NULL UNIQUE,
    full_name       VARCHAR(150) NOT NULL,
    password_hash   VARCHAR(256) NOT NULL,
    role            VARCHAR(20)  NOT NULL DEFAULT 'student',
    is_active       BOOL         NOT NULL DEFAULT 1,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login      DATETIME,
    CONSTRAINT chk_role CHECK (role IN ('student', 'association_rep', 'admin'))
);

-- ---------------------------------------------------------------------------
-- 2. students
-- ---------------------------------------------------------------------------
CREATE TABLE students (
    id              INTEGER     PRIMARY KEY,
    student_id      VARCHAR(20) UNIQUE,
    faculty         VARCHAR(100),
    year_of_study   INTEGER,
    FOREIGN KEY (id) REFERENCES users(id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- 3. associations (created before association_representatives)
-- ---------------------------------------------------------------------------
CREATE TABLE associations (
    id              INTEGER     PRIMARY KEY AUTO_INCREMENT,
    name            VARCHAR(150) NOT NULL UNIQUE,
    description     TEXT,
    logo_url        VARCHAR(255),
    status          VARCHAR(20)  NOT NULL DEFAULT 'pending',
    submitted_by    INTEGER      NOT NULL,
    approved_by     INTEGER,
    created_at      DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    approved_at     DATETIME,
    CONSTRAINT chk_assoc_status CHECK (status IN ('pending', 'approved', 'rejected')),
    FOREIGN KEY (submitted_by) REFERENCES users(id),
    FOREIGN KEY (approved_by)  REFERENCES users(id)
);

-- ---------------------------------------------------------------------------
-- 4. association_representatives
-- ---------------------------------------------------------------------------
CREATE TABLE association_representatives (
    id              INTEGER      PRIMARY KEY,
    position        VARCHAR(100),
    association_id  INTEGER,
    FOREIGN KEY (id)             REFERENCES users(id)         ON DELETE CASCADE,
    FOREIGN KEY (association_id) REFERENCES associations(id)  ON DELETE SET NULL
);

-- ---------------------------------------------------------------------------
-- 5. administrators
-- ---------------------------------------------------------------------------
CREATE TABLE administrators (
    id              INTEGER      PRIMARY KEY,
    department      VARCHAR(100),
    FOREIGN KEY (id) REFERENCES users(id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- 6. events
-- ---------------------------------------------------------------------------
CREATE TABLE events (
    id                      INTEGER      PRIMARY KEY AUTO_INCREMENT,
    title                   VARCHAR(200) NOT NULL,
    description             TEXT,
    location                VARCHAR(200),
    category                VARCHAR(100),
    banner_url              VARCHAR(255),
    start_datetime          DATETIME     NOT NULL,
    end_datetime            DATETIME     NOT NULL,
    registration_deadline   DATETIME,
    max_participants        INTEGER,
    status                  VARCHAR(20)  NOT NULL DEFAULT 'draft',
    association_id          INTEGER      NOT NULL,
    created_by              INTEGER      NOT NULL,
    approved_by             INTEGER,
    created_at              DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    approved_at             DATETIME,
    CONSTRAINT chk_event_dates CHECK (end_datetime > start_datetime),
    CONSTRAINT chk_event_status CHECK (status IN ('draft','pending','approved','rejected','cancelled')),
    FOREIGN KEY (association_id) REFERENCES associations(id),
    FOREIGN KEY (created_by)     REFERENCES users(id),
    FOREIGN KEY (approved_by)    REFERENCES users(id)
);

-- ---------------------------------------------------------------------------
-- 7. registrations
-- ---------------------------------------------------------------------------
CREATE TABLE registrations (
    id              INTEGER     PRIMARY KEY AUTO_INCREMENT,
    student_id      INTEGER     NOT NULL,
    event_id        INTEGER     NOT NULL,
    status          VARCHAR(20) NOT NULL DEFAULT 'confirmed',
    qr_code_path    VARCHAR(255),
    registered_at   DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (student_id, event_id),
    CONSTRAINT chk_reg_status CHECK (status IN ('confirmed', 'cancelled')),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (event_id)   REFERENCES events(id)   ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- 8. waitlists
-- ---------------------------------------------------------------------------
CREATE TABLE waitlists (
    id              INTEGER     PRIMARY KEY AUTO_INCREMENT,
    student_id      INTEGER     NOT NULL,
    event_id        INTEGER     NOT NULL,
    position        INTEGER     NOT NULL,
    added_at        DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (student_id, event_id),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE,
    FOREIGN KEY (event_id)   REFERENCES events(id)   ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- 9. attendance
-- ---------------------------------------------------------------------------
CREATE TABLE attendance (
    id                  INTEGER     PRIMARY KEY AUTO_INCREMENT,
    registration_id     INTEGER     NOT NULL,
    event_id            INTEGER     NOT NULL,
    student_id          INTEGER     NOT NULL,
    checked_in_at       DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    check_in_method     VARCHAR(50) NOT NULL DEFAULT 'qr_code',
    UNIQUE (student_id, event_id),
    FOREIGN KEY (registration_id) REFERENCES registrations(id),
    FOREIGN KEY (event_id)        REFERENCES events(id),
    FOREIGN KEY (student_id)      REFERENCES students(id)
);

-- ---------------------------------------------------------------------------
-- 10. notifications
-- ---------------------------------------------------------------------------
CREATE TABLE notifications (
    id          INTEGER     PRIMARY KEY AUTO_INCREMENT,
    user_id     INTEGER     NOT NULL,
    title       VARCHAR(200) NOT NULL,
    message     TEXT         NOT NULL,
    type        VARCHAR(20)  NOT NULL DEFAULT 'info',
    is_read     BOOL         NOT NULL DEFAULT 0,
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_notif_type CHECK (type IN ('info','success','warning','error')),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- 11. feedback
-- ---------------------------------------------------------------------------
CREATE TABLE feedback (
    id              INTEGER     PRIMARY KEY AUTO_INCREMENT,
    event_id        INTEGER     NOT NULL,
    student_id      INTEGER     NOT NULL,
    rating          INTEGER     NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment         TEXT,
    submitted_at    DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (student_id, event_id),
    FOREIGN KEY (event_id)   REFERENCES events(id)   ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- Indexes for common query patterns
-- ---------------------------------------------------------------------------
CREATE INDEX idx_events_status        ON events(status);
CREATE INDEX idx_events_assoc         ON events(association_id);
CREATE INDEX idx_registrations_event  ON registrations(event_id);
CREATE INDEX idx_registrations_student ON registrations(student_id);
CREATE INDEX idx_waitlists_event      ON waitlists(event_id, position);
CREATE INDEX idx_notifications_user   ON notifications(user_id, is_read);
CREATE INDEX idx_attendance_event     ON attendance(event_id);
