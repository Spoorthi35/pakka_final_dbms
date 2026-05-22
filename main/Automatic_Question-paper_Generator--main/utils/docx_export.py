"""
DOCX Export — institute reference layout (matches PDF).
"""

import os
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from config import Config
from utils.paper_layout import (
    build_paper_structure,
    assign_main_question_numbers,
    SUB_PARTS,
)


def _marks_for_subpart(sub_part):
    sp = (sub_part or 'a').lower().rstrip(')')[:1]
    if sp in SUB_PARTS:
        return Config.SUBPART_MARKS_PATTERN[SUB_PARTS.index(sp)]
    return 7


def _sub_prefix(main_num, sub_part, is_first):
    sp = sub_part.rstrip(')').lower()
    return f'{main_num} {sp}) ' if is_first else f'    {sp}) '


def generate_docx(paper_data, questions, subject_name, faculty_name):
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

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.6)
        section.bottom_margin = Inches(0.6)

    def add_center(text, bold=False, size=12):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(text)
        run.bold = bold
        run.font.size = Pt(size)

    add_center(m['institute_name'], bold=True, size=14)
    add_center(m['institute_address'], size=10)
    add_center(m['test_title'], bold=True, size=11)
    add_center(m['test_subtitle'], size=10)
    doc.add_paragraph()

    course = m['course_name']
    code = m['course_code']
    course_line = f'COURSE (CODE): {course} ({code})' if code else f'COURSE (CODE): {course}'
    p1 = doc.add_paragraph()
    p1.add_run(course_line)
    sem = m.get('semester_label', '')
    if sem:
        p1.add_run(f'\t\t\t\tSEM: {sem}')

    dt = m.get('exam_date', '')
    if m.get('exam_time'):
        dt = f'{dt} & {m["exam_time"]}' if dt else m['exam_time']
    p2 = doc.add_paragraph()
    p2.add_run(f'DATE & TIME: {dt}')
    p2.add_run(f'\t\t\t\tMAX MARKS: {m.get("total_marks", "")}')

    doc.add_paragraph('USN: ____________________')
    doc.add_paragraph()
    note = doc.add_paragraph()
    note.add_run(f'Note: {structure["instruction"]}').bold = True
    doc.add_paragraph()

    hdr = doc.add_paragraph()
    hdr.add_run("Q.No.\t\tQuestions\t\t\tMarks\tCO's\tRBT").bold = True

    for part in parts:
        h = doc.add_paragraph()
        h.add_run(part['part_name']).bold = True
        for gi, group in enumerate(part['groups']):
            qnum = group['main_question_num']
            for si, sq in enumerate(group['sub_questions']):
                prefix = _sub_prefix(qnum, sq['sub_part'], si == 0)
                marks = _marks_for_subpart(sq['sub_part'])
                row = doc.add_paragraph()
                row.add_run(
                    f'{prefix}{sq["question_text"]}\t\t{marks}\t'
                    f'{sq["co_mapping"]}\t{sq["rbt_level"]}'
                )
            if gi < len(part['groups']) - 1:
                or_p = doc.add_paragraph()
                or_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                or_p.add_run('OR').bold = True

    doc.add_paragraph()
    sig = doc.add_paragraph()
    sig.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sig.add_run(
        'Course Co-ordinator    Module Co-ordinator    IQAC    Programme Co-ordinator'
    )

    date_str = str(meta.get('exam_date', 'paper'))[:10]
    safe_name = subject_name.replace(' ', '_')
    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'generated_papers')
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, f'QuestionPaper_{safe_name}_{date_str}.docx')
    doc.save(filepath)
    return filepath
