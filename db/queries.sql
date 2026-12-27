-- Example queries / کوئری‌های نمونه
-- پرتکرارترین موضوع‌ها
SELECT t.name_fa, tc.question_count FROM topic_counts tc
JOIN topics t ON t.id = tc.topic_id WHERE tc.group_id IS NULL
ORDER BY tc.question_count DESC;

-- سؤال‌های یک موضوع با پاسخ‌ها
SELECT q.asked_at, q.text, a.text AS answer FROM questions q
JOIN question_topics qt ON qt.question_id = q.id
JOIN topics t ON t.id = qt.topic_id AND t.slug = 'money'
LEFT JOIN answers a ON a.question_id = q.id
ORDER BY q.asked_at DESC LIMIT 20;

-- جستجوی متنی (PostgreSQL)
SELECT sent_at, text FROM messages
WHERE to_tsvector('simple', text) @@ plainto_tsquery('simple', 'تمکن')
ORDER BY sent_at DESC LIMIT 20;
-- جستجوی متنی (SQLite): SELECT text FROM messages_fts WHERE messages_fts MATCH 'تمکن' LIMIT 20;
