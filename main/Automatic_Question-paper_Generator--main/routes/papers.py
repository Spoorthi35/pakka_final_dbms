"""
Paper Generation & Archive Routes
"""

from flask import (Blueprint, render_template, request, redirect,
                   url_for, flash, session, send_file, jsonify)
from routes.auth import login_required
from utils.db import execute_query
from utils.paper_generator import (
    generate_paper, validate_paper_config, validate_modules_question_bank,
    count_bank_questions_by_module,
)
from utils.pdf_export import generate_pdf
from utils.docx_export import generate_docx
from utils.txt_export import generate_txt
from utils.paper_layout import build_paper_structure, assign_main_question_numbers

papers_bp = Blueprint('papers', __name__, url_prefix='/papers')

EXPORT_FORMATS = {
    'pdf': ('application/pdf', generate_pdf, '.pdf'),
    'docx': ('application/vnd.openxmlformats-officedocument.wordprocessingml.document', generate_docx, '.docx'),
    'txt': ('text/plain', generate_txt, '.txt'),
}


def _serialize_questions(questions):
    out = []
    for q in questions:
        q_copy = dict(q)
        for key in ['last_used_date', 'created_at', 'updated_at']:
            if q_copy.get(key):
                q_copy[key] = str(q_copy[key])
        out.append(q_copy)
    return out


def _get_paper_with_questions(paper_id):
    paper = execute_query(
        """SELECT ep.*, s.subject_name, s.subject_code, s.semester, f.name as faculty_name
           FROM ExamPaper ep
           JOIN Subject s ON ep.subject_id = s.subject_id
           JOIN Faculty f ON ep.faculty_id = f.faculty_id
           WHERE ep.paper_id = %s""",
        (paper_id,), fetchone=True,
    )
    if not paper:
        return None, None

    questions = execute_query(
        """SELECT q.*, pq.question_order, pq.part_label, pq.part_group,
                  pq.sub_part, pq.main_question_num
           FROM PaperQuestions pq
           JOIN QuestionBank q ON pq.question_id = q.question_id
           WHERE pq.paper_id = %s
           ORDER BY pq.question_order""",
        (paper_id,), fetchall=True,
    )
    return paper, questions


@papers_bp.route('/')
@login_required
def list_papers():
    subject_id = request.args.get('subject_id', '', type=str)
    search = request.args.get('search', '', type=str)

    query = """
        SELECT ep.*, s.subject_name, s.subject_code, f.name as faculty_name,
               (SELECT COUNT(*) FROM PaperQuestions pq WHERE pq.paper_id = ep.paper_id) as question_count
        FROM ExamPaper ep
        JOIN Subject s ON ep.subject_id = s.subject_id
        JOIN Faculty f ON ep.faculty_id = f.faculty_id
        WHERE 1=1
    """
    params = []
    if subject_id:
        query += " AND ep.subject_id = %s"
        params.append(int(subject_id))
    if search:
        query += " AND (s.subject_name LIKE %s OR ep.exam_type LIKE %s)"
        params.extend([f'%{search}%', f'%{search}%'])
    query += " ORDER BY ep.generated_at DESC"

    papers = execute_query(query, tuple(params), fetchall=True)
    subjects = execute_query("SELECT * FROM Subject ORDER BY subject_name", fetchall=True)
    return render_template('papers/list.html', papers=papers, subjects=subjects,
                           filters={'subject_id': subject_id, 'search': search})


@papers_bp.route('/generate', methods=['GET', 'POST'])
@login_required
def generate():
    if request.method == 'POST':
        subject_id = request.form.get('subject_id', type=int)
        total_marks = request.form.get('total_marks', type=int)
        modules = request.form.getlist('modules', type=int)
        easy_pct = request.form.get('easy_pct', 30, type=int)
        medium_pct = request.form.get('medium_pct', 50, type=int)
        hard_pct = request.form.get('hard_pct', 20, type=int)
        difficulty_dist = {'Easy': easy_pct, 'Medium': medium_pct, 'Hard': hard_pct}

        is_valid, error_msg = validate_paper_config(total_marks, modules, difficulty_dist)
        if not is_valid:
            flash(error_msg, 'danger')
            subjects = execute_query("SELECT * FROM Subject ORDER BY subject_name", fetchall=True)
            return render_template('papers/generate.html', subjects=subjects, form_data=request.form)

        bank_ok, bank_errors = validate_modules_question_bank(subject_id, modules)
        if not bank_ok:
            for err in bank_errors:
                flash(err, 'danger')
            subjects = execute_query("SELECT * FROM Subject ORDER BY subject_name", fetchall=True)
            return render_template('papers/generate.html', subjects=subjects, form_data=request.form)

        result = generate_paper(subject_id, total_marks, modules, difficulty_dist)
        if not result['questions']:
            flash(result['message'], 'warning')
            subjects = execute_query("SELECT * FROM Subject ORDER BY subject_name", fetchall=True)
            return render_template('papers/generate.html', subjects=subjects, form_data=request.form)

        subject = execute_query(
            "SELECT * FROM Subject WHERE subject_id = %s", (subject_id,), fetchone=True,
        )

        session['paper_preview'] = {
            'subject_id': subject_id,
            'subject_name': subject['subject_name'],
            'subject_code': subject['subject_code'],
            'semester': subject['semester'],
            'total_marks': total_marks,
            'achieved_marks': result.get('achieved_marks', result['total_marks']),
            'questions': _serialize_questions(result['questions']),
            'distribution': result['distribution'],
            'difficulty_dist': difficulty_dist,
            'modules': modules,
            'message': result['message'],
            'success': result['success'],
        }
        return redirect(url_for('papers.preview'))

    subjects = execute_query("SELECT * FROM Subject ORDER BY subject_name", fetchall=True)
    return render_template('papers/generate.html', subjects=subjects, form_data={})


@papers_bp.route('/preview')
@login_required
def preview():
    preview_data = session.get('paper_preview')
    if not preview_data:
        flash('No paper preview available. Please generate a paper first.', 'warning')
        return redirect(url_for('papers.generate'))

    meta = {
        'subject_name': preview_data['subject_name'],
        'subject_code': preview_data.get('subject_code', ''),
        'course_name': preview_data['subject_name'],
        'course_code': preview_data.get('subject_code', ''),
        'total_marks': preview_data.get('total_marks', 0),
        'exam_date': '',
        'exam_time': '',
        'semester_label': f'{preview_data.get("semester", "")} SEM',
    }
    structure = build_paper_structure(meta, preview_data['questions'])
    structure['parts'] = assign_main_question_numbers(structure['parts'])

    return render_template('papers/preview.html', preview=preview_data, structure=structure)


@papers_bp.route('/preview/download')
@login_required
def preview_download():
    """Download preview paper as PDF, Word, or Text before saving."""
    preview_data = session.get('paper_preview')
    if not preview_data:
        flash('No paper preview available.', 'warning')
        return redirect(url_for('papers.generate'))

    fmt = request.args.get('format', 'pdf').lower()
    if fmt not in EXPORT_FORMATS:
        flash('Invalid format. Use pdf, docx, or txt.', 'danger')
        return redirect(url_for('papers.preview'))

    from datetime import date
    paper = {
        'subject_name': preview_data['subject_name'],
        'subject_code': preview_data.get('subject_code', ''),
        'course_name': preview_data['subject_name'],
        'course_code': preview_data.get('subject_code', ''),
        'exam_date': date.today().isoformat(),
        'exam_time': '11.15 AM to 12.45 PM',
        'total_marks': preview_data.get('achieved_marks', preview_data.get('total_marks', 0)),
        'exam_type': 'Internal Assessment',
        'semester_label': f'{preview_data.get("semester", "")} SEM',
    }
    try:
        mimetype, generator, ext = EXPORT_FORMATS[fmt]
        filepath = generator(
            paper, preview_data['questions'],
            preview_data['subject_name'], session.get('faculty_name', 'Faculty'),
        )
        base = f"QuestionPaper_{preview_data['subject_name'].replace(' ', '_')}_{paper['exam_date']}"
        return send_file(filepath, as_attachment=True, download_name=f'{base}{ext}', mimetype=mimetype)
    except Exception as e:
        flash(f'Error generating {fmt.upper()}: {str(e)}', 'danger')
        return redirect(url_for('papers.preview'))


@papers_bp.route('/save', methods=['POST'])
@login_required
def save_paper():
    preview_data = session.get('paper_preview')
    if not preview_data:
        flash('No paper data found.', 'warning')
        return redirect(url_for('papers.generate'))

    exam_type = request.form.get('exam_type', 'Internal Assessment').strip()
    exam_date = request.form.get('exam_date', '').strip()
    exam_time = request.form.get('exam_time', '').strip()
    course_name = request.form.get('course_name', '').strip()
    course_code = request.form.get('course_code', '').strip()
    semester_label = request.form.get('semester_label', '').strip()
    max_marks = request.form.get('max_marks', type=int) or preview_data.get('total_marks', 50)

    if not exam_date:
        flash('Exam date is required.', 'danger')
        return redirect(url_for('papers.preview'))
    if not exam_time:
        flash('Exam time is required.', 'danger')
        return redirect(url_for('papers.preview'))
    if not course_name:
        flash('Course name is required.', 'danger')
        return redirect(url_for('papers.preview'))

    if not course_code:
        course_code = preview_data.get('subject_code', '')
    if not semester_label:
        semester_label = f'{preview_data.get("semester", "")} SEM'

    try:
        paper_id = execute_query(
            """INSERT INTO ExamPaper
               (subject_id, faculty_id, total_marks, exam_type, exam_date,
                course_code, course_name, exam_time, semester_label)
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (
                preview_data['subject_id'], session['faculty_id'], max_marks,
                exam_type, exam_date, course_code, course_name, exam_time, semester_label,
            ),
            commit=True,
        )

        for q in preview_data['questions']:
            execute_query(
                """INSERT INTO PaperQuestions
                   (paper_id, question_id, question_order, part_label, part_group,
                    sub_part, main_question_num)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (
                    paper_id, q['question_id'], q.get('question_order', 1),
                    q.get('part_label'), q.get('part_group', 1),
                    q.get('sub_part', 'a'), q.get('main_question_num'),
                ),
                commit=True,
            )
            execute_query(
                "UPDATE QuestionBank SET last_used_date = %s WHERE question_id = %s",
                (exam_date, q['question_id']), commit=True,
            )

        session.pop('paper_preview', None)
        flash('Question paper saved successfully!', 'success')
        return redirect(url_for('papers.view_paper', paper_id=paper_id))
    except Exception as e:
        flash(f'Error saving paper: {str(e)}', 'danger')
        return redirect(url_for('papers.preview'))


@papers_bp.route('/view/<int:paper_id>')
@login_required
def view_paper(paper_id):
    paper, questions = _get_paper_with_questions(paper_id)
    if not paper:
        flash('Paper not found.', 'danger')
        return redirect(url_for('papers.list_papers'))

    meta = dict(paper)
    structure = build_paper_structure(meta, questions)
    structure['parts'] = assign_main_question_numbers(structure['parts'])

    return render_template('papers/view.html', paper=paper, questions=questions, structure=structure)


@papers_bp.route('/download/<int:paper_id>')
@login_required
def download_paper(paper_id):
    fmt = request.args.get('format', 'pdf').lower()
    if fmt not in EXPORT_FORMATS:
        flash('Invalid format. Use pdf, docx, or txt.', 'danger')
        return redirect(url_for('papers.view_paper', paper_id=paper_id))

    paper, questions = _get_paper_with_questions(paper_id)
    if not paper:
        flash('Paper not found.', 'danger')
        return redirect(url_for('papers.list_papers'))

    mimetype, generator, ext = EXPORT_FORMATS[fmt]
    try:
        filepath = generator(
            paper, questions, paper['subject_name'], paper['faculty_name'],
        )
        base = f"QuestionPaper_{paper['subject_name'].replace(' ', '_')}_{paper['exam_date']}"
        return send_file(filepath, as_attachment=True, download_name=f'{base}{ext}')
    except Exception as e:
        flash(f'Error generating {fmt.upper()}: {str(e)}', 'danger')
        return redirect(url_for('papers.view_paper', paper_id=paper_id))


@papers_bp.route('/api/subject-modules/<int:subject_id>')
@login_required
def get_subject_modules(subject_id):
    counts = count_bank_questions_by_module(subject_id)
    modules = execute_query(
        "SELECT DISTINCT module_number FROM QuestionBank WHERE subject_id = %s ORDER BY module_number",
        (subject_id,), fetchall=True,
    )
    result = []
    for m in modules:
        mod = m['module_number']
        cnt = counts.get(mod, 0)
        result.append({
            'module': mod,
            'count': cnt,
            'ready': cnt >= 6,
        })
    return jsonify(result)
