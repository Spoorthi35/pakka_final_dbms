"""
Plain text export — same structure as institute reference PDF.
"""

import os
from utils.paper_layout import (
    build_paper_structure,
    assign_main_question_numbers,
    format_course_semester_line,
    format_date_marks_line,
    sub_question_prefix,
)


def generate_txt(paper_data, questions, subject_name, faculty_name):
    meta = dict(paper_data)
    meta['subject_name'] = subject_name
    meta['faculty_name'] = faculty_name
    if not meta.get('course_name'):
        meta['course_name'] = subject_name
    if not meta.get('course_code'):
        meta['course_code'] = meta.get('subject_code', '')

    structure = build_paper_structure(meta, questions)
    parts = assign_main_question_numbers(structure['parts'])
    m = structure['metadata']
    lines = []

    lines.append(m['institute_name'].center(70))
    lines.append(m['institute_address'].center(70))
    lines.append(m['test_title'].center(70))
    lines.append(m['test_subtitle'].center(70))
    lines.append('')
    lines.append(format_course_semester_line(m))
    date_part, marks_part = format_date_marks_line(m)
    lines.append(f'{date_part}    {marks_part}')
    lines.append('USN: ____________________')
    lines.append('')
    lines.append(f'Note: {structure["instruction"]}')
    lines.append('')
    lines.append(f"{'Q.No.':<8}{'Questions':<42}{'Marks':<8}{'COs':<8}{'RBT':<6}")

    for part in parts:
        lines.append('')
        lines.append(part['part_name'])
        for gi, group in enumerate(part['groups']):
            qnum = group['main_question_num']
            for si, sq in enumerate(group['sub_questions']):
                sp = sq['sub_part'].rstrip(')')
                prefix = sub_question_prefix(qnum, sp, si == 0)
                qtext = sq['question_text']
                if len(qtext) > 40:
                    lines.append(f'{prefix}{qtext}')
                    lines.append(
                        f'{"":8}{"":42}{sq["marks"]:<8}{sq["co_mapping"]:<8}{sq["rbt_level"]:<6}'
                    )
                else:
                    lines.append(
                        f'{prefix}{qtext:<42}{sq["marks"]:<8}{sq["co_mapping"]:<8}{sq["rbt_level"]:<6}'
                    )
            if gi < len(part['groups']) - 1:
                lines.append('')
                lines.append('OR'.center(50))
                lines.append('')

    lines.append('')
    lines.append(
        'Course Co-ordinator    Module Co-ordinator    IQAC    Programme Co-ordinator'
    )

    content = '\n'.join(lines)
    date_str = str(meta.get('exam_date', 'paper'))[:10]
    safe_name = subject_name.replace(' ', '_')
    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'generated_papers')
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, f'QuestionPaper_{safe_name}_{date_str}.txt')
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    return filepath
