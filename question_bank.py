# question_bank.py - 题库管理层
from typing import List, Dict, Any, Optional
from data_models import QuestionBank, Question
from infra.logger import get_logger
import uuid

log = get_logger("question_bank")


class QuestionBankManager:
    """题库管理器"""

    def __init__(self, data_manager):
        self.data_manager = data_manager

    def get_all_banks(self) -> List[Dict[str, Any]]:
        banks = []
        for bank_id, bank in self.data_manager.question_banks.items():
            banks.append({
                "id": bank_id,
                "name": bank.name,
                "created_time": bank.created_time,
                "question_count": bank.get_question_count(),
                "accuracy": bank.get_accuracy()
            })
        return banks

    def create_bank(self, name: str) -> str:
        return self.data_manager.create_question_bank(name)

    def rename_bank(self, bank_id: str, new_name: str) -> bool:
        if bank_id in self.data_manager.question_banks:
            self.data_manager.question_banks[bank_id].name = new_name
            self.data_manager.save_question_banks()
            return True
        return False

    def delete_bank(self, bank_id: str) -> bool:
        return self.data_manager.delete_question_bank(bank_id)

    def switch_bank(self, bank_id: str) -> bool:
        if bank_id in self.data_manager.question_banks:
            self.data_manager.user_progress.current_bank_id = bank_id
            self.data_manager.save_user_progress()
            return True
        return False

    def get_questions(self, bank_id: str) -> List[Question]:
        if bank_id in self.data_manager.question_banks:
            return self.data_manager.question_banks[bank_id].questions
        return []

    # 在 QuestionBankManager.add_question 方法中添加 images 支持：

    def add_question(self, bank_id: str, question_data: Dict[str, Any]) -> Optional[str]:
        if bank_id not in self.data_manager.question_banks:
            return None

        question = Question(
            id=str(uuid.uuid4()),
            question_type=question_data.get("question_type", 1),
            question_text=question_data.get("question_text", ""),
            options=question_data.get("options", []),
            correct_answer=question_data.get("correct_answer", ""),
            explanation=question_data.get("explanation", ""),
            images=question_data.get("images", []),  # 新增：图片引用
        )

        self.data_manager.question_banks[bank_id].questions.append(question)
        self.data_manager.save_question_banks()
        log.info("添加题目到题库 %s: %s", bank_id[:8], question.question_text[:30])
        return question.id

    def edit_question(self, bank_id: str, question_id: str,
                      question_data: Dict[str, Any]) -> bool:
        if bank_id not in self.data_manager.question_banks:
            return False

        bank = self.data_manager.question_banks[bank_id]
        for question in bank.questions:
            if question.id == question_id:
                for key, value in question_data.items():
                    if hasattr(question, key):
                        setattr(question, key, value)
                self.data_manager.save_question_banks()
                return True
        return False

    def delete_question(self, bank_id: str, question_id: str) -> bool:
        if bank_id not in self.data_manager.question_banks:
            return False

        bank = self.data_manager.question_banks[bank_id]
        for i, question in enumerate(bank.questions):
            if question.id == question_id:
                del bank.questions[i]
                self.data_manager.save_question_banks()
                return True
        return False

    def search_questions(self, keyword: str) -> List[Dict[str, Any]]:
        results = []
        keyword = keyword.lower()

        for bank_id, bank in self.data_manager.question_banks.items():
            for question in bank.questions:
                search_text = (question.question_text.lower() +
                        str(question.correct_answer).lower() +
                        question.explanation.lower()
                )
                if keyword in search_text:
                    results.append({
                        "bank_id": bank_id,
                        "bank_name": bank.name,
                        "question_id": question.id,
                        "question_type": question.question_type,
                        "question_text": question.question_text[:100] + "..."if len(question.question_text) > 100 else question.question_text,
                        "full_question": question
                    })
        return results

    def get_wrong_questions(self) -> List[Question]:
        wrong_questions = []
        user_progress = self.data_manager.user_progress

        for bank_id, question_ids in user_progress.wrong_questions.items():
            if bank_id in self.data_manager.question_banks:
                bank = self.data_manager.question_banks[bank_id]
                for question in bank.questions:
                    if question.id in question_ids:
                        wrong_questions.append(question)

        return sorted(wrong_questions, key=lambda x: x.question_type)

    def get_favorite_questions(self) -> List[Question]:
        favorite_questions = []
        user_progress = self.data_manager.user_progress

        for bank_id, question_ids in user_progress.favorite_questions.items():
            if bank_id in self.data_manager.question_banks:
                bank = self.data_manager.question_banks[bank_id]
                for question in bank.questions:
                    if question.id in question_ids:
                        favorite_questions.append(question)

        return sorted(favorite_questions, key=lambda x: x.question_type)