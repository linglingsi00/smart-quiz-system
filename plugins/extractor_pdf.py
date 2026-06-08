# plugins/extractor_pdf.py - PDF文本提取器
from typing import List
from core.interfaces import IFileExtractor
from infra.logger import get_logger

log = get_logger("extractor_pdf")


class PdfExtractor(IFileExtractor):
    """PDF文件文本提取器"""

    @property
    def supported_extensions(self) -> List[str]:
        return ['.pdf']

    def extract(self, filepath: str) -> str:
        try:
            import PyPDF2

            text = ""
            with open(filepath, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                total_pages = len(reader.pages)
                log.info("PDF共%d页", total_pages)

                for i, page in enumerate(reader.pages):
                    page_text = page.extract_text() or ""
                    text += page_text + "\n\n"
                    log.debug("第%d页提取%d字符", i + 1, len(page_text))

            text = self._clean_text(text)
            log.info("PDF文本提取完成: %d字符", len(text))
            return text

        except Exception as e:
            log.error("PDF提取失败: %s", e)
            return ""

    def _clean_text(self, text: str) -> str:
        if not text:
            return ""
        import re
        lines = text.split('\n')
        cleaned = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
            # 跳过页码
            if re.match(r'^\d+$', line) or re.match(r'^第\d+页$', line):
                continue
            if re.match(r'^- \d+ -$', line) or re.match(r'^Page \d+$', line):
                continue
            cleaned.append(line)
        return '\n'.join(cleaned)