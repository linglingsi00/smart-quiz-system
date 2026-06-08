# plugins/extractor_docx.py - Word文档文本提取器
from typing import List
from core.interfaces import IFileExtractor
from infra.logger import get_logger

log = get_logger("extractor_docx")


class DocxExtractor(IFileExtractor):
    """Word文档文本提取器"""

    @property
    def supported_extensions(self) -> List[str]:
        return ['.docx']

    def extract(self, filepath: str) -> str:
        try:
            from docx import Document

            doc = Document(filepath)
            text_parts = []

            # 提取段落
            for para in doc.paragraphs:
                if para.text.strip():
                    text_parts.append(para.text)

            # 提取表格
            for table in doc.tables:
                for row in table.rows:
                    row_text = " | ".join(
                        cell.text.strip() for cell in row.cells if cell.text.strip()
                    )
                    if row_text:
                        text_parts.append(row_text)
                        text_parts.append("")  # 表格间空行

            text = '\n'.join(text_parts)
            log.info("DOCX文本提取完成: %d字符", len(text))
            return text

        except Exception as e:
            log.error("DOCX提取失败: %s", e)
            return ""