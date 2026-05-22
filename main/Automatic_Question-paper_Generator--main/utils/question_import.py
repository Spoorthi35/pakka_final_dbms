"""
Bulk import questions from CSV into QuestionBank.
"""

import csv
import io
from utils.db import execute_query

REQUIRED_COLUMNS = [
    'subject_code', 'question_text', 'module_number', 'part_group',
    'sub_part', 'marks', 'difficulty_level', 'co_mapping', 'po_mapping',
]
OPTIONAL_COLUMNS = ['rbt_level']
VALID_DIFFICULTY = ('Easy', 'Medium', 'Hard')
VALID_SUB_PARTS = ('a', 'b', 'c')
VALID_GROUPS = (1, 2)


def parse_csv_file(file_stream):
    """Parse uploaded CSV; return (rows, errors)."""
    try:
        content = file_stream.read().decode('utf-8-sig')
    except UnicodeDecodeError:
        content = file_stream.read().decode('latin-1')

    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        return [], ['CSV file is empty or has no header row.']

    fields = [f.strip().lower() for f in reader.fieldnames]
    missing = [c for c in REQUIRED_COLUMNS if c not in fields]
    if missing:
        return [], [f'Missing columns: {", ".join(missing)}. Required: {", ".join(REQUIRED_COLUMNS)}']

    rows = []
    errors = []
    for i, row in enumerate(reader, start=2):
        normalized = {k.strip().lower(): (v or '').strip() for k, v in row.items()}
        rows.append((i, normalized))

    return rows, errors


def validate_row(row_num, row, subject_map):
    """Validate one row; return (data dict, error list)."""
    errs = []
    code = row.get('subject_code', '')
    subject_id = subject_map.get(code.upper()) if code else None
    if not subject_id:
        errs.append(f'Row {row_num}: Unknown subject_code "{code}".')

    text = row.get('question_text', '')
    if not text:
        errs.append(f'Row {row_num}: question_text is required.')

    try:
        module = int(row.get('module_number', 0))
        if module < 1 or module > 6:
            errs.append(f'Row {row_num}: module_number must be 1-6.')
    except ValueError:
        errs.append(f'Row {row_num}: Invalid module_number.')
        module = None

    try:
        part_group = int(row.get('part_group', 0))
        if part_group not in VALID_GROUPS:
            errs.append(f'Row {row_num}: part_group must be 1 or 2.')
    except ValueError:
        errs.append(f'Row {row_num}: Invalid part_group.')
        part_group = None

    sub_part = row.get('sub_part', 'a').lower().rstrip(')')
    if sub_part not in VALID_SUB_PARTS:
        errs.append(f'Row {row_num}: sub_part must be a, b, or c.')

    try:
        marks = int(row.get('marks', 0))
        if marks < 1:
            errs.append(f'Row {row_num}: marks must be positive.')
    except ValueError:
        errs.append(f'Row {row_num}: Invalid marks.')
        marks = None

    diff = row.get('difficulty_level', '')
    if diff not in VALID_DIFFICULTY:
        errs.append(f'Row {row_num}: difficulty_level must be Easy, Medium, or Hard.')

    co = row.get('co_mapping', '')
    po = row.get('po_mapping', '')
    if not co:
        errs.append(f'Row {row_num}: co_mapping is required.')
    if not po:
        errs.append(f'Row {row_num}: po_mapping is required.')

    rbt = row.get('rbt_level', '') or _default_rbt(diff)

    if errs:
        return None, errs

    return {
        'subject_id': subject_id,
        'question_text': text,
        'module_number': module,
        'part_group': part_group,
        'sub_part': sub_part,
        'marks': marks,
        'difficulty_level': diff,
        'co_mapping': co,
        'po_mapping': po,
        'rbt_level': rbt,
    }, []


def _default_rbt(difficulty):
    return {'Easy': 'L1', 'Medium': 'L2', 'Hard': 'L3'}.get(difficulty, 'L2')


def import_questions(rows, faculty_id):
    """Import validated rows. Returns (inserted_count, errors)."""
    subjects = execute_query("SELECT subject_id, subject_code FROM Subject", fetchall=True)
    subject_map = {s['subject_code'].upper(): s['subject_id'] for s in subjects}

    all_errors = []
    valid_rows = []

    for row_num, row in rows:
        data, errs = validate_row(row_num, row, subject_map)
        if errs:
            all_errors.extend(errs)
        else:
            existing = execute_query(
                "SELECT question_id FROM QuestionBank WHERE subject_id = %s AND question_text = %s",
                (data['subject_id'], data['question_text']),
                fetchone=True,
            )
            if existing:
                all_errors.append(f'Row {row_num}: Duplicate question text for this subject.')
            else:
                valid_rows.append((row_num, data))

    if all_errors:
        return 0, all_errors

    inserted = 0
    for _, data in valid_rows:
        execute_query(
            """INSERT INTO QuestionBank
               (subject_id, question_text, module_number, marks, difficulty_level,
                co_mapping, po_mapping, part_group, sub_part, rbt_level, added_by)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (
                data['subject_id'], data['question_text'], data['module_number'],
                data['marks'], data['difficulty_level'], data['co_mapping'],
                data['po_mapping'], data['part_group'], data['sub_part'],
                data['rbt_level'], faculty_id,
            ),
            commit=True,
        )
        inserted += 1

    return inserted, []


def sample_csv_content():
    """Return sample CSV template string."""
    return (
        'subject_code,question_text,module_number,part_group,sub_part,marks,'
        'difficulty_level,co_mapping,po_mapping,rbt_level\n'
        'CS301,Define a Database Management System. Explain advantages of DBMS.,'
        '1,1,a,7,Easy,CO1,PO1,L1\n'
        'CS301,Explain the three-level architecture of DBMS with a diagram.,'
        '1,1,b,7,Medium,CO1,PO1,L2\n'
        'CS301,Differentiate data independence and data abstraction.,'
        '1,1,c,6,Medium,CO1,PO1,L2\n'
        'CS301,Define ER model. Explain entities and relationships.,'
        '1,2,a,7,Medium,CO2,PO2,L2\n'
        'CS301,Explain keys: candidate primary and foreign keys.,'
        '1,2,b,7,Medium,CO2,PO2,L2\n'
        'CS301,Convert ER diagram to relational schema.,'
        '1,2,c,6,Hard,CO2,PO2,L3\n'
    )
