-- Finland A-to-Z (فنلاند از الف تا ی) — PostgreSQL schema
-- Anonymized extracted data only: no names, phone numbers, emails or Telegram IDs.
CREATE TABLE IF NOT EXISTS groups (
    id            SERIAL PRIMARY KEY,
    slug          TEXT UNIQUE NOT NULL,
    name_fa       TEXT NOT NULL,
    members       INTEGER,
    message_count INTEGER NOT NULL DEFAULT 0,
    text_count    INTEGER NOT NULL DEFAULT 0,
    question_count INTEGER NOT NULL DEFAULT 0,
    first_date    DATE,
    last_date     DATE
);

CREATE TABLE IF NOT EXISTS messages (
    id              BIGSERIAL PRIMARY KEY,
    group_id        INTEGER NOT NULL REFERENCES groups(id),
    telegram_msg_id BIGINT NOT NULL,
    sent_at         TIMESTAMP,
    is_question     BOOLEAN NOT NULL DEFAULT FALSE,
    reply_to_msg_id BIGINT,
    text            TEXT NOT NULL,
    source_file     TEXT,
    UNIQUE (group_id, telegram_msg_id)
);
CREATE INDEX IF NOT EXISTS idx_messages_group_date ON messages(group_id, sent_at);
CREATE INDEX IF NOT EXISTS idx_messages_question ON messages(is_question) WHERE is_question;
CREATE INDEX IF NOT EXISTS idx_messages_reply ON messages(group_id, reply_to_msg_id);
-- Full-text search (simple config works for Persian text as token search)
CREATE INDEX IF NOT EXISTS idx_messages_fts ON messages USING GIN (to_tsvector('simple', text));

CREATE TABLE IF NOT EXISTS questions (
    id         BIGINT PRIMARY KEY REFERENCES messages(id),
    group_id   INTEGER NOT NULL REFERENCES groups(id),
    asked_at   TIMESTAMP,
    text       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS answers (
    id          BIGINT PRIMARY KEY REFERENCES messages(id),
    question_id BIGINT REFERENCES questions(id),
    group_id    INTEGER NOT NULL REFERENCES groups(id),
    answered_at TIMESTAMP,
    text        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_answers_question ON answers(question_id);

CREATE TABLE IF NOT EXISTS topics (
    id       SERIAL PRIMARY KEY,
    slug     TEXT UNIQUE NOT NULL,
    name_fa  TEXT NOT NULL,
    keywords TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS question_topics (
    question_id BIGINT NOT NULL REFERENCES questions(id),
    topic_id    INTEGER NOT NULL REFERENCES topics(id),
    PRIMARY KEY (question_id, topic_id)
);

CREATE TABLE IF NOT EXISTS topic_counts (
    topic_id       INTEGER NOT NULL REFERENCES topics(id),
    group_id       INTEGER REFERENCES groups(id),
    question_count INTEGER NOT NULL,
    PRIMARY KEY (topic_id, group_id)
);

CREATE TABLE IF NOT EXISTS official_verification (
    id          SERIAL PRIMARY KEY,
    title       TEXT NOT NULL,
    body_md     TEXT NOT NULL,
    source_urls TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'checked',  -- checked | unverified
    checked_at  DATE
);
