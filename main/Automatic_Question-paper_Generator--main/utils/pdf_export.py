"""
PDF Export — Bangalore Institute of Technology question paper layout
with bordered question grid (Q.No. | Questions | Marks | CO's | RBT).
"""

from fpdf import FPDF
import os
from config import Config
from utils.paper_layout import (
    build_paper_structure,
    assign_main_question_numbers,
    SUB_PARTS,
)

MARGIN_L = 11
X_SEM = 179
X_MAX_MARKS = 171

# Table column widths (mm) — full grid
W_QNO = 15
W_TEXT = 128
W_MARKS = 14
W_CO = 18
W_RBT = 14
TABLE_RIGHT = MARGIN_L + W_QNO + W_TEXT + W_MARKS + W_CO + W_RBT

X_TEXT = MARGIN_L + W_QNO + 1
TEXT_COL_W = W_TEXT - 2


def _marks_for_subpart(sub_part):
    sp = (sub_part or 'a').lower().rstrip(')')[:1]
    if sp in SUB_PARTS:
        return Config.SUBPART_MARKS_PATTERN[SUB_PARTS.index(sp)]
    return Config.SUBPART_MARKS_PATTERN[0]


def _sub_prefix(main_num, sub_part, is_first):
    sp = sub_part.rstrip(')').lower()
    if is_first:
        return f'{main_num} {sp}) '
    return f'    {sp}) '


class QuestionPaperPDF(FPDF):
    def __init__(self, structure):
        super().__init__()
        self.structure = structure
        self.meta = structure['metadata']
        self._header_done = False
        self.set_auto_page_break(auto=True, margin=20)
        self.set_margins(MARGIN_L, 10, 10)

    def header(self):
        pass

    def footer(self):
        self.set_y(-14)
        self.set_font('Helvetica', '', 9)
        self.cell(0, 5, f'Page {self.page_no()}/{{nb}}', align='R')

    def _sanitize(self, text):
        replacements = {
            '\u2013': '-', '\u2014': '--', '\u2018': "'", '\u2019': "'",
            '\u201c': '"', '\u201d': '"', '\u2026': '...', '\u2022': '*',
            '\u00d7': 'x', '\u00f7': '/',
        }
        for old, new in replacements.items():
            text = text.replace(old, new)
        return text.encode('latin-1', 'replace').decode('latin-1')

    def _course_line(self):
        course = self.meta['course_name']
        code = self.meta['course_code']
        if code and code not in course:
            return f'COURSE (CODE): {course} ({code})'
        return f'COURSE (CODE): {course}'

    def _set_grid_color(self):
        self.set_draw_color(0, 0, 0)
        self.set_line_width(0.25)

    def _draw_row_grid(self, y_top, y_bottom):
        """Draw bordered grid lines for one table row."""
        self._set_grid_color()
        splits = [
            MARGIN_L,
            MARGIN_L + W_QNO,
            MARGIN_L + W_QNO + W_TEXT,
            MARGIN_L + W_QNO + W_TEXT + W_MARKS,
            MARGIN_L + W_QNO + W_TEXT + W_MARKS + W_CO,
            TABLE_RIGHT,
        ]
        for x in splits:
            self.line(x, y_top, x, y_bottom)
        self.line(MARGIN_L, y_top, TABLE_RIGHT, y_top)
        self.line(MARGIN_L, y_bottom, TABLE_RIGHT, y_bottom)

    def _render_institute_header(self):
        self.set_font('Helvetica', 'B', 14)
        self.cell(0, 7, self.meta['institute_name'], ln=True, align='C')
        self.set_font('Helvetica', '', 10)
        self.cell(0, 5, self.meta['institute_address'], ln=True, align='C')
        self.ln(2)
        self.set_font('Helvetica', 'B', 11)
        self.cell(0, 6, self.meta['test_title'], ln=True, align='C')
        self.cell(0, 5, self.meta['test_subtitle'], ln=True, align='C')
        self.ln(4)

        y = self.get_y()
        self.set_font('Helvetica', '', 10)
        self.set_xy(MARGIN_L, y)
        self.cell(120, 5, self._course_line())
        sem = self.meta.get('semester_label', '')
        if sem:
            self.set_xy(X_SEM, y)
            self.cell(30, 5, f'SEM: {sem}')

        y = self.get_y() + 6
        dt = self.meta.get('exam_date', '')
        if self.meta.get('exam_time'):
            dt = f'{dt} & {self.meta["exam_time"]}' if dt else self.meta['exam_time']
        self.set_xy(MARGIN_L, y)
        self.cell(130, 5, f'DATE & TIME: {dt}')
        self.set_xy(X_MAX_MARKS, y)
        self.cell(30, 5, f'MAX MARKS: {self.meta.get("total_marks", "")}')

        self.ln(8)
        self.set_x(MARGIN_L)
        self.cell(0, 5, 'USN: ____________________', ln=True)
        self.ln(3)
        self.set_font('Helvetica', 'B', 9)
        self.cell(0, 5, f'Note: {self.structure["instruction"]}', ln=True)
        self.ln(4)
        self._header_done = True

    def _render_table_header(self):
        y0 = self.get_y()
        h = 7
        self.set_font('Helvetica', 'B', 9)
        self.set_xy(MARGIN_L, y0)
        self.cell(W_QNO, h, 'Q.No.', border=1, align='C')
        self.cell(W_TEXT, h, 'Questions', border=1, align='C')
        self.cell(W_MARKS, h, 'Marks', border=1, align='C')
        self.cell(W_CO, h, "CO's", border=1, align='C')
        self.cell(W_RBT, h, 'RBT', border=1, align='C', ln=True)
        self.set_y(y0 + h)

    def _maybe_page_break(self):
        if self.get_y() > 250:
            self.add_page()
            self._render_table_header()

    def _render_sub_question(self, main_num, sub_part, is_first, text, co, rbt):
        self._maybe_page_break()
        y0 = self.get_y()
        prefix = _sub_prefix(main_num, sub_part, is_first)
        marks = _marks_for_subpart(sub_part)

        self.set_font('Helvetica', '', 9)
        self.set_xy(X_TEXT, y0)
        self.multi_cell(TEXT_COL_W, 4.5, self._sanitize(text))
        y1 = self.get_y()
        row_h = max(7, y1 - y0)

        self.set_font('Helvetica', '', 9)
        self.set_xy(MARGIN_L, y0)
        self.cell(W_QNO, row_h, prefix, align='L')
        self.set_xy(MARGIN_L + W_QNO + W_TEXT, y0)
        self.cell(W_MARKS, row_h, str(marks), align='C')
        self.cell(W_CO, row_h, self._sanitize(str(co)), align='C')
        self.cell(W_RBT, row_h, str(rbt), align='C')

        self._draw_row_grid(y0, y0 + row_h)
        self.set_xy(MARGIN_L, y0 + row_h)
        self.ln(0.5)

    def render_body(self):
        if not self._header_done:
            self._render_institute_header()
        self._render_table_header()

        parts = assign_main_question_numbers(self.structure['parts'])
        for part in parts:
            self.ln(2)
            self.set_font('Helvetica', 'B', 11)
            self.cell(0, 6, self._sanitize(part['part_name']), ln=True)
            self.ln(1)

            for gi, group in enumerate(part['groups']):
                qnum = group['main_question_num']
                for si, sq in enumerate(group['sub_questions']):
                    self._render_sub_question(
                        qnum,
                        sq['sub_part'],
                        si == 0,
                        sq['question_text'],
                        sq['co_mapping'],
                        sq['rbt_level'],
                    )
                if gi < len(part['groups']) - 1:
                    self.ln(2)
                    self.set_font('Helvetica', 'B', 12)
                    self.cell(0, 7, 'OR', ln=True, align='C')
                    self.ln(2)

        self.ln(12)
        self.set_font('Helvetica', '', 9)
        self.cell(
            0, 5,
            'Course Co-ordinator    Module Co-ordinator    IQAC    Programme Co-ordinator',
            align='C', ln=True,
        )

    def generate(self):
        self.alias_nb_pages()
        self.add_page()
        self.render_body()
        return self


def generate_pdf(paper_data, questions, subject_name, faculty_name):
    meta = dict(paper_data)
    meta['subject_name'] = subject_name
    meta['faculty_name'] = faculty_name
    if not meta.get('course_name'):
        meta['course_name'] = subject_name
    if not meta.get('course_code'):
        meta['course_code'] = meta.get('subject_code', '')

    structure = build_paper_structure(meta, questions)
    pdf = QuestionPaperPDF(structure)
    pdf.generate()

    date_str = str(meta.get('exam_date', 'paper'))[:10]
    safe_name = subject_name.replace(' ', '_')
    output_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'generated_papers')
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, f'QuestionPaper_{safe_name}_{date_str}.pdf')
    pdf.output(filepath)
    return filepath
