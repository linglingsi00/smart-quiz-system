# ai_api.py - AI API兼容层（多模态识别排版 + 在线搜题）
import os
import requests
import json
import re
from typing import Dict, Any, Optional, List
from config import MULTIMODAL_AI_CONFIG, SEARCH_AI_CONFIG
from infra.retry import retry_with_timeout
from infra.logger import get_logger

log = get_logger("ai_api")


class AIAssistant:
    """AI助手 - 多模态模型（识别+排版）+ 搜题模型"""

    def __init__(self):
        self.reload_config()

    def reload_config(self):
        """重新加载配置"""
        # 多模态模型（识别 + 排版）
        self.mm_api_key = MULTIMODAL_AI_CONFIG.API_KEY
        self.mm_base_url = MULTIMODAL_AI_CONFIG.BASE_URL
        self.mm_model = MULTIMODAL_AI_CONFIG.MODEL
        self.mm_temperature = MULTIMODAL_AI_CONFIG.DEFAULT_TEMPERATURE
        self.mm_top_p = MULTIMODAL_AI_CONFIG.DEFAULT_TOP_P
        self.mm_timeout = MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT

        # 搜题模型
        self.search_api_key = SEARCH_AI_CONFIG.API_KEY
        self.search_base_url = SEARCH_AI_CONFIG.BASE_URL
        self.search_model = SEARCH_AI_CONFIG.MODEL
        self.search_temperature = SEARCH_AI_CONFIG.DEFAULT_TEMPERATURE
        self.search_top_p = SEARCH_AI_CONFIG.DEFAULT_TOP_P
        self.search_timeout = SEARCH_AI_CONFIG.REQUEST_TIMEOUT

    def extract_text_from_file(self, file_path: str) -> str:
        """识别文件 - 复用 import_service 的多模态OCR引擎"""
        try:
            from services.import_service import _ocr
            import fitz

            ext = os.path.splitext(file_path)[1].lower()
            all_text = ""

            if ext == '.pdf':
                doc = fitz.open(file_path)
                total = len(doc)
                log.info("PDF共%d页，开始识别...", total)
                for page_num in range(total):
                    page = doc.load_page(page_num)
                    page_text = _ocr.ocr_page(page)
                    all_text += f"\n--- 第{page_num + 1}页 ---\n{page_text}\n"
                    log.info("第%d/%d页完成", page_num + 1, total)
                doc.close()
            elif ext in ['.png', '.jpg', '.jpeg', '.bmp', '.tiff']:
                with open(file_path, 'rb') as f:
                    img_bytes = f.read()
                all_text = _ocr.ocr_image_bytes(img_bytes, ext.lstrip('.'))
            else:
                raise ValueError(f"不支持: {ext}")

            return all_text
        except Exception as e:
            log.error("文件识别失败: %s", e)
            return ""
            # ========== 题目提取提示词（识别+排版共用，强化题型判定）==========
    def _question_extract_prompt(self, from_images: bool) -> str:
        src = "这些按页码顺序排列的文档图片" if from_images else "以下文档文本"
        return f"""你是专业的考试题目提取助手。请从{src}中完整提取所有题目。

【题型代码】
1=单选题  2=多选题  3=判断题  4=填空题  5=简答题

【题型判定铁律 - 必须严格执行】
- 只要题目带有 A/B/C/D 等字母选项：正确答案只有一个 → 1单选；正确答案有多个 → 2多选。带字母选项的题目【绝对不可能】是4填空或5简答。
- 选项内容只有"正确/错误""对/错""√/×"两项，或题目要求判断对错 → 3判断。
- 题干中有下划线 ____ 或括号空位（  ）需要填入内容，且没有字母选项 → 4填空。
- 题目要求"简述/论述/说明/分析/计算/证明/为什么/如何"等，且没有字母选项 → 5简答。
- 判定不准时，优先依据"是否存在字母选项"，不要轻易判为简答题。

【跨页/跨图合并】
- 一道题的题干、选项、答案、解析可能被分割在不同图片或不同段落。若上一部分末尾与下一部分开头属于同一题，请合并为完整的一道题，不要拆成两题，也不要漏掉选项。

【输出格式】严格输出JSON数组，不要任何额外说明：
[
  {{
    "question_text": "完整题干",
    "question_type": 1,
    "options": ["选项A内容", "选项B内容"],
    "correct_answer": "正确答案(选择题用字母如A或AB，判断题用正确/错误)",
    "explanation": "解析，没有则填 无",
    "confidence": 0.9
  }}
]
没有选项时 options 为 []。只返回JSON数组。"""

    # ========== 多模态：直接从页面图片识别+排版 ==========
    def extract_questions_from_images(self, images_b64: List[str],
                                      mime: str = "image/png") -> List[Dict[str, Any]]:
        """把若干页图片一次性发给多模态模型，识别与排版一步完成（保留版面与跨页上下文）"""
        if not images_b64:
            return []
        content = []
        for b64 in images_b64:
            content.append({
                "type": "image_url",
                "image_url": {"url": f"data:{mime};base64,{b64}"}
            })
        content.append({"type": "text", "text": self._question_extract_prompt(from_images=True)})

        result = self._multimodal_chat([{"role": "user", "content": content}])
        if result and result.get("success"):
            return self._parse_json_array(result["answer"])
        return []

    # ========== 多模态：从文本排版 ==========
    def extract_questions_from_text(self, text: str) -> List[Dict[str, Any]]:
        """从纯文本提取/排版题目（有文本层的PDF/DOCX/TXT走这里）"""
        if not text or not text.strip():
            return []
        prompt = f"{self._question_extract_prompt(from_images=False)}\n\n文档内容：\n{text}"
        result = self._multimodal_chat([{"role": "user", "content": prompt}])
        if result and result.get("success"):
            return self._parse_json_array(result["answer"])
        return []

    # 向后兼容旧名字
    def extract_questions_from_ocr_text_with_ai(self, ocr_text: str) -> List[Dict[str, Any]]:
        return self.extract_questions_from_text(ocr_text)

    def search_question(self, question_text: str) -> Optional[Dict[str, Any]]:
        """搜索题目答案（使用搜题模型，带系统提示词）"""
        messages = [
            {
                "role": "system",
                "content": "你是一个ai在线搜题助手，根据用户输入的题目只输出准确的答案和解析"
            },
            {
                "role": "user",
                "content": question_text
            }
        ]
        result = self._search_chat(messages)
        if result and result.get("success"):
            return {
                "success": True,
                "answer": result["answer"],
                "search_results": [],
                "raw_response": {}
            }
        return result

    # ========== 多模态模型调用（识别 + 排版）==========
    @retry_with_timeout(max_retries=2, timeout=120, backoff=2.0)
    def _multimodal_chat(self, messages: list) -> Optional[Dict[str, Any]]:
        headers = {
            'Authorization': f'Bearer {self.mm_api_key}',
            'Content-Type': 'application/json'
        }
        payload = {
            "model": self.mm_model,
            "messages": messages,
            "temperature": self.mm_temperature,
            "top_p": self.mm_top_p,
            "stream": False
        }
        resp = requests.post(self.mm_base_url, headers=headers,
                             json=payload, timeout=self.mm_timeout)
        if resp.status_code == 200:
            data = resp.json()
            if 'choices' in data and data['choices']:
                content = data['choices'][0].get('message', {}).get('content', '')
                return {"success": True, "answer": content}
            return {"success": False, "error": "响应格式异常"}
        return {"success": False, "error": f"HTTP {resp.status_code}: {resp.text[:200]}"}

    # ========== 搜题模型调用 ==========
    @retry_with_timeout(max_retries=2, timeout=120, backoff=2.0)
    def _search_chat(self, messages: list) -> Optional[Dict[str, Any]]:
        headers = {
            'Authorization': f'Bearer {self.search_api_key}',
            'Content-Type': 'application/json'
        }
        payload = {
            "model": self.search_model,
            "messages": messages,
            "temperature": self.search_temperature,
            "top_p": self.search_top_p,
            "stream": False
        }
        resp = requests.post(self.search_base_url, headers=headers,
                             json=payload, timeout=self.search_timeout)
        if resp.status_code == 200:
            data = resp.json()
            if 'choices' in data and data['choices']:
                content = data['choices'][0].get('message', {}).get('content', '')
                return {"success": True, "answer": content}
            return {"success": False, "error": "响应格式异常"}
        return {"success": False, "error": f"HTTP {resp.status_code}: {resp.text[:200]}"}

    def _parse_json_array(self, text: str) -> List[Dict]:
        if not text:
            return []
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r'\[[\s\S]*\]', text)
            if match:
                try:
                    return json.loads(match.group(0))
                except json.JSONDecodeError:
                    pass
        return []


# 全局实例
ai_assistant = AIAssistant()