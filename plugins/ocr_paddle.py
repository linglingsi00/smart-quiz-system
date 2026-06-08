# plugins/ocr_paddle.py - 多模态OCR引擎（使用多模态模型配置）
import os
import time
import base64
from core.interfaces import IOcrEngine, OcrResult
from infra.retry import retry_with_timeout
from infra.logger import get_logger
from config import MULTIMODAL_AI_CONFIG

log = get_logger("ocr_paddle")


class PaddleOcrEngine(IOcrEngine):
    """多模态OCR引擎（保留类名以兼容插件注册）"""
    name = "multimodal"

    def __init__(self, api_key: str = None):
        self.reload_config(api_key)

    def reload_config(self, api_key: str = None):
        self.api_key = api_key or MULTIMODAL_AI_CONFIG.API_KEY
        self.base_url = MULTIMODAL_AI_CONFIG.BASE_URL
        self.model = MULTIMODAL_AI_CONFIG.MODEL
        self.timeout = MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT

    def is_available(self) -> bool:
        return bool(self.api_key and self.base_url and self.model)

    def recognize_file(self, filepath: str) -> OcrResult:
        self.reload_config()
        t0 = time.time()
        ext = os.path.splitext(filepath)[1].lower()
        all_text = ""
        page_results = []

        try:
            if ext == '.pdf':
                all_text, page_results = self._ocr_pdf(filepath)
            elif ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff']:
                all_text = self._ocr_image_file(filepath)
            else:
                return OcrResult(error=f"不支持的文件类型: {ext}", engine=self.name)
        except Exception as e:
            log.error("多模态OCR识别异常: %s", e)
            return OcrResult(error=str(e), engine=self.name)

        cost_ms = int((time.time() - t0) * 1000)
        confidence = 0.9 if all_text.strip() else 0.0
        log.info("多模态OCR完成: %d字符, 耗时%dms", len(all_text), cost_ms)
        return OcrResult(text=all_text, confidence=confidence,
                         page_results=page_results, engine=self.name, cost_ms=cost_ms)

    def _ocr_pdf(self, filepath: str):
        import fitz
        doc = fitz.open(filepath)
        total = len(doc)
        all_text = ""
        page_results = []
        log.info("PDF共%d页，开始识别...", total)
        for page_num in range(total):
            page = doc.load_page(page_num)
            pix = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
            img_b64 = base64.b64encode(pix.tobytes("png")).decode('utf-8')
            page_text = self._ocr_single_image(img_b64, "png")
            page_results.append({
                "page": page_num + 1,
                "text_length": len(page_text),
                "success": bool(page_text.strip())
            })
            all_text += f"\n--- 第{page_num + 1}页 ---\n{page_text}\n"
            log.info("第%d/%d页完成, %d字符", page_num + 1, total, len(page_text))
        doc.close()
        return all_text, page_results

    def _ocr_image_file(self, filepath: str) -> str:
        with open(filepath, 'rb') as f:
            img_b64 = base64.b64encode(f.read()).decode('utf-8')
        ext = os.path.splitext(filepath)[1].lstrip('.').lower()
        return self._ocr_single_image(img_b64, ext)

    @retry_with_timeout(max_retries=3, timeout=120, backoff=2.0)
    def _ocr_single_image(self, img_b64: str, img_ext: str = "png") -> str:
        import requests

        mime_map = {"png": "image/png", "jpg": "image/jpeg",
                    "jpeg": "image/jpeg", "bmp": "image/bmp"}
        mime = mime_map.get(img_ext.lower(), "image/png")

        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        payload = {
            "model": self.model,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "image_url",
                     "image_url": {"url": f"data:{mime};base64,{img_b64}"}},
                    {"type": "text",
                     "text": "请识别图片中的所有文字内容，保持原始排版格式，直接输出文字，不要添加任何说明。"}
                ]
            }],
            "temperature": 0.1,
            "stream": False
        }

        resp = requests.post(self.base_url, headers=headers,
                             json=payload, timeout=self.timeout)
        if resp.status_code == 200:
            data = resp.json()
            if 'choices' in data and data['choices']:
                return data['choices'][0].get('message', {}).get('content', '') or ""
            log.warning("多模态OCR响应格式异常: %s", str(data)[:200])
            return ""
        log.error("多模态OCR请求失败 HTTP %d: %s", resp.status_code, resp.text[:200])
        raise ConnectionError(f"HTTP {resp.status_code}")