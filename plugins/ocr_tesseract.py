# plugins/ocr_tesseract.py - Tesseract OCR引擎（预留扩展）
import os
import time
from core.interfaces import IOcrEngine, OcrResult
from infra.logger import get_logger

log = get_logger("ocr_tesseract")


class TesseractOcrEngine(IOcrEngine):
    """Tesseract本地OCR引擎"""
    name = "tesseract"

    def is_available(self) -> bool:
        try:
            import pytesseract
            pytesseract.get_tesseract_version()
            return True
        except Exception:
            return False

    def recognize_file(self, filepath: str) -> OcrResult:
        t0 = time.time()
        try:
            import pytesseract
            from PIL import Image

            ext = os.path.splitext(filepath)[1].lower()

            if ext == '.pdf':
                text = self._ocr_pdf(filepath)
            elif ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff']:
                img = Image.open(filepath)
                text = pytesseract.image_to_string(img, lang='chi_sim+eng')
            else:
                return OcrResult(error=f"Tesseract不支持: {ext}", engine=self.name)

            cost_ms = int((time.time() - t0) * 1000)
            confidence = 0.7 if text.strip() else 0.0
            return OcrResult(
                text=text,
                confidence=confidence,
                engine=self.name,
                cost_ms=cost_ms
            )
        except Exception as e:
            log.error("Tesseract识别失败: %s", e)
            return OcrResult(error=str(e), engine=self.name)

    def _ocr_pdf(self, filepath: str) -> str:
        """PDF转图片再OCR"""
        try:
            import fitz
            import pytesseract
            from PIL import Image
            import io

            doc = fitz.open(filepath)
            all_text = ""
            for i, page in enumerate(doc):
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                img = Image.open(io.BytesIO(pix.tobytes("png")))
                text = pytesseract.image_to_string(img, lang='chi_sim+eng')
                all_text += f"\n--- 第{i + 1}页 ---\n{text}\n"
            doc.close()
            return all_text
        except Exception as e:
            log.error("Tesseract PDF OCR失败: %s", e)
            return ""