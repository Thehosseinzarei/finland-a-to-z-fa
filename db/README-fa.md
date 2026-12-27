# دیتابیس فنلاند از الف تا ی

داده استخراج‌شده و ناشناس‌سازی‌شده (بدون نام، تلفن، ایمیل، آیدی) در دیتابیس.

## جدول‌ها
`groups` گروه‌ها | `messages` پیام‌ها | `questions` سؤال‌ها | `answers` پاسخ‌ها (ریپلای به سؤال) |
`topics` موضوع‌ها | `question_topics` موضوع هر سؤال | `topic_counts` شمارش تکرار موضوع |
`official_verification` راستی‌آزمایی رسمی Migri/Kela/Studyinfo

## SQLite (فوری، بدون نصب)
```bash
python3 load_data.py        # finland.db ساخته می‌شود
sqlite3 finland.db "SELECT * FROM topic_counts;"
```

## PostgreSQL
```bash
docker compose up -d        # Postgres 16 روی پورت 5432، دیتابیس/کاربر/رمز: finland
pip install "psycopg[binary]"
DATABASE_URL=postgresql://finland:finland@localhost:5432/finland python3 load_data.py
```
اسکیما: `schema.sql` — کوئری نمونه: `queries.sql`

نکته: فایل داده خام (jsonl) و `finland.db` در گیت‌هاب نیستند؛ فقط کد و اسکیما عمومی است.
