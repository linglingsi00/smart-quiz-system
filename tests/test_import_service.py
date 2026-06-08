# tests/test_import_service.py - 导入服务测试
import os
import pytest
from unittest.mock import MagicMock, patch
from core.interfaces import IOcrEngine, OcrResult, IQuestionParser, ParsedQuestion
from core.registry import registry
from services.import_service import ImportService


class FakeOcr(IOcrEngine):
    name = "fake_ocr"

    def is_available(self):
        return True

    def recognize_file(self, filepath):
        return OcrResult(
            text="1. 1+1=? A.1B.2 C.3 D.4 答案：B解析：简单加法",
            confidence=1.0,
            engine=self.name
        )


class FakeParser(IQuestionParser):
    name = "fake_parser"
    priority = 100

    def can_handle(self, text):
        return 1.0

    def parse(self, text):
        return [
            ParsedQuestion(
                question_text="1+1=?",
                question_type=1,
                options=["1", "2", "3", "4"],
                correct_answer="B",
                confidence=0.9
            )
        ]


class TestImportService:
    def setup_method(self):
        # 保存原始状态
        self._orig_ocr = dict(registry._ocr_engines)
        self._orig_parsers = list(registry._parsers)
        self._orig_extractors = dict(registry._extractors)# 注册假引擎
        registry._ocr_engines.clear()
        registry._parsers.clear()
        registry.register_ocr(FakeOcr())
        registry.register_parser(FakeParser())

    def teardown_method(self):
        # 恢复
        registry._ocr_engines = self._orig_ocr
        registry._parsers = self._orig_parsers
        registry._extractors = self._orig_extractors

    @patch("infra.security.validate_upload")
    def test_import_basic(self, mock_validate, tmp_path):
        mock_validate.return_value = None
        fake_file = tmp_path / "test.pdf"
        fake_file.write_bytes(b"%PDF-1.4 fake content")

        service = ImportService()
        questions = service.import_file(str(fake_file), use_cache=False)

        assert len(questions) >= 1
        assert "1+1" in questions[0].question_text

    @patch("infra.security.validate_upload")
    def test_import_with_progress(self, mock_validate, tmp_path):
        mock_validate.return_value = None
        fake_file = tmp_path / "test.pdf"
        fake_file.write_bytes(b"%PDF-1.4 fake content")

        progress_calls = []

        def on_progress(p, m):
            progress_calls.append((p, m))

        service = ImportService()
        questions = service.import_file(
            str(fake_file), progress_cb=on_progress, use_cache=False
        )

        assert len(progress_calls) > 0
        assert progress_calls[-1][0] == 100


if __name__ == "__main__":
    pytest.main([__file__, "-v"])