# core/registry.py - 插件注册中心
from typing import List, Dict, Optional
from core.interfaces import IOcrEngine, IFileExtractor, IQuestionParser
from infra.logger import get_logger

log = get_logger("registry")


class PluginRegistry:
    """插件注册中心 - 实现开闭原则"""

    def __init__(self):
        self._ocr_engines: Dict[str, IOcrEngine] = {}
        self._extractors: Dict[str, IFileExtractor] = {}
        self._parsers: List[IQuestionParser] = []

    #========== OCR引擎 ==========
    def register_ocr(self, engine: IOcrEngine):
        self._ocr_engines[engine.name] = engine
        log.info("注册OCR引擎: %s", engine.name)

    def get_ocr(self, name: str = None) -> IOcrEngine:
        if name and name in self._ocr_engines:
            engine = self._ocr_engines[name]
            if engine.is_available():
                return engine
        for engine in self._ocr_engines.values():
            if engine.is_available():
                return engine
        from core.exceptions import OcrEngineUnavailable
        raise OcrEngineUnavailable("没有可用的OCR引擎")

    def list_ocr_engines(self) -> List[str]:
        return [name for name, e in self._ocr_engines.items() if e.is_available()]

    # ========== 文件提取器 ==========
    def register_extractor(self, extractor: IFileExtractor):
        for ext in extractor.supported_extensions:
            self._extractors[ext.lower()] = extractor
            log.info("注册文件提取器: %s -> %s", ext, extractor.__class__.__name__)

    def get_extractor(self, extension: str) -> Optional[IFileExtractor]:
        return self._extractors.get(extension.lower())

    def supported_extensions(self) -> List[str]:
        return list(self._extractors.keys())

    # ========== 解析器 ==========
    def register_parser(self, parser: IQuestionParser):
        self._parsers.append(parser)
        self._parsers.sort(key=lambda p: p.priority, reverse=True)
        log.info("注册解析器: %s (优先级=%d)", parser.name, parser.priority)

    def best_parsers(self, text: str, top_k: int = 3) -> List[IQuestionParser]:
        scored = [(p.can_handle(text), p) for p in self._parsers]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [p for s, p in scored[:top_k] if s > 0]

    def get_parser(self, name: str) -> Optional[IQuestionParser]:
        for p in self._parsers:
            if p.name == name:
                return p
        return None


# 全局单例
registry = PluginRegistry()