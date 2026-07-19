# question_grading.py - 题目判分逻辑
import re
import math
from typing import Any, List, Optional, Set
from data_models import Question
from question_types import QuestionType, is_subjective, is_auto_gradable


def _to_index(val) -> Optional[int]:
    if val is None:
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        val = val.strip()
        if len(val) == 1 and val.upper().isalpha():
            return ord(val.upper()) - ord('A')
        try:
            return int(val)
        except (ValueError, TypeError):
            pass
    return None


def _to_index_list(val) -> List[int]:
    if val is None:
        return []
    if isinstance(val, list):
        result = []
        for item in val:
            idx = _to_index(item)
            if idx is not None:
                result.append(idx)
        return sorted(set(result))
    if isinstance(val, str):
        val = val.strip()
        letters = re.findall(r'[A-Ha-h]', val)
        if letters:
            return sorted(set(ord(ch.upper()) - ord('A') for ch in letters))
        nums = re.findall(r'\d+', val)
        if nums:
            return sorted(set(int(n) for n in nums))
        return []
    if isinstance(val, int):
        return [val]
    return []


def _to_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip() in ["正确", "对", "是", "True", "true", "1", "√", "✓"]
    if isinstance(val, (int, float)):
        return bool(val)
    return False


def _normalize_text(s: str) -> str:
    s = str(s or "").strip().lower()
    remove = set("，。、；：,.;:()（） \"'\u201c\u201d\u2018\u2019")
    return "".join(c for c in s if c not in remove and not c.isspace())


def _text_match(user: str, correct: Any, synonyms: Optional[List[str]] = None) -> bool:
    user_n = _normalize_text(user)
    if not user_n:
        return False
    candidates = []
    if isinstance(correct, list):
        candidates = [str(c) for c in correct]
    else:
        candidates = [str(correct)]
    if synonyms:
        candidates.extend(str(s) for s in synonyms)
    return any(_normalize_text(c) == user_n for c in candidates if c)


def _check_single(user_answer: Any, correct_answer: Any) -> float:
    u = _to_index(user_answer)
    c = _to_index(correct_answer)
    if u is None or c is None:
        return 0.0
    return 1.0 if u == c else 0.0


def _check_multiple(user_answer: Any, correct_answer: Any, scoring_rule: str) -> float:
    user_set = set(_to_index_list(user_answer))
    correct_set = set(_to_index_list(correct_answer))
    if not correct_set:
        return 0.0
    if not user_set:
        return 0.0
    if user_set == correct_set:
        return 1.0
    if scoring_rule == "proportional":
        wrong = user_set - correct_set
        if wrong:
            return 0.0
        return len(user_set) / len(correct_set)
    return 0.0


def _check_indefinite(user_answer: Any, correct_answer: Any) -> float:
    user_set = set(_to_index_list(user_answer))
    correct_set = set(_to_index_list(correct_answer))
    if not user_set or not correct_set:
        return 0.0
    if user_set == correct_set:
        return 1.0
    return 0.0


def _check_multi_blank_choice(user_answer: Any, question: Question) -> float:
    blanks = question.blank_options or []
    answers = question.blank_answers or question.correct_answer
    if not blanks:
        return 0.0
    if not isinstance(user_answer, list):
        return 0.0
    if not isinstance(answers, list):
        answers = [answers] * len(blanks)
    total = len(blanks)
    correct_count = 0
    for i in range(total):
        ua = user_answer[i] if i < len(user_answer) else None
        ca = answers[i] if i < len(answers) else None
        if ua is None:
            continue
        if _to_index(ua) == _to_index(ca):
            correct_count += 1
    return correct_count / total if total else 0.0


def _check_matching(user_answer: Any, question: Question) -> float:
    subs = question.sub_questions
    if not subs:
        return 0.0
    if not isinstance(user_answer, list):
        return 0.0
    total = len(subs)
    correct_count = 0
    for i, sq in enumerate(subs):
        ca = sq.get("correct_answer", sq.get("answer", ""))
        ua = user_answer[i] if i < len(user_answer) else None
        if ua is None:
            continue
        if _to_index(ua) == _to_index(ca):
            correct_count += 1
    return correct_count / total if total else 0.0


def _check_true_false_correction(user_answer: Any, question: Question) -> float:
    if not isinstance(user_answer, dict):
        return _check_true_false_simple(user_answer, question.correct_answer)
    judgment = user_answer.get("judgment")
    correction = str(user_answer.get("correction", "") or "").strip()
    correct_j = _to_bool(question.correct_answer)
    user_j = _to_bool(judgment)
    if user_j != correct_j:
        return 0.0
    if correct_j:
        return 1.0
    expected = str(question.correction_answer or "").strip()
    if not expected:
        return 1.0
    return 1.0 if _text_match(correction, expected) else 0.0


def _check_true_false_simple(user_answer: Any, correct_answer: Any) -> float:
    return 1.0 if _to_bool(user_answer) == _to_bool(correct_answer) else 0.0


def _check_multi_fill(user_answer: Any, question: Question) -> float:
    answers = question.blank_answers
    if not answers and isinstance(question.correct_answer, list):
        answers = question.correct_answer
    if not answers:
        return _check_fill_single(user_answer, question.correct_answer)
    if not isinstance(user_answer, list):
        user_answer = [user_answer]
    total = len(answers)
    correct_count = 0
    for i in range(total):
        ua = user_answer[i] if i < len(user_answer) else ""
        ca = answers[i]
        syns = ca if isinstance(ca, list) else [ca]
        if _text_match(str(ua), syns[0], syns[1:] if len(syns) > 1 else None):
            correct_count += 1
    return correct_count / total if total else 0.0


def _check_fill_single(user_answer: Any, correct_answer: Any) -> float:
    if not correct_answer or not str(correct_answer).strip():
        return 0.0
    if isinstance(correct_answer, list):
        return 1.0 if any(_text_match(str(user_answer), c) for c in correct_answer) else 0.0
    return 1.0 if _text_match(str(user_answer), correct_answer) else 0.0


def _check_word_bank(user_answer: Any, question: Question) -> float:
    answers = question.blank_answers or question.correct_answer
    if not isinstance(answers, list):
        answers = [answers]
    if not isinstance(user_answer, list):
        return 0.0
    total = len(answers)
    if total == 0:
        return 0.0
    used: Set[str] = set()
    correct_count = 0
    for i in range(total):
        ua = str(user_answer[i] if i < len(user_answer) else "").strip()
        ca = answers[i]
        expected = ca if isinstance(ca, str) else str(ca)
        if _normalize_text(ua) == _normalize_text(expected):
            if not question.word_bank_reusable and ua in used:
                continue
            correct_count += 1
            used.add(ua)
    return correct_count / total


def _check_ordering(user_answer: Any, correct_answer: Any) -> float:
    if not isinstance(user_answer, list) or not isinstance(correct_answer, list):
        if isinstance(user_answer, list) and isinstance(correct_answer, list):
            pass
        else:
            user_list = _to_index_list(user_answer)
            correct_list = _to_index_list(correct_answer)
            return 1.0 if user_list == correct_list else 0.0
    if user_answer == correct_answer:
        return 1.0
    return 0.0


def _check_calculation(user_answer: Any, question: Question) -> float:
    if user_answer is None or str(user_answer).strip() == "":
        return 0.0
    user_str = str(user_answer).strip()
    unit = (question.unit or "").strip()
    if unit:
        user_str = user_str.replace(unit, "").strip()
    try:
        user_val = float(re.sub(r'[^\d\.\-\+eE]', '', user_str.split()[0] if user_str else "0"))
    except (ValueError, IndexError):
        return 0.0
    correct = question.correct_answer
    try:
        correct_val = float(str(correct).replace(unit, "").strip())
    except (ValueError, TypeError):
        return _check_fill_single(user_answer, correct)
    tol = question.tolerance or 0.0
    if tol > 0:
        return 1.0 if abs(user_val - correct_val) <= tol else 0.0
    return 1.0 if math.isclose(user_val, correct_val, rel_tol=1e-6) else 0.0


def score_answer(question: Question, user_answer: Any) -> Optional[float]:
    """返回答题得分比 0.0~1.0；主观题返回 None"""
    if user_answer is None:
        return 0.0
    if is_subjective(question.question_type):
        return None

    qt = question.question_type
    rule = question.scoring_rule or "strict"

    if qt == QuestionType.SINGLE_CHOICE.value or qt == QuestionType.COMBO_CHOICE.value:
        return _check_single(user_answer, question.correct_answer)
    if qt == QuestionType.MULTIPLE_CHOICE.value:
        return _check_multiple(user_answer, question.correct_answer, rule)
    if qt == QuestionType.INDEFINITE_CHOICE.value:
        return _check_indefinite(user_answer, question.correct_answer)
    if qt == QuestionType.TRUE_FALSE.value:
        return _check_true_false_simple(user_answer, question.correct_answer)
    if qt == QuestionType.TRUE_FALSE_CORRECTION.value:
        return _check_true_false_correction(user_answer, question)
    if qt == QuestionType.FILL_BLANK.value:
        return _check_fill_single(user_answer, question.correct_answer)
    if qt == QuestionType.MULTI_FILL_BLANK.value:
        return _check_multi_fill(user_answer, question)
    if qt == QuestionType.MULTI_BLANK_CHOICE.value:
        return _check_multi_blank_choice(user_answer, question)
    if qt == QuestionType.MATCHING.value:
        return _check_matching(user_answer, question)
    if qt == QuestionType.WORD_BANK_FILL.value:
        return _check_word_bank(user_answer, question)
    if qt == QuestionType.ORDERING.value:
        return _check_ordering(user_answer, question.correct_answer)
    if qt == QuestionType.CALCULATION_FILL.value:
        return _check_calculation(user_answer, question)
    if qt == QuestionType.ESSAY.value:
        return None
    return 0.0


def check_answer(question: Question, user_answer: Any) -> bool:
    """兼容旧接口：满分返回 True"""
    ratio = score_answer(question, user_answer)
    if ratio is None:
        return bool(user_answer)
    return ratio >= 1.0
