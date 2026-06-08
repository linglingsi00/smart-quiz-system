# quiz_engine.py - 答题引擎层
import re
from typing import List, Dict, Any, Optional
from data_models import Question, QuestionType
from config import APP_CONFIG
from infra.logger import get_logger

log = get_logger("quiz_engine")


class QuizEngine:
    """答题引擎"""

    def __init__(self, data_manager, question_bank_manager):
        self.data_manager = data_manager
        self.bank_manager = question_bank_manager
        self.current_mode = "practice"
        self.current_question_index = 0
        self.current_questions: List[Question] = []

    def set_mode(self, mode: str, bank_id: Optional[str] = None):
        self.current_mode = mode

        if mode == "practice":
            if bank_id:
                bank = self.data_manager.question_banks.get(bank_id)
                if bank:
                    self.current_questions = bank.questions
                    self.current_question_index = bank.current_question_index
        elif mode == "wrong":
            self.current_questions = self.bank_manager.get_wrong_questions()
            self.current_question_index = 0
        elif mode == "favorite":
            self.current_questions = self.bank_manager.get_favorite_questions()
            self.current_question_index = 0

    def get_current_question(self) -> Optional[Question]:
        if 0 <= self.current_question_index < len(self.current_questions):
            return self.current_questions[self.current_question_index]
        return None

    def submit_answer(self, user_answer: Any) -> Dict[str, Any]:
        current_question = self.get_current_question()
        if not current_question:
            return {"error": "没有当前题目"}

        current_question.user_answer = user_answer
        is_correct = self._check_answer(current_question, user_answer)
        current_question.is_correct = is_correct
        self._update_progress(current_question, is_correct)

        return {
            "is_correct": is_correct,
            "correct_answer": current_question.correct_answer,
            "explanation": current_question.explanation,
            "should_add_to_wrong": not is_correct
        }

    def _check_answer(self, question: Question, user_answer: Any) -> bool:
        correct_answer = question.correct_answer

        if question.question_type == QuestionType.SINGLE_CHOICE.value:
            def _to_index(val):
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
                return val

            return _to_index(user_answer) == _to_index(correct_answer)

        elif question.question_type == QuestionType.MULTIPLE_CHOICE.value:
            def _to_index_list(val):
                """统一转为排序后的数字索引列表"""
                if val is None:
                    return []
                if isinstance(val, list):
                    result = []
                    for item in val:
                        if isinstance(item, int):
                            result.append(item)
                        elif isinstance(item, str):
                            s = item.strip()
                            if len(s) == 1 and s.upper().isalpha():
                                result.append(ord(s.upper()) - ord('A'))
                            else:
                                try:
                                    result.append(int(s))
                                except (ValueError, TypeError):
                                    pass
                    return sorted(result)
                if isinstance(val, str):
                    val = val.strip()
                    # "ABC" 或 "A,B,C" 或 "A B C" 格式
                    letters = re.findall(r'[A-Ha-h]', val)
                    if letters:
                        return sorted(ord(ch.upper()) - ord('A') for ch in set(letters))
                    # "0,1,2" 格式
                    nums = re.findall(r'\d+', val)
                    if nums:
                        return sorted(int(n) for n in nums)
                    return []
                if isinstance(val, int):
                    return [val]
                return []

            return _to_index_list(user_answer) == _to_index_list(correct_answer)

        elif question.question_type == QuestionType.TRUE_FALSE.value:
            def _to_bool(val):
                if isinstance(val, bool):
                    return val
                if isinstance(val, str):
                    return val.strip() in ["正确", "对", "是", "True", "true", "1", "√"]
                if isinstance(val, (int, float)):
                    return bool(val)
                return False

            return _to_bool(user_answer) == _to_bool(correct_answer)

        elif question.question_type == QuestionType.FILL_BLANK.value:
            if not correct_answer or not str(correct_answer).strip():
                log.warning("题目 %s 的正确答案为空", question.id[:8])
                return False
            # 容错：去空格、统一小写
            user_str = str(user_answer).strip().lower()
            correct_str = str(correct_answer).strip().lower()
            if user_str == correct_str:
                return True
            # 额外容错：去掉标点后比较
            import re as _re
            user_clean = _re.sub(r'[，。、；：""''（）\s\.\,\;\:\'\"\(\)]', '', user_str)
            correct_clean = _re.sub(r'[，。、；：""''（）\s\.\,\;\:\'\"\(\)]', '', correct_str)
            return user_clean == correct_clean

        elif question.question_type == QuestionType.ESSAY.value:
            return True

        return False

    def _update_progress(self, question: Question, is_correct: bool):
        current_bank = self.data_manager.get_current_bank()
        if not current_bank:
            return

        current_bank.current_question_index = self.current_question_index

        if not is_correct:
            self.data_manager.user_progress.add_wrong_question(
                current_bank.id, question.id
            )

        self.data_manager.save_all_data()

    def toggle_favorite(self, question_id: str) -> bool:
        """切换收藏状态（支持跨题库操作，兼容收藏夹模式）"""

        # 先在当前题库找
        current_bank = self.data_manager.get_current_bank()
        found_bank_id = None
        question = None

        if current_bank:
            for q in current_bank.questions:
                if q.id == question_id:
                    question = q
                    found_bank_id = current_bank.id
                    break

        # 当前题库没找到 → 遍历所有题库（收藏夹模式下题目可能来自任意题库）
        if not question:
            for bank_id, bank in self.data_manager.question_banks.items():
                for q in bank.questions:
                    if q.id == question_id:
                        question = q
                        found_bank_id = bank_id
                        break
                if question:
                    break

        if not question or not found_bank_id:
            return False

        question.is_favorite = not question.is_favorite

        if question.is_favorite:
            self.data_manager.user_progress.add_favorite_question(
                found_bank_id, question_id
            )
        else:
            self.data_manager.user_progress.remove_favorite_question(
                found_bank_id, question_id
            )

        self.data_manager.save_all_data()
        return question.is_favorite

    def next_question(self) -> bool:
        if self.current_question_index < len(self.current_questions) - 1:
            self.current_question_index += 1
            return True
        return False

    def prev_question(self) -> bool:
        if self.current_question_index > 0:
            self.current_question_index -= 1
            return True
        return False

    def jump_to_question(self, index: int) -> bool:
        if 0 <= index < len(self.current_questions):
            self.current_question_index = index
            return True
        return False

    def reset_progress(self, bank_id: str) -> bool:
        if bank_id in self.data_manager.question_banks:
            bank = self.data_manager.question_banks[bank_id]
            for question in bank.questions:
                question.user_answer = None
                question.is_correct = None
            bank.current_question_index = 0
            self.data_manager.user_progress.wrong_questions.pop(bank_id, None)
            self.data_manager.user_progress.favorite_questions.pop(bank_id, None)
            self.data_manager.save_all_data()
            return True
        return False

    def get_progress_stats(self) -> Dict[str, Any]:
        if not self.current_questions:
            return {
                "total": 0, "answered": 0, "correct": 0,
                "wrong": 0, "accuracy": 0, "current_index": 0
            }

        total = len(self.current_questions)
        answered = sum(1 for q in self.current_questions if q.user_answer is not None)
        correct = sum(1 for q in self.current_questions if q.is_correct is True)
        wrong = sum(1 for q in self.current_questions if q.is_correct is False)
        accuracy = round(correct / answered * 100, 2) if answered > 0 else 0

        return {
            "total": total, "answered": answered, "correct": correct,
            "wrong": wrong, "accuracy": accuracy,
            "current_index": self.current_question_index + 1
        }