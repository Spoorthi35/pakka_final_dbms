"""
Semi-Automatic Question Paper Generator
Generates structured papers: each module = PART with two OR groups of 3 sub-questions.
"""

from datetime import datetime, timedelta
from utils.db import execute_query
from config import Config
from utils.paper_layout import PART_LABELS, SUB_PARTS, DIFFICULTY_TO_RBT
from utils.question_filters import filter_real_questions
import random

MIN_QUESTIONS_PER_MODULE = 6


def marks_per_module_for_paper(total_marks, modules):
    """Split total marks evenly across selected modules (one PART per module)."""
    n = len(modules)
    if n == 0:
        return {}
    base, remainder = divmod(total_marks, n)
    per_module = {}
    for i, module in enumerate(sorted(modules)):
        per_module[module] = base + (1 if i < remainder else 0)
    return per_module


def compute_subpart_marks_pattern(marks_per_module):
    """
    Sub-part marks (a, b, c) that sum to marks_per_module, keeping the 7:7:6 ratio.
    Returns None if marks_per_module is too small for three positive parts.
    """
    if marks_per_module < 3:
        return None
    base = Config.SUBPART_MARKS_PATTERN
    base_sum = sum(base)
    if marks_per_module == base_sum:
        return base
    scaled = [max(1, round(marks_per_module * part / base_sum)) for part in base]
    diff = marks_per_module - sum(scaled)
    scaled[-1] += diff
    if scaled[-1] < 1:
        scaled[-1] = 1
        excess = sum(scaled) - marks_per_module
        for i in range(2, -1, -1):
            if excess <= 0:
                break
            take = min(scaled[i] - 1, excess)
            scaled[i] -= take
            excess -= take
    if sum(scaled) != marks_per_module:
        return None
    return tuple(scaled)


def count_bank_questions_by_module(subject_id, modules=None, real_only=True):
    """Questions in bank per module. By default counts only real (non-sample) questions."""
    query = """
        SELECT module_number, question_text
        FROM QuestionBank WHERE subject_id = %s
    """
    params = [subject_id]
    if modules:
        placeholders = ','.join(['%s'] * len(modules))
        query += f" AND module_number IN ({placeholders})"
        params.extend(modules)
    rows = execute_query(query, tuple(params), fetchall=True)
    counts = {}
    for row in rows:
        if real_only and is_placeholder_row(row):
            continue
        mod = row['module_number']
        counts[mod] = counts.get(mod, 0) + 1
    return counts


def is_placeholder_row(row):
    from utils.question_filters import is_placeholder_question
    return is_placeholder_question(row.get('question_text'))


def validate_modules_question_bank(subject_id, modules):
    """
    Ensure each module has at least 6 questions in the bank.

    Returns:
        (ok: bool, errors: list[str])
    """
    counts = count_bank_questions_by_module(subject_id, modules)
    errors = []
    for module in sorted(modules):
        n = counts.get(module, 0)
        if n < MIN_QUESTIONS_PER_MODULE:
            errors.append(
                f'Module {module} does not have enough questions (at least {MIN_QUESTIONS_PER_MODULE} '
                f'questions are required in the bank to form Option A and B of 3 questions each). '
                f'Currently: {n} real question(s). Add more via Question Bank → Add Question or Upload CSV.'
            )
    return len(errors) == 0, errors


def get_available_questions(subject_id, modules, exclude_question_ids=None):
    """Fetch eligible questions for paper generation."""
    module_placeholders = ','.join(['%s'] * len(modules))
    query = f"""
        SELECT q.question_id, q.question_text, q.module_number, q.marks,
               q.difficulty_level, q.co_mapping, q.po_mapping, q.last_used_date,
               q.part_group, q.sub_part, q.rbt_level
        FROM QuestionBank q
        WHERE q.subject_id = %s
          AND q.module_number IN ({module_placeholders})
    """
    params = [subject_id] + list(modules)

    if exclude_question_ids:
        id_placeholders = ','.join(['%s'] * len(exclude_question_ids))
        query += f" AND q.question_id NOT IN ({id_placeholders})"
        params.extend(exclude_question_ids)

    query += " ORDER BY q.module_number, q.part_group, q.sub_part, q.marks"
    rows = execute_query(query, tuple(params), fetchall=True)
    return filter_real_questions(rows)


def get_recently_used_question_ids(subject_id, years=None):
    if years is None:
        years = Config.DUPLICATE_CHECK_YEARS
    cutoff_date = datetime.now() - timedelta(days=years * 365)
    query = """
        SELECT DISTINCT pq.question_id
        FROM PaperQuestions pq
        JOIN ExamPaper ep ON pq.paper_id = ep.paper_id
        WHERE ep.subject_id = %s AND ep.exam_date >= %s
    """
    results = execute_query(query, (subject_id, cutoff_date.date()), fetchall=True)
    return [r['question_id'] for r in results] if results else []


def _pick_three_for_group(group_pool, mod_pool, used_ids):
    """Pick 3 questions for one OR option; prefers tagged sub-parts a, b, c."""
    picked = []
    for sp in SUB_PARTS:
        tagged = [
            q for q in group_pool
            if (q.get('sub_part') or '').lower() == sp and q['question_id'] not in used_ids
        ]
        if tagged:
            choice = random.choice(tagged)
            picked.append(choice)
            used_ids.add(choice['question_id'])
    if len(picked) < 3:
        extra = [
            q for q in group_pool
            if q['question_id'] not in used_ids and q not in picked
        ]
        random.shuffle(extra)
        for q in extra:
            picked.append(q)
            used_ids.add(q['question_id'])
            if len(picked) == 3:
                break
    if len(picked) < 3:
        remaining = [q for q in mod_pool if q['question_id'] not in used_ids]
        random.shuffle(remaining)
        for q in remaining:
            if q['question_id'] not in used_ids:
                picked.append(q)
                used_ids.add(q['question_id'])
            if len(picked) == 3:
                break
    return picked


def _pick_six_for_module(pool, module_number, marks_pattern=None):
    """
    Pick 6 questions: Option A (group 1: a,b,c) and Option B (group 2: a,b,c).
    Prefers questions tagged with matching part_group and sub-parts.
    """
    mod_pool = [q for q in pool if q['module_number'] == module_number]
    if len(mod_pool) < MIN_QUESTIONS_PER_MODULE:
        return None

    marks_pattern = marks_pattern or Config.SUBPART_MARKS_PATTERN
    result = []
    used_ids = set()

    for group_num in (1, 2):
        group_pool = [q for q in mod_pool if (q.get('part_group') or 1) == group_num]
        if len(group_pool) < 3:
            group_pool = [q for q in mod_pool if q['question_id'] not in used_ids]
        picked = _pick_three_for_group(group_pool, mod_pool, used_ids)
        if len(picked) < 3:
            return None

        for sub_idx, q in enumerate(picked):
            row = dict(q)
            row['part_group'] = group_num
            row['sub_part'] = SUB_PARTS[sub_idx]
            row['part_label'] = PART_LABELS[min(module_number - 1, 5)]
            if not row.get('rbt_level'):
                row['rbt_level'] = DIFFICULTY_TO_RBT.get(row.get('difficulty_level', ''), 'L2')
            row['marks'] = Config.SUBPART_MARKS_PATTERN[sub_idx]
            result.append(row)
            mod_pool = [x for x in mod_pool if x['question_id'] not in used_ids]

    return result if len(result) == MIN_QUESTIONS_PER_MODULE else None


def generate_paper(subject_id, total_marks, modules, difficulty_dist):
    """Generate structured paper: per module, 6 questions in 2 OR groups of 3."""
    try:
        from seed_dummy_questions import purge_placeholder_questions
        purge_placeholder_questions()
    except Exception:
        pass

    try:
        from utils.builtin_questions import ensure_builtin_questions
        subject = execute_query(
            'SELECT subject_code FROM Subject WHERE subject_id = %s',
            (subject_id,), fetchone=True,
        )
        if subject:
            ensure_builtin_questions(subject_id, subject['subject_code'])
    except Exception:
        pass

    ok, bank_errors = validate_modules_question_bank(subject_id, modules)
    if not ok:
        return {
            'success': False,
            'questions': [],
            'total_marks': 0,
            'message': ' '.join(bank_errors),
            'distribution': {},
        }

    module_marks = marks_per_module_for_paper(total_marks, modules)
    module_patterns = {}
    for module, mpm in module_marks.items():
        pattern = compute_subpart_marks_pattern(mpm)
        if not pattern:
            return {
                'success': False,
                'questions': [],
                'total_marks': 0,
                'message': (
                    f'Cannot allocate {mpm} marks across three sub-parts for Module {module}. '
                    f'Choose fewer modules or a higher total marks value.'
                ),
                'distribution': {},
            }
        module_patterns[module] = pattern

    recently_used_ids = get_recently_used_question_ids(subject_id)
    available = get_available_questions(subject_id, modules, recently_used_ids)
    used_fallback = False

    if not available:
        available = get_available_questions(subject_id, modules, None)
        used_fallback = True

    for module in modules:
        mod_count = len([q for q in available if q['module_number'] == module])
        if mod_count < MIN_QUESTIONS_PER_MODULE:
            available = get_available_questions(subject_id, modules, None)
            used_fallback = True
            break

    selected = []
    actual_marks = {'Easy': 0, 'Medium': 0, 'Hard': 0}
    failed_modules = []

    for module in sorted(modules):
        module_questions = _pick_six_for_module(
            available, module, module_patterns.get(module),
        )
        if not module_questions:
            failed_modules.append(module)
            continue
        selected.extend(module_questions)
        for q in module_questions:
            level = q.get('difficulty_level', 'Medium')
            if level in actual_marks:
                actual_marks[level] += q['marks']

    if failed_modules:
        counts = count_bank_questions_by_module(subject_id, failed_modules)
        details = ', '.join(f'Module {m} ({counts.get(m, 0)} in bank)' for m in failed_modules)
        return {
            'success': False,
            'questions': selected,
            'total_marks': sum(q['marks'] for q in selected),
            'message': (
                f'Could not form Option A and B for: {details}. '
                f'Each module needs at least {MIN_QUESTIONS_PER_MODULE} questions in the bank.'
            ),
            'distribution': actual_marks,
        }

    order = 1
    main_num = 1
    current_module = None
    current_group = None

    for q in selected:
        q['question_order'] = order
        order += 1
        mod = q['module_number']
        grp = q['part_group']
        if mod != current_module or grp != current_group:
            q['main_question_num'] = main_num
            main_num += 1
            current_module = mod
            current_group = grp
        else:
            q['main_question_num'] = main_num - 1

    achieved_total = sum(
        max(
            sum(x['marks'] for x in selected if x['module_number'] == m and x['part_group'] == 1),
            sum(x['marks'] for x in selected if x['module_number'] == m and x['part_group'] == 2),
        )
        for m in modules
    )

    all_questions_picked = len(selected) == len(modules) * MIN_QUESTIONS_PER_MODULE
    marks_match = achieved_total == total_marks
    success = all_questions_picked and marks_match

    if success:
        message = 'Paper generated successfully!'
        if used_fallback:
            message += ' (Some recently-used questions were included due to limited bank size.)'
    elif not all_questions_picked:
        message = f'Partial generation: {len(selected)} questions selected.'
    elif not marks_match:
        message = (
            f'Could only achieve {achieved_total}/{total_marks} marks with available questions.'
        )
    else:
        message = 'Paper generation failed.'

    return {
        'success': success,
        'questions': selected,
        'total_marks': total_marks,
        'achieved_marks': achieved_total,
        'message': message,
        'distribution': actual_marks,
    }


def validate_paper_config(total_marks, modules, difficulty_dist):
    allowed = [20, 30, 50, 100]
    if total_marks not in allowed:
        return False, f'Total marks must be one of: {", ".join(map(str, allowed))}.'
    if total_marks == 100 and len(modules) != 5:
        return False, '100 marks papers require exactly 5 modules selected (20 marks per PART).'
    if not modules:
        return False, 'At least one module must be selected.'
    if any(m < 1 or m > 6 for m in modules):
        return False, 'Module numbers must be between 1 and 6.'
    if total_marks // len(modules) < 3:
        return False, (
            f'Too many modules for {total_marks} marks. '
            f'Each module needs at least 3 marks (sub-parts a, b, c). '
            f'Select at most {total_marks // 3} module(s).'
        )
    total_pct = sum(difficulty_dist.values())
    if abs(total_pct - 100) > 1:
        return False, f'Difficulty percentages must sum to 100 (currently {total_pct}).'
    return True, ''
