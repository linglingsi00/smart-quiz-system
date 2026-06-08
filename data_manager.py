# data_manager.py - 数据持久化管理（v4.0 - 兼容考试记录）
import json
import os
from typing import Dict, List, Optional
from datetime import datetime
import uuid
from data_models import QuestionBank, UserProgress, Question
from infra.logger import get_logger

log = get_logger("data_manager")


class DataManager:
    """数据管理器"""

    def __init__(self, storage_dir: str = None):
        from config import get_base_dir
        if storage_dir is None:
            storage_dir = os.path.join(get_base_dir(), "data")
        self.storage_dir = storage_dir
        self.question_banks: Dict[str, QuestionBank] = {}
        self.user_progress = UserProgress()

        os.makedirs(storage_dir, exist_ok=True)
        self.load_all_data()

    def load_all_data(self):
        self.load_question_banks()
        self.load_user_progress()

    def load_question_banks(self):
        banks_file = os.path.join(self.storage_dir, "question_banks.json")
        if os.path.exists(banks_file):
            try:
                with open(banks_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.question_banks = {
                        bank_id: QuestionBank.from_dict(bank_data)
                        for bank_id, bank_data in data.items()
                    }
                log.info("已加载 %d 个题库", len(self.question_banks))
            except Exception as e:
                log.error("加载题库数据失败: %s", e)
                self.question_banks = {}
        else:
            self.question_banks = {}
            self.create_default_bank()

    def load_user_progress(self):
        progress_file = os.path.join(self.storage_dir, "user_progress.json")
        if os.path.exists(progress_file):
            try:
                with open(progress_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.user_progress = UserProgress.from_dict(data)
                log.info("已加载用户进度（含 %d 条考试记录）", len(self.user_progress.exam_records))
            except Exception as e:
                log.error("加载用户进度失败: %s", e)
                self.user_progress = UserProgress()

    def save_all_data(self):
        self.save_question_banks()
        self.save_user_progress()

    def save_question_banks(self):
        banks_file = os.path.join(self.storage_dir, "question_banks.json")
        try:
            data = {
                bank_id: bank.to_dict()
                for bank_id, bank in self.question_banks.items()
            }
            with open(banks_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            log.info("题库数据已保存")
        except Exception as e:
            log.error("保存题库数据失败: %s", e)

    def save_user_progress(self):
        progress_file = os.path.join(self.storage_dir, "user_progress.json")
        try:
            with open(progress_file, 'w', encoding='utf-8') as f:
                json.dump(self.user_progress.to_dict(), f, ensure_ascii=False, indent=2)
            log.info("用户进度已保存")
        except Exception as e:
            log.error("保存用户进度失败: %s", e)

    def create_default_bank(self):
        default_bank = QuestionBank(
            id=str(uuid.uuid4()),
            name="示例题库",
            created_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        example_questions = [
            Question(
                id=str(uuid.uuid4()),
                question_type=1,
                question_text="Python中用于创建类的关键字是什么？",
                options=["class", "def", "struct", "object"],
                correct_answer="A",
                explanation="在Python中，使用'class'关键字来定义类。"
            ),
            Question(
                id=str(uuid.uuid4()),
                question_type=2,
                question_text="下列哪些是Python的基本数据类型？",
                options=["int", "string", "float", "boolean"],
                correct_answer="AC",
                explanation="Python的基本数据类型包括：int, float, bool, str等。注意string不是类型名，应为str。"
            ),
            Question(
                id=str(uuid.uuid4()),
                question_type=3,
                question_text="Python是一种编译型语言。",
                correct_answer="错误",
                explanation="Python是解释型语言，代码在运行时逐行解释执行。"
            ),
            Question(
                id=str(uuid.uuid4()),
                question_type=4,
                question_text="Python中用于输出内容的函数是______。",
                correct_answer="print",
                explanation="print()函数用于在控制台输出内容。"
            ),
            Question(
                id=str(uuid.uuid4()),
                question_type=5,
                question_text="简述Python中列表和元组的区别。",
                correct_answer="列表是可变的，使用方括号[]；元组是不可变的，使用圆括号()。",
                explanation="列表支持增删改操作，而元组一旦创建就不能修改。"
            )
        ]

        default_bank.questions = example_questions
        self.question_banks[default_bank.id] = default_bank
        self.user_progress.current_bank_id = default_bank.id
        self.save_all_data()
        log.info("已创建默认题库")

    def create_question_bank(self, name: str) -> str:
        bank_id = str(uuid.uuid4())
        new_bank = QuestionBank(
            id=bank_id,
            name=name,
            created_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )
        self.question_banks[bank_id] = new_bank
        self.save_question_banks()
        return bank_id

    def delete_question_bank(self, bank_id: str) -> bool:
        if bank_id in self.question_banks:
            del self.question_banks[bank_id]
            self.save_question_banks()
            if self.user_progress.current_bank_id == bank_id:
                if self.question_banks:
                    self.user_progress.current_bank_id = next(iter(self.question_banks))
                else:
                    self.user_progress.current_bank_id = ""
            return True
        return False

    def get_current_bank(self) -> Optional[QuestionBank]:
        if self.user_progress.current_bank_id in self.question_banks:
            return self.question_banks[self.user_progress.current_bank_id]
        return None

    def export_data(self, filepath: str) -> bool:
        try:
            data = {
                "question_banks": {
                    bank_id: bank.to_dict()
                    for bank_id, bank in self.question_banks.items()
                },
                "user_progress": self.user_progress.to_dict()
            }
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            log.error("导出数据失败: %s", e)
            return False

    def import_data(self, filepath: str) -> bool:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.question_banks = {
                bank_id: QuestionBank.from_dict(bank_data)
                for bank_id, bank_data in data.get("question_banks", {}).items()
            }
            self.user_progress = UserProgress.from_dict(data.get("user_progress", {}))
            self.save_all_data()
            return True
        except Exception as e:
            log.error("导入数据失败: %s", e)
            return False