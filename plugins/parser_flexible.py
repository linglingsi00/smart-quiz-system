# plugins/parser_flexible.py - 万能解析器（兜底）
import re
import uuid
from typing import List
from core.interfaces import IQuestionParser, ParsedQuestion
from infra.logger import get_logger

log = get_logger("parser_flexible")


class FlexibleParser(IQuestionParser):
    """万能解析器 - 尝试多种格式，作为兜底方案"""
    name = "flexible"
    priority = 50

    def can_handle(self, text: str) -> float:
        # 万能解析器总是可以尝试
        if len(text) < 10:
            return 0.0
        return 0.3

    def parse(self, text: str) -> List[ParsedQuestion]:
        questions = []
        lines = text.strip().split('\n')

        current_question = None
        current_options = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # 尝试多种题号格式
            q_text = self._try_match_question(line)
            if q_text:
                if current_question:
                    current_question.options = current_options
                    current_question.question_type = self._infer_type(current_question)
                    current_question.confidence = self._calc_confidence(current_question)
                    current_question.needs_review = current_question.confidence < 0.7
                    questions.append(current_question)

                current_question = ParsedQuestion(
                    question_text=q_text,
                    extraction_method="flexible"
                )
                current_options = []
                continue

            # 尝试多种选项格式
            opt_text = self._try_match_option(line)
            if opt_text and current_question:
                current_options.append(opt_text)
                continue

            # 尝试多种答案格式
            ans_text = self._try_match_answer(line)
            if ans_text and current_question:
                current_question.correct_answer = ans_text
                continue

            # 尝试解析格式
            exp_text = self._try_match_explanation(line)
            if exp_text and current_question:
                current_question.explanation = exp_text
                continue

            # 题干延续
            if current_question and not current_options:
                current_question.question_text += ' ' + line

        # 保存最后一题
        if current_question:
            current_question.options = current_options
            current_question.question_type = self._infer_type(current_question)
            current_question.confidence = self._calc_confidence(current_question)
            current_question.needs_review = current_question.confidence < 0.7
            questions.append(current_question)

        # 过滤无效题目
        valid = [q for q in questions if len(q.question_text.strip()) >= 5]
        log.info("万能解析完成: %d题 (过滤前%d题)", len(valid), len(questions))
        return valid

    def _try_match_question(self, line: str) -> str:
        patterns = [
            r'^(\d+)[\.、．)\s]+(.*)',
            r'^第?(\d+)[题]\s*(.*)',
            r'^\(?(\d+)\)?\s+(.*)',
            r'^([一二三四五六七八九十]+)[\.、．]\s*(.*)',
        ]
        for p in patterns:
            m = re.match(p, line)
            if m:
                return m.group(2).strip() if m.lastindex >= 2 else m.group(1).strip()
        return ""

    def _try_match_option(self, line: str) -> str:
        patterns = [
            r'^([A-Da-d])[\.、．)\s]+(.*)',
            r'^（([A-Da-d])）\s*(.*)',
            r'^\(([A-Da-d])\)\s*(.*)',
            r'^([①②③④⑤⑥⑦⑧⑨⑩])\s*(.*)',
        ]
        for p in patterns:
            m = re.match(p, line)
            if m:
                return m.group(2).strip() if m.lastindex >= 2 else m.group(1).strip()
        return ""

    def _try_match_answer(self, line: str) -> str:
        patterns = [
            r'^(?:答案|正确答案|标准答案|参考答案)[：:]\s*(.*)',
            r'^(?:答)[：:]\s*(.*)',
            r'^Answer\s*[:：]?\s*(.*)',
        ]
        for p in patterns:
            m = re.match(p, line)
            if m:
                return m.group(1).strip()
        return ""

    def _try_match_explanation(self, line: str) -> str:
        patterns = [
            r'^(?:解析|解答|说明|分析|详解)[：:]\s*(.*)',
            r'^Explanation\s*[:：]?\s*(.*)',
        ]
        for p in patterns:
            m = re.match(p, line)
            if m:
                return m.group(1).strip()
        return ""

    def _infer_type(self, q: ParsedQuestion) -> int:
        if q.options:
            if len(q.options) == 2:
                combined = ' '.join(q.options)
                tf_pairs = [('正确', '错误'), ('对', '错'), ('是', '否')]
                for t, f in tf_pairs:
                    if t in combined and f in combined:
                        return 3
            ans = q.correct_answer
            if isinstance(ans, str) and (',' in ans or (len(ans) > 1 and ans.isalpha())):
                return 2
            return 1
        if '______' in q.question_text or '____' in q.question_text:
            return 4
        essay_kw = ['简述', '论述', '说明', '分析', '为什么', '如何', '怎样']
        if any(kw in q.question_text for kw in essay_kw):
            return 5
        return 1

    def _calc_confidence(self, q: ParsedQuestion) -> float:
        c = 0.2
        if len(q.question_text) >= 10:
            c += 0.15
        if '?' in q.question_text or '？' in q.question_text:
            c += 0.1
        if q.options and len(q.options) >= 2:
            c += 0.2
        if q.correct_answer:
            c += 0.25
        if q.explanation:
            c += 0.1
        return min(1.0, c)