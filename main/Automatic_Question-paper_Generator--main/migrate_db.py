"""
Apply v2 database migrations (SQLite).
Usage: python migrate_db.py
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'smartqgen.db')

MIGRATIONS = [
    ("QuestionBank", "part_group", "INTEGER DEFAULT 1"),
    ("QuestionBank", "sub_part", "TEXT DEFAULT 'a'"),
    ("QuestionBank", "rbt_level", "TEXT DEFAULT 'L2'"),
    ("ExamPaper", "course_code", "TEXT"),
    ("ExamPaper", "course_name", "TEXT"),
    ("ExamPaper", "exam_time", "TEXT"),
    ("ExamPaper", "semester_label", "TEXT"),
    ("PaperQuestions", "part_label", "TEXT"),
    ("PaperQuestions", "part_group", "INTEGER DEFAULT 1"),
    ("PaperQuestions", "sub_part", "TEXT"),
    ("PaperQuestions", "main_question_num", "INTEGER"),
]


def column_exists(cursor, table, column):
    cursor.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())


def migrate():
    if not os.path.exists(DB_PATH):
        print("No database found. Run: python setup_db.py")
        return

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    applied = 0

    for table, column, col_type in MIGRATIONS:
        if not column_exists(c, table, column):
            c.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")
            print(f"[OK] Added {table}.{column}")
            applied += 1
        else:
            print(f"[SKIP] {table}.{column} exists")

    conn.commit()
    conn.close()
    print(f"\nMigration complete. {applied} column(s) added.")


if __name__ == '__main__':
    migrate()
