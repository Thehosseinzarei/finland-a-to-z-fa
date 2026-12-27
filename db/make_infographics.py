#!/usr/bin/env python3
"""Infographics from finland.db -> ../repo/infographics/*.png (+ .svg)
Needs: matplotlib, arabic-reshaper, python-bidi, Noto Sans Arabic font.
"""
import sqlite3
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import arabic_reshaper
from bidi.algorithm import get_display

BASE = Path(__file__).resolve().parent
OUT = BASE.parent / "repo" / "infographics"
OUT.mkdir(parents=True, exist_ok=True)

for f in ["/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
          "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf"]:
    if Path(f).exists():
        font_manager.fontManager.addfont(f)
plt.rcParams["font.family"] = "Noto Sans Arabic"
BLUE, LIGHT, TAUPE, DARK = "#002F6C", "#5B8DBF", "#C4A484", "#222222"

def fa(s):
    return get_display(arabic_reshaper.reshape(str(s)))

def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight")
    fig.savefig(OUT / f"{name}.svg", bbox_inches="tight")
    plt.close(fig)
    print(name)

c = sqlite3.connect(BASE / "finland.db")

# 1) Top topics
rows = c.execute("""SELECT t.name_fa, tc.question_count FROM topic_counts tc
  JOIN topics t ON t.id=tc.topic_id WHERE tc.group_id IS NULL ORDER BY 2""").fetchall()
fig, ax = plt.subplots(figsize=(10, 6))
ax.barh([fa(r[0]) for r in rows], [r[1] for r in rows], color=BLUE)
for i, r in enumerate(rows):
    ax.text(r[1] + 300, i, f"{r[1]:,}", va="center", fontsize=10)
ax.set_title(fa("پرتکرارترین موضوع سؤال‌ها - فنلاند از الف تا ی"), fontsize=15, color=DARK)
ax.set_xlabel(fa("تعداد سؤال - یک سؤال می‌تواند چند موضوع داشته باشد"))
ax.set_xlim(0, max(r[1] for r in rows) * 1.18)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "top-topics")

# 2) Groups: messages vs questions
rows = c.execute("SELECT name_fa, text_count, question_count FROM groups ORDER BY text_count DESC").fetchall()
fig, ax = plt.subplots(figsize=(10, 5.5))
x = range(len(rows))
ax.bar([i - 0.2 for i in x], [r[1] for r in rows], 0.4, label=fa("پیام متنی"), color=BLUE)
ax.bar([i + 0.2 for i in x], [r[2] for r in rows], 0.4, label=fa("سؤال"), color=TAUPE)
ax.set_xticks(list(x)); ax.set_xticklabels([fa(r[0].replace("VFS Finland","وی اف اس فنلاند")) for r in rows], fontsize=10)
for i, r in enumerate(rows):
    ax.text(i - 0.2, r[1], f"{r[1]:,}", ha="center", va="bottom", fontsize=9)
    ax.text(i + 0.2, r[2], f"{r[2]:,}", ha="center", va="bottom", fontsize=9)
ax.set_title(fa("پیام و سؤال در هر گروه - جمع ۵۶۳٬۲۳۴ پیام، ۱۴۶٬۷۴۰ سؤال"), fontsize=14)
ax.legend(); ax.spines[["top", "right"]].set_visible(False)
save(fig, "groups")

# 3) Timeline per year
msgs = dict(c.execute("SELECT substr(sent_at,1,4), COUNT(*) FROM messages GROUP BY 1").fetchall())
qs = dict(c.execute("SELECT substr(asked_at,1,4), COUNT(*) FROM questions GROUP BY 1").fetchall())
years = sorted(msgs)
fig, ax = plt.subplots(figsize=(10, 5.5))
ax.plot(years, [msgs[y] for y in years], marker="o", color=BLUE, linewidth=2.5, label=fa("پیام"))
ax.plot(years, [qs.get(y, 0) for y in years], marker="o", color=TAUPE, linewidth=2.5, label=fa("سؤال"))
ax.fill_between(years, [msgs[y] for y in years], alpha=0.12, color=BLUE)
ax.set_title(fa("خط زمانی پیام‌ها و سؤال‌ها ۲۰۱۸ تا ۲۰۲۶"), fontsize=15)
ax.legend(); ax.grid(axis="y", alpha=0.3); ax.spines[["top", "right"]].set_visible(False)
save(fig, "timeline")

# 4) Official money figures (verified 2026-12-28, Migri/کلا/Studyinfo)
items = [
    ("تمکن ماهانه دانشجو", 800),
    ("تمکن سال اول", 9600),
    ("هزینه اقامت تحصیلی آنلاین", 600),
    ("هزینه اقامت تحصیلی کاغذی", 750),
    ("هزینه پذیرش مشترک", 100),
    ("هزینه سلامت کلا بهار ۲۰۲۷", 35.55),
]
fig, ax = plt.subplots(figsize=(10, 5.5))
ax.barh([fa(i[0]) for i in items], [i[1] for i in items], color=[BLUE, BLUE, LIGHT, LIGHT, TAUPE, TAUPE])
for i, it in enumerate(items):
    ax.text(it[1] + 180, i, f"{it[1]:,.0f}" if it[1] >= 100 else f"{it[1]}", va="center", fontsize=11)
ax.set_title(fa("پول و تمکن - اعداد رسمی بررسی‌شده در دسامبر ۲۰۲۶(Migri / کلا / Studyinfo)"), fontsize=13)
ax.set_xlabel(fa("یورو - شهریه جدا از تمکن است"))
ax.set_xlim(0, 11200); ax.spines[["top", "right"]].set_visible(False)
save(fig, "money-official")
print("done", OUT)
