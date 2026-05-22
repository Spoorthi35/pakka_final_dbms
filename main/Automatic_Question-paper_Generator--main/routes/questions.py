"""
Question Bank Routes
--------------------
CRUD operations for managing the question bank.
Supports add, edit, delete, and search/filter functionality.
"""

from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_file
from routes.auth import login_required
from utils.db import execute_query
from utils.question_import import parse_csv_file, import_questions, sample_csv_content
from utils.db import DB_PATH
import io
import os

questions_bp = Blueprint('questions', __name__, url_prefix='/questions')


@questions_bp.route('/')
@login_required
def list_questions():
    """
    List all questions with optional search and filter.
    Supports filtering by subject, module, and difficulty level.
    """
    # Get filter parameters
    subject_id = request.args.get('subject_id', '', type=str)
    module = request.args.get('module', '', type=str)
    difficulty = request.args.get('difficulty', '', type=str)
    search = request.args.get('search', '', type=str)

    # Build dynamic query
    query = """
        SELECT q.*, s.subject_name, s.subject_code
        FROM QuestionBank q
        JOIN Subject s ON q.subject_id = s.subject_id
        WHERE 1=1
    """
    params = []

    if subject_id:
        query += " AND q.subject_id = %s"
        params.append(int(subject_id))

    if module:
        query += " AND q.module_number = %s"
        params.append(int(module))

    if difficulty:
        query += " AND q.difficulty_level = %s"
        params.append(difficulty)

    if search:
        query += " AND q.question_text LIKE %s"
        params.append(f'%{search}%')

    query += " ORDER BY q.subject_id, q.module_number, q.question_id"

    questions = execute_query(query, tuple(params), fetchall=True)

    bank_total = execute_query('SELECT COUNT(*) as c FROM QuestionBank', fetchone=True)['c']

    # Get subjects for filter dropdown
    subjects = execute_query(
        "SELECT * FROM Subject ORDER BY subject_name",
        fetchall=True
    )

    return render_template('questions/list.html',
                           questions=questions,
                           subjects=subjects,
                           bank_total=bank_total,
                           db_path=DB_PATH,
                           filters={
                               'subject_id': subject_id,
                               'module': module,
                               'difficulty': difficulty,
                               'search': search
                           })


@questions_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_question():
    """Add a new question to the question bank."""

    if request.method == 'POST':
        # Extract form data
        subject_id = request.form.get('subject_id', type=int)
        question_text = request.form.get('question_text', '').strip()
        module_number = request.form.get('module_number', type=int)
        marks = request.form.get('marks', type=int)
        difficulty_level = request.form.get('difficulty_level', '').strip()
        co_mapping = request.form.get('co_mapping', '').strip()
        po_mapping = request.form.get('po_mapping', '').strip()
        part_group = request.form.get('part_group', 1, type=int)
        sub_part = request.form.get('sub_part', 'a').strip().lower()
        rbt_level = request.form.get('rbt_level', 'L2').strip()

        # Server-side validation
        errors = []
        if not subject_id:
            errors.append('Subject is required.')
        if not question_text:
            errors.append('Question text is required.')
        if not module_number or module_number < 1 or module_number > 6:
            errors.append('Module number must be between 1 and 6.')
        if not marks or marks < 1:
            errors.append('Marks must be a positive number.')
        if difficulty_level not in ('Easy', 'Medium', 'Hard'):
            errors.append('Invalid difficulty level.')
        if not co_mapping:
            errors.append('CO mapping is required.')
        if not po_mapping:
            errors.append('PO mapping is required.')
        if part_group not in (1, 2):
            errors.append('Part group must be 1 or 2 (OR alternative).')
        if sub_part not in ('a', 'b', 'c'):
            errors.append('Sub-part must be a, b, or c.')

        # Check for duplicate question text in same subject
        if question_text and subject_id:
            existing = execute_query(
                "SELECT question_id FROM QuestionBank WHERE subject_id = %s AND question_text = %s",
                (subject_id, question_text),
                fetchone=True
            )
            if existing:
                errors.append('A question with identical text already exists for this subject.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            subjects = execute_query("SELECT * FROM Subject ORDER BY subject_name", fetchall=True)
            return render_template('questions/add.html', subjects=subjects,
                                   form_data=request.form)

        # Insert the question
        try:
            execute_query(
                """INSERT INTO QuestionBank
                   (subject_id, question_text, module_number, marks,
                    difficulty_level, co_mapping, po_mapping, part_group, sub_part,
                    rbt_level, added_by)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (subject_id, question_text, module_number, marks,
                 difficulty_level, co_mapping, po_mapping, part_group, sub_part,
                 rbt_level, session['faculty_id']),
                commit=True
            )
            flash('Question added successfully!', 'success')
            return redirect(url_for('questions.list_questions'))
        except Exception as e:
            flash(f'Error adding question: {str(e)}', 'danger')

    # GET request — show empty form
    subjects = execute_query("SELECT * FROM Subject ORDER BY subject_name", fetchall=True)
    return render_template('questions/add.html', subjects=subjects, form_data={})


@questions_bp.route('/edit/<int:question_id>', methods=['GET', 'POST'])
@login_required
def edit_question(question_id):
    """Edit an existing question."""

    # Fetch the question
    question = execute_query(
        "SELECT * FROM QuestionBank WHERE question_id = %s",
        (question_id,),
        fetchone=True
    )

    if not question:
        flash('Question not found.', 'danger')
        return redirect(url_for('questions.list_questions'))

    if request.method == 'POST':
        # Extract form data
        subject_id = request.form.get('subject_id', type=int)
        question_text = request.form.get('question_text', '').strip()
        module_number = request.form.get('module_number', type=int)
        marks = request.form.get('marks', type=int)
        difficulty_level = request.form.get('difficulty_level', '').strip()
        co_mapping = request.form.get('co_mapping', '').strip()
        po_mapping = request.form.get('po_mapping', '').strip()
        part_group = request.form.get('part_group', 1, type=int)
        sub_part = request.form.get('sub_part', 'a').strip().lower()
        rbt_level = request.form.get('rbt_level', 'L2').strip()

        # Server-side validation
        errors = []
        if not subject_id:
            errors.append('Subject is required.')
        if not question_text:
            errors.append('Question text is required.')
        if not module_number or module_number < 1 or module_number > 6:
            errors.append('Module number must be between 1 and 6.')
        if not marks or marks < 1:
            errors.append('Marks must be a positive number.')
        if difficulty_level not in ('Easy', 'Medium', 'Hard'):
            errors.append('Invalid difficulty level.')
        if not co_mapping:
            errors.append('CO mapping is required.')
        if not po_mapping:
            errors.append('PO mapping is required.')
        if part_group not in (1, 2):
            errors.append('Part group must be 1 or 2.')
        if sub_part not in ('a', 'b', 'c'):
            errors.append('Sub-part must be a, b, or c.')

        if errors:
            for error in errors:
                flash(error, 'danger')
            subjects = execute_query("SELECT * FROM Subject ORDER BY subject_name", fetchall=True)
            return render_template('questions/edit.html', question=question,
                                   subjects=subjects, form_data=request.form)

        # Update the question
        try:
            execute_query(
                """UPDATE QuestionBank SET
                   subject_id = %s, question_text = %s, module_number = %s,
                   marks = %s, difficulty_level = %s, co_mapping = %s, po_mapping = %s,
                   part_group = %s, sub_part = %s, rbt_level = %s
                   WHERE question_id = %s""",
                (subject_id, question_text, module_number, marks,
                 difficulty_level, co_mapping, po_mapping, part_group, sub_part,
                 rbt_level, question_id),
                commit=True
            )
            flash('Question updated successfully!', 'success')
            return redirect(url_for('questions.list_questions'))
        except Exception as e:
            flash(f'Error updating question: {str(e)}', 'danger')

    # GET request — show pre-filled form
    subjects = execute_query("SELECT * FROM Subject ORDER BY subject_name", fetchall=True)
    return render_template('questions/edit.html', question=question,
                           subjects=subjects, form_data={})


@questions_bp.route('/delete/<int:question_id>', methods=['POST'])
@login_required
def delete_question(question_id):
    """Delete a question from the question bank."""

    # Check if question exists
    question = execute_query(
        "SELECT question_id FROM QuestionBank WHERE question_id = %s",
        (question_id,),
        fetchone=True
    )

    if not question:
        flash('Question not found.', 'danger')
        return redirect(url_for('questions.list_questions'))

    # Check if question is used in any paper
    used_in_paper = execute_query(
        "SELECT COUNT(*) as count FROM PaperQuestions WHERE question_id = %s",
        (question_id,),
        fetchone=True
    )['count']

    if used_in_paper > 0:
        flash('Cannot delete this question as it is used in existing papers.', 'warning')
        return redirect(url_for('questions.list_questions'))

    try:
        execute_query(
            "DELETE FROM QuestionBank WHERE question_id = %s",
            (question_id,),
            commit=True
        )
        flash('Question deleted successfully!', 'success')
    except Exception as e:
        flash(f'Error deleting question: {str(e)}', 'danger')

    return redirect(url_for('questions.list_questions'))


@questions_bp.route('/seed-dummies', methods=['POST'])
@login_required
def seed_dummies():
    """Insert placeholder questions for testing only (not used in real papers)."""
    try:
        from migrate_db import migrate
        migrate()
        from seed_dummy_questions import run_seed
        added = run_seed(force=False)
        total = execute_query('SELECT COUNT(*) as c FROM QuestionBank', fetchone=True)['c']
        flash(
            f'Added {added} test placeholder(s). Total in database: {total}. '
            f'These are not used when generating papers — add real questions for exams.',
            'warning',
        )
    except Exception as e:
        flash(f'Seed failed: {str(e)}', 'danger')
    return redirect(url_for('questions.list_questions'))


@questions_bp.route('/sync-curriculum', methods=['POST'])
@login_required
def sync_curriculum():
    """Load built-in curriculum questions (e.g. CS401 Computer Networks)."""
    try:
        from seed_dummy_questions import purge_placeholder_questions
        from utils.builtin_questions import sync_all_builtin_subjects
        purge_placeholder_questions()
        added = sync_all_builtin_subjects()
        flash(f'Curriculum sync complete. Added {added} new question(s) to the bank.', 'success')
    except Exception as e:
        flash(f'Sync failed: {str(e)}', 'danger')
    return redirect(url_for('questions.list_questions'))


@questions_bp.route('/remove-samples', methods=['POST'])
@login_required
def remove_sample_questions():
    """Delete auto-generated sample/placeholder questions from the bank."""
    try:
        from seed_dummy_questions import purge_placeholder_questions
        removed = purge_placeholder_questions()
        total = execute_query('SELECT COUNT(*) as c FROM QuestionBank', fetchone=True)['c']
        if removed:
            flash(
                f'Removed {removed} sample question(s). {total} real question(s) remain in the bank.',
                'success',
            )
        else:
            flash('No sample questions found in the bank.', 'info')
    except Exception as e:
        flash(f'Could not remove samples: {str(e)}', 'danger')
    return redirect(url_for('questions.list_questions'))


@questions_bp.route('/upload', methods=['GET', 'POST'])
@login_required
def upload_questions():
    """Bulk upload questions from CSV."""
    if request.method == 'POST':
        if 'csv_file' not in request.files or not request.files['csv_file'].filename:
            flash('Please select a CSV file to upload.', 'danger')
            return redirect(url_for('questions.upload_questions'))

        f = request.files['csv_file']
        if not f.filename.lower().endswith('.csv'):
            flash('Only CSV files are supported.', 'danger')
            return redirect(url_for('questions.upload_questions'))

        rows, parse_errors = parse_csv_file(f.stream)
        if parse_errors:
            for err in parse_errors:
                flash(err, 'danger')
            return redirect(url_for('questions.upload_questions'))

        inserted, import_errors = import_questions(rows, session['faculty_id'])
        if import_errors:
            for err in import_errors[:10]:
                flash(err, 'danger')
            if len(import_errors) > 10:
                flash(f'...and {len(import_errors) - 10} more errors.', 'warning')
            return redirect(url_for('questions.upload_questions'))

        flash(f'Successfully imported {inserted} question(s)!', 'success')
        return redirect(url_for('questions.list_questions'))

    return render_template('questions/upload.html')


@questions_bp.route('/upload/sample')
@login_required
def download_sample():
    """Download sample CSV template."""
    sample_path = os.path.join(
        os.path.dirname(os.path.dirname(__file__)),
        'static', 'samples', 'question_bank_template.csv',
    )
    if os.path.exists(sample_path):
        return send_file(sample_path, as_attachment=True,
                         download_name='question_bank_template.csv')
    return send_file(
        io.BytesIO(sample_csv_content().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name='question_bank_template.csv',
    )
