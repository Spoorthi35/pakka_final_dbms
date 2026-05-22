"""
Sync Computer Networks (CS401) faculty question set into the database.
Run: python sync_cn_questions.py
"""

from migrate_db import migrate
from seed_dummy_questions import purge_placeholder_questions
from utils.builtin_questions import ensure_builtin_questions, sync_all_builtin_subjects
from utils.db import execute_query


def main():
    migrate()
    removed = purge_placeholder_questions()
    print(f'Removed {removed} sample/placeholder question(s).')

    sub = execute_query(
        "SELECT subject_id, subject_code FROM Subject WHERE subject_code = 'CS401'",
        fetchone=True,
    )
    if sub:
        n = ensure_builtin_questions(sub['subject_id'], sub['subject_code'])
        print(f'CS401: inserted {n} new question(s).')
    else:
        print('CS401 subject not found. Run: python setup_db.py')

    total = sync_all_builtin_subjects()
    print(f'Total inserted this run (all subjects): {total}')

    rows = execute_query(
        """SELECT module_number, COUNT(*) as c FROM QuestionBank
           WHERE subject_id = (SELECT subject_id FROM Subject WHERE subject_code = 'CS401')
           GROUP BY module_number ORDER BY module_number""",
        fetchall=True,
    )
    print('CS401 questions per module:', {r['module_number']: r['c'] for r in rows})


if __name__ == '__main__':
    main()
