# data_models.py - 数据模型定义（v4.1 - 新增图片引用支持）
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any, Optional
from enum import Enum


class QuestionType(Enum):
    """题型枚举"""
    SINGLE_CHOICE = 1
    MULTIPLE_CHOICE = 2
    TRUE_FALSE = 3
    FILL_BLANK = 4
    ESSAY = 5

    @classmethod
    def get_name(cls, value):
        names = {1: "单选题", 2: "多选题", 3: "判断题", 4: "填空题", 5: "简答题"}
        return names.get(value, "未知题型")


@dataclass
class Question:
    """题目数据类"""
    id: str
    question_type: int
    question_text: str
    options: List[str] = field(default_factory=list)
    correct_answer: Any = None
    explanation: str = ""
    user_answer: Any = None
    is_correct: Optional[bool] = None
    is_favorite: bool = False
    # v4.1新增：关联图片列表（配图/图表文件路径）
    images: List[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict):
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)

    def get_type_name(self):
        return QuestionType.get_name(self.question_type)

    def get_formatted_text(self) -> str:
        """获取格式化的完整题目文本（用于复制）"""
        lines = []
        lines.append(self.get_type_name())
        lines.append(self.question_text)
        if self.options:
            for i, opt in enumerate(self.options):
                lines.append(f"{chr(65 + i)}. {opt}")
        return "\n".join(lines)

    def has_images(self) -> bool:
        """是否有关联配图"""
        return len(self.images) > 0


@dataclass
class ExamQuestionRecord:
    """考试中单题记录"""
    question_id: str = ""
    question_text: str = ""
    question_type: int = 1
    options: List[str] = field(default_factory=list)
    correct_answer: Any = None
    explanation: str = ""
    user_answer: Any = None
    is_correct: Optional[bool] = None

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict):
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        return cls(**filtered)


@dataclass
class ExamRecord:
    """一次考试的完整记录"""
    exam_id: str = ""
    exam_time: str = ""
    bank_id: str = ""
    bank_name: str = ""
    total: int = 0
    answered: int = 0
    correct: int = 0
    wrong: int = 0
    unanswered: int = 0
    accuracy: float = 0.0
    time_used: str = ""
    question_records: List[ExamQuestionRecord] = field(default_factory=list)

    def to_dict(self):
        d = {
            "exam_id": self.exam_id,
            "exam_time": self.exam_time,
            "bank_id": self.bank_id,
            "bank_name": self.bank_name,
            "total": self.total,
            "answered": self.answered,
            "correct": self.correct,
            "wrong": self.wrong,
            "unanswered": self.unanswered,
            "accuracy": self.accuracy,
            "time_used": self.time_used,
            "question_records": [qr.to_dict() for qr in self.question_records],
        }
        return d

    @classmethod
    def from_dict(cls, data: dict):
        qr_list = [ExamQuestionRecord.from_dict(qr) for qr in data.get("question_records", [])]
        return cls(
            exam_id=data.get("exam_id", ""),
            exam_time=data.get("exam_time", ""),
            bank_id=data.get("bank_id", ""),
            bank_name=data.get("bank_name", ""),
            total=data.get("total", 0),
            answered=data.get("answered", 0),
            correct=data.get("correct", 0),
            wrong=data.get("wrong", 0),
            unanswered=data.get("unanswered", 0),
            accuracy=data.get("accuracy", 0.0),
            time_used=data.get("time_used", ""),
            question_records=qr_list,
        )

    def get_display_time(self) -> str:
        """返回显示格式: 2026年05月10日 11:11"""
        try:
            from datetime import datetime
            dt = datetime.strptime(self.exam_time, "%Y-%m-%d %H:%M:%S")
            return dt.strftime("%Y年%m月%d日 %H:%M")
        except Exception:
            return self.exam_time


@dataclass
class QuestionBank:
    """题库数据类"""
    id: str
    name: str
    created_time: str
    questions: List[Question] = field(default_factory=list)
    current_question_index: int = 0

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'created_time': self.created_time,
            'questions': [q.to_dict() for q in self.questions],
            'current_question_index': self.current_question_index
        }

    @classmethod
    def from_dict(cls, data: dict):
        questions = [Question.from_dict(q) for q in data.get('questions', [])]
        return cls(
            id=data['id'],
            name=data['name'],
            created_time=data['created_time'],
            questions=questions,
            current_question_index=data.get('current_question_index', 0)
        )

    def get_question_count(self):
        return len(self.questions)

    def get_correct_count(self):
        return sum(1 for q in self.questions if q.is_correct is True)

    def get_accuracy(self):
        total_answered = sum(1 for q in self.questions if q.is_correct is not None)
        if total_answered == 0:
            return 0
        return round(self.get_correct_count() / total_answered * 100, 2)


@dataclass
class UserProgress:
    """用户进度数据类"""
    current_bank_id: str = ""
    wrong_questions: Dict[str, List[str]] = field(default_factory=dict)
    favorite_questions: Dict[str, List[str]] = field(default_factory=dict)
    exam_records: List[ExamRecord] = field(default_factory=list)

    def to_dict(self):
        return {
            "current_bank_id": self.current_bank_id,
            "wrong_questions": self.wrong_questions,
            "favorite_questions": self.favorite_questions,
            "exam_records": [er.to_dict() for er in self.exam_records],
        }

    @classmethod
    def from_dict(cls, data: dict):
        exam_records = [ExamRecord.from_dict(er) for er in data.get("exam_records", [])]
        return cls(
            current_bank_id=data.get("current_bank_id", ""),
            wrong_questions=data.get("wrong_questions", {}),
            favorite_questions=data.get("favorite_questions", {}),
            exam_records=exam_records,
        )

    def add_wrong_question(self, bank_id: str, question_id: str):
        if bank_id not in self.wrong_questions:
            self.wrong_questions[bank_id] = []
        if question_id not in self.wrong_questions[bank_id]:
            self.wrong_questions[bank_id].append(question_id)

    def remove_wrong_question(self, bank_id: str, question_id: str):
        if bank_id in self.wrong_questions and question_id in self.wrong_questions[bank_id]:
            self.wrong_questions[bank_id].remove(question_id)

    def add_favorite_question(self, bank_id: str, question_id: str):
        if bank_id not in self.favorite_questions:
            self.favorite_questions[bank_id] = []
        if question_id not in self.favorite_questions[bank_id]:
            self.favorite_questions[bank_id].append(question_id)

    def remove_favorite_question(self, bank_id: str, question_id: str):
        if bank_id in self.favorite_questions and question_id in self.favorite_questions[bank_id]:
            self.favorite_questions[bank_id].remove(question_id)

    def add_exam_record(self, record: ExamRecord):
        self.exam_records.insert(0, record)

    def clear_exam_records(self):
        self.exam_records.clear()