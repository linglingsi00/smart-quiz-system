# plugins/extractor_txt.py - 文本文件提取器
from typing import List
from core.interfaces import IFileExtractor
from infra.logger import get_logger

log = get_logger("extractor_txt")


class TxtExtractor(IFileExtractor):
    """纯文本文件提取器"""

    @property
    def supported_extensions(self) -> List[str]:
        return ['.txt']

    def extract(self, filepath: str) -> str:
        # 尝试多种编码
        encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16', 'big5', 'latin-1']

        for encoding in encodings:
            try:
                with open(filepath, 'r', encoding=encoding) as f:
                    text = f.read()
                if text and len(text.strip()) > 10:
                    log.info("TXT提取成功 (编码=%s): %d字符", encoding, len(text))
                    return text
            except (UnicodeDecodeError, UnicodeError):
                continue

        # 尝试自动检测编码
        try:
            import chardet
            with open(filepath, 'rb') as f:
                raw = f.read()
            detected = chardet.detect(raw)
            enc = detected.get('encoding', 'utf-8')
            text = raw.decode(enc, errors='ignore')
            log.info("TXT提取成功 (自动检测编码=%s): %d字符", enc, len(text))
            return text
        except Exception as e:
            log.error("TXT提取失败: %s", e)
            return ""