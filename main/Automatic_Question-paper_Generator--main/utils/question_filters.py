"""
Detect and filter placeholder / sample questions.
Only real faculty questions should appear on generated papers.
"""

PLACEHOLDER_PHRASES = (
    'sample question for paper generation',
    'sample alternative',
    'sample first sub-question',
    'explain key concepts of module',
    'neat diagram where applicable',
)

# Bracket tags like [CS401 M1 Q6] or [CS401 Mod1 Option A a]
PLACEHOLDER_TAG_MARKERS = (
    '[cs401 m',
    '[cs401 mod',
)


def is_placeholder_question(question_text):
    """True if this row is auto-generated filler, not a real exam question."""
    if not question_text:
        return False
    text = question_text.strip().lower()
    if any(phrase in text for phrase in PLACEHOLDER_PHRASES):
        return True
    if any(text.startswith(tag) or tag in text for tag in PLACEHOLDER_TAG_MARKERS):
        return True
    if text.startswith('[') and ']' in text[:20] and 'sample' in text:
        return True
    return False


def filter_real_questions(questions):
    """Return only non-placeholder questions."""
    return [q for q in questions if not is_placeholder_question(q.get('question_text'))]
