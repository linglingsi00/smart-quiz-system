# core/interfaces.py - 核心抽象接口
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional


@dataclass
class OcrResult:
    """OCR统一返回结构"""
    text: str = ""
    confidence: float = 0.0
    page_results: List[Dict[str, Any]] = field(default_factory=list)
    engine: str = ""
    cost_ms: int = 0
    error: str = ""


@dataclass
class ParsedQuestion:
    """解析器统一返回结构"""
    question_text: str = ""
    question_type: int = 1
    options: List[str] = field(default_factory=list)
    correct_answer: Any = ""
    explanation: str = ""
    confidence: float = 0.5
    needs_review: bool = False
    source_span: Optional[tuple] = None
    extraction_method: str = "unknown"
    knowledge_points: List[str] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "question_text": self.question_text,
            "question_type": self.question_type,
            "options": list(self.options),
            "correct_answer": self.correct_answer,
            "explanation": self.explanation,
            "confidence": self.confidence,
            "needs_review": self.needs_review,
            "extraction_method": self.extraction_method,
            "knowledge_points": list(self.knowledge_points),}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ParsedQuestion":
        return cls(
            question_text=data.get("question_text", ""),
            question_type=data.get("question_type", 1),
            options=data.get("options", []),
            correct_answer=data.get("correct_answer", ""),
            explanation=data.get("explanation", ""),
            confidence=data.get("confidence", 0.5),
            needs_review=data.get("needs_review", False),
            extraction_method=data.get("extraction_method", "unknown"),
            knowledge_points=data.get("knowledge_points", []),
        )


class IFileExtractor(ABC):
    """文件文本抽取器接口"""

    @property
    @abstractmethod
    def supported_extensions(self) -> List[str]:
        """返回支持的文件扩展名列表"""
        ...

    @abstractmethod
    def extract(self, filepath: str) -> str:
        """从文件中提取文本"""
        ...


class IOcrEngine(ABC):
    """OCR引擎抽象接口"""
    name: str = "base"

    @abstractmethod
    def recognize_file(self, filepath: str) -> OcrResult:
        """识别文件中的文字"""
        ...

    @abstractmethod
    def is_available(self) -> bool:
        """检查引擎是否可用"""
        ...


class IQuestionParser(ABC):
    """题目解析器抽象接口"""
    name: str = "base"
    priority: int = 50

    @abstractmethod
    def can_handle(self, text: str) -> float:
        """返回0~1，表示该解析器对此文本的适配度"""
        ...

    @abstractmethod
    def parse(self, text: str) -> List[ParsedQuestion]:
        """解析文本为题目列表"""
        ...