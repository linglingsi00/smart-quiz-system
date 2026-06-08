# plugins/__init__.py - 插件启动注册
from core.registry import registry
from infra.logger import get_logger

log = get_logger("plugins")


def bootstrap():
    """启动时注册所有插件"""
    log.info("开始注册插件...")

    # OCR引擎
    try:
        from plugins.ocr_paddle import PaddleOcrEngine
        registry.register_ocr(PaddleOcrEngine())
    except Exception as e:
        log.warning("PaddleOCR引擎注册失败: %s", e)

    try:
        from plugins.ocr_tesseract import TesseractOcrEngine
        registry.register_ocr(TesseractOcrEngine())
    except Exception as e:
        log.warning("Tesseract引擎注册失败: %s", e)

    # 文件提取器
    try:
        from plugins.extractor_pdf import PdfExtractor
        registry.register_extractor(PdfExtractor())
    except Exception as e:
        log.warning("PDF提取器注册失败: %s", e)

    try:
        from plugins.extractor_docx import DocxExtractor
        registry.register_extractor(DocxExtractor())
    except Exception as e:
        log.warning("DOCX提取器注册失败: %s", e)

    try:
        from plugins.extractor_txt import TxtExtractor
        registry.register_extractor(TxtExtractor())
    except Exception as e:
        log.warning("TXT提取器注册失败: %s", e)

    # 解析器
    try:
        from plugins.parser_ai import AiParser
        registry.register_parser(AiParser())
    except Exception as e:
        log.warning("AI解析器注册失败: %s", e)

    try:
        from plugins.parser_regex import RegexParser
        registry.register_parser(RegexParser())
    except Exception as e:
        log.warning("正则解析器注册失败: %s", e)

    try:
        from plugins.parser_flexible import FlexibleParser
        registry.register_parser(FlexibleParser())
    except Exception as e:
        log.warning("万能解析器注册失败: %s", e)

    log.info("插件注册完成: OCR=%s, 提取器=%s, 解析器=%d个",
             registry.list_ocr_engines(),
             registry.supported_extensions(),
             len(registry._parsers))