"""
Seed dummy questions so every module has at least 6 questions
(3 in OR group 1 + 3 in OR group 2 with sub-parts a, b, c).

Usage: python seed_dummy_questions.py
       python seed_dummy_questions.py --force
"""

import sys
import time
from utils.db import DB_PATH, execute_query, get_db
from utils.question_filters import is_placeholder_question

SLOTS = [
    (1, 'a', 7, 'Easy', 'L1'),
    (1, 'b', 7, 'Medium', 'L2'),
    (1, 'c', 6, 'Medium', 'L2'),
    (2, 'a', 7, 'Medium', 'L2'),
    (2, 'b', 7, 'Hard', 'L3'),
    (2, 'c', 6, 'Easy', 'L1'),
]


def _table_columns(table):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(f'PRAGMA table_info({table})')
    cols = {row[1] for row in cur.fetchall()}
    cur.close()
    conn.close()
    return cols


def count_by_module(subject_id):
    rows = execute_query(
        """SELECT module_number, COUNT(*) as c FROM QuestionBank
           WHERE subject_id = %s GROUP BY module_number""",
        (subject_id,), fetchall=True,
    )
    return {r['module_number']: r['c'] for r in rows}


def dummy_text(subject_code, module, group, sub_part, slot_index):
    g_label = 'Option A' if group == 1 else 'Option B (OR)'
    return (
        f'[{subject_code} Mod{module} {g_label} {sub_part}] '
        f'Sample question for paper generation slot {slot_index}. '
        f'Explain concepts with examples and diagram.'
    )


def ensure_module(subject_id, subject_code, module, faculty_id=1, force=False):
    counts = count_by_module(subject_id)
    current = counts.get(module, 0)
    if current >= 6 and not force:
        return 0

    qb_cols = _table_columns('QuestionBank')
    has_structure = 'part_group' in qb_cols and 'sub_part' in qb_cols

    co = f'CO{min(module, 5)}'
    inserted = 0
    ts = int(time.time() * 1000)

    for idx in range(6):
        if not force and idx < current:
            continue
        group, sp, marks, diff, rbt = SLOTS[idx]
        text = dummy_text(subject_code, module, group, sp, idx + 1)
        if force:
            text += f' (id-{ts}-{idx})'

        if has_structure:
            execute_query(
                """INSERT INTO QuestionBank
                   (subject_id, question_text, module_number, marks, difficulty_level,
                    co_mapping, po_mapping, part_group, sub_part, rbt_level, added_by)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (
                    subject_id, text, module, marks, diff,
                    co, 'PO1', group, sp, rbt, faculty_id,
                ),
                commit=True,
            )
        else:
            execute_query(
                """INSERT INTO QuestionBank
                   (subject_id, question_text, module_number, marks, difficulty_level,
                    co_mapping, po_mapping, added_by)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s)""",
                (
                    subject_id, text, module, marks, diff,
                    co, 'PO1', faculty_id,
                ),
                commit=True,
            )
        inserted += 1

    return inserted


def purge_placeholder_questions():
    """Remove auto-generated sample questions from the bank (and paper links)."""
    rows = execute_query(
        'SELECT question_id, question_text FROM QuestionBank',
        fetchall=True,
    )
    ids = [r['question_id'] for r in rows if is_placeholder_question(r['question_text'])]
    if not ids:
        return 0
    for qid in ids:
        execute_query(
            'DELETE FROM PaperQuestions WHERE question_id = %s',
            (qid,), commit=True,
        )
        execute_query(
            'DELETE FROM QuestionBank WHERE question_id = %s',
            (qid,), commit=True,
        )
    return len(ids)


def run_seed(force=False):
    try:
        from migrate_db import migrate
        migrate()
    except Exception as e:
        print(f'[WARN] migrate: {e}')

    subjects = execute_query(
        'SELECT subject_id, subject_code FROM Subject ORDER BY subject_id',
        fetchall=True,
    )
    if not subjects:
        print('No subjects found. Run: python setup_db.py')
        return 0

    total = 0
    print(f'Database: {DB_PATH}\n')
    print('Seeding dummy questions (6 per module, modules 1-6)...\n')

    for sub in subjects:
        sid, code = sub['subject_id'], sub['subject_code']
        sub_total = 0
        for module in range(1, 7):
            n = ensure_module(sid, code, module, force=force)
            sub_total += n
            if n:
                print(f'  {code} Module {module}: +{n} questions')
        total += sub_total
        after = count_by_module(sid)
        print(f'  -> {code} totals: {dict(sorted(after.items()))}\n')

    grand = execute_query('SELECT COUNT(*) as c FROM QuestionBank', fetchone=True)['c']
    print(f'Done. Inserted {total} this run. Total questions in bank: {grand}')
    return total


def main():
    force = '--force' in sys.argv
    run_seed(force=force)


if __name__ == '__main__':
    main()
