# plugins/parser_regex.py - 增强正则规则解析器 v2.0
# 特性:
#   1. 多种题号格式 + 无题号模式
#   2. 四步OCR文本清洗（去噪→标准化→合并断行→预处理）
#   3. 题型自动推断 + 答案归一化
#   4. 鲁棒性：容忍OCR错字、多余空格、缺失字段
#   5. 纯本地CPU，零网络依赖

import re
from typing import List, Optional, Tuple
from core.interfaces import IQuestionParser, ParsedQuestion
from infra.logger import get_logger

log = get_logger("parser_regex")

# ============================================================
#  预编译正则（性能优化：避免重复编译）
# ============================================================

# 题号模式 - 覆盖尽可能多的格式
_Q_PATTERNS = [
    # 1. / 1、 / 1） / 1) / (1) / 【1】
    re.compile(r'^[\s]*(\d{1,3})\s*[\.、．\)）]\s*(.+)', re.DOTALL),
    re.compile(r'^[\s]*[（\(]\s*(\d{1,3})\s*[）\)]\s*(.+)', re.DOTALL),
    re.compile(r'^[\s]*[【]\s*(\d{1,3})\s*[】]\s*(.+)', re.DOTALL),
    # 第1题 / 第一题
    re.compile(r'^[\s]*第\s*(\d{1,3})\s*题[\.、：:\s]*(.+)', re.DOTALL),
    re.compile(r'^[\s]*第\s*([一二三四五六七八九十百]+)\s*题[\.、：:\s]*(.+)', re.DOTALL),
    # "题目X" 格式
    re.compile(r'^[\s]*题目\s*(\d{1,3})[\.、：:\s]*(.+)', re.DOTALL),
]

# 选项模式
_OPT_PATTERNS = [
    re.compile(r'^[\s]*([A-Ha-h])\s*[\.、．\)）]\s*(.+)'),
    re.compile(r'^[\s]*[（\(]\s*([A-Ha-h])\s*[）\)]\s*(.+)'),
    re.compile(r'^[\s]*([A-Ha-h])\s*[:：]\s*(.+)'),
]

# 答案模式
_ANS_PATTERNS = [
    re.compile(r'^[\s]*(?:答案|正确答案|标准答案|参考答案)\s*[：:]\s*(.+)', re.IGNORECASE),
    re.compile(r'^[\s]*(?:答)\s*[：:]\s*(.+)'),
    re.compile(r'^[\s]*Answer\s*[：:]?\s*(.+)', re.IGNORECASE),
]

# 解析模式
_EXP_PATTERNS = [
    re.compile(r'^[\s]*(?:解析|解答|说明|分析|详解|解题思路)\s*[：:]\s*(.*)'),
    re.compile(r'^[\s]*(?:Explanation|Analysis)\s*[：:]?\s*(.*)', re.IGNORECASE),
]

# 题型关键词标记
_TYPE_MARKERS = [
    re.compile(r'(?:单选|单项选择|单选题)', re.IGNORECASE),
    re.compile(r'(?:多选|多项选择|多选题|不定项)', re.IGNORECASE),
    re.compile(r'(?:判断|判断题|是非题|对错题)', re.IGNORECASE),
    re.compile(r'(?:填空|填空题)', re.IGNORECASE),
    re.compile(r'(?:简答|论述|问答|简答题|论述题|计算题|解答题)', re.IGNORECASE),
]

# 无题号但可能是新题的线索
_NEW_Q_HINTS = [
    re.compile(r'^[\s]*(?:单选|多选|判断|填空|简答|论述|选择题|问答题)'),
    re.compile(r'^[\s]*(?:以下|下列|关于|对于|在|若|设|已知|某|试|请|简述)'),
    re.compile(r'^.{8,}[？\?_]+'),  # 带问号或下划线的长句
]


# ============================================================
#  OCR文本清洗四步法
# ============================================================

def _clean_noise(text: str) -> str:
    """第一步：去噪 - 移除OCR常见垃圾字符"""
    # 移除零宽空格、BOM、控制字符
    text = re.sub(r'[\u200b-\u200f\uFEFF\u2028\u2029\u0000-\u0008\u000b\u000c\u000e-\u001f]', '', text)
    # 移除PDF页码标记: — 12 — / - 12 - / [12]
    text = re.sub(r'\n\s*[-—]\s*\d+\s*[-—]\s*\n', '\n', text)
    text = re.sub(r'\n\s*\[\d+\]\s*\n', '\n', text)
    text = re.sub(r'\n\s*第\d+页\s*\n', '\n', text)
    text = re.sub(r'\n\s*Page\s*\d+\s*\n', '\n', text, flags=re.IGNORECASE)
    # 移除连续的装饰符号
    text = re.sub(r'[*]{3,}', '', text)
    text = re.sub(r'[-=]{5,}', '', text)
    text = re.sub(r'[_]{5,}', '______', text)  # 保留填空标记
    return text


def _normalize_whitespace(text: str) -> str:
    """第二步：标准化空白和标点"""
    # 全角空格 → 半角
    text = text.replace('\u3000', ' ').replace('\u00A0', ' ')
    # 多个连续空格 → 单个（但保留换行结构）
    text = re.sub(r'[ \t]+', ' ', text)
    # 多个连续空行 → 单个
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def _merge_broken_lines(text: str) -> str:
    """第三步：合并OCR断行（只修复被误切的行，保留有意义的换行）"""
    lines = text.split('\n')
    merged = []
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            merged.append('')
            i += 1
            continue

        # 如果当前行看起来是题号、选项、答案、解析的开头 → 不合并
        is_struct = (
            any(p.match(line) for p in _Q_PATTERNS) or
            any(p.match(line) for p in _OPT_PATTERNS) or
            any(p.match(line) for p in _ANS_PATTERNS) or
            any(p.match(line) for p in _EXP_PATTERNS)
        )

        if is_struct:
            merged.append(line)
            i += 1
            continue

        # 如果下一行存在且不是结构化行开头，且当前行较短 → 可能是断行
        if (i + 1 < len(lines) and
            len(line) < 60 and
            not line.endswith(('。', '！', '？', '：', ':', '.', '!', '?')) and
            lines[i + 1].strip()):
            next_line = lines[i + 1].strip()
            next_is_struct = (
                any(p.match(next_line) for p in _Q_PATTERNS) or
                any(p.match(next_line) for p in _OPT_PATTERNS) or
                any(p.match(next_line) for p in _ANS_PATTERNS) or
                any(p.match(next_line) for p in _EXP_PATTERNS)
            )
            if not next_is_struct:
                merged.append(line + ' ' + next_line)
                i += 2
                continue

        merged.append(line)
        i += 1

    return '\n'.join(merged)


def clean_ocr_text(text: str) -> str:
    """完整的OCR文本清洗流水线"""
    text = _clean_noise(text)
    text = _normalize_whitespace(text)
    text = _merge_broken_lines(text)
    return text


# ============================================================
#  题目分割与解析
# ============================================================

def _match_question(line: str) -> Optional[Tuple[str, str]]:
    """尝试匹配题号，返回 (题号, 题干) 或 None"""
    for p in _Q_PATTERNS:
        m = p.match(line)
        if m:
            return m.group(1), m.group(2).strip()
    return None


def _match_option(line: str) -> Optional[Tuple[str, str]]:
    """尝试匹配选项，返回 (字母, 内容) 或 None"""
    for p in _OPT_PATTERNS:
        m = p.match(line)
        if m:
            return m.group(1).upper(), m.group(2).strip()
    return None


def _match_answer(line: str) -> Optional[str]:
    for p in _ANS_PATTERNS:
        m = p.match(line)
        if m:
            return m.group(1).strip()
    return None


def _match_explanation(line: str) -> Optional[str]:
    for p in _EXP_PATTERNS:
        m = p.match(line)
        if m:
            return m.group(1).strip()
    return None


def _looks_like_new_question(line: str) -> bool:
    """判断一行是否"看起来像"新题目的开头（用于无题号场景）"""
    if len(line.strip()) < 8:
        return False
    return any(p.search(line) for p in _NEW_Q_HINTS)


def _infer_question_type(q: ParsedQuestion) -> int:
    """推断题型"""
    text = q.question_text

    # 先检查题干中是否有题型标记
    type_map = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5}
    for idx, marker in enumerate(_TYPE_MARKERS):
        if marker.search(text):
            return type_map[idx]

    # 根据选项数量和答案格式推断
    if q.options:
        if len(q.options) == 2:
            combined = ' '.join(q.options).lower()
            tf_pairs = [('正确', '错误'), ('对', '错'), ('是', '否'),
                        ('true', 'false'), ('√', '×')]
            for t, f in tf_pairs:
                if t in combined and f in combined:
                    return 3  # 判断题

        ans = str(q.correct_answer) if q.correct_answer else ""
        # 多个字母 → 多选
        if isinstance(q.correct_answer, str):
            letters = re.findall(r'[A-Ha-h]', ans)
            if len(letters) > 1:
                return 2
        return 1  # 默认单选

    # 填空标记
    if any(marker in text for marker in ['______', '____', '（ ）', '( )', '___']):
        return 4

    # 简答题关键词
    essay_kw = ['简述', '论述', '说明', '分析', '为什么', '如何', '怎样',
                '试', '请', '画出', '计算', '证明', '推导', '设计']
    if any(kw in text for kw in essay_kw):
        return 5

    # 有问号的可能是简答
    if '？' in text or '?' in text:
        if len(text) > 30:
            return 5

    return 1  # 实在无法判断默认单选


def _calc_confidence(q: ParsedQuestion) -> float:
    """计算置信度"""
    c = 0.2
    if len(q.question_text) >= 10:
        c += 0.15
    if '?' in q.question_text or '？' in q.question_text or '___' in q.question_text:
        c += 0.1
    if q.options and len(q.options) >= 2:
        c += 0.2
    if q.options and len(q.options) >= 4:
        c += 0.05
    if q.correct_answer and str(q.correct_answer).strip():
        c += 0.2
    if q.explanation and len(q.explanation) > 5:
        c += 0.1
    return min(1.0, c)


# ============================================================
#  主解析器
# ============================================================

class RegexParser(IQuestionParser):
    """增强正则解析器 v2.0 - 支持无题号、多格式、OCR容错"""
    name = "regex"
    priority = 70

    def can_handle(self, text: str) -> float:
        if not text or len(text.strip()) < 30:
            return 0.0

        lines = text.strip().split('\n')
        total = max(len(lines), 1)
        q_count = sum(1 for l in lines if _match_question(l.strip()))
        opt_count = sum(1 for l in lines if _match_option(l.strip()))
        ans_count = sum(1 for l in lines if _match_answer(l.strip()))

        if q_count > 0 and opt_count > 0:
            return max(0.4, min(1.0, (q_count + opt_count) / total * 3))
        if q_count > 0:
            return 0.35
        if opt_count > 2:
            return 0.25
        # 即使没有明确题号，如果有选项和答案也能处理
        if ans_count > 0:
            return 0.2
        return 0.1

    def parse(self, text: str) -> List[ParsedQuestion]:
        # 第一步：清洗OCR文本
        text = clean_ocr_text(text)

        lines = text.strip().split('\n')
        questions: List[ParsedQuestion] = []

        current_q: Optional[ParsedQuestion] = None
        current_options: List[str] = []
        in_explanation = False
        last_option_letter = ''

        def _save_current():
            """保存当前题目"""
            nonlocal current_q, current_options, in_explanation, last_option_letter
            if current_q and current_q.question_text.strip():
                current_q.options = current_options
                current_q.question_type = _infer_question_type(current_q)
                current_q.confidence = _calc_confidence(current_q)
                current_q.needs_review = current_q.confidence < 0.7
                current_q.extraction_method = "regex_v2"
                questions.append(current_q)
            current_q = None
            current_options = []
            in_explanation = False
            last_option_letter = ''

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # ── 1. 尝试匹配题号 ──
            q_match = _match_question(line)
            if q_match:
                _save_current()
                _, q_text = q_match
                current_q = ParsedQuestion(question_text=q_text)
                in_explanation = False
                continue

            # ── 2. 尝试匹配选项 ──
            opt_match = _match_option(line)
            if opt_match and current_q:
                letter, opt_text = opt_match
                current_options.append(opt_text)
                last_option_letter = letter
                in_explanation = False
                continue

            # ── 3. 尝试匹配答案 ──
            ans = _match_answer(line)
            if ans is not None:
                if current_q:
                    current_q.correct_answer = ans
                    in_explanation = False
                    continue
                # 答案出现在题目之前（无题号情况），暂存
                elif questions:
                    # 回填给上一题
                    if not questions[-1].correct_answer:
                        questions[-1].correct_answer = ans
                    continue

            # ── 4. 尝试匹配解析 ──
            exp = _match_explanation(line)
            if exp is not None:
                if current_q:
                    current_q.explanation = exp
                    in_explanation = True
                    continue
                elif questions:
                    if not questions[-1].explanation:
                        questions[-1].explanation = exp
                    in_explanation = True
                    continue

            # ── 5. 无题号模式：检测是否像新题目 ──
            if not current_q and _looks_like_new_question(line):
                _save_current()
                current_q = ParsedQuestion(question_text=line)
                in_explanation = False
                continue

            # ── 6. 内容续行 ──
            if current_q:
                if in_explanation:
                    current_q.explanation += ' ' + line
                elif current_options:
                    # 如果看起来像选项续行
                    current_options[-1] += ' ' + line
                else:
                    current_q.question_text += ' ' + line

        # 保存最后一题
        _save_current()

        # 过滤无效题目
        valid = [q for q in questions if len(q.question_text.strip()) >= 5]

        log.info("增强正则解析完成: %d题 (过滤前%d题)", len(valid), len(questions))
        return valid