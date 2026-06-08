# tests/test_parsers.py - 解析器单元测试
import pytest
from plugins.parser_regex import RegexParser
from plugins.parser_flexible import FlexibleParser

SAMPLE_TEXT = """
1. Python中用于创建类的关键字是什么？
A. class
B. def
C. struct
D. object
答案：A
解析：在Python中，使用'class'关键字来定义类。

2. 下列哪些是Python的基本数据类型？
A. int
B. string
C. float
D. boolean
答案：A,C
解析：Python的基本数据类型包括：int, float, bool, str等。

3. Python是一种编译型语言。
答案：错误
解析：Python是解释型语言。
"""


class TestRegexParser:
    def setup_method(self):
        self.parser = RegexParser()

    def test_can_handle(self):
        score = self.parser.can_handle(SAMPLE_TEXT)
        assert score > 0.3

    def test_parse_basic(self):
        questions = self.parser.parse(SAMPLE_TEXT)
        assert len(questions) >= 2

    def test_parse_single_choice(self):
        questions = self.parser.parse(SAMPLE_TEXT)
        q1 = questions[0]
        assert "class" in q1.question_text or "关键字" in q1.question_text
        assert len(q1.options) >= 2
        assert q1.correct_answer

    def test_confidence(self):
        questions = self.parser.parse(SAMPLE_TEXT)
        for q in questions:
            assert 0.0 <= q.confidence <= 1.0

    def test_empty_text(self):
        questions = self.parser.parse("")
        assert len(questions) == 0


class TestFlexibleParser:
    def setup_method(self):
        self.parser = FlexibleParser()

    def test_can_handle(self):
        score = self.parser.can_handle(SAMPLE_TEXT)
        assert score > 0

    def test_parse(self):
        questions = self.parser.parse(SAMPLE_TEXT)
        assert len(questions) >= 1

    def test_short_text(self):
        questions = self.parser.parse("abc")
        assert len(questions) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])