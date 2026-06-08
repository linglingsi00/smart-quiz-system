# services/import_service.py - 智能文件导入服务（v5.0 - 多模态识别 + 排版合一）
#
# 识别：使用多模态大模型 (/v2/chat/completions, image_url格式) 做图片/扫描页文字识别
# 排版：
#   - regex: 本地状态机正则排版（无需网络）
#   - ai:    多模态模型排版（失败自动回退正则）
#
# 混合内容处理策略：
#   1. 有文本层 → 直接提取
#   2. 文本稀疏+大图 → 全页OCR
#   3. 图表/配图 → 保存为文件，题目通过images引用
#   4. 文字截图 → OCR后丢弃原图
import difflib
import os
import re
import uuid
import base64
import struct
import tempfile
from typing import List, Dict, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field
from urllib.parse import urlparse
from infra.logger import get_logger
from data_models import Question

log = get_logger("import_service")

def _strip_html(text: str) -> str:
    """清除题干中混入的 HTML 标签碎片"""
    if not text:
        return text
    # 去掉成对/单个 HTML 标签 <div> </div> <img ... />
    text = re.sub(r'<[^>]*>', '', text)
    # 去掉残留的属性碎片，如 alt="Image" width="59%" src="xxx.jpg"
    text = re.sub(r'\b(?:alt|src|width|height|class|style|id)\s*=\s*"[^"]*"', '', text)
    # 去掉落单的引号和斜杠碎片
    text = re.sub(r'^["\'/\s>]+', '', text)
    return text.strip()

def _is_valid_url(url: str) -> bool:
    if not url or not url.strip():
        return False
    try:
        r = urlparse(url.strip())
        return all([r.scheme, r.netloc])
    except Exception:
        return False


# ============================================================
#  数据结构
# ============================================================

@dataclass
class PageContent:
    page_num: int = 0
    text: str = ""
    ocr_text: str = ""
    images: List[Dict[str, Any]] = field(default_factory=list)
    is_scanned: bool = False
    image_coverage: float = 0.0


@dataclass
class ExtractResult:
    raw_text: str = ""
    images: List[Dict[str, Any]] = field(default_factory=list)
    pages: List[PageContent] = field(default_factory=list)
    file_type: str = ""
    ocr_used: bool = False


# ============================================================
#  图片分类器
# ============================================================

class ImageClassifier:
    MIN_MEANINGFUL_AREA = 5000
    TEXT_DENSITY_THRESHOLD = 0.0005

    @classmethod
    def classify(cls, w: int, h: int, ocr_text: str = "",
                 img_bytes: bytes = None) -> str:
        """分类: text_image / diagram / photo / decoration"""
        area = w * h
        if area < cls.MIN_MEANINGFUL_AREA:
            return "decoration"
        if h > 0:
            aspect = w / h
            if aspect < 0.15 or aspect > 8.0:
                return "decoration"
        if ocr_text and len(ocr_text.strip()) > 20:
            density = len(ocr_text.strip()) / max(area, 1)
            if density > cls.TEXT_DENSITY_THRESHOLD:
                return "text_image"
            if len(ocr_text.strip()) < 20 and area > 50000:
                return "diagram"
        if area > 30000:
            return "photo"
        return "decoration"


# ============================================================
#  OCR引擎 - 使用多模态大模型进行图片文字识别
# ============================================================

class OCREngine:
    """OCR引擎 - 使用多模态大模型进行图片文字识别（识别步骤）"""

    def __init__(self):
        self._stats = {"multimodal": 0, "success": 0}

    def ocr_image_bytes(self, img_bytes: bytes, img_ext: str = "png") -> str:
        if not img_bytes:
            return ""
        img_b64 = base64.b64encode(img_bytes).decode('utf-8')
        text = self._call_multimodal(img_b64, img_ext)
        if text:
            return text
        log.warning("多模态OCR未识别到文字")
        return ""

    def ocr_page(self, page) -> str:
        try:
            import fitz
            mat = fitz.Matrix(2.0, 2.0)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            img_bytes = pix.tobytes("png")
            return self.ocr_image_bytes(img_bytes, "png")
        except Exception as e:
            log.error("页面渲染失败: %s", e)
            return ""

    # ── 多模态VL大模型OCR ──
    def _call_multimodal(self, img_b64: str, img_ext: str) -> str:
        try:
            from config import MULTIMODAL_AI_CONFIG
            import requests

            base_url = MULTIMODAL_AI_CONFIG.BASE_URL
            api_key = MULTIMODAL_AI_CONFIG.API_KEY
            model = MULTIMODAL_AI_CONFIG.MODEL

            if not _is_valid_url(base_url) or not api_key or not model:
                log.debug("多模态模型配置不完整，跳过")
                return ""

            mime_map = {"png": "image/png", "jpg": "image/jpeg",
                        "jpeg": "image/jpeg", "bmp": "image/bmp"}
            mime = mime_map.get(img_ext.lower(), "image/png")

            headers = {
                'Authorization': f'Bearer {api_key.strip()}',
                'Content-Type': 'application/json'
            }
            payload = {
                "model": model.strip(),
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

            self._stats["multimodal"] += 1
            log.info("调用多模态OCR: %s (model=%s)", base_url, model)

            resp = requests.post(base_url.strip(), headers=headers,
                                 json=payload, timeout=MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT)

            if resp.status_code == 200:
                data = resp.json()
                if 'choices' in data and data['choices']:
                    c = data['choices'][0].get('message', {}).get('content', '')
                    if c and c.strip():
                        self._stats["success"] += 1
                        log.info("多模态OCR成功: %d字符", len(c))
                        return c.strip()
            else:
                log.warning("多模态OCR HTTP %d: %s", resp.status_code, resp.text[:200])
        except Exception as e:
            log.error("多模态OCR异常: %s", e)
        return ""

    def get_stats(self) -> Dict:
        return self._stats


# 全局OCR引擎
_ocr = OCREngine()


# ============================================================
#  PDF智能提取器（混合内容处理）
# ============================================================

class SmartPDFExtractor:
    MIN_TEXT_CHARS_PER_PAGE = 50
    SCAN_IMAGE_COVERAGE = 0.6

    def __init__(self, images_dir: str):
        self.images_dir = images_dir
        os.makedirs(images_dir, exist_ok=True)

    def extract(self, pdf_path: str, progress_cb: Callable = None) -> ExtractResult:
        try:
            import fitz
        except ImportError:
            raise ImportError("需要安装PyMuPDF: pip install PyMuPDF")

        result = ExtractResult(file_type="pdf")
        doc = fitz.open(pdf_path)
        total_pages = doc.page_count
        log.info("开始分析PDF: %s (%d页)", os.path.basename(pdf_path), total_pages)

        all_text_parts = []
        all_images = []

        for pn in range(total_pages):
            if progress_cb:
                pct = int((pn / total_pages) * 70)
                progress_cb(pct, f"分析第 {pn + 1}/{total_pages} 页...")

            page = doc.load_page(pn)
            pc = self._analyze_page(doc, page, pn)
            result.pages.append(pc)

            if pc.is_scanned:
                # 扫描页：全页OCR
                log.info("第%d页: 扫描页/文本稀疏，执行全页OCR", pn + 1)
                if progress_cb:
                    progress_cb(pct, f"第 {pn + 1} 页: OCR中...")
                ocr_text = _ocr.ocr_page(page)
                pc.ocr_text = ocr_text
                if ocr_text:
                    result.ocr_used = True
                    all_text_parts.append(f"\n--- 第{pn + 1}页 ---\n{ocr_text}")
                else:
                    log.warning("第%d页OCR未识别到文字", pn + 1)
            else:
                # 有文本层：直接提取文字
                text = pc.text.strip()
                if text:
                    all_text_parts.append(f"\n--- 第{pn + 1}页 ---\n{text}")

                # 处理页面中的图片
                for img_info in pc.images:
                    if img_info["type"] == "text_image" and img_info.get("ocr_text"):
                        # 文字截图：OCR后的文字加入文本，丢弃图片
                        all_text_parts.append(img_info['ocr_text'])
                        result.ocr_used = True
                    elif img_info["type"] in ("diagram", "photo"):
                        # 图表/配图：保存文件，文本中添加占位符
                        all_images.append(img_info)
                        all_text_parts.append(
                            f"[图片: {img_info.get('filename', '未知')}]"
                        )

        doc.close()
        result.raw_text = "\n".join(all_text_parts)
        result.images = all_images
        log.info("PDF完成: %d页, %d字符, %d配图, OCR=%s, stats=%s",
                 total_pages, len(result.raw_text), len(all_images),
                 result.ocr_used, _ocr.get_stats())
        return result

    def _analyze_page(self, doc, page, pn: int) -> PageContent:
        import fitz
        pc = PageContent(page_num=pn)
        page_area = page.rect.width * page.rect.height

        text = page.get_text("text").strip()
        pc.text = text

        images = page.get_images(full=True)
        total_img_area = 0

        for idx, img in enumerate(images):
            xref = img[0]
            try:
                base_image = doc.extract_image(xref)
                if not base_image:
                    continue
                img_bytes = base_image["image"]
                img_ext = base_image.get("ext", "png")
                img_w = base_image.get("width", 0)
                img_h = base_image.get("height", 0)
                total_img_area += img_w * img_h
                area = img_w * img_h

                # 只对有意义尺寸的图片做OCR
                ocr_text = ""
                if area > ImageClassifier.MIN_MEANINGFUL_AREA:
                    ocr_text = _ocr.ocr_image_bytes(img_bytes, img_ext)

                img_type = ImageClassifier.classify(img_w, img_h, ocr_text, img_bytes)
                if img_type == "decoration":
                    continue

                filename = f"page{pn + 1}_img{idx + 1}.{img_ext}"
                filepath = os.path.join(self.images_dir, filename)

                # 图表/配图保存到磁盘
                if img_type in ("diagram", "photo"):
                    with open(filepath, "wb") as f:
                        f.write(img_bytes)

                pc.images.append({
                    "path": filepath,
                    "filename": filename,
                    "type": img_type,
                    "ocr_text": ocr_text,
                    "width": img_w,
                    "height": img_h,
                })
            except Exception as e:
                log.warning("提取第%d页图片%d失败: %s", pn + 1, idx + 1, e)

        if page_area > 0:
            pc.image_coverage = total_img_area / page_area

        is_text_sparse = len(text) < self.MIN_TEXT_CHARS_PER_PAGE
        has_large_images = pc.image_coverage > self.SCAN_IMAGE_COVERAGE
        has_any_image = len(images) > 0
        pc.is_scanned = is_text_sparse and (
                has_large_images or (has_any_image and len(text) < 10)
        )
        return pc


# ============================================================
#  DOCX / TXT / 图片提取器
# ============================================================

class SmartDocxExtractor:
    def __init__(self, images_dir: str):
        self.images_dir = images_dir
        os.makedirs(images_dir, exist_ok=True)

    def extract(self, docx_path: str, progress_cb: Callable = None) -> ExtractResult:
        try:
            from docx import Document
        except ImportError:
            raise ImportError("需要安装python-docx")

        result = ExtractResult(file_type="docx")
        if progress_cb:
            progress_cb(10, "读取DOCX...")
        doc = Document(docx_path)
        text_parts = []

        for para in doc.paragraphs:
            t = para.text.strip()
            if t:
                text_parts.append(t)

        if len("\n".join(text_parts).strip()) < 50:
            if progress_cb:
                progress_cb(40, "文字稀少，OCR图片...")
            for rel in doc.part.rels.values():
                if "image" in rel.reltype:
                    try:
                        img_bytes = rel.target_part.blob
                        ct = rel.target_part.content_type
                        ext = ct.split("/")[-1] if "/" in ct else "png"
                        text = _ocr.ocr_image_bytes(img_bytes, ext)
                        if text:
                            text_parts.append(text)
                            result.ocr_used = True
                    except Exception:
                        pass

        result.raw_text = "\n".join(text_parts)
        return result


class TextFileExtractor:
    def extract(self, path: str, progress_cb: Callable = None) -> ExtractResult:
        result = ExtractResult(file_type="txt")
        for enc in ['utf-8', 'gbk', 'gb2312', 'utf-16', 'latin-1']:
            try:
                with open(path, 'r', encoding=enc) as f:
                    result.raw_text = f.read()
                break
            except (UnicodeDecodeError, UnicodeError):
                continue
        return result


class ImageFileExtractor:
    def extract(self, path: str, progress_cb: Callable = None) -> ExtractResult:
        result = ExtractResult(file_type="image", ocr_used=True)
        if progress_cb:
            progress_cb(20, "OCR识别图片...")
        with open(path, 'rb') as f:
            img_bytes = f.read()
        ext = os.path.splitext(path)[1].lstrip('.').lower()
        result.raw_text = _ocr.ocr_image_bytes(img_bytes, ext)
        return result


# ============================================================
#  状态机题目格式化器（本地正则排版）
# ============================================================

class RegexQuestionFormatter:
    """状态机 + 上下文感知的题目解析器"""

    _RE_QNUM = re.compile(
        r'^[\s]*(?:'
        r'(\d{1,3})\s*[\.、．\)）]\s*(.+)'
        r'|[（\(]\s*(\d{1,3})\s*[）\)]\s*(.+)'
        r'|[【]\s*(\d{1,3})\s*[】]\s*(.+)'
        r'|第\s*(\d{1,3})\s*题[\.、：:\s]*(.+)'
        r'|第\s*([一二三四五六七八九十百]+)\s*题[\.、：:\s]*(.+)'
        r'|题目\s*(\d{1,3})[\.、：:\s]*(.+)'
        r')', re.DOTALL
    )

    _RE_OPTION = re.compile(
        r'^[\s]*([A-Ha-h])\s*[\.、．\)）：:]\s*(.+)'
    )

    _RE_ANSWER = re.compile(
        r'^[\s]*(?:答案|正确答案|标准答案|参考答案|【答案】|答)\s*[：:]\s*(.*)$'
    )

    _RE_ANALYSIS = re.compile(
        r'^[\s]*(?:解析|解答|说明|分析|详解|解题思路|考点|【解析】)\s*[：:]\s*(.*)$'
    )

    _RE_TYPE_SECTION = re.compile(
        r'^[\s]*[一二三四五六七八九十\d]+\s*[、\.．]\s*'
        r'(?:单选题|多选题|判断题|填空题|简答题|选择题|论述题|问答题|计算题)'
        r'[（\(]?.*[）\)]?\s*$'
    )

    _RE_NEW_Q_HINTS = [
        re.compile(r'^[\s]*(?:以下|下列|关于|对于|在|若|设|已知|某|试|请|简述|论述)'),
        re.compile(r'^.{10,}[？\?]\s*$'),
        re.compile(r'^.{6,}_{2,}'),
        re.compile(r'^.{8,}(?:是|为|等于|包括|属于)\s*[（\(]\s*[）\)]\s*'),
    ]

    _TYPE_KEYWORDS = {
        1: re.compile(r'(?:单选|单项选择)'),
        2: re.compile(r'(?:多选|多项选择|不定项)'),
        3: re.compile(r'(?:判断|是非|对错)'),
        4: re.compile(r'(?:填空)'),
        5: re.compile(r'(?:简答|论述|问答|计算|解答|编程|设计)'),
    }

    def format_questions(self, er, progress_cb=None) -> List[Question]:
        if not er.raw_text.strip():
            return []

        if progress_cb:
            progress_cb(75, "状态机解析题目中...")

        text = self._clean_ocr_text(er.raw_text)
        text = self._pre_split_lines(text)
        raw_questions = self._state_machine_parse(text)

        if progress_cb:
            progress_cb(85, f"解析到 {len(raw_questions)} 道题目，后处理中...")

        questions = self._convert_to_questions(raw_questions, er)
        questions = self._deduplicate(questions)

        if progress_cb:
            progress_cb(95, f"完成: {len(questions)} 道有效题目")

        log.info("状态机格式化完成: %d 题", len(questions))
        return questions

    def _clean_ocr_text(self, text: str) -> str:
        text = re.sub(r'[\u200b-\u200f\uFEFF\u2028\u2029\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
        text = re.sub(r'\n\s*[-—]\s*\d+\s*[-—]\s*\n', '\n', text)
        text = re.sub(r'\n\s*第?\s*\d+\s*页\s*\n', '\n', text)
        text = re.sub(r'\n\s*Page\s*\d+\s*\n', '\n', text, flags=re.IGNORECASE)
        text = re.sub(r'[*]{3,}', '', text)
        text = re.sub(r'[-=]{5,}', '', text)
        text = re.sub(r'[_]{5,}', '______', text)
        text = text.replace('\u3000', ' ').replace('\u00A0', ' ')
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def _pre_split_lines(self, text: str) -> str:
        text = re.sub(
            r'(?<=[^\n\r])(?=\s*[A-Ha-h]\s*[\.、．\)）：:]\s*)',
            r'\n',
            text
        )
        text = re.sub(
            r'(?<=[^\n\r])\s*(?=(?:答案|正确答案|参考答案|标准答案|【答案】)\s*[：:])',
            r'\n',
            text
        )
        text = re.sub(
            r'(?<=[^\n\r])\s*(?=(?:解析|解答|详解|分析|【解析】)\s*[：:])',
            r'\n',
            text
        )
        text = re.sub(
            r'(?<=[^\n\r])\s*(?=\d{1,3}\s*[\.、．\)）]\s*[^\d\s])',
            r'\n',
            text
        )
        return text

    def _state_machine_parse(self, text: str) -> List[Dict[str, Any]]:
        lines = text.split('\n')
        questions = []
        current = None
        state = 'IDLE'

        for line in lines:
            line_stripped = line.strip()
            if not line_stripped:
                continue

            if self._RE_TYPE_SECTION.match(line_stripped):
                continue

            ans_match = self._RE_ANSWER.match(line_stripped)
            if ans_match:
                if current:
                    current['answer'] = ans_match.group(1).strip()
                    state = 'ANSWER'
                elif questions:
                    if not questions[-1].get('answer'):
                        questions[-1]['answer'] = ans_match.group(1).strip()
                    state = 'ANSWER'
                continue

            ana_match = self._RE_ANALYSIS.match(line_stripped)
            if ana_match:
                if current:
                    current['analysis'] = ana_match.group(1).strip()
                    state = 'ANALYSIS'
                elif questions:
                    if not questions[-1].get('analysis'):
                        questions[-1]['analysis'] = ana_match.group(1).strip()
                    state = 'ANALYSIS'
                continue

            q_text = self._extract_question_text(line_stripped)
            is_new_q = False

            if q_text is not None:
                is_new_q = True
            elif state in ('ANSWER', 'ANALYSIS', 'IDLE'):
                if self._looks_like_new_question(line_stripped):
                    q_text = line_stripped
                    is_new_q = True
            elif state == 'OPTIONS' or state == 'STEM':
                if (current and current.get('options') and
                        not self._RE_OPTION.match(line_stripped) and
                        self._looks_like_new_question(line_stripped)):
                    q_text = line_stripped
                    is_new_q = True

            if is_new_q:
                if current and current.get('stem', '').strip():
                    questions.append(current)
                current = {
                    'stem': q_text if q_text else line_stripped,
                    'options': {},
                    'answer': '',
                    'analysis': ''
                }
                state = 'STEM'
                continue

            opt_match = self._RE_OPTION.match(line_stripped)
            if opt_match and current:
                letter = opt_match.group(1).upper()
                content = opt_match.group(2).strip()

                if self._should_accept_option(letter, current['options']):
                    remaining = content
                    current_letter = letter

                    while remaining:
                        next_opt = re.search(
                            r'(?:^|(?<=\s))([A-Ha-h])\s*[\.、．\)）：:]\s*',
                            remaining[1:]
                        )

                        if next_opt:
                            next_letter = next_opt.group(1).upper()
                            split_pos = next_opt.start() + 1

                            if self._should_accept_option(next_letter, current['options']):
                                opt_content = remaining[:split_pos].strip()
                                if opt_content:
                                    current['options'][current_letter] = opt_content
                                elif current_letter not in current['options']:
                                    current['options'][current_letter] = ""

                                after_marker = remaining[split_pos:]
                                marker_match = re.match(
                                    r'\s*[A-Ha-h]\s*[\.、．\)）：:]\s*',
                                    after_marker
                                )
                                if marker_match:
                                    remaining = after_marker[marker_match.end():]
                                else:
                                    remaining = after_marker
                                current_letter = next_letter
                            else:
                                break
                        else:
                            break

                    current['options'][current_letter] = remaining.strip() if remaining.strip() else ""
                    state = 'OPTIONS'
                    continue

            if current:
                if state == 'ANALYSIS':
                    current['analysis'] += ' ' + line_stripped
                elif state == 'ANSWER':
                    current['answer'] += ' ' + line_stripped
                elif state == 'OPTIONS' and current['options']:
                    last_key = list(current['options'].keys())[-1]
                    current['options'][last_key] += ' ' + line_stripped
                elif state == 'STEM':
                    current['stem'] += ' ' + line_stripped
            else:
                current = {
                    'stem': line_stripped,
                    'options': {},
                    'answer': '',
                    'analysis': ''
                }
                state = 'STEM'

        if current and current.get('stem', '').strip():
            questions.append(current)

        return questions

    def _extract_question_text(self, line: str) -> Optional[str]:
        m = self._RE_QNUM.match(line)
        if not m:
            return None
        groups = m.groups()
        for i in range(0, len(groups), 2):
            if groups[i] is not None and i + 1 < len(groups):
                return groups[i + 1].strip()
        return line.strip()

    def _should_accept_option(self, letter: str, current_options: dict) -> bool:
        expected_order = 'ABCDEFGH'
        next_idx = len(current_options)
        if next_idx >= len(expected_order):
            return False
        return letter == expected_order[next_idx]

    def _looks_like_new_question(self, line: str) -> bool:
        if len(line.strip()) < 6:
            return False
        if any(p.search(line) for p in self._RE_NEW_Q_HINTS):
            return True
        if len(line) > 15 and ('？' in line or '?' in line):
            return True
        if re.search(r'(?:是|为|属于|包括|正确的是|错误的是)\s*[（\(]?\s*[）\)]?', line):
            return True
        return False

    def _infer_type(self, q: Dict) -> int:
        text = q.get('stem', '')
        options = q.get('options', {})
        answer = q.get('answer', '')
        combined = text + ' ' + answer

        for qtype, kw in self._TYPE_KEYWORDS.items():
            if kw.search(combined):
                return qtype

        if options:
            opt_values = list(options.values())
            if len(opt_values) == 2:
                combined_opts = ' '.join(opt_values).lower()
                tf_pairs = [('正确', '错误'), ('对', '错'), ('是', '否'),
                            ('true', 'false'), ('√', '×')]
                for t, f in tf_pairs:
                    if t in combined_opts and f in combined_opts:
                        return 3

            if isinstance(answer, str):
                letters = re.findall(r'[A-Ha-h]', answer)
                if len(letters) > 1:
                    return 2
            return 1

        if any(m in text for m in ['______', '____', '（ ）', '( )', '___', '（）']):
            return 4

        essay_kw = ['简述', '论述', '说明', '分析', '为什么', '如何', '怎样',
                    '试', '请', '画出', '计算', '证明', '推导', '设计', '举例']
        if any(kw in text for kw in essay_kw):
            return 5

        if ('？' in text or '?' in text) and len(text) > 30:
            return 5

        return 1

    def _normalize_answer(self, answer: str, q_type: int, options: dict):
        if not answer or not answer.strip():
            return "无"

        answer = answer.strip()

        if q_type == 1:
            m = re.match(r'^([A-Ha-h])', answer)
            if m:
                return m.group(1).upper()
            return answer

        elif q_type == 2:
            letters = re.findall(r'[A-Ha-h]', answer)
            if letters:
                return ''.join(ch.upper() for ch in sorted(set(letters)))
            return answer

        elif q_type == 3:
            positive = ['正确', '对', '是', 'true', '√', 'right', 'yes', 'T', '✓']
            if any(p.lower() in answer.lower() for p in positive):
                return "正确"
            negative = ['错误', '错', '否', 'false', '×', 'wrong', 'no', 'F', '✗']
            if any(p.lower() in answer.lower() for p in negative):
                return "错误"
            return answer

        return answer if answer else "无"

    def _convert_to_questions(self, raw_list: List[Dict], er) -> List[Question]:
        img_map = {img.get("filename", ""): img.get("path", "")
                   for img in er.images} if er.images else {}

        questions = []
        for qd in raw_list:
            text = _strip_html(qd.get('stem', '').strip())
            if len(text) < 5:
                continue

            opt_dict = qd.get('options', {})
            options_list = [opt_dict[k] for k in sorted(opt_dict.keys())]

            q_type = self._infer_type(qd)
            answer = self._normalize_answer(qd.get('answer', ''), q_type, opt_dict)
            explanation = qd.get('analysis', '').strip()

            if not answer or answer.strip() == '':
                answer = "无"
            if not explanation or explanation.strip() == '':
                explanation = "无"

            q_images = []
            for fn, fp in img_map.items():
                if f"[图片: {fn}]" in text:
                    q_images.append(fp)

            questions.append(Question(
                id=str(uuid.uuid4()),
                question_type=q_type,
                question_text=text,
                options=options_list,
                correct_answer=answer,
                explanation=explanation,
                images=q_images,
            ))

        return questions

    def _deduplicate(self, questions: List[Question]) -> List[Question]:
        unique = []
        seen = []
        for q in questions:
            q_lower = q.question_text.lower().strip()
            is_dup = False
            for s in seen:
                if len(q_lower) > 10 and q_lower[:30] == s[:30]:
                    is_dup = True
                    break
            if not is_dup:
                unique.append(q)
                seen.append(q_lower)
        return unique


# ============================================================
#  导入服务
# ============================================================

# ============================================================
#  导入服务（v5.1 - 多模态批量识别排版 + 跨页合并）
# ============================================================

class ImportService:
    PAGES_PER_BATCH = 4          # 每批发送给多模态模型的页数
    PAGE_OVERLAP = 1             # 相邻批次重叠页数（解决跨页题目）
    TEXT_LAYER_MIN_CHARS = 100   # 每页平均字符数，超过则视为有有效文本层
    PDF_RENDER_SCALE = 2.0       # 渲染倍率
    TEXT_CHUNK_SIZE = 16000      # 文本分块大小
    TEXT_CHUNK_OVERLAP = 1000    # 文本分块重叠

    def __init__(self):
        from config import get_base_dir
        self.images_dir = os.path.join(get_base_dir(), "data", "extracted_images")
        os.makedirs(self.images_dir, exist_ok=True)

        self.pdf_extractor = SmartPDFExtractor(self.images_dir)
        self.docx_extractor = SmartDocxExtractor(self.images_dir)
        self.txt_extractor = TextFileExtractor()
        self.image_extractor = ImageFileExtractor()
        self.formatter = RegexQuestionFormatter()

    # ── 配置就绪检测 ──
    def _ai_ready(self) -> bool:
        from config import MULTIMODAL_AI_CONFIG
        return (_is_valid_url(MULTIMODAL_AI_CONFIG.BASE_URL) and
                bool(MULTIMODAL_AI_CONFIG.API_KEY) and
                bool(MULTIMODAL_AI_CONFIG.MODEL))

    # ── 主入口 ──
    def import_file(self, file_path: str,
                    progress_cb: Callable = None,
                    format_method: str = 'ai') -> List[Question]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        ext = os.path.splitext(file_path)[1].lower()
        log.info("开始导入: %s (type=%s)", os.path.basename(file_path), ext)
        self._diagnose()

        if progress_cb:
            progress_cb(5, f"准备: {os.path.basename(file_path)}")

        if ext == '.pdf':
            questions = self._import_pdf(file_path, progress_cb)
        elif ext in ('.png', '.jpg', '.jpeg', '.bmp', '.tiff'):
            questions = self._import_image(file_path, progress_cb)
        elif ext == '.docx':
            er = self.docx_extractor.extract(file_path, progress_cb)
            questions = self._format_text(er, progress_cb)
        elif ext == '.txt':
            er = self.txt_extractor.extract(file_path, progress_cb)
            questions = self._format_text(er, progress_cb)
        else:
            raise ValueError(f"不支持: {ext}")

        if progress_cb:
            progress_cb(100, f"完成！{len(questions)} 道题目")
        log.info("导入完成: %d题", len(questions))
        return questions

    # ── PDF：有文本层走文本，扫描件走多模态图片 ──
    def _import_pdf(self, path: str, progress_cb: Callable = None) -> List[Question]:
        try:
            import fitz
        except ImportError:
            raise ImportError("需要安装PyMuPDF: pip install PyMuPDF")

        doc = fitz.open(path)
        total = doc.page_count
        if total == 0:
            doc.close()
            return []

        text_chars = 0
        for i in range(total):
            text_chars += len(doc.load_page(i).get_text("text").strip())
        has_text_layer = (text_chars / total) >= self.TEXT_LAYER_MIN_CHARS

        if has_text_layer:
            log.info("PDF含文本层（平均%d字符/页），直接抽取文本排版", text_chars // total)
            parts = [doc.load_page(i).get_text("text") for i in range(total)]
            doc.close()
            er = ExtractResult(file_type="pdf", raw_text="\n".join(parts))
            return self._format_text(er, progress_cb)

        # 扫描件 → 必须用多模态
        if not self._ai_ready():
            doc.close()
            log.warning("扫描PDF需要多模态模型，但未配置")
            if progress_cb:
                progress_cb(100, "未配置多模态模型，无法识别扫描件")
            return []

        if progress_cb:
            progress_cb(15, f"渲染 {total} 页图片...")
        images_b64 = []
        for i in range(total):
            page = doc.load_page(i)
            pix = page.get_pixmap(
                matrix=fitz.Matrix(self.PDF_RENDER_SCALE, self.PDF_RENDER_SCALE),
                alpha=False
            )
            images_b64.append(base64.b64encode(pix.tobytes("png")).decode('utf-8'))
        doc.close()
        return self._extract_from_images(images_b64, progress_cb)

    # ── 单张图片 ──
    def _import_image(self, path: str, progress_cb: Callable = None) -> List[Question]:
        if not self._ai_ready():
            log.warning("图片识别需要多模态模型，但未配置")
            if progress_cb:
                progress_cb(100, "未配置多模态模型，无法识别图片")
            return []
        if progress_cb:
            progress_cb(40, "AI识别+排版图片...")
        with open(path, 'rb') as f:
            img_bytes = f.read()
        b64 = base64.b64encode(img_bytes).decode('utf-8')
        ext = os.path.splitext(path)[1].lstrip('.').lower()
        mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
                "bmp": "image/bmp"}.get(ext, "image/png")
        from ai_api import ai_assistant
        data = ai_assistant.extract_questions_from_images([b64], mime=mime)
        return self._dedup_questions(self._dicts_to_questions(data))

    # ── 多模态批量识别（重叠分批 + 去重）──
    def _extract_from_images(self, images_b64: List[str], progress_cb: Callable = None) -> List[Question]:
        from ai_api import ai_assistant
        n = len(images_b64)
        step = max(1, self.PAGES_PER_BATCH - self.PAGE_OVERLAP)
        all_data = []

        start = 0
        batch_idx = 0
        total_batches = (n + step - 1) // step
        while start < n:
            end = min(start + self.PAGES_PER_BATCH, n)
            batch = images_b64[start:end]
            if progress_cb:
                pct = 20 + int((batch_idx / max(total_batches, 1)) * 70)
                progress_cb(pct, f"AI识别+排版 第 {start + 1}-{end} 页...")
            try:
                data = ai_assistant.extract_questions_from_images(batch)
                all_data.extend(data)
            except Exception as e:
                log.error("第%d-%d页识别失败: %s", start + 1, end, e)
            batch_idx += 1
            if end >= n:
                break
            start += step

        questions = self._dicts_to_questions(all_data)
        questions = self._dedup_questions(questions)
        log.info("多模态批量识别完成: %d题", len(questions))
        return questions

    # ── 文本排版（AI优先，失败回退正则）──
    def _format_text(self, er, progress_cb: Callable = None) -> List[Question]:
        if not er or not er.raw_text.strip():
            log.warning("未提取到文字")
            return []

        if self._ai_ready():
            if progress_cb:
                progress_cb(75, "AI排版中...")
            from ai_api import ai_assistant
            chunks = self._chunk_text(er.raw_text, self.TEXT_CHUNK_SIZE, self.TEXT_CHUNK_OVERLAP)
            all_data = []
            for ci, ch in enumerate(chunks):
                if progress_cb and len(chunks) > 1:
                    progress_cb(75 + int(ci / len(chunks) * 15), f"AI排版 {ci + 1}/{len(chunks)}...")
                try:
                    all_data.extend(ai_assistant.extract_questions_from_text(ch))
                except Exception as e:
                    log.error("文本块%d排版失败: %s", ci + 1, e)
            questions = self._dedup_questions(self._dicts_to_questions(all_data, er))
            if questions:
                return questions
            log.warning("AI排版无结果，回退到正则排版")

        return self.formatter.format_questions(er, progress_cb)

    # ── 工具：dict → Question ──
    def _dicts_to_questions(self, qlist: List[Dict], er=None) -> List[Question]:
        img_map = {}
        if er and getattr(er, "images", None):
            img_map = {img.get("filename", ""): img.get("path", "") for img in er.images}

        result = []
        for qd in qlist:
            if not isinstance(qd, dict):
                continue
            text = _strip_html(str(qd.get('question_text', '') or '').strip())
            if len(text) < 5:
                continue
            try:
                q_type = int(qd.get('question_type', 1) or 1)
            except (ValueError, TypeError):
                q_type = 1
            if q_type not in (1, 2, 3, 4, 5):
                q_type = 1
            answer = str(qd.get('correct_answer', '') or '').strip() or "无"
            explanation = str(qd.get('explanation', '') or '').strip() or "无"
            options = qd.get('options', []) or []
            q_images = [fp for fn, fp in img_map.items() if fn and f"[图片: {fn}]" in text]

            result.append(Question(
                id=str(uuid.uuid4()),
                question_type=q_type,
                question_text=text,
                options=options,
                correct_answer=answer,
                explanation=explanation,
                images=q_images,
            ))
        return result

    # ── 工具：跨批次去重（相似度匹配 + 保留更完整版本）──
    def _dedup_questions(self, questions: List[Question]) -> List[Question]:
        def norm(s: str) -> str:
            # 去除所有空白与常见标点，仅保留实义字符用于比对
            return re.sub(r'[\s，。、；：:,.;？?！!（）()【】\[\]"\'’”“]+', '', (s or '').lower())

        def completeness(q: Question) -> int:
            # 选项越多、文本越长视为越完整
            opts = len(q.options) if isinstance(q.options, (list, tuple)) else 0
            ans = 0 if (not q.correct_answer or q.correct_answer == "无") else 1
            return opts * 1000 + ans * 500 + len(q.question_text or '')

        kept: List[Question] = []
        kept_keys: List[str] = []

        for q in questions:
            key = norm(q.question_text)
            if not key:
                continue

            dup_idx = -1
            for i, ek in enumerate(kept_keys):
                if not ek:
                    continue
                # 完全包含（跨页拆分：一段是另一段的子串）或高相似度
                shorter, longer = (key, ek) if len(key) <= len(ek) else (ek, key)
                if len(shorter) >= 8 and shorter in longer:
                    dup_idx = i
                    break
                ratio = difflib.SequenceMatcher(None, key, ek).ratio()
                if ratio >= 0.85:
                    dup_idx = i
                    break

            if dup_idx == -1:
                kept.append(q)
                kept_keys.append(key)
            else:
                # 命中重复：保留更完整的一份
                if completeness(q) > completeness(kept[dup_idx]):
                    kept[dup_idx] = q
                    kept_keys[dup_idx] = key

        return kept

    # ── 工具：文本分块（带重叠）──
    def _chunk_text(self, text: str, size: int, overlap: int) -> List[str]:
        if len(text) <= size:
            return [text]
        chunks = []
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            chunks.append(text[start:end])
            if end >= len(text):
                break
            start = end - overlap
        return chunks

    def _diagnose(self):
        from config import MULTIMODAL_AI_CONFIG, SEARCH_AI_CONFIG
        log.info("=" * 50)
        ok = (_is_valid_url(MULTIMODAL_AI_CONFIG.BASE_URL) and
              MULTIMODAL_AI_CONFIG.API_KEY and MULTIMODAL_AI_CONFIG.MODEL)
        log.info("  %s 多模态模型(识别+排版): %s (model=%s)",
                 "✅" if ok else "❌",
                 MULTIMODAL_AI_CONFIG.BASE_URL, MULTIMODAL_AI_CONFIG.MODEL)
        ok2 = (_is_valid_url(SEARCH_AI_CONFIG.BASE_URL) and
               SEARCH_AI_CONFIG.API_KEY and SEARCH_AI_CONFIG.MODEL)
        log.info("  %s 搜题模型: %s (model=%s)",
                 "✅" if ok2 else "❌",
                 SEARCH_AI_CONFIG.BASE_URL, SEARCH_AI_CONFIG.MODEL)
        log.info("=" * 50)


import_service = ImportService()