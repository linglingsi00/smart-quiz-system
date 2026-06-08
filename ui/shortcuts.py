# ui/shortcuts.py - 键盘快捷键
from PyQt5.QtWidgets import QShortcut
from PyQt5.QtGui import QKeySequence
from infra.logger import get_logger

log = get_logger("shortcuts")


def install_quiz_shortcuts(window, card):
    """
    安装答题快捷键
    1/2/3/4 → 选择ABCD
    Enter→ 提交答案
    ←/→→ 上一题/下一题
    F→ 收藏/取消收藏
    """

    def select_option(idx):
        """选择第idx个选项"""
        if not card.current_question:
            return
        from config import QuestionType
        qt = card.current_question.question_type

        if qt == QuestionType.SINGLE_CHOICE.value:
            if hasattr(card, 'radio_buttons') and idx < len(card.radio_buttons):
                card.radio_buttons[idx].setChecked(True)
        elif qt == QuestionType.MULTIPLE_CHOICE.value:
            if hasattr(card, 'check_boxes') and idx < len(card.check_boxes):
                cb = card.check_boxes[idx]
                cb.setChecked(not cb.isChecked())
        elif qt == QuestionType.TRUE_FALSE.value:
            if idx == 0 and hasattr(card, 'true_radio'):
                card.true_radio.setChecked(True)
            elif idx == 1 and hasattr(card, 'false_radio'):
                card.false_radio.setChecked(True)

    # 数字键选选项
    for key_str, idx in [('1', 0), ('2', 1), ('3', 2), ('4', 3)]:
        QShortcut(QKeySequence(key_str), window,
                  activated=lambda i=idx: select_option(i))

    # Enter提交
    QShortcut(QKeySequence("Return"), window,
              activated=card.submit_answer)

    # 左右箭头切题
    QShortcut(QKeySequence("Right"), window,
              activated=window.on_next_question)
    QShortcut(QKeySequence("Left"), window,
              activated=window.on_prev_question)

    # F收藏
    def toggle_fav():
        if card.current_question:
            card.favorite_toggled.emit(card.current_question.id)

    QShortcut(QKeySequence("F"), window, activated=toggle_fav)

    log.info("快捷键已安装:1234=选项, Enter=提交, ←→=切题, F=收藏")