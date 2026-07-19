# ui/question_helpers.py - 多题型 UI 渲染与答案读写
import os
from typing import Any, Dict, List, Optional, Callable
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QRadioButton, QCheckBox,
    QButtonGroup, QLineEdit, QTextEdit, QComboBox, QPushButton, QFrame,
    QListWidget, QListWidgetItem, QSizePolicy, QScrollArea,
)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QCursor
from question_types import QuestionType, is_subjective
from ui.theme import Colors, Typography, Spacing, Radius, Theme

class _ClickableOptionFrame(QFrame):
    """整卡片可点击：点框内任意空白处即选中对应选项，无需精确点圆圈"""
    def __init__(self, target_widget):
        super().__init__()
        self._target = target_widget

    def mousePressEvent(self, event):
        w = self._target
        try:
            if event.button() == Qt.LeftButton and w is not None and w.isEnabled():
                if isinstance(w, QRadioButton):
                    w.setChecked(True)
                elif isinstance(w, QCheckBox):
                    w.setChecked(not w.isChecked())
        except RuntimeError:
            pass
        super().mousePressEvent(event)

class QuestionUIState:
    """保存题目 UI 控件引用，供 get/restore 使用"""

    def __init__(self):
        self.radio_group: Optional[QButtonGroup] = None
        self.checkbox_group: Optional[QButtonGroup] = None
        self.radio_buttons: List[QRadioButton] = []
        self.check_boxes: List[QCheckBox] = []
        self.blank_radio_groups: List[QButtonGroup] = []
        self.blank_combos: List[QComboBox] = []
        self.blank_inputs: List[QLineEdit] = []
        self.match_combos: List[QComboBox] = []
        self.true_radio: Optional[QRadioButton] = None
        self.false_radio: Optional[QRadioButton] = None
        self.correction_input: Optional[QLineEdit] = None
        self.fill_input: Optional[QLineEdit] = None
        self.essay_input: Optional[QTextEdit] = None
        self.order_list: Optional[QListWidget] = None
        self.order_items: List[str] = []


def _opt_inner_style() -> str:
    return Theme.option_inner()


def _opt_frame_style(selected: bool) -> str:
    return Theme.option_frame(selected)


def add_option_frame(
    layout, widget, images, add_image_widget: Callable,
    style_fn: Callable = _opt_frame_style,
) -> QFrame:
    frame = _ClickableOptionFrame(widget)
    frame.setObjectName("optFrame")
    frame.setCursor(QCursor(Qt.PointingHandCursor))
    frame.setStyleSheet(style_fn(False))
    frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
    v = QVBoxLayout(frame)
    v.setContentsMargins(12, 8, 12, 10)
    v.setSpacing(8)
    v.addWidget(widget)
    valid = [p for p in (images or []) if p and os.path.exists(p)]
    if valid:
        img_row = QWidget()
        img_row.setStyleSheet("background: transparent; border: none;")
        hl = QHBoxLayout(img_row)
        hl.setContentsMargins(28, 0, 0, 0)
        hl.setSpacing(10)
        for p in valid:
            hl.addWidget(add_image_widget(p))
        hl.addStretch()
        v.addWidget(img_row)
    widget.toggled.connect(lambda checked, f=frame: f.setStyleSheet(style_fn(checked)))
    layout.addWidget(frame)
    return frame


def _add_section_label(layout, text: str):
    lbl = QLabel(text)
    lbl.setStyleSheet(Theme.section_label())
    layout.addWidget(lbl)


def render_question_ui(
    question,
    options_layout,
    answer_layout,
    add_image_widget: Callable,
) -> QuestionUIState:
    """根据题型渲染选项/作答区域，返回控件状态"""
    state = QuestionUIState()
    qt = question.question_type
    opt_imgs = getattr(question, 'option_images', None) or []

    if qt in (QuestionType.SINGLE_CHOICE.value, QuestionType.COMBO_CHOICE.value):
        if question.statements:
            _add_section_label(options_layout, "论断")
            for i, st in enumerate(question.statements):
                lbl = QLabel(f"  {i + 1}. {st}")
                lbl.setWordWrap(True)
                lbl.setStyleSheet(f"font-size:{Typography.BODY}px; color:{Colors.TEXT_SECONDARY}; padding:4px 0;")
                options_layout.addWidget(lbl)
            _add_section_label(options_layout, "请选择正确组合")
        _build_single_choice(question.options, opt_imgs, options_layout, state, add_image_widget)

    elif qt in (QuestionType.MULTIPLE_CHOICE.value, QuestionType.INDEFINITE_CHOICE.value):
        _add_section_label(options_layout, "多选题" if qt == QuestionType.MULTIPLE_CHOICE.value else "不定项选择题")
        _build_multiple_choice(question.options, opt_imgs, options_layout, state, add_image_widget)

    elif qt == QuestionType.TRUE_FALSE.value:
        _build_true_false(options_layout, state, add_image_widget)

    elif qt == QuestionType.TRUE_FALSE_CORRECTION.value:
        _build_true_false_correction(answer_layout, state)

    elif qt == QuestionType.FILL_BLANK.value:
        state.fill_input = QLineEdit()
        state.fill_input.setPlaceholderText("在此输入答案...")
        state.fill_input.setMinimumHeight(36)
        answer_layout.addWidget(state.fill_input)

    elif qt == QuestionType.MULTI_FILL_BLANK.value:
        count = question.blank_count()
        answers_hint = question.blank_answers or question.correct_answer
        if isinstance(answers_hint, list):
            count = max(count, len(answers_hint))
        for i in range(count):
            row = QHBoxLayout()
            lbl = QLabel(f"第{i + 1}空：")
            lbl.setFixedWidth(60)
            inp = QLineEdit()
            inp.setPlaceholderText(f"填写第{i + 1}空答案")
            inp.setMinimumHeight(32)
            row_w = QWidget()
            row_w.setLayout(row)
            row.addWidget(lbl)
            row.addWidget(inp, 1)
            answer_layout.addWidget(row_w)
            state.blank_inputs.append(inp)

    elif qt == QuestionType.CALCULATION_FILL.value:
        state.fill_input = QLineEdit()
        unit = getattr(question, 'unit', '') or ''
        tol = getattr(question, 'tolerance', 0) or 0
        hint = "输入计算结果"
        if unit:
            hint += f"（单位：{unit}）"
        if tol:
            hint += f"，允许误差 ±{tol}"
        state.fill_input.setPlaceholderText(hint)
        state.fill_input.setMinimumHeight(36)
        answer_layout.addWidget(state.fill_input)

    elif qt == QuestionType.MULTI_BLANK_CHOICE.value:
        blanks = question.blank_options or []
        if not blanks and question.options:
            blanks = [question.options]
        for i, opts in enumerate(blanks):
            _add_section_label(options_layout, f"第{i + 1}空")
            grp = QButtonGroup()
            grp.setExclusive(True)
            state.blank_radio_groups.append(grp)
            for j, opt in enumerate(opts):
                r = QRadioButton(f"  {chr(65 + j)}.  {opt}")
                r.setStyleSheet(_opt_inner_style())
                grp.addButton(r, j)
                add_option_frame(options_layout, r, [], add_image_widget)

    elif qt == QuestionType.MATCHING.value:
        pool = question.options or []
        if pool:
            _add_section_label(options_layout, "共用选项")
            pool_lbl = QLabel("  ".join(f"{chr(65 + i)}.{o}" for i, o in enumerate(pool)))
            pool_lbl.setWordWrap(True)
            pool_lbl.setStyleSheet(
                f"font-size:{Typography.BODY}px; background:{Colors.APP_BG}; "
                f"padding:{Spacing.SM}px; border-radius:{Radius.MD}px; color:{Colors.TEXT_SECONDARY};"
            )
            options_layout.addWidget(pool_lbl)
        subs = question.sub_questions or []
        for i, sq in enumerate(subs):
            stem = sq.get("stem", sq.get("question_text", f"小题{i + 1}"))
            row = QHBoxLayout()
            lbl = QLabel(f"({i + 1}) {stem}")
            lbl.setWordWrap(True)
            lbl.setMinimumWidth(200)
            combo = QComboBox()
            combo.addItem("— 请选择 —", -1)
            for j, opt in enumerate(pool):
                combo.addItem(f"{chr(65 + j)}. {opt}", j)
            row_w = QWidget()
            row_w.setLayout(row)
            row.addWidget(lbl, 2)
            row.addWidget(combo, 1)
            answer_layout.addWidget(row_w)
            state.match_combos.append(combo)

    elif qt == QuestionType.WORD_BANK_FILL.value:
        bank = question.word_bank or question.options or []
        if bank:
            _add_section_label(answer_layout, "词库" + ("（可重复使用）" if question.word_bank_reusable else "（不可重复）"))
            bank_lbl = QLabel("  |  ".join(bank))
            bank_lbl.setWordWrap(True)
            bank_lbl.setStyleSheet(
                f"font-size:{Typography.BODY}px; background:{Colors.SUCCESS_LIGHT}; "
                f"padding:{Spacing.SM}px; border-radius:{Radius.MD}px; color:{Colors.TEXT_SECONDARY};"
            )
            answer_layout.addWidget(bank_lbl)
        count = question.blank_count()
        for i in range(count):
            row = QHBoxLayout()
            lbl = QLabel(f"第{i + 1}空：")
            combo = QComboBox()
            combo.addItem("— 请选择 —", "")
            for w in bank:
                combo.addItem(w, w)
            row_w = QWidget()
            row_w.setLayout(row)
            row.addWidget(lbl)
            row.addWidget(combo, 1)
            answer_layout.addWidget(row_w)
            state.blank_combos.append(combo)

    elif qt == QuestionType.ORDERING.value:
        items = question.options or []
        state.order_items = list(items)
        _add_section_label(answer_layout, "拖动或使用按钮调整顺序")
        state.order_list = QListWidget()
        state.order_list.setDragDropMode(QListWidget.InternalMove)
        state.order_list.setDefaultDropAction(Qt.MoveAction)
        state.order_list.setMinimumHeight(min(50 * len(items), 250))
        for item in items:
            state.order_list.addItem(QListWidgetItem(item))
        answer_layout.addWidget(state.order_list)
        btn_row = QHBoxLayout()
        up_btn = QPushButton("↑ 上移")
        down_btn = QPushButton("↓ 下移")
        up_btn.clicked.connect(lambda: _move_order_item(state.order_list, -1))
        down_btn.clicked.connect(lambda: _move_order_item(state.order_list, 1))
        btn_w = QWidget()
        btn_w.setLayout(btn_row)
        btn_row.addWidget(up_btn)
        btn_row.addWidget(down_btn)
        btn_row.addStretch()
        answer_layout.addWidget(btn_w)

    elif is_subjective(qt) or qt == QuestionType.ESSAY.value:
        ref = getattr(question, 'reference_answer', '') or ''
        criteria = getattr(question, 'score_criteria', '') or ''
        if ref or criteria:
            hint_parts = []
            if ref:
                hint_parts.append("请对照参考答案自评")
            state.essay_input = QTextEdit()
            state.essay_input.setMaximumHeight(180)
            state.essay_input.setPlaceholderText("在此输入你的作答...")
            answer_layout.addWidget(state.essay_input)
        else:
            state.essay_input = QTextEdit()
            state.essay_input.setMaximumHeight(180)
            state.essay_input.setPlaceholderText("在此输入你的作答（主观题需自行对照解析）...")
            answer_layout.addWidget(state.essay_input)

    return state


def _build_single_choice(options, opt_imgs, layout, state, add_image_widget):
    state.radio_group = QButtonGroup()
    state.radio_group.setExclusive(True)
    for i, opt in enumerate(options):
        r = QRadioButton(f"  {chr(65 + i)}.  {opt}")
        r.setStyleSheet(_opt_inner_style())
        state.radio_buttons.append(r)
        state.radio_group.addButton(r, i)
        imgs = opt_imgs[i] if i < len(opt_imgs) else []
        add_option_frame(layout, r, imgs, add_image_widget)


def _build_multiple_choice(options, opt_imgs, layout, state, add_image_widget):
    state.checkbox_group = QButtonGroup()
    state.checkbox_group.setExclusive(False)
    for i, opt in enumerate(options):
        c = QCheckBox(f"  {chr(65 + i)}.  {opt}")
        c.setStyleSheet(_opt_inner_style())
        state.check_boxes.append(c)
        state.checkbox_group.addButton(c, i)
        imgs = opt_imgs[i] if i < len(opt_imgs) else []
        add_option_frame(layout, c, imgs, add_image_widget)


def _build_true_false(layout, state, add_image_widget):
    state.radio_group = QButtonGroup()
    state.radio_group.setExclusive(True)
    state.true_radio = QRadioButton("  ✓  正确")
    state.false_radio = QRadioButton("  ✗  错误")
    state.true_radio.setStyleSheet(_opt_inner_style())
    state.false_radio.setStyleSheet(_opt_inner_style())
    state.radio_group.addButton(state.true_radio, 0)
    state.radio_group.addButton(state.false_radio, 1)
    state.radio_buttons = [state.true_radio, state.false_radio]
    add_option_frame(layout, state.true_radio, [], add_image_widget)
    add_option_frame(layout, state.false_radio, [], add_image_widget)


def _build_true_false_correction(layout, state):
    state.radio_group = QButtonGroup()
    state.radio_group.setExclusive(True)
    state.true_radio = QRadioButton("  ✓  正确")
    state.false_radio = QRadioButton("  ✗  错误（需改正）")
    state.true_radio.setStyleSheet(_opt_inner_style())
    state.false_radio.setStyleSheet(_opt_inner_style())
    state.radio_group.addButton(state.true_radio, 0)
    state.radio_group.addButton(state.false_radio, 1)
    row = QHBoxLayout()
    row.addWidget(state.true_radio)
    row.addWidget(state.false_radio)
    w = QWidget()
    w.setLayout(row)
    layout.addWidget(w)
    state.correction_input = QLineEdit()
    state.correction_input.setPlaceholderText("若判断为错误，请填写改正后的内容")
    state.correction_input.setMinimumHeight(36)
    layout.addWidget(state.correction_input)
    state.false_radio.toggled.connect(
        lambda checked: state.correction_input.setEnabled(checked)
    )
    state.correction_input.setEnabled(False)


def _move_order_item(lst: QListWidget, delta: int):
    row = lst.currentRow()
    if row < 0:
        return
    new_row = row + delta
    if new_row < 0 or new_row >= lst.count():
        return
    item = lst.takeItem(row)
    lst.insertItem(new_row, item)
    lst.setCurrentRow(new_row)


def get_user_answer(question, state: QuestionUIState) -> Any:
    qt = question.question_type

    if qt in (QuestionType.SINGLE_CHOICE.value, QuestionType.COMBO_CHOICE.value):
        for i, r in enumerate(state.radio_buttons):
            if r.isChecked():
                return i
        return None

    if qt in (QuestionType.MULTIPLE_CHOICE.value, QuestionType.INDEFINITE_CHOICE.value):
        sel = [i for i, c in enumerate(state.check_boxes) if c.isChecked()]
        return sel if sel else None

    if qt == QuestionType.TRUE_FALSE.value:
        if state.true_radio and state.true_radio.isChecked():
            return True
        if state.false_radio and state.false_radio.isChecked():
            return False
        return None

    if qt == QuestionType.TRUE_FALSE_CORRECTION.value:
        if state.true_radio and state.true_radio.isChecked():
            return {"judgment": True, "correction": ""}
        if state.false_radio and state.false_radio.isChecked():
            corr = state.correction_input.text().strip() if state.correction_input else ""
            return {"judgment": False, "correction": corr} if corr else None
        return None

    if qt in (QuestionType.FILL_BLANK.value, QuestionType.CALCULATION_FILL.value):
        if state.fill_input:
            return state.fill_input.text().strip() or None
        return None

    if qt == QuestionType.MULTI_FILL_BLANK.value:
        vals = [inp.text().strip() for inp in state.blank_inputs]
        return vals if any(vals) else None

    if qt == QuestionType.MULTI_BLANK_CHOICE.value:
        result = []
        for grp in state.blank_radio_groups:
            idx = grp.checkedId()
            result.append(idx if idx >= 0 else None)
        return result if any(v is not None for v in result) else None

    if qt == QuestionType.MATCHING.value:
        result = []
        for combo in state.match_combos:
            result.append(combo.currentData())
        return result if any(v is not None and v >= 0 for v in result) else None

    if qt == QuestionType.WORD_BANK_FILL.value:
        result = [c.currentData() or "" for c in state.blank_combos]
        return result if any(result) else None

    if qt == QuestionType.ORDERING.value:
        if state.order_list:
            order = []
            for i in range(state.order_list.count()):
                text = state.order_list.item(i).text()
                for j, orig in enumerate(state.order_items):
                    if orig == text:
                        order.append(j)
                        break
            return order if order else None
        return None

    if is_subjective(qt) or qt == QuestionType.ESSAY.value:
        if state.essay_input:
            return state.essay_input.toPlainText().strip() or None
        return None

    return None


def restore_user_answer(question, state: QuestionUIState, user_answer: Any):
    if user_answer is None:
        return
    qt = question.question_type

    if qt in (QuestionType.SINGLE_CHOICE.value, QuestionType.COMBO_CHOICE.value):
        idx = user_answer if isinstance(user_answer, int) else None
        if idx is not None and idx < len(state.radio_buttons):
            state.radio_buttons[idx].setChecked(True)

    elif qt in (QuestionType.MULTIPLE_CHOICE.value, QuestionType.INDEFINITE_CHOICE.value):
        if isinstance(user_answer, list):
            for idx in user_answer:
                if isinstance(idx, int) and idx < len(state.check_boxes):
                    state.check_boxes[idx].setChecked(True)

    elif qt == QuestionType.TRUE_FALSE.value:
        if user_answer is True or user_answer == "正确":
            state.true_radio and state.true_radio.setChecked(True)
        elif user_answer is False or user_answer == "错误":
            state.false_radio and state.false_radio.setChecked(True)

    elif qt == QuestionType.TRUE_FALSE_CORRECTION.value:
        if isinstance(user_answer, dict):
            if user_answer.get("judgment"):
                state.true_radio and state.true_radio.setChecked(True)
            else:
                state.false_radio and state.false_radio.setChecked(True)
                if state.correction_input:
                    state.correction_input.setText(str(user_answer.get("correction", "")))

    elif qt in (QuestionType.FILL_BLANK.value, QuestionType.CALCULATION_FILL.value):
        if state.fill_input:
            state.fill_input.setText(str(user_answer))

    elif qt == QuestionType.MULTI_FILL_BLANK.value:
        if isinstance(user_answer, list):
            for i, val in enumerate(user_answer):
                if i < len(state.blank_inputs):
                    state.blank_inputs[i].setText(str(val))

    elif qt == QuestionType.MULTI_BLANK_CHOICE.value:
        if isinstance(user_answer, list):
            for i, val in enumerate(user_answer):
                if i < len(state.blank_radio_groups) and val is not None:
                    btn = state.blank_radio_groups[i].button(val)
                    if btn:
                        btn.setChecked(True)

    elif qt == QuestionType.MATCHING.value:
        if isinstance(user_answer, list):
            for i, val in enumerate(user_answer):
                if i < len(state.match_combos) and val is not None and val >= 0:
                    state.match_combos[i].setCurrentIndex(val + 1)

    elif qt == QuestionType.WORD_BANK_FILL.value:
        if isinstance(user_answer, list):
            for i, val in enumerate(user_answer):
                if i < len(state.blank_combos):
                    idx = state.blank_combos[i].findData(val)
                    if idx >= 0:
                        state.blank_combos[i].setCurrentIndex(idx)

    elif qt == QuestionType.ORDERING.value:
        if isinstance(user_answer, list) and state.order_list:
            items = question.options or []
            state.order_list.clear()
            for idx in user_answer:
                if 0 <= idx < len(items):
                    state.order_list.addItem(QListWidgetItem(items[idx]))

    elif is_subjective(qt) or qt == QuestionType.ESSAY.value:
        if state.essay_input:
            state.essay_input.setText(str(user_answer))