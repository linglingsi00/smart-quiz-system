# tests/test_ocr_mock.py - OCR引擎Mock测试
import pytest
from core.interfaces import IOcrEngine, OcrResult
from core.registry import registry


class MockOcr(IOcrEngine):
    name = "mock"

    def __init__(self, text="测试文本", available=True):
        self._text = text
        self._available = available

    def is_available(self):
        return self._available

    def recognize_file(self, filepath):
        return OcrResult(text=self._text, confidence=0.95, engine=self.name)


class TestOcrRegistry:
    def setup_method(self):
        self._orig = dict(registry._ocr_engines)
        registry._ocr_engines.clear()

    def teardown_method(self):
        registry._ocr_engines = self._orig

    def test_register_and_get(self):
        mock = MockOcr("hello")
        registry.register_ocr(mock)
        engine = registry.get_ocr("mock")
        assert engine.name == "mock"

    def test_get_default(self):
        mock = MockOcr("hello")
        registry.register_ocr(mock)
        engine = registry.get_ocr()
        assert engine is not None

    def test_unavailable_engine(self):
        mock = MockOcr("hello", available=False)
        registry.register_ocr(mock)
        from core.exceptions import OcrEngineUnavailable
        with pytest.raises(OcrEngineUnavailable):
            registry.get_ocr()

    def test_recognize(self):
        mock = MockOcr("识别结果")
        registry.register_ocr(mock)
        result = registry.get_ocr().recognize_file("fake.pdf")
        assert result.text == "识别结果"
        assert result.confidence > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])