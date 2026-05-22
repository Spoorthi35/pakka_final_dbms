"""
Shared paper structure builder for preview and export (PDF/DOCX/TXT).
"""

from config import Config

PART_LABELS = ['A', 'B', 'C', 'D', 'E', 'F']
ROMAN_MODULES = ['I', 'II', 'III', 'IV', 'V', 'VI']
SUB_PARTS = ['a', 'b', 'c']
DIFFICULTY_TO_RBT = {'Easy': 'L1', 'Medium': 'L2', 'Hard': 'L3'}


def _rbt_level(question):
    return question.get('rbt_level') or DIFFICULTY_TO_RBT.get(
        question.get('difficulty_level', ''), 'L2'
    )


def build_paper_structure(paper_meta, questions):
    """
    Group flat question rows into PART / OR / sub-part structure.

    Args:
        paper_meta (dict): Exam paper metadata.
        questions (list[dict]): Ordered questions with layout fields.

    Returns:
        dict: {metadata, parts, total_marks_one_per_part}
    """
    parts_map = {}

    for q in sorted(questions, key=lambda x: (
        x.get('question_order', 0),
        x.get('part_label', ''),
        x.get('part_group', 1),
        x.get('sub_part', 'a'),
    )):
        module = q.get('module_number', 1)
        part_label = q.get('part_label') or PART_LABELS[min(module - 1, 5)]
        part_key = (part_label, module)

        if part_key not in parts_map:
            parts_map[part_key] = {
                'part_label': part_label,
                'module_number': module,
                'module_title': f'Module - {ROMAN_MODULES[min(module - 1, 5)]}',
                'groups': {},
            }

        group_num = q.get('part_group') or 1
        main_num = q.get('main_question_num')

        if group_num not in parts_map[part_key]['groups']:
            parts_map[part_key]['groups'][group_num] = {
                'part_group': group_num,
                'main_question_num': main_num,
                'sub_questions': [],
            }

        parts_map[part_key]['groups'][group_num]['sub_questions'].append({
            'sub_part': (q.get('sub_part') or 'a').lower().rstrip(')'),
            'question_text': q.get('question_text', ''),
            'marks': q.get('marks', 0),
            'co_mapping': q.get('co_mapping', ''),
            'po_mapping': q.get('po_mapping', ''),
            'rbt_level': _rbt_level(q),
            'difficulty_level': q.get('difficulty_level', ''),
            'question_id': q.get('question_id'),
        })

    parts = []
    for part_key in sorted(parts_map.keys(), key=lambda k: k[1]):
        part = parts_map[part_key]
        groups = []
        for gnum in sorted(part['groups'].keys()):
            g = part['groups'][gnum]
            g['sub_questions'].sort(
                key=lambda s: SUB_PARTS.index(s['sub_part'][:1])
                if s['sub_part'][:1] in SUB_PARTS else 0
            )
            g['group_marks'] = sum(s['marks'] for s in g['sub_questions'])
            groups.append(g)
        part['groups'] = groups
        part['part_name'] = f"PART {part['part_label']} ({part['module_title']})"
        parts.append(part)

    total_per_part = sum(
        max((g['group_marks'] for g in p['groups']), default=0) for p in parts
    )

    metadata = {
        'institute_name': Config.INSTITUTE_NAME,
        'institute_address': Config.INSTITUTE_ADDRESS,
        'test_title': Config.TEST_TITLE,
        'test_subtitle': Config.TEST_SUBTITLE,
        'course_name': paper_meta.get('course_name') or paper_meta.get('subject_name', ''),
        'course_code': paper_meta.get('course_code') or paper_meta.get('subject_code', ''),
        'exam_date': _format_date(paper_meta.get('exam_date')),
        'exam_time': paper_meta.get('exam_time', ''),
        'semester_label': paper_meta.get('semester_label', ''),
        'exam_type': paper_meta.get('exam_type', 'Internal Assessment'),
        'total_marks': paper_meta.get('total_marks', 0),
        'subject_name': paper_meta.get('subject_name', ''),
        'faculty_name': paper_meta.get('faculty_name', ''),
    }

    return {
        'metadata': metadata,
        'parts': parts,
        'total_marks_one_per_part': total_per_part,
        'instruction': 'Answer any one full question from each PART',
    }


def assign_main_question_numbers(parts):
    """Assign sequential main Q numbers (1, 2 OR 3, 4 OR ...) across the paper."""
    num = 1
    for part in parts:
        for i, group in enumerate(part['groups']):
            group['main_question_num'] = num
            if i < len(part['groups']) - 1:
                group['show_or_after'] = True
            else:
                group['show_or_after'] = False
            num += 1
    return parts


def _format_date(value):
    """Format exam date as YYYY-MM-DD (matches institute question paper PDF)."""
    if not value:
        return ''
    if hasattr(value, 'strftime'):
        return value.strftime('%Y-%m-%d')
    s = str(value)[:10]
    if len(s) == 10 and s[4] == '-':
        return s
    return s


def format_course_semester_line(metadata):
    """COURSE (CODE): Name (CODE) SEM: IV SEM"""
    course = metadata.get('course_name') or metadata.get('subject_name', '')
    code = metadata.get('course_code', '')
    sem = metadata.get('semester_label', '')
    if code and code not in course:
        line = f'COURSE (CODE): {course} ({code})'
    else:
        line = f'COURSE (CODE): {course}'
    if sem:
        line = f'{line} SEM: {sem}'
    return line


def format_date_marks_line(metadata):
    """DATE & TIME: ... MAX MARKS: N"""
    dt = metadata.get('exam_date', '')
    if metadata.get('exam_time'):
        dt = f'{dt} & {metadata["exam_time"]}' if dt else metadata['exam_time']
    marks = metadata.get('total_marks', '')
    return f'DATE & TIME: {dt}', f'MAX MARKS: {marks}'


def sub_question_prefix(main_num, sub_part, is_first_in_group):
    """1 a) ...  or indented     b) ..."""
    sp = sub_part.rstrip(')').lower()
    if is_first_in_group:
        return f'{main_num} {sp}) '
    return f'    {sp}) '
