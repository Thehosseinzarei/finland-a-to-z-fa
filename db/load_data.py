#!/usr/bin/env python3
"""Load anonymized Finland guide data into SQLite (default) or PostgreSQL.

Usage:
  python3 load_data.py                     # builds finland.db (SQLite) next to this file
  DATABASE_URL=postgresql://finland:finland@localhost:5432/finland python3 load_data.py
                                           # PostgreSQL (needs: pip install "psycopg[binary]")

Input: ../mined/{tahsil,vfs,finlandia}.jsonl + ../official-verification.md
No personal data: input is already anonymized; emails/phones/@handles are scrubbed again here.
"""
import json, os, re, sqlite3, sys
from datetime import datetime
from pathlib import Path

BASE = Path(__file__).resolve().parent
MINED = BASE.parent / "mined"

GROUPS = [
    ("finlandia", "فینلندیا - تحصیل و زندگی در فنلاند", 9230, "finlandia.jsonl", 513634),
    ("vfs", "VFS Finland", 891, "vfs.jsonl", 58061),
    ("tahsil", "تحصیل در فنلاند", 264, "tahsil.jsonl", 5037),
]

TOPICS = [
    ("money", "پول و هزینه و تمکن", "پول هزینه تمکن یورو شهریه بودجه خرج قیمت ارزان گران"),
    ("family", "خانواده و همراه", "خانواده همسر همراه فرزند بچه ازدواج"),
    ("admission", "پذیرش و اپلای و دانشگاه", "پذیرش اپلای دانشگاه رشته استاد اپلیکیشن بورسیه"),
    ("bank-tax", "بانک و حساب و مالیات", "بانک حساب مالیات کارت رولوت revolut"),
    ("visa-residence", "ویزا و اقامت و میگری", "ویزا اقامت میگری migri enter finland vfs"),
    ("entry-travel", "ورود و سفر و پرواز", "پرواز فرودگاه ورود سفر بلیط سیم‌کارت سیم کارت"),
    ("housing", "مسکن و خوابگاه", "مسکن خوابگاه اجاره آپارتمان خانه"),
    ("health-kela", "سلامت و بیمه و کلا", "سلامت بیمه کلا kela درمان پزشک"),
    ("work", "کار و شغل", "کار شغل استخدام حقوق درآمد"),
    ("documents", "مدارک و ترجمه و قانونی", "مدرک مدارک ترجمه قانونی پاسپورت شناسنامه"),
]

SCRUB = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"), "[email]"),
    (re.compile(r"\+?\d[\d\s-]{8,}\d"), "[phone]"),
    (re.compile(r"@[A-Za-z0-9_]{4,}"), "[id]"),
]

def scrub(text):
    for pat, repl in SCRUB:
        text = pat.sub(repl, text)
    return text

def parse_date(s):
    try:
        return datetime.strptime(s, "%d %B %Y, %H:%M").isoformat(sep=" ")
    except Exception:
        return None

SQLITE_SCHEMA = """
DROP TABLE IF EXISTS topic_counts; DROP TABLE IF EXISTS question_topics;
DROP TABLE IF EXISTS answers; DROP TABLE IF EXISTS questions;
DROP TABLE IF EXISTS messages; DROP TABLE IF EXISTS topics;
DROP TABLE IF EXISTS official_verification; DROP TABLE IF EXISTS groups;
CREATE TABLE groups (id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name_fa TEXT, members INTEGER,
  message_count INTEGER, text_count INTEGER, question_count INTEGER, first_date TEXT, last_date TEXT);
CREATE TABLE messages (id INTEGER PRIMARY KEY, group_id INTEGER REFERENCES groups(id),
  telegram_msg_id INTEGER, sent_at TEXT, is_question INTEGER, reply_to_msg_id INTEGER,
  text TEXT, source_file TEXT, UNIQUE(group_id, telegram_msg_id));
CREATE TABLE questions (id INTEGER PRIMARY KEY REFERENCES messages(id), group_id INTEGER, asked_at TEXT, text TEXT);
CREATE TABLE answers (id INTEGER PRIMARY KEY REFERENCES messages(id), question_id INTEGER REFERENCES questions(id),
  group_id INTEGER, answered_at TEXT, text TEXT);
CREATE TABLE topics (id INTEGER PRIMARY KEY, slug TEXT UNIQUE, name_fa TEXT, keywords TEXT);
CREATE TABLE question_topics (question_id INTEGER, topic_id INTEGER, PRIMARY KEY(question_id, topic_id));
CREATE TABLE topic_counts (topic_id INTEGER, group_id INTEGER, question_count INTEGER, PRIMARY KEY(topic_id, group_id));
CREATE TABLE official_verification (id INTEGER PRIMARY KEY, title TEXT, body_md TEXT, source_urls TEXT, status TEXT, checked_at TEXT);
"""

def main():
    url = os.environ.get("DATABASE_URL", "")
    pg = url.startswith("postgres")
    if pg:
        import psycopg
        conn = psycopg.connect(url)
        cur = conn.cursor()
        cur.execute((BASE / "schema.sql").read_text(encoding="utf-8"))
        for t in ["topic_counts","question_topics","answers","questions","messages","topics","official_verification","groups"]:
            cur.execute(f"TRUNCATE {t} RESTART IDENTITY CASCADE")
        ph = "%s"
    else:
        db = BASE / "finland.db"
        if db.exists():
            db.unlink()
        conn = sqlite3.connect(db)
        cur = conn.cursor()
        cur.executescript(SQLITE_SCHEMA)
        ph = "?"

    def ins(sql, rows):
        cur.executemany(sql.replace("?", ph), rows)

    topic_ids = {}
    for slug, name, kw in TOPICS:
        cur.execute(f"INSERT INTO topics(slug,name_fa,keywords) VALUES({ph},{ph},{ph}) RETURNING id" if pg
                    else "INSERT INTO topics(slug,name_fa,keywords) VALUES(?,?,?)", (slug, name, kw))
        topic_ids[slug] = cur.fetchone()[0] if pg else cur.lastrowid

    counts = {}
    for slug, name, members, fname, msg_total in GROUPS:
        cur.execute(f"INSERT INTO groups(slug,name_fa,members,message_count) VALUES({ph},{ph},{ph},{ph}) RETURNING id" if pg
                    else "INSERT INTO groups(slug,name_fa,members,message_count) VALUES(?,?,?,?)",
                    (slug, name, members, msg_total))
        gid = cur.fetchone()[0] if pg else cur.lastrowid
        rows, questions, answers = [], [], []
        id_by_msg = {}
        path = MINED / fname
        if not path.exists():
            print(f"missing {path}", file=sys.stderr); continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                d = json.loads(line)
                rows.append((gid, d["msg_id"], parse_date(d["date"]), 1 if d["is_question"] else 0,
                             d["reply_to"], scrub(d["text"]), d["source_file"]))
        ins("INSERT INTO messages(group_id,telegram_msg_id,sent_at,is_question,reply_to_msg_id,text,source_file)"
            " VALUES(?,?,?,?,?,?,?)", rows)
        cur.execute(f"SELECT id,telegram_msg_id,sent_at,is_question,reply_to_msg_id,text FROM messages WHERE group_id={ph}", (gid,))
        fetched = cur.fetchall()
        for mid, tmid, sent, isq, reply, text in fetched:
            id_by_msg[tmid] = mid
            if isq:
                questions.append((mid, gid, sent, text))
        ins("INSERT INTO questions(id,group_id,asked_at,text) VALUES(?,?,?,?)", questions)
        qids = {q[0] for q in questions}
        for mid, tmid, sent, isq, reply, text in fetched:
            if reply is not None and id_by_msg.get(reply) in qids:
                answers.append((mid, id_by_msg[reply], gid, sent, text))
        ins("INSERT INTO answers(id,question_id,group_id,answered_at,text) VALUES(?,?,?,?,?)", answers)
        # topics
        qt = []
        for qid, _, _, text in questions:
            tokens = re.findall(r"[^\s،.؟?!:؛()«»\"']+", text.lower())
            for tslug, _, kw in TOPICS:
                if any(tok == k or (len(k) >= 4 and tok.startswith(k)) for tok in tokens for k in kw.split()):
                    qt.append((qid, topic_ids[tslug]))
        ins("INSERT OR IGNORE INTO question_topics(question_id,topic_id) VALUES(?,?)"
            if not pg else "INSERT INTO question_topics(question_id,topic_id) VALUES(?,?) ON CONFLICT DO NOTHING", qt)
        dates = [r[2] for r in rows if r[2]]
        cur.execute(f"UPDATE groups SET text_count={ph},question_count={ph},first_date={ph},last_date={ph} WHERE id={ph}",
                    (len(rows), len(questions), min(dates)[:10], max(dates)[:10], gid))
        counts[slug] = (len(rows), len(questions), len(answers), len(qt))
        print(slug, counts[slug])

    # topic_counts per group + total (group_id NULL = all) -> use 0 sentinel in sqlite, NULL in pg
    cur.execute("SELECT topic_id, group_id, COUNT(*) FROM question_topics qt JOIN questions q ON q.id=qt.question_id GROUP BY topic_id, group_id")
    tc = [(t, g, c) for t, g, c in cur.fetchall()]
    cur.execute("SELECT topic_id, COUNT(*) FROM question_topics GROUP BY topic_id")
    tc += [(t, None, c) for t, c in cur.fetchall()]
    ins("INSERT INTO topic_counts(topic_id,group_id,question_count) VALUES(?,?,?)", tc)

    # official verification split by ## headings
    ov = BASE.parent / "official-verification.md"
    if ov.exists():
        parts = re.split(r"\n## ", ov.read_text(encoding="utf-8"))
        rows = []
        for p in parts[1:]:
            title = p.split("\n", 1)[0].strip()
            urls = " ".join(sorted(set(re.findall(r"https://\S+", p))))
            status = "unverified" if "تأییدنشده" in p and "✅" not in p else "checked"
            rows.append((title, p.strip(), urls, status, "2026-12-28"))
        ins("INSERT INTO official_verification(title,body_md,source_urls,status,checked_at) VALUES(?,?,?,?,?)", rows)
        print("official_verification", len(rows))

    if not pg:
        cur.executescript("""
        CREATE INDEX idx_messages_group_date ON messages(group_id, sent_at);
        CREATE INDEX idx_messages_question ON messages(is_question);
        CREATE INDEX idx_answers_question ON answers(question_id);
        CREATE VIRTUAL TABLE messages_fts USING fts5(text, content=messages, content_rowid=id);
        INSERT INTO messages_fts(rowid, text) SELECT id, text FROM messages;
        """)
    conn.commit()
    for t in ["groups","messages","questions","answers","topics","question_topics","topic_counts","official_verification"]:
        cur.execute(f"SELECT COUNT(*) FROM {t}")
        print(t, cur.fetchone()[0])
    conn.close()

if __name__ == "__main__":
    main()
