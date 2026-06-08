# utils.py - 工具函数
import re
from typing import List, Dict, Any
from data_models import QuestionType


def sort_questions_by_type(questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    type_order = {
        QuestionType.SINGLE_CHOICE.value: 1,
        QuestionType.MULTIPLE_CHOICE.value: 2,
        QuestionType.TRUE_FALSE.value: 3,
        QuestionType.FILL_BLANK.value: 4,
        QuestionType.ESSAY.value: 5
    }
    return sorted(questions, key=lambda x: type_order.get(x.get("question_type", 1), 6))


def remove_duplicates(questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen = set()
    unique = []
    for q in questions:
        text = q.get("question_text", "").strip().lower()
        if text and text not in seen:
            seen.add(text)
            unique.append(q)
    return unique


def calculate_progress(questions: List[Dict[str, Any]]) -> Dict[str, float]:
    total = len(questions)
    if total == 0:
        return {"progress": 0.0, "accuracy": 0.0}
    answered = sum(1 for q in questions if q.get("user_answer") is not None)
    correct = sum(1 for q in questions if q.get("is_correct") is True)
    progress = round(answered / total * 100, 2) if total > 0 else 0
    accuracy = round(correct / answered * 100, 2) if answered > 0 else 0
    return {"progress": progress, "accuracy": accuracy}


def get_color_indicator(question: Dict[str, Any]) -> str:
    from config import APP_CONFIG
    if question.get("is_favorite"):
        return APP_CONFIG.COLORS['favorite']
    elif question.get("is_correct") is True:
        return APP_CONFIG.COLORS['correct']
    elif question.get("is_correct") is False:
        return APP_CONFIG.COLORS['wrong']
    else:
        return APP_CONFIG.COLORS['unanswered']


def validate_question_data(data: Dict[str, Any]) -> Dict[str, Any]:
    errors = []
    required_fields = ["question_type", "question_text"]
    for f in required_fields:
        if f not in data or not data[f]:
            errors.append(f"缺少必要字段: {f}")

    if "question_type" in data:
        qt = data["question_type"]
        if qt not in [t.value for t in QuestionType]:
            errors.append(f"无效的题型: {qt}")

    if data.get("question_type") in [1, 2]:
        options = data.get("options", [])
        if not options:
            errors.append("选择题必须提供选项")
        elif len(options) < 2:
            errors.append("选择题至少需要2个选项")

    return {"valid": len(errors) == 0, "errors": errors}


def format_answer_for_display(answer: Any, question_type: int) -> str:
    if answer is None:
        return "未作答"

    if question_type == QuestionType.SINGLE_CHOICE.value:
        if isinstance(answer, int):
            return chr(65 + answer)
        if isinstance(answer, str):
            s = answer.strip()
            # 如果是单个字母（如 "C"），直接显示
            if len(s) == 1 and s.upper().isalpha():
                return s.upper()
            # 如果是数字字符串（如 "2"），转为字母
            try:
                idx = int(s)
                if 0 <= idx <= 25:
                    return chr(65 + idx)
            except (ValueError, TypeError):
                pass
        return str(answer)

    elif question_type == QuestionType.MULTIPLE_CHOICE.value:
        if isinstance(answer, list):
            parts = []
            for item in sorted(answer):
                if isinstance(item, int):
                    parts.append(chr(65 + item))
                elif isinstance(item, str) and len(item.strip()) == 1 and item.strip().isalpha():
                    parts.append(item.strip().upper())
                else:
                    parts.append(str(item))
            return ", ".join(parts)
        if isinstance(answer, str):
            # 如果是 "ABC" 或 "A,B,C" 格式
            letters = re.findall(r'[A-Ha-h]', answer)
            if letters:
                return ", ".join(ch.upper() for ch in sorted(set(letters)))
        return str(answer)

    elif question_type == QuestionType.TRUE_FALSE.value:
        if isinstance(answer, bool):
            return "正确" if answer else "错误"
        if isinstance(answer, str):
            s = answer.strip()
            if s in ["正确", "对", "是", "True", "true", "1"]:
                return "正确"
            if s in ["错误", "错", "否", "False", "false", "0"]:
                return "错误"
        return str(answer)

    else:
        return str(answer)


def parse_ai_search_result(result: Dict[str, Any]) -> Dict[str, Any]:
    if not result.get("success"):
        return {"error": result.get("error", "AI搜索失败")}

    ai_answer = result.get("answer", "")
    search_results = result.get("search_results", [])

    parsed = {
        "answer": ai_answer,
        "sources": [],
        "suggested_questions": []
    }

    for item in search_results[:3]:
        if isinstance(item, dict):
            parsed["sources"].append({
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "snippet": item.get("snippet", "")[:200]
            })

    for line in ai_answer.split('\n'):
        line = line.strip()
        if line.endswith('?') or line.endswith('？'):
            parsed["suggested_questions"].append(line)

    return parsed