# plugins/parser_ai.py - AI增强解析器（使用多模态模型）
import re
import json
from typing import List, Optional
from core.interfaces import IQuestionParser, ParsedQuestion
from infra.retry import retry_with_timeout
from infra.logger import get_logger
from config import MULTIMODAL_AI_CONFIG   # ← 改这里

log = get_logger("parser_ai")


class AiParser(IQuestionParser):
    """AI增强的题目解析器 - 使用多模态模型"""
    name = "ai"
    priority = 90

    def __init__(self):
        self.reload_config()

    def reload_config(self):
        """重新加载配置"""
        self.api_key = MULTIMODAL_AI_CONFIG.API_KEY          # ← 改
        self.base_url = MULTIMODAL_AI_CONFIG.BASE_URL        # ← 改
        self.model = MULTIMODAL_AI_CONFIG.MODEL              # ← 改
        self.temperature = MULTIMODAL_AI_CONFIG.DEFAULT_TEMPERATURE  # ← 改
        self.top_p = MULTIMODAL_AI_CONFIG.DEFAULT_TOP_P      # ← 改
        self.timeout = MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT  # ← 改

    def can_handle(self, text: str) -> float:
        if not self.api_key:
            return 0.0
        if len(text) < 20:
            return 0.0
        return 0.6

    def parse(self, text: str) -> List[ParsedQuestion]:
        # 每次解析前重新加载配置
        self.reload_config()

        if len(text) > 25000:
            return self._parse_large_text(text)
        return self._parse_single(text)

    def _parse_single(self, text: str) -> List[ParsedQuestion]:
        prompt = self._build_prompt(text)
        result = self._call_ai(prompt)

        if not result:
            log.warning("AI解析未返回结果")
            return []

        questions = self._parse_json_response(result)
        for q in questions:
            q.extraction_method = "ai"
            q.needs_review = q.confidence < 0.7

        log.info("AI解析完成: %d题", len(questions))
        return questions

    def _parse_large_text(self, text: str) -> List[ParsedQuestion]:
        segments = self._split_text(text, 8000)
        all_questions = []

        for i, seg in enumerate(segments):
            log.info("AI解析段落 %d/%d", i + 1, len(segments))
            qs = self._parse_single(seg)
            all_questions.extend(qs)

        return self._deduplicate(all_questions)

    def _build_prompt(self, text: str) -> str:
        return f"""你是一个专业的题目提取助手。请从以下文档内容中提取所有考试题目。

文档内容：
{text}

要求：
1. 识别每道题的题干、选项（如果有）、答案、解析
2. 题型代码：1=单选题, 2=多选题, 3=判断题, 4=填空题, 5=简答题
3. 严格按以下JSON格式返回：

[
  {{
    "question_text": "题干完整内容",
    "question_type": 1,
    "options": ["选项A内容", "选项B内容"],
    "correct_answer": "正确答案",
    "explanation": "解析内容",
    "confidence": 0.9
  }}
]

注意：
- 没有选项的题目options为[]
- 判断题答案用"正确"或"错误"
- confidence表示提取置信度(0-1)
- 只返回JSON数组，不要其他内容"""

    @retry_with_timeout(max_retries=2, timeout=120, backoff=2.0)
    def _call_ai(self, prompt: str) -> Optional[str]:
        import requests

        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": self.temperature,
            "top_p": self.top_p,
            "stream": False
        }

        resp = requests.post(self.base_url, headers=headers,
                             json=payload, timeout=self.timeout)

        if resp.status_code == 200:
            data = resp.json()
            if 'choices' in data and data['choices']:
                return data['choices'][0].get('message', {}).get('content', '')
        else:
            log.error("AI API调用失败: HTTP %d", resp.status_code)

        return None

    def _parse_json_response(self, text: str) -> List[ParsedQuestion]:
        try:
            data = json.loads(text)
            if isinstance(data, list):
                return [self._dict_to_parsed(d) for d in data if self._validate(d)]
        except json.JSONDecodeError:
            pass

        match = re.search(r'\[[\s\S]*\]', text)
        if match:
            try:
                data = json.loads(match.group(0))
                return [self._dict_to_parsed(d) for d in data if self._validate(d)]
            except json.JSONDecodeError:
                pass

        log.warning("无法解析AI返回的JSON")
        return []

    def _dict_to_parsed(self, d: dict) -> ParsedQuestion:
        return ParsedQuestion(
            question_text=d.get("question_text", ""),
            question_type=int(d.get("question_type", 1)),
            options=d.get("options", []),
            correct_answer=d.get("correct_answer", ""),
            explanation=d.get("explanation", ""),
            confidence=float(d.get("confidence", 0.8)),)

    def _validate(self, d: dict) -> bool:
        if not d.get("question_text") or len(d.get("question_text", "")) < 5:
            return False
        try:
            qt = int(d.get("question_type", 0))
            if qt not in [1, 2, 3, 4, 5]:
                return False
        except (ValueError, TypeError):
            return False
        return True

    def _split_text(self, text: str, max_len: int) -> List[str]:
        paragraphs = text.split('\n\n')
        segments = []
        current = ""
        for para in paragraphs:
            if len(current) + len(para) > max_len:
                if current:
                    segments.append(current)
                current = para
            else:
                current = current + '\n\n' + para if current else para
        if current:
            segments.append(current)
        return segments

    def _deduplicate(self, questions: List[ParsedQuestion]) -> List[ParsedQuestion]:
        import difflib
        unique = []
        seen = []
        for q in questions:
            is_dup = False
            for s in seen:
                ratio = difflib.SequenceMatcher(
                    None, q.question_text.lower(), s.lower()
                ).ratio()
                if ratio > 0.8:
                    is_dup = True
                    break
            if not is_dup and q.question_text:
                unique.append(q)
                seen.append(q.question_text)
        return unique