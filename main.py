# main.py - 主程序入口（v4.0 全面重设计）
# 核心改动:
#   1. 全尺寸响应式布局（QSplitter + 弹性伸缩 + 最小尺寸约束 + 抽屉折叠）
#   2. 一键复制整题功能
#   3. 练习/考试数据完全隔离 + 考试记录系统
#   4. 界面细节优化（导航高亮、滚动条、题号颜色指示）
import sys
from PyQt5.QtWidgets import QApplication
from ui.agreement_dialog import AgreementDialog, AGREEMENT_VERSION
from infra.agreement import has_accepted, save_accepted


def ensure_agreement() -> bool:
    """返回 True 表示可继续启动；False 表示用户拒绝。"""
    if has_accepted(AGREEMENT_VERSION):
        return True
    dlg = AgreementDialog()
    if dlg.exec_() == AgreementDialog.Accepted:
        save_accepted(AGREEMENT_VERSION)
        return True
    return False


if __name__ == "__main__":
    app = QApplication(sys.argv)
    if not ensure_agreement():
        sys.exit(0)   # 用户不同意，直接退出
    # ... 正常创建并显示主窗口
import sys
import os
import time
import copy
from datetime import datetime
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QLabel, QPushButton, QComboBox,
                             QTextEdit, QListWidget, QListWidgetItem, QFrame,
                             QMessageBox, QFileDialog, QInputDialog,
                             QLineEdit, QRadioButton, QCheckBox, QGroupBox,
                             QGridLayout, QTabWidget, QScrollArea, QSizePolicy,
                             QAction, QDialog, QDialogButtonBox, QProgressDialog,
                             QSplitter, QFormLayout, QSpinBox, QDoubleSpinBox,
                             QStackedWidget, QButtonGroup, QProgressBar,
                             QToolButton, QToolBar, QShortcut, QGraphicsDropShadowEffect)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QSize, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import (QFont, QColor, QPalette, QIcon, QLinearGradient,
                          QPainter, QKeySequence, QClipboard, QCursor)

# 初始化插件系统
from plugins import bootstrap
bootstrap()

from ui.correction_dialog import QuestionCorrectionDialog
from data_manager import DataManager
from question_bank import QuestionBankManager
from quiz_engine import QuizEngine
from ai_api import ai_assistant
from services.import_service import import_service
from services.statistics_service import statistics_service
from utils import format_answer_for_display, get_color_indicator, parse_ai_search_result
from config import QuestionType, MULTIMODAL_AI_CONFIG, SEARCH_AI_CONFIG, save_ai_config, load_ai_config
from data_models import ExamRecord, ExamQuestionRecord
from infra.logger import get_logger
import uuid


log = get_logger("main")


# ============================================================
#  全局样式表 - 基于心理学配色设计 + 响应式优化
# ============================================================

GLOBAL_STYLE = """
QMainWindow {
    background-color: #F5F7FA;
}
QLabel {
    color: #37474F;
}
QPushButton {
    border: 1px solid #CFD8DC;
    border-radius: 6px;
    padding: 6px 14px;
    background-color: #FFFFFF;
    color: #37474F;
    font-size: 10pt;
    min-height: 28px;
}
QPushButton:hover {
    background-color: #E8EAF6;
    border-color: #3F51B5;
}
QPushButton:pressed {
    background-color: #C5CAE9;
}
QPushButton:disabled {
    background-color: #ECEFF1;
    color: #B0BEC5;
}
QComboBox {
    border: 1px solid #CFD8DC;
    border-radius: 6px;
    padding: 5px 10px;
    background-color: #FFFFFF;
    min-height: 24px;
}
QComboBox:hover {
    border-color: #3F51B5;
}
QLineEdit {
    border: 1px solid #CFD8DC;
    border-radius: 6px;
    padding: 6px 10px;
    background-color: #FFFFFF;
}
QLineEdit:focus {
    border-color: #3F51B5;
    border-width: 2px;
}
QTextEdit {
    border: 1px solid #CFD8DC;
    border-radius: 6px;
    padding: 6px;
    background-color: #FFFFFF;
}
QTextEdit:focus {
    border-color: #3F51B5;
}
QTabWidget::pane {
    border: 1px solid #CFD8DC;
    border-radius: 8px;
    background-color: #FFFFFF;
}
QTabBar::tab {
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    background-color: #ECEFF1;
    color: #546E7A;
}
QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #3F51B5;
    font-weight: bold;
    border: 2px solid #3F51B5;
    border-bottom: none;
}
QTabBar::tab:hover {
    background-color: #E8EAF6;
}
QScrollArea {
    border: none;
    background-color: transparent;
}
QListWidget {
    border: 1px solid #CFD8DC;
    border-radius: 6px;
    background-color: #FFFFFF;
    outline: none;
}
QListWidget::item {
    padding: 6px 8px;
    border-bottom: 1px solid #F5F5F5;
}
QListWidget::item:selected {
    background-color: #E8EAF6;
    color: #3F51B5;
}
QListWidget::item:hover {
    background-color: #F5F7FA;
}
QProgressBar {
    border: 1px solid #CFD8DC;
    border-radius: 6px;
    text-align: center;
    background-color: #ECEFF1;
    height: 20px;
}
QProgressBar::chunk {
    background-color: #3F51B5;
    border-radius: 5px;
}
QMenuBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #E0E0E0;
}
QMenuBar::item:selected {
    background-color: #E8EAF6;
}
QMenu {
    background-color: #FFFFFF;
    border: 1px solid #CFD8DC;
}
QMenu::item:selected {
    background-color: #E8EAF6;
}
QSplitter::handle {
    background-color: #E0E0E0;
    width: 3px;
}
QSplitter::handle:hover {
    background-color: #3F51B5;
}
"""


# ============================================================
#  通用样式辅助
# ============================================================
class Styles:
    """集中管理按钮样式"""
    PRIMARY = (
        "QPushButton { background-color: #3F51B5; color: white; border: none; "
        "font-weight: bold; border-radius: 6px; padding: 8px 18px; min-height: 32px; }"
        "QPushButton:hover { background-color: #3949AB; }"
        "QPushButton:pressed { background-color: #303F9F; }"
        "QPushButton:disabled { background-color: #9FA8DA; }"
    )
    SUCCESS = (
        "QPushButton { background-color: #43A047; color: white; border: none; "
        "font-weight: bold; border-radius: 6px; padding: 8px 18px; min-height: 32px; }"
        "QPushButton:hover { background-color: #388E3C; }"
        "QPushButton:pressed { background-color: #2E7D32; }"
    )
    WARNING = (
        "QPushButton { background-color: #FB8C00; color: white; border: none; "
        "font-weight: bold; border-radius: 6px; padding: 8px 18px; min-height: 32px; }"
        "QPushButton:hover { background-color: #F57C00; }"
    )
    DANGER = (
        "QPushButton { background-color: #E53935; color: white; border: none; "
        "font-weight: bold; border-radius: 6px; padding: 8px 18px; min-height: 32px; }"
        "QPushButton:hover { background-color: #D32F2F; }"
    )
    GHOST = (
        "QPushButton { background-color: transparent; color: #3F51B5; border: 1px solid #3F51B5; "
        "border-radius: 6px; padding: 6px 14px; min-height: 28px; }"
        "QPushButton:hover { background-color: #E8EAF6; }"
    )
    CARD = (
        "QFrame { background-color: #FFFFFF; border: 1px solid #E0E0E0; "
        "border-radius: 10px; }"
    )
    CARD_ELEVATED = (
        "QFrame { background-color: #FFFFFF; border: none; "
        "border-radius: 12px; }"
    )
    # 模式按钮选中态
    MODE_ACTIVE = (
        "QPushButton { border: 2px solid #3F51B5; background-color: #E8EAF6; "
        "font-weight: bold; border-radius: 6px; padding: 6px 14px; min-height: 28px; }"
    )


# ============================================================
#  复制成功浮动提示
# ============================================================
class CopyToast(QLabel):
    """复制成功后的轻量提示，1.5秒后自动消失"""

    def __init__(self, parent=None):
        super().__init__("✅ 复制成功", parent)
        self.setStyleSheet(
            "QLabel { background-color: #43A047; color: white; font-size: 10pt; "
            "font-weight: bold; padding: 6px 16px; border-radius: 14px; }"
        )
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(32)
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)

    def show_at(self, global_pos):
        """在指定全局坐标附近显示"""
        parent = self.parent()
        if parent:
            local = parent.mapFromGlobal(global_pos)
            self.move(max(0, local.x() - 40), max(0, local.y() - 40))
        self.adjustSize()
        self.show()
        self.raise_()
        self._timer.start(1500)


# ============================================================
#  题目卡片组件（含复制按钮、优化间距）
# ============================================================
class QuestionCard(QFrame):
    """题目卡片 - 支持复制整题、响应式间距"""
    answer_submitted = pyqtSignal(object)
    favorite_toggled = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_question = None
        self.radio_buttons = []
        self.check_boxes = []
        self.is_exam_mode = False
        self.is_favorite_mode = False  # ★ 新增
        self.show_fav_answers = False  # ★ 新增：收藏夹是否显示答案
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet(Styles.CARD_ELEVATED)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 12, 20, 12)
        layout.setSpacing(0)  # 手动控制所有间距

        # ── 标题行：题型 + 收藏 + 复制 ──
        title_layout = QHBoxLayout()
        title_layout.setSpacing(8)
        self.type_label = QLabel()
        self.type_label.setStyleSheet(
            "font-weight: bold; color: #3F51B5; font-size: 13pt; "
            "background: transparent; border: none;"
        )
        title_layout.addWidget(self.type_label)
        title_layout.addStretch()

        # 复制按钮
        self.copy_btn = QPushButton("📋")
        self.copy_btn.setFixedSize(100, 100)
        self.copy_btn.setToolTip("复制题目及所有选项")
        self.copy_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.copy_btn.setStyleSheet(
            "QPushButton { font-size: 16pt; border: none; background: transparent; min-height: 0; }"
            "QPushButton:hover { background-color: #E3F2FD; border-radius: 17px; }"
        )
        self.copy_btn.clicked.connect(self._copy_question)
        title_layout.addWidget(self.copy_btn)

        # 收藏按钮
        self.favorite_btn = QPushButton("☆")
        self.favorite_btn.setFixedSize(100, 100)
        self.favorite_btn.setToolTip("收藏/取消收藏")
        self.favorite_btn.setCursor(QCursor(Qt.PointingHandCursor))
        self.favorite_btn.setStyleSheet(
            "QPushButton { font-size: 18pt; border: none; background: transparent; min-height: 0; }"
            "QPushButton:hover { background-color: #FFF8E1; border-radius: 17px; }"
        )
        self.favorite_btn.clicked.connect(self._toggle_fav)
        title_layout.addWidget(self.favorite_btn)
        layout.addLayout(title_layout)

        # ── 间距：标题到"题目"标签 = 12px ──
        layout.addSpacing(12)

        # 题干标签
        stem_label = QLabel("题目")
        stem_label.setStyleSheet(
            "font-size: 9pt; color: #90A4AE; font-weight: bold; "
            "background: transparent; border: none;"
        )
        layout.addWidget(stem_label)

        # ── 间距："题目"标签到题干文字 = 8px ──
        layout.addSpacing(8)

        # 题干内容
        self.question_text = QTextEdit()
        self.question_text.setReadOnly(True)
        self.question_text.setMaximumHeight(130)
        self.question_text.setMinimumHeight(50)
        self.question_text.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.question_text.setStyleSheet(
            "QTextEdit { background-color: #FAFBFC; border: 1px solid #E8EAF6; "
            "border-radius: 8px; padding: 10px; font-size: 11pt; color: #37474F; }"
        )
        layout.addWidget(self.question_text)

        # ── 间距：题干到第一个选项 = 20px ──
        layout.addSpacing(20)

        # 选项区域（使用scroll确保大量选项可滚动）
        self.options_scroll = QScrollArea()
        self.options_scroll.setWidgetResizable(True)
        self.options_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.options_scroll.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
        )
        self.options_widget = QWidget()
        self.options_widget.setStyleSheet("background: transparent; border: none;")
        self.options_layout = QVBoxLayout(self.options_widget)
        self.options_layout.setContentsMargins(0, 0, 0, 0)
        self.options_layout.setSpacing(16)  # 选项之间统一间距16px
        self.options_scroll.setWidget(self.options_widget)
        layout.addWidget(self.options_scroll, 1)

        # 填空/简答区域
        self.answer_widget = QWidget()
        self.answer_widget.setStyleSheet("background: transparent; border: none;")
        self.answer_layout = QVBoxLayout(self.answer_widget)
        self.answer_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.answer_widget)

        # ── 间距：最后选项到按钮区域 = 20px ──
        layout.addSpacing(20)

        # ★ 收藏夹答案开关行（默认隐藏）
        self.fav_answer_bar = QFrame()
        self.fav_answer_bar.setStyleSheet(
            "QFrame { background-color: #FFF8E1; border: 1px solid #FFE082; "
            "border-radius: 8px; }"
        )
        fav_bar_layout = QHBoxLayout(self.fav_answer_bar)
        fav_bar_layout.setContentsMargins(12, 6, 12, 6)
        fav_bar_layout.setSpacing(10)

        fav_bar_icon = QLabel("⭐")
        fav_bar_icon.setStyleSheet("background: transparent; border: none; font-size: 13pt;")
        fav_bar_layout.addWidget(fav_bar_icon)

        fav_bar_tip = QLabel("收藏夹练习模式，答案默认隐藏")
        fav_bar_tip.setStyleSheet(
            "color: #795548; font-size: 9pt; background: transparent; border: none;"
        )
        fav_bar_layout.addWidget(fav_bar_tip)
        fav_bar_layout.addStretch()

        self.toggle_fav_answer_btn = QPushButton("👁 显示全部答案")
        self.toggle_fav_answer_btn.setCheckable(True)
        self.toggle_fav_answer_btn.setStyleSheet(
            "QPushButton { background-color: #FFA000; color: white; border: none; "
            "font-weight: bold; border-radius: 6px; padding: 4px 12px; min-height: 26px; }"
            "QPushButton:hover { background-color: #FF8F00; }"
            "QPushButton:checked { background-color: #43A047; }"
            "QPushButton:checked:hover { background-color: #388E3C; }"
        )
        self.toggle_fav_answer_btn.clicked.connect(self._on_toggle_fav_answer)
        fav_bar_layout.addWidget(self.toggle_fav_answer_btn)

        self.fav_answer_bar.setVisible(False)
        layout.addWidget(self.fav_answer_bar)

        # 确认作答按钮
        self.submit_btn = QPushButton("确认作答")
        self.submit_btn.setStyleSheet(Styles.PRIMARY)
        self.submit_btn.setMinimumHeight(44)
        self.submit_btn.setMaximumHeight(48)
        self.submit_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.submit_btn.clicked.connect(self._submit)
        layout.addWidget(self.submit_btn)

        # 间距
        layout.addSpacing(8)

        # 上一题 / 下一题 按钮行（与确认作答按钮左右对齐）
        nav_row = QHBoxLayout()
        nav_row.setSpacing(12)
        nav_row.setContentsMargins(0, 0, 0, 0)

        self.btn_prev_card = QPushButton("←  上一题")
        self.btn_prev_card.setStyleSheet(Styles.SUCCESS)
        self.btn_prev_card.setMinimumHeight(40)
        self.btn_prev_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        nav_row.addWidget(self.btn_prev_card)

        self.btn_next_card = QPushButton("下一题  →")
        self.btn_next_card.setStyleSheet(Styles.SUCCESS)
        self.btn_next_card.setMinimumHeight(40)
        self.btn_next_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        nav_row.addWidget(self.btn_next_card)

        layout.addLayout(nav_row)

        # ── 反馈区域 ──

        layout.addSpacing(8)
        self.feedback_frame = QFrame()
        self.feedback_frame.setStyleSheet(
            "QFrame { background-color: #FAFBFC; border: 1px solid #E0E0E0; "
            "border-radius: 8px; }"
        )
        self.feedback_layout = QVBoxLayout(self.feedback_frame)
        self.feedback_layout.setContentsMargins(12, 10, 12, 10)
        self.feedback_frame.setVisible(False)
        layout.addWidget(self.feedback_frame)

        # 复制成功浮动提示
        self.copy_toast = CopyToast(self)

    def set_question(self, question, exam_mode=False, fav_mode=False, show_fav_answer=False):
        """设置当前题目"""
        self.current_question = question
        self.is_exam_mode = exam_mode
        self.is_favorite_mode = fav_mode
        self.feedback_frame.setVisible(False)
        self.submit_btn.setEnabled(True)

        self.type_label.setText(f"{question.get_type_name()}")
        self.question_text.setText(question.question_text)
        self.favorite_btn.setText("★" if question.is_favorite else "☆")
        self.favorite_btn.setStyleSheet(
            f"QPushButton {{ font-size: 18pt; border: none; background: transparent; min-height: 0; "
            f"color: {'#FB8C00' if question.is_favorite else '#B0BEC5'}; }}"
            f"QPushButton:hover {{ background-color: #FFF8E1; border-radius: 17px; }}"
        )

        self._clear_layout(self.options_layout)
        self._clear_layout(self.answer_layout)

        # ── 显示题目配图（如果有）──
        self._show_question_images(question)

        qt = question.question_type
        if qt == QuestionType.SINGLE_CHOICE.value:
            self._create_single_choice(question.options)
        elif qt == QuestionType.MULTIPLE_CHOICE.value:
            self._create_multiple_choice(question.options)
        elif qt == QuestionType.TRUE_FALSE.value:
            self._create_true_false()
        elif qt == QuestionType.FILL_BLANK.value:
            self._create_fill_blank()
        elif qt == QuestionType.ESSAY.value:
            self._create_essay()

        if question.user_answer is not None:
            if exam_mode:
                self._restore_user_answer(question.user_answer)
            else:
                self._show_feedback(question.user_answer)
                self.submit_btn.setEnabled(False)
        elif fav_mode and show_fav_answer:
            # ★ 收藏夹模式且开启显示答案：直接显示答案和解析（不需要作答）
            self._show_fav_answer_only(question)
            self.submit_btn.setEnabled(True)  # 仍可作答（测试自己）

    def _show_question_images(self, question):
        """显示题目关联的配图"""
        if not hasattr(question, 'images') or not question.images:
            return

        for img_path in question.images:
            if not os.path.exists(img_path):
                continue
            try:
                from PyQt5.QtGui import QPixmap
                from PyQt5.QtWidgets import QLabel

                pixmap = QPixmap(img_path)
                if pixmap.isNull():
                    continue

                # 限制图片最大显示尺寸
                max_width = 400
                max_height = 300
                if pixmap.width() > max_width or pixmap.height() > max_height:
                    pixmap = pixmap.scaled(
                        max_width, max_height,
                        Qt.KeepAspectRatio, Qt.SmoothTransformation
                    )

                img_label = QLabel()
                img_label.setPixmap(pixmap)
                img_label.setAlignment(Qt.AlignCenter)
                img_label.setStyleSheet(
                    "QLabel { border: 1px solid #E0E0E0; border-radius: 6px; "
                    "padding: 4px; background: white; }"
                )
                # 添加到选项区域的最前面
                self.options_layout.addWidget(img_label)

            except Exception as e:
                log.warning("显示配图失败: %s - %s", img_path, e)

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _option_style(self):
        return (
            "QRadioButton, QCheckBox { font-size: 11pt; padding: 8px 12px; "
            "background-color: #FAFBFC; border: 1px solid #E8EAF6; "
            "border-radius: 8px; color: #37474F; min-height: 28px; }"
            "QRadioButton:hover, QCheckBox:hover { background-color: #E8EAF6; "
            "border-color: #3F51B5; }"
        )

    def _create_single_choice(self, options):
        self.radio_buttons = []
        self.check_boxes = []
        for i, opt in enumerate(options):
            r = QRadioButton(f"  {chr(65 + i)}.  {opt}")
            r.setStyleSheet(self._option_style())
            r.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            self.options_layout.addWidget(r)
            self.radio_buttons.append(r)

    def _create_multiple_choice(self, options):
        self.check_boxes = []
        self.radio_buttons = []
        for i, opt in enumerate(options):
            c = QCheckBox(f"  {chr(65 + i)}.  {opt}")
            c.setStyleSheet(self._option_style())
            c.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            self.options_layout.addWidget(c)
            self.check_boxes.append(c)

    def _create_true_false(self):
        self.radio_buttons = []
        self.check_boxes = []
        self.true_radio = QRadioButton("  ✓  正确")
        self.false_radio = QRadioButton("  ✗  错误")
        self.true_radio.setStyleSheet(self._option_style())
        self.false_radio.setStyleSheet(self._option_style())
        self.options_layout.addWidget(self.true_radio)
        self.options_layout.addWidget(self.false_radio)

    def _create_fill_blank(self):
        self.radio_buttons = []
        self.check_boxes = []
        self.fill_input = QLineEdit()
        self.fill_input.setPlaceholderText("在此输入答案...")
        self.fill_input.setMinimumHeight(36)
        self.answer_layout.addWidget(self.fill_input)

    def _create_essay(self):
        self.radio_buttons = []
        self.check_boxes = []
        self.essay_input = QTextEdit()
        self.essay_input.setMaximumHeight(160)
        self.essay_input.setPlaceholderText("在此输入答案...")
        self.answer_layout.addWidget(self.essay_input)

    def _show_feedback(self, user_answer):
        """显示答题反馈（仅非考试模式使用）"""
        self._clear_layout(self.feedback_layout)

        ans_text = format_answer_for_display(user_answer, self.current_question.question_type)
        your_lbl = QLabel(f"你的答案：{ans_text}")
        your_lbl.setStyleSheet("color: #546E7A; font-size: 10pt; background: transparent; border: none;")
        self.feedback_layout.addWidget(your_lbl)

        if self.current_question.is_correct is not None:
            if self.current_question.is_correct:
                icon_lbl = QLabel("✅  回答正确")
                icon_lbl.setStyleSheet(
                    "color: #43A047; font-weight: bold; font-size: 13pt; "
                    "background: transparent; border: none;"
                )
                self.feedback_frame.setStyleSheet(
                    "QFrame { background-color: #F1F8E9; border: 1px solid #C5E1A5; border-radius: 8px; }"
                )
            else:
                icon_lbl = QLabel("❌  回答错误")
                icon_lbl.setStyleSheet(
                    "color: #E53935; font-weight: bold; font-size: 13pt; "
                    "background: transparent; border: none;"
                )
                self.feedback_frame.setStyleSheet(
                    "QFrame { background-color: #FFEBEE; border: 1px solid #EF9A9A; border-radius: 8px; }"
                )
            self.feedback_layout.addWidget(icon_lbl)

            correct = self.current_question.correct_answer
            if correct is None or str(correct).strip() == "" or str(correct).strip() == "无":
                c_text = "无"
            else:
                c_text = format_answer_for_display(correct, self.current_question.question_type)
            c_lbl = QLabel(f"正确答案：{c_text}")
            c_lbl.setStyleSheet("color: #37474F; font-size: 10pt; background: transparent; border: none;")
            self.feedback_layout.addWidget(c_lbl)

            if self.current_question.explanation:
                sep = QFrame()
                sep.setFrameShape(QFrame.HLine)
                sep.setStyleSheet("background-color: #E0E0E0; max-height: 1px; border: none;")
                self.feedback_layout.addWidget(sep)
                exp_title = QLabel("💡 解析")
                exp_title.setStyleSheet(
                    "font-weight: bold; color: #546E7A; font-size: 10pt; "
                    "background: transparent; border: none;"
                )
                self.feedback_layout.addWidget(exp_title)
                exp = QTextEdit()
                exp.setText(self.current_question.explanation)
                exp.setReadOnly(True)
                exp.setMaximumHeight(80)
                exp.setStyleSheet(
                    "QTextEdit { background: transparent; border: none; "
                    "font-size: 10pt; color: #546E7A; }"
                )
                self.feedback_layout.addWidget(exp)

        self.feedback_frame.setVisible(True)
        self.submit_btn.setEnabled(False)

    def _show_fav_answer_only(self, question):
        """收藏夹模式：直接显示答案和解析（作为笔记用）"""
        self._clear_layout(self.feedback_layout)

        self.feedback_frame.setStyleSheet(
            "QFrame { background-color: #FFF8E1; border: 1px solid #FFE082; border-radius: 8px; }"
        )

        title_lbl = QLabel("📖 参考答案")
        title_lbl.setStyleSheet(
            "color: #F57F17; font-weight: bold; font-size: 11pt; "
            "background: transparent; border: none;"
        )
        self.feedback_layout.addWidget(title_lbl)

        correct = question.correct_answer
        if correct is None or str(correct).strip() == "" or str(correct).strip() == "无":
            c_text = "无"
        else:
            c_text = format_answer_for_display(correct, question.question_type)

        ans_lbl = QLabel(f"正确答案：{c_text}")
        ans_lbl.setStyleSheet(
            "color: #37474F; font-size: 11pt; font-weight: bold; "
            "background: transparent; border: none;"
        )
        self.feedback_layout.addWidget(ans_lbl)

        if question.explanation and question.explanation.strip() not in ("", "无"):
            sep = QFrame()
            sep.setFrameShape(QFrame.HLine)
            sep.setStyleSheet("background-color: #FFE082; max-height: 1px; border: none;")
            self.feedback_layout.addWidget(sep)

            exp_title = QLabel("💡 解析")
            exp_title.setStyleSheet(
                "font-weight: bold; color: #795548; font-size: 10pt; "
                "background: transparent; border: none;"
            )
            self.feedback_layout.addWidget(exp_title)

            exp = QTextEdit()
            exp.setText(question.explanation)
            exp.setReadOnly(True)
            exp.setMaximumHeight(80)
            exp.setStyleSheet(
                "QTextEdit { background: transparent; border: none; "
                "font-size: 10pt; color: #546E7A; }"
            )
            self.feedback_layout.addWidget(exp)

        self.feedback_frame.setVisible(True)

    def get_user_answer(self):
        if not self.current_question:
            return None
        qt = self.current_question.question_type
        if qt == QuestionType.SINGLE_CHOICE.value:
            for i, r in enumerate(self.radio_buttons):
                if r.isChecked():
                    return i
        elif qt == QuestionType.MULTIPLE_CHOICE.value:
            sel = [i for i, c in enumerate(self.check_boxes) if c.isChecked()]
            return sel if sel else None
        elif qt == QuestionType.TRUE_FALSE.value:
            if hasattr(self, 'true_radio') and self.true_radio.isChecked():
                return True
            if hasattr(self, 'false_radio') and self.false_radio.isChecked():
                return False
        elif qt == QuestionType.FILL_BLANK.value:
            if hasattr(self, 'fill_input'):
                return self.fill_input.text().strip() or None
        elif qt == QuestionType.ESSAY.value:
            if hasattr(self, 'essay_input'):
                return self.essay_input.toPlainText().strip() or None
        return None

    def _restore_user_answer(self, user_answer):
        """考试模式下回显已选择的答案（不显示对错）"""
        if not self.current_question or user_answer is None:
            return

        qt = self.current_question.question_type

        if qt == QuestionType.SINGLE_CHOICE.value:
            if isinstance(user_answer, int) and user_answer < len(self.radio_buttons):
                self.radio_buttons[user_answer].setChecked(True)

        elif qt == QuestionType.MULTIPLE_CHOICE.value:
            if isinstance(user_answer, list):
                for idx in user_answer:
                    if isinstance(idx, int) and idx < len(self.check_boxes):
                        self.check_boxes[idx].setChecked(True)

        elif qt == QuestionType.TRUE_FALSE.value:
            if hasattr(self, 'true_radio') and hasattr(self, 'false_radio'):
                if user_answer is True or user_answer == "正确":
                    self.true_radio.setChecked(True)
                elif user_answer is False or user_answer == "错误":
                    self.false_radio.setChecked(True)

        elif qt == QuestionType.FILL_BLANK.value:
            if hasattr(self, 'fill_input'):
                self.fill_input.setText(str(user_answer))

        elif qt == QuestionType.ESSAY.value:
            if hasattr(self, 'essay_input'):
                self.essay_input.setText(str(user_answer))

    def set_favorite_mode(self, enabled: bool, show_answers: bool = False):
        """设置收藏夹模式"""
        self.is_favorite_mode = enabled
        self.show_fav_answers = show_answers
        self.fav_answer_bar.setVisible(enabled)
        if enabled:
            self.toggle_fav_answer_btn.setChecked(show_answers)
            self.toggle_fav_answer_btn.setText(
                "🙈 隐藏答案" if show_answers else "👁 显示全部答案"
            )

    def _on_toggle_fav_answer(self):
        """点击显示/隐藏答案开关"""
        self.show_fav_answers = self.toggle_fav_answer_btn.isChecked()
        self.toggle_fav_answer_btn.setText(
            "🙈 隐藏答案" if self.show_fav_answers else "👁 显示全部答案"
        )
        # 刷新当前题目显示
        if self.current_question:
            self.set_question(
                self.current_question,
                exam_mode=self.is_exam_mode,
                fav_mode=self.is_favorite_mode,
                show_fav_answer=self.show_fav_answers
            )

    def _submit(self):
        ans = self.get_user_answer()
        if ans is None:
            QMessageBox.warning(self, "提示", "请先作答再提交！")
            return
        self.answer_submitted.emit(ans)

    def _toggle_fav(self):
        if self.current_question:
            self.favorite_toggled.emit(self.current_question.id)

    def _copy_question(self):
        """复制当前题目的完整文本到剪贴板"""
        if not self.current_question:
            return
        text = self.current_question.get_formatted_text()
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        # 显示浮动提示
        btn_pos = self.copy_btn.mapToGlobal(self.copy_btn.rect().center())
        self.copy_toast.show_at(btn_pos)


# ============================================================
#  题号导航面板
# ============================================================
class QuestionNavPanel(QWidget):
    """题号导航 - 固定大小圆角正方形，每行5个，美观间距"""
    question_clicked = pyqtSignal(int)

    COLS = 5         # 每行个数
    BTN_SIZE = 52    # 按钮宽高(px) - 适中大小
    SPACING = 5      # 按钮间距(px) - 舒适间距

    def __init__(self, parent=None):
        super().__init__(parent)
        self.questions = []
        self.current_index = 0
        self.buttons = []
        self.setup_ui()

    def setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)
        outer.setSpacing(6)

        title = QLabel("题号导航")
        title.setStyleSheet(
            "font-weight: bold; font-size: 10pt; color: #546E7A; "
            "padding: 2px 4px; background: transparent;"
        )
        outer.addWidget(title)

        # 图例
        legend = QHBoxLayout()
        legend.setSpacing(6)
        for color, text in [("#43A047", "● 正确"), ("#E53935", "● 错误"),
                            ("#FB8C00", "★ 收藏"), ("#B0BEC5", "● 未答")]:
            dot = QLabel(text)
            dot.setStyleSheet(
                f"color: {color}; font-size: 8pt; background: transparent; border: none;"
            )
            legend.addWidget(dot)
        legend.addStretch()
        outer.addLayout(legend)

        # ── 关键：使用 QScrollArea + 内部 QVBoxLayout 包裹 grid + stretch ──
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        self.grid_container = QWidget()
        self.grid_container.setStyleSheet("background: transparent;")
        self.container_layout = QVBoxLayout(self.grid_container)
        self.container_layout.setContentsMargins(0, 0, 0, 0)
        self.container_layout.setSpacing(0)

        # grid 放在一个内部 widget 中
        self.grid_widget = QWidget()
        self.grid_widget.setStyleSheet("background: transparent;")
        self.grid_layout = QGridLayout(self.grid_widget)
        self.grid_layout.setSpacing(self.SPACING)
        self.grid_layout.setContentsMargins(4, 4, 4, 4)

        self.container_layout.addWidget(self.grid_widget)
        # ★ 关键：底部弹簧，防止按钮被纵向拉伸
        self.container_layout.addStretch(1)

        scroll.setWidget(self.grid_container)
        outer.addWidget(scroll)

    def set_questions(self, questions, current_index=0):
        self.questions = questions
        self.current_index = current_index
        self._rebuild()

    def _rebuild(self):
        # 清除旧按钮
        for b in self.buttons:
            b.deleteLater()
        self.buttons.clear()

        # 同时清除 grid 中的所有项
        while self.grid_layout.count():
            item = self.grid_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        for i in range(len(self.questions)):
            btn = QPushButton(str(i + 1))
            btn.setFixedSize(self.BTN_SIZE, self.BTN_SIZE)
            btn.setFont(QFont("Arial", 9))
            btn.setCursor(Qt.PointingHandCursor)
            btn.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
            btn.clicked.connect(lambda _, idx=i: self.question_clicked.emit(idx))
            row = i // self.COLS
            col = i % self.COLS
            self.grid_layout.addWidget(btn, row, col, Qt.AlignCenter)
            self.buttons.append(btn)

        # 设置所有列等宽，防止某列被拉伸
        for c in range(self.COLS):
            self.grid_layout.setColumnStretch(c, 1)

        self._paint()

    def update_current(self, idx):
        self.current_index = idx
        self._paint()

    def _paint(self):
        for i, btn in enumerate(self.buttons):
            if i >= len(self.questions):
                break
            q = self.questions[i]

            # 颜色优先级：收藏（黄）> 正确（绿）> 错误（红）> 已答未判（蓝）> 未答（灰）
            if q.is_favorite:
                bg = "#FB8C00"
                btn.setText("★")
            elif q.is_correct is True:
                bg = "#43A047"
                btn.setText(str(i + 1))
            elif q.is_correct is False:
                bg = "#E53935"
                btn.setText(str(i + 1))
            elif q.user_answer is not None:
                # 已作答但未判对错（考试模式）
                bg = "#2196F3"
                btn.setText(str(i + 1))
            else:
                bg = "#B0BEC5"
                btn.setText(str(i + 1))

            selected = (i == self.current_index)
            border = "3px solid #3F51B5" if selected else "1px solid transparent"
            font_weight = "font-weight: bold;" if selected else ""

            btn.setStyleSheet(
                f"QPushButton {{ "
                f"  background-color: {bg}; color: white; "
                f"  border: {border}; border-radius: 6px; "
                f"  {font_weight} "
                f"  min-height: {self.BTN_SIZE}px; max-height: {self.BTN_SIZE}px; "
                f"  min-width: {self.BTN_SIZE}px; max-width: {self.BTN_SIZE}px; "
                f"  padding: 0px; margin: 0px; "
                f"}}"
                f"QPushButton:hover {{ border: 2px solid #3F51B5; }}"
            )

# ============================================================
#  AI 搜题面板（增加结果滚动条、按钮大小统一）
# ============================================================
class AISearchPanel(QFrame):
    """AI搜题"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.search_result = None
        self.setup_ui()

    def setup_ui(self):
        self.setStyleSheet(Styles.CARD)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        title = QLabel("🔍 AI 搜题")
        title.setStyleSheet(
            "font-weight: bold; font-size: 11pt; color: #3F51B5; "
            "background: transparent; border: none;"
        )
        layout.addWidget(title)

        self.input_box = QTextEdit()
        self.input_box.setPlaceholderText("输入题目或问题...")
        self.input_box.setMaximumHeight(60)
        self.input_box.setMinimumHeight(40)
        layout.addWidget(self.input_box)

        # 按钮行 - 统一大小和间距
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.search_btn = QPushButton("搜索")
        self.search_btn.setStyleSheet(Styles.PRIMARY)
        self.search_btn.setMinimumWidth(60)
        self.search_btn.clicked.connect(self.do_search)
        btn_row.addWidget(self.search_btn)

        self.add_btn = QPushButton("入题")
        self.add_btn.setStyleSheet(Styles.SUCCESS)
        self.add_btn.setMinimumWidth(60)
        self.add_btn.setEnabled(False)
        self.add_btn.clicked.connect(self.add_to_bank)
        btn_row.addWidget(self.add_btn)

        clear_btn = QPushButton("清空")
        clear_btn.setStyleSheet(Styles.GHOST)
        clear_btn.setMinimumWidth(60)
        clear_btn.clicked.connect(self.clear_all)
        btn_row.addWidget(clear_btn)
        layout.addLayout(btn_row)

        # 结果区 - 添加垂直滚动条
        self.result_box = QTextEdit()
        self.result_box.setReadOnly(True)
        self.result_box.setPlaceholderText("结果显示区...")
        self.result_box.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        layout.addWidget(self.result_box, 1)

    def do_search(self):
        q = self.input_box.toPlainText().strip()
        if not q:
            return
        self.search_btn.setEnabled(False)
        self.search_btn.setText("搜索中…")
        self.result_box.setText("正在搜索，请稍候...")
        QApplication.processEvents()

        try:
            r = ai_assistant.search_question(q)
            if r and r.get("success"):
                parsed = parse_ai_search_result(r)
                if "error" not in parsed:
                    self.result_box.setText(f"✅ AI 答案\n\n{parsed['answer']}")
                    self.search_result = parsed
                    self.add_btn.setEnabled(True)
                    return
            self.result_box.setText("❌ 搜索未返回结果")
            self.search_result = None
            self.add_btn.setEnabled(False)
        except Exception as e:
            self.result_box.setText(f"❌ {e}")
        finally:
            self.search_btn.setText("搜索")
            self.search_btn.setEnabled(True)

    def add_to_bank(self):
        if not self.search_result:
            return
        main_win = self._find_main()
        if not main_win:
            return
        bank = main_win.data_manager.get_current_bank()
        if not bank:
            QMessageBox.warning(self, "提示", "请先选择题库")
            return

        question_text = self.input_box.toPlainText().strip()
        answer_text = self.search_result.get('answer', '')

        # ── 智能推断题型 ──
        q_type = self._infer_question_type(question_text, answer_text)

        qid = main_win.bank_manager.add_question(bank.id, {
            "question_type": q_type,
            "question_text": question_text,
            "correct_answer": answer_text,
            "explanation": "AI搜索答案"
        })
        if qid:
            type_names = {1: "单选题", 2: "多选题", 3: "判断题", 4: "填空题", 5: "简答题"}
            QMessageBox.information(self, "✓",
                                    f"已存入当前题库\n题型：{type_names.get(q_type, '未知')}")
            main_win.refresh_all()
            self.add_btn.setEnabled(False)

    def _infer_question_type(self, question_text: str, answer_text: str) -> int:
        """根据题干和答案内容智能推断题型"""
        import re

        q = question_text.lower()
        a = answer_text.strip()

        # 判断题：答案是 正确/错误/对/错/True/False
        tf_keywords = ['正确', '错误', '对', '错', 'true', 'false', '√', '×']
        if a in tf_keywords or a.lower() in tf_keywords:
            return 3

        # 检查题干是否有选项标记
        has_options = bool(re.search(r'[A-D]\s*[\.、．\)）]', question_text))

        # 单选：答案是单个字母
        if has_options and re.match(r'^[A-Ha-h]$', a):
            return 1

        # 多选：答案是多个字母
        if has_options and re.match(r'^[A-Ha-h]{2,}$', a):
            return 2
        if has_options and re.match(r'^[A-Ha-h][\s,，、]+[A-Ha-h]', a):
            return 2

        # 填空题：题干有明显的填空标记
        fill_markers = ['______', '____', '（ ）', '( )', '___', '（）']
        if any(m in question_text for m in fill_markers):
            return 4

        # 简答题：默认
        return 5

    def clear_all(self):
        self.input_box.clear()
        self.result_box.clear()
        self.search_result = None
        self.add_btn.setEnabled(False)

    def _find_main(self):
        w = self.parent()
        while w:
            if isinstance(w, MainWindow):
                return w
            w = w.parent()
        return None


# ============================================================
#  考试设置对话框
# ============================================================
class ExamSetupDialog(QDialog):
    """考试模式设置"""

    def __init__(self, bank_name: str, question_count: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("考试设置")
        self.setFixedSize(420, 320)
        self.exam_minutes = 0

        layout = QVBoxLayout(self)
        layout.setSpacing(16)

        title = QLabel("📝 拟真考试模式")
        title.setStyleSheet(
            "font-size: 16pt; font-weight: bold; color: #3F51B5; background: transparent;"
        )
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        info_frame = QFrame()
        info_frame.setStyleSheet("QFrame { background-color: #E8EAF6; border-radius: 8px; }")
        info_layout = QVBoxLayout(info_frame)
        info_layout.addWidget(QLabel(f"题库：{bank_name}"))
        info_layout.addWidget(QLabel(f"题目数量：{question_count} 题"))
        layout.addWidget(info_frame)

        time_layout = QHBoxLayout()
        time_layout.addWidget(QLabel("考试时长："))
        self.time_spin = QSpinBox()
        self.time_spin.setRange(1, 300)
        self.time_spin.setValue(60)
        self.time_spin.setSuffix(" 分钟")
        self.time_spin.setMinimumHeight(32)
        time_layout.addWidget(self.time_spin)
        layout.addLayout(time_layout)

        tip = QLabel(
            "⚠ 考试期间不显示答案，倒计时结束自动交卷。\n"
            "    可随时手动交卷。"
        )
        tip.setStyleSheet("color: #78909C; font-size: 9pt; background: transparent;")
        tip.setWordWrap(True)
        layout.addWidget(tip)

        layout.addStretch()

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)
        start_btn = QPushButton("开始考试")
        start_btn.setStyleSheet(Styles.PRIMARY)
        start_btn.clicked.connect(self._start)
        btn_row.addWidget(start_btn)
        layout.addLayout(btn_row)

    def _start(self):
        self.exam_minutes = self.time_spin.value()
        self.accept()


# ============================================================
#  考试结果对话框（增强版 - 支持完整题目回顾）
# ============================================================
class ExamResultDialog(QDialog):
    """考试结果报告 - 支持从考试记录重新打开查看"""

    def __init__(self, results: dict, parent=None, from_record=False):
        super().__init__(parent)
        self.setWindowTitle("考试结果")
        self.setMinimumSize(560, 520)
        self.results = results
        self.from_record = from_record  # 是否来自历史记录查看

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # 标题
        title = QLabel("📊 考试结果")
        title.setStyleSheet("font-size: 18pt; font-weight: bold; color: #3F51B5;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        # 成绩卡片
        score_frame = QFrame()
        accuracy = results.get("accuracy", 0)
        if accuracy >= 80:
            grade_color = "#43A047"
            grade_text = "优秀 🎉"
        elif accuracy >= 60:
            grade_color = "#FB8C00"
            grade_text = "及格 👍"
        else:
            grade_color = "#E53935"
            grade_text = "不及格 💪"

        score_frame.setStyleSheet(
            f"QFrame {{ background-color: {grade_color}; border-radius: 12px; }}"
        )
        score_layout = QVBoxLayout(score_frame)
        score_lbl = QLabel(f"{accuracy:.1f}%")
        score_lbl.setStyleSheet("font-size: 36pt; font-weight: bold; color: white;")
        score_lbl.setAlignment(Qt.AlignCenter)
        score_layout.addWidget(score_lbl)
        grade_lbl = QLabel(grade_text)
        grade_lbl.setStyleSheet("font-size: 14pt; color: white;")
        grade_lbl.setAlignment(Qt.AlignCenter)
        score_layout.addWidget(grade_lbl)
        layout.addWidget(score_frame)

        # 详细数据
        detail_frame = QFrame()
        detail_frame.setStyleSheet(Styles.CARD)
        detail_layout = QGridLayout(detail_frame)
        detail_layout.setSpacing(8)

        items = [
            ("总题数", str(results.get("total", 0))),
            ("已答题", str(results.get("answered", 0))),
            ("正确数", str(results.get("correct", 0))),
            ("错误数", str(results.get("wrong", 0))),
            ("未答题", str(results.get("unanswered", 0))),
            ("用时", results.get("time_used", "—")),
        ]
        for i, (k, v) in enumerate(items):
            kl = QLabel(k)
            kl.setStyleSheet("color: #78909C; font-size: 10pt; background: transparent; border: none;")
            vl = QLabel(v)
            vl.setStyleSheet(
                "color: #37474F; font-size: 12pt; font-weight: bold; "
                "background: transparent; border: none;"
            )
            detail_layout.addWidget(kl, i // 3, (i % 3) * 2)
            detail_layout.addWidget(vl, i // 3, (i % 3) * 2 + 1)
        layout.addWidget(detail_frame)

        # 题目详情列表（支持查看每道题的答案和解析）
        question_records = results.get("question_records", [])
        wrong_list = results.get("wrong_list", [])

        if question_records:
            detail_label = QLabel(f"📋 题目详情（共 {len(question_records)} 题）")
            detail_label.setStyleSheet("font-weight: bold; color: #3F51B5; font-size: 10pt;")
            layout.addWidget(detail_label)

            detail_scroll = QScrollArea()
            detail_scroll.setWidgetResizable(True)
            detail_scroll.setMaximumHeight(200)
            detail_scroll.setStyleSheet("QScrollArea { border: 1px solid #E0E0E0; border-radius: 6px; }")

            detail_widget = QWidget()
            detail_vlayout = QVBoxLayout(detail_widget)
            detail_vlayout.setSpacing(4)
            detail_vlayout.setContentsMargins(8, 8, 8, 8)

            for idx, qr in enumerate(question_records):
                is_correct = qr.get("is_correct", None) if isinstance(qr, dict) else getattr(qr, 'is_correct', None)
                q_text = qr.get("question_text", "") if isinstance(qr, dict) else getattr(qr, 'question_text', '')
                user_ans = qr.get("user_answer", None) if isinstance(qr, dict) else getattr(qr, 'user_answer', None)
                correct_ans = qr.get("correct_answer", None) if isinstance(qr, dict) else getattr(qr, 'correct_answer', None)
                explanation = qr.get("explanation", "") if isinstance(qr, dict) else getattr(qr, 'explanation', '')
                q_type = qr.get("question_type", 1) if isinstance(qr, dict) else getattr(qr, 'question_type', 1)

                status_icon = "✅" if is_correct else ("❌" if is_correct is False else "⬜")
                short_text = q_text[:50] + ("..." if len(q_text) > 50 else "")

                item_frame = QFrame()
                item_frame.setStyleSheet(
                    "QFrame { background-color: #FAFBFC; border: 1px solid #E8EAF6; "
                    "border-radius: 6px; padding: 4px; }"
                )
                item_layout = QVBoxLayout(item_frame)
                item_layout.setContentsMargins(8, 4, 8, 4)
                item_layout.setSpacing(2)

                header = QLabel(f"{status_icon} 第{idx + 1}题：{short_text}")
                header.setStyleSheet(
                    f"font-size: 9pt; color: {'#43A047' if is_correct else '#E53935'}; "
                    f"background: transparent; border: none;"
                )
                header.setWordWrap(True)
                item_layout.addWidget(header)

                if is_correct is False:
                    ua_text = format_answer_for_display(user_ans, q_type) if user_ans is not None else "未作答"
                    if correct_ans is None or str(correct_ans).strip() == "" or str(correct_ans).strip() == "无":
                        ca_text = "无"
                    else:
                        ca_text = format_answer_for_display(correct_ans, q_type)
                    ans_lbl = QLabel(f"  你的答案: {ua_text}  |  正确: {ca_text}")
                    ans_lbl.setStyleSheet(
                        "font-size: 8pt; color: #78909C; background: transparent; border: none;"
                    )
                    item_layout.addWidget(ans_lbl)

                    if explanation:
                        exp_lbl = QLabel(f"  💡 {explanation[:80]}")
                        exp_lbl.setStyleSheet(
                            "font-size: 8pt; color: #546E7A; background: transparent; border: none;"
                        )
                        exp_lbl.setWordWrap(True)
                        item_layout.addWidget(exp_lbl)

                detail_vlayout.addWidget(item_frame)

            detail_vlayout.addStretch()
            detail_scroll.setWidget(detail_widget)
            layout.addWidget(detail_scroll)

        elif wrong_list:
            # 兼容旧格式
            wrong_label = QLabel(f"❌ 错题回顾（共 {len(wrong_list)} 题）")
            wrong_label.setStyleSheet("font-weight: bold; color: #E53935; font-size: 10pt;")
            layout.addWidget(wrong_label)

            wrong_list_widget = QListWidget()
            wrong_list_widget.setMaximumHeight(150)
            for wq in wrong_list[:20]:
                text = wq.get("text", "")[:60]
                wrong_list_widget.addItem(QListWidgetItem(f"• {text}"))
            layout.addWidget(wrong_list_widget)

        # 按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.setStyleSheet(Styles.PRIMARY)
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)


# ============================================================
#  考试记录面板（右侧标签页）
# ============================================================
class ExamRecordPanel(QWidget):
    """考试记录标签页"""

    def __init__(self, data_manager, parent=None):
        super().__init__(parent)
        self.data_manager = data_manager
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(8)

        title = QLabel("📝 考试记录")
        title.setStyleSheet(
            "font-weight: bold; font-size: 11pt; color: #3F51B5; "
            "background: transparent; border: none;"
        )
        layout.addWidget(title)

        # 记录列表
        self.record_list = QListWidget()
        self.record_list.setStyleSheet(
            "QListWidget { border: 1px solid #CFD8DC; border-radius: 6px; }"
            "QListWidget::item { padding: 8px; border-bottom: 1px solid #F0F0F0; }"
            "QListWidget::item:hover { background-color: #F5F7FA; }"
            "QListWidget::item:selected { background-color: #E8EAF6; }"
        )
        self.record_list.itemDoubleClicked.connect(self._on_record_clicked)
        layout.addWidget(self.record_list, 1)

        # 底部按钮
        self.clear_btn = QPushButton("🗑 清空所有考试记录")
        self.clear_btn.setStyleSheet(Styles.DANGER)
        self.clear_btn.clicked.connect(self._on_clear)
        layout.addWidget(self.clear_btn)

    def refresh(self):
        """刷新考试记录列表"""
        self.record_list.clear()
        records = self.data_manager.user_progress.exam_records

        if not records:
            item = QListWidgetItem("暂无考试记录")
            item.setFlags(item.flags() & ~Qt.ItemIsSelectable)
            self.record_list.addItem(item)
            return

        for i, rec in enumerate(records):
            # 创建自定义显示widget
            widget = QWidget()
            widget_layout = QVBoxLayout(widget)
            widget_layout.setContentsMargins(4, 4, 4, 4)
            widget_layout.setSpacing(2)

            # 考试时间（加粗深灰）
            time_label = QLabel(rec.get_display_time())
            time_label.setStyleSheet(
                "font-weight: bold; color: #37474F; font-size: 10pt; "
                "background: transparent; border: none;"
            )
            widget_layout.addWidget(time_label)

            # 题库名称
            bank_label = QLabel(rec.bank_name)
            bank_label.setStyleSheet(
                "color: #37474F; font-size: 9pt; background: transparent; border: none;"
            )
            widget_layout.addWidget(bank_label)

            # 正确率（颜色根据分数变化）
            accuracy = rec.accuracy
            if accuracy >= 80:
                acc_color = "#43A047"
            elif accuracy >= 60:
                acc_color = "#FB8C00"
            else:
                acc_color = "#E53935"

            acc_label = QLabel(f"正确率：{accuracy:.1f}%")
            acc_label.setStyleSheet(
                f"color: {acc_color}; font-size: 9pt; font-weight: bold; "
                f"background: transparent; border: none;"
            )
            widget_layout.addWidget(acc_label)

            item = QListWidgetItem()
            item.setSizeHint(widget.sizeHint())
            item.setData(Qt.UserRole, i)  # 记录索引
            self.record_list.addItem(item)
            self.record_list.setItemWidget(item, widget)

    def _on_record_clicked(self, item):
        """点击查看某次考试记录的详细结果"""
        idx = item.data(Qt.UserRole)
        if idx is None:
            return

        records = self.data_manager.user_progress.exam_records
        if 0 <= idx < len(records):
            rec = records[idx]
            # 构造results字典用于显示
            question_records = []
            for qr in rec.question_records:
                question_records.append({
                    "question_text": qr.question_text,
                    "question_type": qr.question_type,
                    "options": qr.options,
                    "correct_answer": qr.correct_answer,
                    "explanation": qr.explanation,
                    "user_answer": qr.user_answer,
                    "is_correct": qr.is_correct,
                })
            results = {
                "total": rec.total,
                "answered": rec.answered,
                "correct": rec.correct,
                "wrong": rec.wrong,
                "unanswered": rec.unanswered,
                "accuracy": rec.accuracy,
                "time_used": rec.time_used,
                "question_records": question_records,
                "wrong_list": [],
            }
            dlg = ExamResultDialog(results, self, from_record=True)
            dlg.exec_()

    def _on_clear(self):
        """清空所有考试记录（二次确认）"""
        reply = QMessageBox.question(
            self, "确认清空",
            "确定要清空所有考试记录吗？\n此操作不可恢复！",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            self.data_manager.user_progress.clear_exam_records()
            self.data_manager.save_user_progress()
            self.refresh()
            QMessageBox.information(self, "✓", "所有考试记录已清空")


# ============================================================
#  AI 配置对话框（与原版一致，无需修改核心逻辑）
# ============================================================
class AIConfigDialog(QDialog):
    """AI模型配置 - 多模态模型(识别+排版) + 搜题模型"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AI 模型配置")
        self.setMinimumSize(620, 520)
        self.setup_ui()
        self.load_current()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        desc = QLabel(
            "💡 多模态模型：图片/PDF文字识别 + 题目排版（识别与排版合一）\n"
            "💡 搜题模型：AI在线搜题、答案解析、自动校正"
        )
        desc.setStyleSheet(
            "background-color: #E8EAF6; padding: 10px; border-radius: 6px; "
            "color: #3F51B5; font-size: 10pt;"
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        tabs = QTabWidget()

        # ── 多模态模型 ──
        mm_tab = QWidget()
        ml = QFormLayout(mm_tab)
        ml.setSpacing(10)
        self.mm_url = QLineEdit()
        ml.addRow("Base URL:", self.mm_url)
        self.mm_key = QLineEdit()
        self.mm_key.setEchoMode(QLineEdit.Password)
        ml.addRow("API Key:", self.mm_key)
        show_mm = QCheckBox("显示密钥")
        show_mm.stateChanged.connect(
            lambda s: self.mm_key.setEchoMode(QLineEdit.Normal if s else QLineEdit.Password)
        )
        ml.addRow("", show_mm)
        self.mm_model = QLineEdit()
        ml.addRow("Model:", self.mm_model)
        self.mm_temp = QDoubleSpinBox()
        self.mm_temp.setRange(0.0, 2.0)
        self.mm_temp.setSingleStep(0.05)
        self.mm_temp.setDecimals(2)
        ml.addRow("Temperature:", self.mm_temp)
        self.mm_topp = QDoubleSpinBox()
        self.mm_topp.setRange(0.0, 1.0)
        self.mm_topp.setSingleStep(0.05)
        self.mm_topp.setDecimals(2)
        ml.addRow("Top P:", self.mm_topp)
        self.mm_timeout = QSpinBox()
        self.mm_timeout.setRange(10, 600)
        self.mm_timeout.setSuffix("s")
        ml.addRow("超时:", self.mm_timeout)

        mm_hint = QLabel(
            "💡 请填写支持图片理解的多模态VL模型\n"
            "推荐Model: ernie-4.5-turbo-vl 或其他VL模型\n"
            "Base URL填 chat/completions 端点\n"
            "例如：https://××××.××××.com/v×/chat/completions\n"
        )
        mm_hint.setWordWrap(True)
        mm_hint.setStyleSheet("color: #78909C; font-size: 9pt; background: transparent;")
        ml.addRow("", mm_hint)

        test_mm = QPushButton("测试连接")
        test_mm.setStyleSheet(Styles.WARNING)
        test_mm.clicked.connect(self._test_multimodal)
        ml.addRow("", test_mm)
        tabs.addTab(mm_tab, "🖼 多模态模型（识别+排版）")

        # ── 搜题模型 ──
        se_tab = QWidget()
        sl = QFormLayout(se_tab)
        sl.setSpacing(10)
        self.se_url = QLineEdit()
        sl.addRow("Base URL:", self.se_url)
        self.se_key = QLineEdit()
        self.se_key.setEchoMode(QLineEdit.Password)
        sl.addRow("API Key:", self.se_key)
        show_se = QCheckBox("显示密钥")
        show_se.stateChanged.connect(
            lambda s: self.se_key.setEchoMode(QLineEdit.Normal if s else QLineEdit.Password)
        )
        sl.addRow("", show_se)
        self.se_model = QLineEdit()
        sl.addRow("Model:", self.se_model)
        self.se_temp = QDoubleSpinBox()
        self.se_temp.setRange(0.0, 2.0)
        self.se_temp.setSingleStep(0.05)
        self.se_temp.setDecimals(2)
        sl.addRow("Temperature:", self.se_temp)
        self.se_topp = QDoubleSpinBox()
        self.se_topp.setRange(0.0, 1.0)
        self.se_topp.setSingleStep(0.05)
        self.se_topp.setDecimals(2)
        sl.addRow("Top P:", self.se_topp)
        self.se_timeout = QSpinBox()
        self.se_timeout.setRange(10, 600)
        self.se_timeout.setSuffix("s")
        sl.addRow("超时:", self.se_timeout)
        test_se = QPushButton("测试连接")
        test_se.setStyleSheet(Styles.PRIMARY)
        test_se.clicked.connect(self._test_search)
        sl.addRow("", test_se)
        tabs.addTab(se_tab, "🔍 搜题模型")

        # ── 快捷 ──
        quick_tab = QWidget()
        ql = QVBoxLayout(quick_tab)
        ql.addWidget(QLabel("一键操作："))
        cp1 = QPushButton("多模态配置 → 搜题模型")
        cp1.clicked.connect(self._copy_mm_to_se)
        ql.addWidget(cp1)
        cp2 = QPushButton("搜题配置 → 多模态模型")
        cp2.clicked.connect(self._copy_se_to_mm)
        ql.addWidget(cp2)

        ql.addSpacing(12)
        ql.addWidget(QLabel("常用平台预设 URL："))
        for name, url in [
            ("百度千帆", "https://qianfan.baidubce.com/v2/chat/completions"),
            ("OpenAI", "https://api.openai.com/v1/chat/completions"),
            ("通义千问", "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"),
            ("DeepSeek", "https://api.deepseek.com/v1/chat/completions"),
        ]:
            b = QPushButton(f"{name}：{url}")
            b.setStyleSheet("text-align: left; padding: 6px;")
            b.clicked.connect(lambda _, u=url: self._preset(u))
            ql.addWidget(b)
        ql.addStretch()
        tabs.addTab(quick_tab, "⚡ 快捷")

        layout.addWidget(tabs)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        save_btn = QPushButton("保存配置")
        save_btn.setStyleSheet(Styles.SUCCESS)
        save_btn.clicked.connect(self._save)
        btn_row.addWidget(save_btn)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)

    def load_current(self):
        self.mm_url.setText(MULTIMODAL_AI_CONFIG.BASE_URL)
        self.mm_key.setText(MULTIMODAL_AI_CONFIG.API_KEY)
        self.mm_model.setText(MULTIMODAL_AI_CONFIG.MODEL)
        self.mm_temp.setValue(MULTIMODAL_AI_CONFIG.DEFAULT_TEMPERATURE)
        self.mm_topp.setValue(MULTIMODAL_AI_CONFIG.DEFAULT_TOP_P)
        self.mm_timeout.setValue(MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT)

        self.se_url.setText(SEARCH_AI_CONFIG.BASE_URL)
        self.se_key.setText(SEARCH_AI_CONFIG.API_KEY)
        self.se_model.setText(SEARCH_AI_CONFIG.MODEL)
        self.se_temp.setValue(SEARCH_AI_CONFIG.DEFAULT_TEMPERATURE)
        self.se_topp.setValue(SEARCH_AI_CONFIG.DEFAULT_TOP_P)
        self.se_timeout.setValue(SEARCH_AI_CONFIG.REQUEST_TIMEOUT)

    def _save(self):
        MULTIMODAL_AI_CONFIG.BASE_URL = self.mm_url.text().strip()
        MULTIMODAL_AI_CONFIG.API_KEY = self.mm_key.text().strip()
        MULTIMODAL_AI_CONFIG.MODEL = self.mm_model.text().strip()
        MULTIMODAL_AI_CONFIG.DEFAULT_TEMPERATURE = self.mm_temp.value()
        MULTIMODAL_AI_CONFIG.DEFAULT_TOP_P = self.mm_topp.value()
        MULTIMODAL_AI_CONFIG.REQUEST_TIMEOUT = self.mm_timeout.value()

        SEARCH_AI_CONFIG.BASE_URL = self.se_url.text().strip()
        SEARCH_AI_CONFIG.API_KEY = self.se_key.text().strip()
        SEARCH_AI_CONFIG.MODEL = self.se_model.text().strip()
        SEARCH_AI_CONFIG.DEFAULT_TEMPERATURE = self.se_temp.value()
        SEARCH_AI_CONFIG.DEFAULT_TOP_P = self.se_topp.value()
        SEARCH_AI_CONFIG.REQUEST_TIMEOUT = self.se_timeout.value()

        save_ai_config()
        ai_assistant.reload_config()
        QMessageBox.information(self, "✓", "配置已保存，立即生效")
        self.accept()

    def _test_multimodal(self):
        base_url = self.mm_url.text().strip()
        key = self.mm_key.text().strip()
        model = self.mm_model.text().strip()
        if not all([base_url, key, model]):
            QMessageBox.warning(self, "提示", "请填写完整")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            import requests, base64
            from io import BytesIO
            try:
                from PIL import Image, ImageDraw, ImageFont
                img = Image.new('RGB', (400, 400), 'white')
                draw = ImageDraw.Draw(img)
                try:
                    font = ImageFont.truetype("arial.ttf", 48)
                except (IOError, OSError):
                    font = ImageFont.load_default()
                draw.text((120, 170), "TEST OCR", fill='black', font=font)
                buf = BytesIO()
                img.save(buf, format='PNG')
                test_bytes = buf.getvalue()
            except ImportError:
                import zlib, struct
                width, height = 400, 400
                raw_data = b''
                for _ in range(height):
                    raw_data += b'\x00' + b'\xff\xff\xff' * width
                compressed = zlib.compress(raw_data)

                def _png_chunk(ct, d):
                    ch = ct + d
                    crc = zlib.crc32(ch) & 0xffffffff
                    return struct.pack('>I', len(d)) + ch + struct.pack('>I', crc)

                png = b'\x89PNG\r\n\x1a\n'
                ihdr = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
                png += _png_chunk(b'IHDR', ihdr)
                png += _png_chunk(b'IDAT', compressed)
                png += _png_chunk(b'IEND', b'')
                test_bytes = png

            img_b64 = base64.b64encode(test_bytes).decode('utf-8')
            resp = requests.post(base_url, headers={
                'Authorization': f'Bearer {key}',
                'Content-Type': 'application/json'
            }, json={
                "model": model,
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "image_url",
                         "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                        {"type": "text", "text": "识别图中文字"}
                    ]
                }],
                "temperature": 0.1, "stream": False
            }, timeout=30)
            if resp.status_code == 200:
                QMessageBox.information(self, "✓", "多模态模型连接成功！")
            else:
                QMessageBox.warning(self, "✗", f"HTTP {resp.status_code}\n{resp.text[:300]}")
        except Exception as e:
            QMessageBox.critical(self, "✗", str(e))
        finally:
            QApplication.restoreOverrideCursor()

    def _test_search(self):
        url = self.se_url.text().strip()
        key = self.se_key.text().strip()
        model = self.se_model.text().strip()
        if not all([url, key, model]):
            QMessageBox.warning(self, "提示", "请填写完整")
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            import requests
            resp = requests.post(url, headers={
                'Authorization': f'Bearer {key}',
                'Content-Type': 'application/json'
            }, json={
                "model": model,
                "messages": [{"role": "user", "content": "hello"}],
                "temperature": 0.1, "stream": False
            }, timeout=15)
            if resp.status_code == 200:
                QMessageBox.information(self, "✓", "搜题模型连接成功！")
            else:
                QMessageBox.warning(self, "✗", f"HTTP {resp.status_code}\n{resp.text[:200]}")
        except Exception as e:
            QMessageBox.critical(self, "✗", str(e))
        finally:
            QApplication.restoreOverrideCursor()

    def _copy_mm_to_se(self):
        self.se_url.setText(self.mm_url.text())
        self.se_key.setText(self.mm_key.text())
        self.se_model.setText(self.mm_model.text())

    def _copy_se_to_mm(self):
        self.mm_url.setText(self.se_url.text())
        self.mm_key.setText(self.se_key.text())
        self.mm_model.setText(self.se_model.text())

    def _preset(self, url):
        reply = QMessageBox.question(
            self, "应用到", "应用到哪个模型？",
            "多模态", "搜题", "两者"
        )
        if reply == 0:
            self.mm_url.setText(url)
        elif reply == 1:
            self.se_url.setText(url)
        else:
            self.mm_url.setText(url)
            self.se_url.setText(url)


# ============================================================
#  主窗口（全面重构）
# ============================================================
class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.data_manager = DataManager()
        self.bank_manager = QuestionBankManager(self.data_manager)
        self.quiz_engine = QuizEngine(self.data_manager, self.bank_manager)
        self.questions = []
        self.current_index = 0

        # 模式: practice / wrong / favorite / exam
        self.current_mode = "practice"

        # ── 练习模式数据快照（用于数据隔离）──
        # 进入考试模式前保存练习模式的答题状态，考试结束后恢复
        self._practice_snapshot = {}  # {question_id: {user_answer, is_correct}}
        self._practice_bank_index = 0

        # ── 考试模式状态 ──
        self.exam_active = False
        self.exam_start_time = 0
        self.exam_total_seconds = 0
        self.exam_remaining = 0
        self.exam_paused = False
        self.exam_pause_start = 0  # 暂停开始时间
        self.exam_total_paused = 0  # 总暂停时长
        # 考试模式的临时答题记录（与练习完全隔离）
        self._exam_answers = {}  # {question_id: user_answer}

        # 定时器
        self.auto_jump_timer = QTimer(self)
        self.auto_jump_timer.setSingleShot(True)
        self.auto_jump_timer.timeout.connect(self._auto_jump_next)

        self.exam_timer = QTimer(self)
        self.exam_timer.setInterval(1000)
        self.exam_timer.timeout.connect(self._exam_tick)

        from config import APP_VERSION
        self.setWindowTitle(f"智能答题系统 v{APP_VERSION}")
        # 设置最小窗口大小，防止缩放到破坏布局的极限
        self.setMinimumSize(600, 400)
        self.setGeometry(60, 40, 1320, 830)

        self.setup_ui()
        self.setup_menu()
        self._install_shortcuts()
        self.load_initial_data()

    # ========== UI构建 ==========
    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(0)
        root.setContentsMargins(0, 0, 0, 0)

        # ── 顶栏（固定） ──
        self._build_topbar()
        root.addWidget(self.topbar)

        # ── 考试倒计时栏（默认隐藏） ──
        self._build_exam_bar()
        root.addWidget(self.exam_bar)

        # ── 主内容区使用 QSplitter 三栏 ──
        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setHandleWidth(4)

        # 左栏容器
        self.left_panel = QWidget()
        self.left_panel.setMinimumWidth(180)
        left_layout = QVBoxLayout(self.left_panel)
        left_layout.setContentsMargins(8, 8, 4, 8)
        left_layout.setSpacing(8)

        self.ai_panel = AISearchPanel(self)
        left_layout.addWidget(self.ai_panel, 3)

        self.nav_panel = QuestionNavPanel()
        self.nav_panel.question_clicked.connect(self.jump_to)
        left_layout.addWidget(self.nav_panel, 2)

        self.main_splitter.addWidget(self.left_panel)

        # 中栏容器
        self.center_panel = QWidget()
        center_layout = QVBoxLayout(self.center_panel)
        center_layout.setContentsMargins(4, 8, 4, 0)
        center_layout.setSpacing(8)

        # 题目卡片（弹性伸缩）
        self.card = QuestionCard()
        self.card.btn_prev_card.clicked.connect(self.go_prev)
        self.card.btn_next_card.clicked.connect(self.go_next)
        self.card.answer_submitted.connect(self.on_answer)
        self.card.favorite_toggled.connect(self.toggle_fav)
        center_layout.addWidget(self.card, 1)

        self.main_splitter.addWidget(self.center_panel)

        # 右栏容器
        self._build_sidebar()
        self.main_splitter.addWidget(self.sidebar)

        # 设置初始比例 2:5:3
        self.main_splitter.setStretchFactor(0, 2)
        self.main_splitter.setStretchFactor(1, 5)
        self.main_splitter.setStretchFactor(2, 3)
        self.main_splitter.setSizes([240, 600, 360])

        root.addWidget(self.main_splitter, 1)

        # ── 底栏（固定在底部） ──
        self._build_bottombar()
        root.addWidget(self.bottombar)

    def _build_topbar(self):
        self.topbar = QFrame()
        self.topbar.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border-bottom: 1px solid #E0E0E0; }"
        )
        self.topbar.setFixedHeight(52)
        h = QHBoxLayout(self.topbar)
        h.setContentsMargins(14, 0, 14, 0)
        h.setSpacing(8)

        h.addWidget(QLabel("题库"))
        self.bank_combo = QComboBox()
        self.bank_combo.setMinimumWidth(160)
        self.bank_combo.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.bank_combo.setMaximumWidth(400)
        self.bank_combo.currentIndexChanged.connect(self.on_bank_changed)
        h.addWidget(self.bank_combo)

        h.addSpacing(12)

        # 模式标签
        self.mode_label = QLabel("📖 练习模式")
        self.mode_label.setStyleSheet(
            "font-weight: bold; font-size: 11pt; color: #3F51B5; "
            "background: transparent; border: none;"
        )
        h.addWidget(self.mode_label)
        h.addStretch()

        # 模式切换按钮（带选中状态蓝色边框高亮）
        self.btn_practice = QPushButton("📖 练习")
        self.btn_practice.clicked.connect(lambda: self.set_mode("practice"))
        h.addWidget(self.btn_practice)

        self.btn_exam = QPushButton("📝 考试")
        self.btn_exam.clicked.connect(self._start_exam_setup)
        h.addWidget(self.btn_exam)

        self.btn_wrong = QPushButton("📕 错题 (0)")
        self.btn_wrong.clicked.connect(lambda: self.set_mode("wrong"))
        h.addWidget(self.btn_wrong)

        self.btn_fav = QPushButton("⭐ 收藏 (0)")
        self.btn_fav.clicked.connect(lambda: self.set_mode("favorite"))
        h.addWidget(self.btn_fav)

        # 初始高亮练习按钮
        self._update_mode_buttons()

    def _update_mode_buttons(self):
        """更新模式按钮的选中高亮状态"""
        # 练习按钮
        if self.current_mode == "practice":
            self.btn_practice.setStyleSheet(
                "QPushButton { background-color: #E8EAF6; color: #3F51B5; "
                "border: 2px solid #3F51B5; font-weight: bold; border-radius: 6px; "
                "padding: 6px 14px; min-height: 28px; }"
                "QPushButton:hover { background-color: #C5CAE9; }"
            )
        else:
            self.btn_practice.setStyleSheet(Styles.PRIMARY)

        # 考试按钮
        if self.current_mode == "exam":
            self.btn_exam.setStyleSheet(
                "QPushButton { background-color: #FFF3E0; color: #E65100; "
                "border: 2px solid #FB8C00; font-weight: bold; border-radius: 6px; "
                "padding: 6px 14px; min-height: 28px; }"
                "QPushButton:hover { background-color: #FFE0B2; }"
            )
        else:
            self.btn_exam.setStyleSheet(Styles.WARNING)

        # 错题按钮
        if self.current_mode == "wrong":
            self.btn_wrong.setStyleSheet(
                "QPushButton { background-color: #FFEBEE; color: #E53935; "
                "border: 2px solid #E53935; font-weight: bold; border-radius: 6px; "
                "padding: 6px 14px; min-height: 28px; }"
                "QPushButton:hover { background-color: #FFCDD2; }"
            )
        else:
            self.btn_wrong.setStyleSheet(
                "QPushButton { color: #E53935; font-weight: bold; border: 1px solid #E53935; "
                "border-radius: 6px; padding: 6px 14px; min-height: 28px; }"
                "QPushButton:hover { background-color: #FFEBEE; }"
            )

        # 收藏按钮
        if self.current_mode == "favorite":
            self.btn_fav.setStyleSheet(
                "QPushButton { background-color: #FFF8E1; color: #FB8C00; "
                "border: 2px solid #FB8C00; font-weight: bold; border-radius: 6px; "
                "padding: 6px 14px; min-height: 28px; }"
                "QPushButton:hover { background-color: #FFECB3; }"
            )
        else:
            self.btn_fav.setStyleSheet(
                "QPushButton { color: #FB8C00; font-weight: bold; border: 1px solid #FB8C00; "
                "border-radius: 6px; padding: 6px 14px; min-height: 28px; }"
                "QPushButton:hover { background-color: #FFF8E1; }"
            )

    def _build_exam_bar(self):
        """考试信息栏"""
        self.exam_bar = QFrame()
        self.exam_bar.setStyleSheet(
            "QFrame { background-color: #FFF3E0; border: 1px solid #FFE0B2; }"
        )
        self.exam_bar.setFixedHeight(44)
        self.exam_bar.setVisible(False)

        h = QHBoxLayout(self.exam_bar)
        h.setContentsMargins(14, 0, 14, 0)

        self.exam_icon = QLabel("⏱")
        self.exam_icon.setStyleSheet("font-size: 18pt; background: transparent; border: none;")
        h.addWidget(self.exam_icon)

        self.exam_time_label = QLabel("剩余时间：--:--")
        self.exam_time_label.setStyleSheet(
            "font-size: 14pt; font-weight: bold; color: #E65100; "
            "background: transparent; border: none;"
        )
        h.addWidget(self.exam_time_label)

        self.exam_progress = QProgressBar()
        self.exam_progress.setFixedWidth(200)
        self.exam_progress.setTextVisible(False)
        self.exam_progress.setStyleSheet(
            "QProgressBar { border-radius: 6px; background: #FFE0B2; height: 10px; }"
            "QProgressBar::chunk { background: #FB8C00; border-radius: 5px; }"
        )
        h.addWidget(self.exam_progress)

        h.addStretch()

        self.exam_answered_label = QLabel("已答 0/0")
        self.exam_answered_label.setStyleSheet(
            "color: #E65100; font-size: 10pt; background: transparent; border: none;"
        )
        h.addWidget(self.exam_answered_label)

        # 暂停按钮
        self.btn_pause_exam = QPushButton("⏸ 暂停")
        self.btn_pause_exam.setStyleSheet(
            "QPushButton { background-color: #FF9800; color: white; border: none; "
            "font-weight: bold; border-radius: 6px; padding: 6px 14px; min-height: 28px; }"
            "QPushButton:hover { background-color: #F57C00; }"
        )
        self.btn_pause_exam.clicked.connect(self._toggle_exam_pause)
        h.addWidget(self.btn_pause_exam)

        self.btn_submit_exam = QPushButton("交卷")
        self.btn_submit_exam.setStyleSheet(Styles.DANGER)
        self.btn_submit_exam.clicked.connect(self._submit_exam)
        h.addWidget(self.btn_submit_exam)

    def _build_bottombar(self):
        """底部状态栏 - 进度信息 + GitHub 链接"""
        self.bottombar = QFrame()
        self.bottombar.setStyleSheet(
            "QFrame { background-color: #FFFFFF; border-top: 1px solid #E0E0E0; }"
        )
        self.bottombar.setFixedHeight(42)
        h = QHBoxLayout(self.bottombar)
        h.setContentsMargins(14, 0, 14, 0)

        h.addStretch()

        self.lbl_progress = QLabel("0 / 0")
        self.lbl_progress.setStyleSheet(
            "font-size: 11pt; color: #546E7A; background: transparent; border: none;"
        )
        h.addWidget(self.lbl_progress)

        h.addSpacing(20)

        self.lbl_pos = QLabel("第 1 题")
        self.lbl_pos.setStyleSheet(
            "font-size: 12pt; font-weight: bold; color: #3F51B5; "
            "background: transparent; border: none;"
        )
        h.addWidget(self.lbl_pos)

        h.addSpacing(20)

        self.lbl_hint = QLabel("")
        self.lbl_hint.setStyleSheet(
            "font-size: 10pt; color: #43A047; background: transparent; border: none;"
        )
        h.addWidget(self.lbl_hint)

        h.addStretch()

        # ── GitHub 链接（底栏最右，与"第 X 题"同一行）──
        self.github_label = QLabel(
            '<a href="https://github.com/linglingsi00/smart-quiz-system" '
            'style="color:#3F51B5; text-decoration:none;">点亮start：🔗 GitHub</a>'
        )
        self.github_label.setOpenExternalLinks(True)  # 点击用系统默认浏览器打开
        self.github_label.setToolTip("点击访问本项目的 GitHub 仓库")
        self.github_label.setStyleSheet(
            "background: transparent; border: none; font-size: 10pt;"
        )
        h.addWidget(self.github_label)

        from config import APP_VERSION
        self.version_label = QLabel(f"v{APP_VERSION}")
        self.version_label.setStyleSheet(
            "background: transparent; border: none; font-size: 9pt; color: #90A4AE;"
        )
        h.addWidget(self.version_label)
        h.addSpacing(12)
        h.addWidget(self.github_label)

    def _build_sidebar(self):
        """右侧面板 - 统计 + 题库 + 考试记录 + 搜索"""
        self.sidebar = QTabWidget()
        self.sidebar.setMinimumWidth(220)

        # 统计
        stat_w = QWidget()
        sl = QVBoxLayout(stat_w)
        sl.setContentsMargins(8, 8, 8, 8)
        self.stats_label = QLabel()
        self.stats_label.setAlignment(Qt.AlignTop)
        self.stats_label.setWordWrap(True)
        self.stats_label.setStyleSheet("background: transparent; border: none;")
        sl.addWidget(self.stats_label)
        report_btn = QPushButton("📊 学习报告")
        report_btn.clicked.connect(self.show_report)
        sl.addWidget(report_btn)
        sl.addStretch()
        reset_btn = QPushButton("重置进度")
        reset_btn.setStyleSheet(Styles.DANGER)
        reset_btn.clicked.connect(self.on_reset)
        sl.addWidget(reset_btn)
        self.sidebar.addTab(stat_w, "统计")

        # 题库
        bank_w = QWidget()
        bl = QVBoxLayout(bank_w)
        bl.setContentsMargins(8, 8, 8, 8)
        self.bank_list = QListWidget()
        self.bank_list.itemClicked.connect(self.on_bank_list_click)
        bl.addWidget(self.bank_list)
        bbtns = QHBoxLayout()
        bbtns.setSpacing(4)
        for text, slot in [("新建", self.on_new_bank), ("重命名", self.on_rename_bank),
                           ("删除", self.on_del_bank)]:
            b = QPushButton(text)
            b.clicked.connect(slot)
            bbtns.addWidget(b)
        bl.addLayout(bbtns)
        imp_btn = QPushButton("📂 导入文件")
        imp_btn.setStyleSheet(Styles.WARNING)
        imp_btn.clicked.connect(self.on_import_file)
        bl.addWidget(imp_btn)
        bl.addStretch()
        self.sidebar.addTab(bank_w, "题库")

        # ── 新增：考试记录标签页 ──
        self.exam_record_panel = ExamRecordPanel(self.data_manager, self)
        self.sidebar.addTab(self.exam_record_panel, "考试记录")

        # 搜索
        search_w = QWidget()
        scl = QVBoxLayout(search_w)
        scl.setContentsMargins(8, 8, 8, 8)
        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("题目关键词...")
        self.search_input.returnPressed.connect(self.do_keyword_search)
        search_row.addWidget(self.search_input)
        sb = QPushButton("搜索")
        sb.setStyleSheet(Styles.PRIMARY)
        sb.clicked.connect(self.do_keyword_search)
        search_row.addWidget(sb)
        scl.addLayout(search_row)
        scl.addWidget(QLabel("双击跳转："))
        self.search_list = QListWidget()
        self.search_list.itemDoubleClicked.connect(self.on_search_click)
        scl.addWidget(self.search_list)
        scl.addStretch()
        self.sidebar.addTab(search_w, "搜索")

    def setup_menu(self):
        mb = self.menuBar()

        fm = mb.addMenu("文件")
        fm.addAction("导入备份", self.on_import_data)
        fm.addAction("导出备份", self.on_export_data)
        fm.addSeparator()
        fm.addAction("退出", self.close)

        sm = mb.addMenu("设置")
        sm.addAction("🤖 AI 引擎配置", self.on_ai_config)
        sm.addAction("清除缓存", self.on_clear_cache)

        hm = mb.addMenu("帮助")
        hm.addAction("关于", self.on_about)

        # 运行日志：菜单栏顶级项，位于"帮助"与"赞助"之间
        mb.addAction("📜 运行日志", self.show_log_dialog)

        # 赞助：菜单栏顶级项，紧跟其后，点击直接弹窗
        mb.addAction("❤ 赞助", self.show_donate_dialog)

    def _install_shortcuts(self):
        """快捷键"""
        QShortcut(QKeySequence(Qt.Key_Left), self, self.go_prev)
        QShortcut(QKeySequence(Qt.Key_Right), self, self.go_next)
        QShortcut(QKeySequence(Qt.Key_Return), self, self.card._submit)
        QShortcut(QKeySequence(Qt.Key_Enter), self, self.card._submit)
        QShortcut(QKeySequence(Qt.Key_F), self, lambda: self.toggle_fav(
            self.card.current_question.id if self.card.current_question else ""
        ))

        for i in range(4):
            QShortcut(QKeySequence(str(i + 1)), self, lambda idx=i: self._select_option(idx))

    def _select_option(self, idx):
        """数字键选择选项"""
        if self.card.radio_buttons and idx < len(self.card.radio_buttons):
            self.card.radio_buttons[idx].setChecked(True)
        elif self.card.check_boxes and idx < len(self.card.check_boxes):
            cb = self.card.check_boxes[idx]
            cb.setChecked(not cb.isChecked())

    # ========== 响应式布局处理 ==========
    def resizeEvent(self, event):
        """窗口缩放时自动调整三栏布局"""
        super().resizeEvent(event)
        width = self.width()

        if width < 800:
            # 窄窗口：隐藏左右栏
            self.left_panel.setVisible(False)
            self.sidebar.setVisible(False)
        elif width < 1200:
            # 中等窗口：左栏缩窄，右栏可见
            self.left_panel.setVisible(True)
            self.sidebar.setVisible(True)
            self.left_panel.setMaximumWidth(180)
        else:
            # 宽屏：完整三栏
            self.left_panel.setVisible(True)
            self.sidebar.setVisible(True)
            self.left_panel.setMaximumWidth(16777215)  # 取消最大宽度限制

    # ========== 数据加载 ==========
    def load_initial_data(self):
        self.refresh_bank_combo()
        self.refresh_bank_list()
        self.exam_record_panel.refresh()
        self.set_mode("practice")

    def refresh_all(self):
        self.refresh_bank_combo()
        self.refresh_bank_list()
        self.exam_record_panel.refresh()
        self.update_stats()
        self.update_display()

    def refresh_bank_combo(self):
        self.bank_combo.blockSignals(True)
        self.bank_combo.clear()
        banks = self.bank_manager.get_all_banks()
        cur_id = self.data_manager.user_progress.current_bank_id
        for i, b in enumerate(banks):
            self.bank_combo.addItem(f"{b['name']} ({b['question_count']}题)", b['id'])
            if b['id'] == cur_id:
                self.bank_combo.setCurrentIndex(i)
        self.bank_combo.blockSignals(False)

    def refresh_bank_list(self):
        self.bank_list.clear()
        for b in self.bank_manager.get_all_banks():
            txt = f"{b['name']} ({b['question_count']}题)"
            if b['accuracy'] > 0:
                txt += f"  {b['accuracy']}%"
            item = QListWidgetItem(txt)
            item.setData(Qt.UserRole, b['id'])
            self.bank_list.addItem(item)

    def update_stats(self):
        # 先清理可能的孤立错题
        self._cleanup_orphan_wrong_questions()
        self._cleanup_orphan_favorite_questions()

        bank = self.data_manager.get_current_bank()
        if not bank:
            self.stats_label.setText("暂无题库")
            return

        answered = sum(1 for q in bank.questions if q.user_answer is not None)
        wrong_n = len(self.data_manager.user_progress.wrong_questions.get(bank.id, []))
        fav_n = len(self.data_manager.user_progress.favorite_questions.get(bank.id, []))

        self.stats_label.setText(f"""
        <h3 style="color:#3F51B5">{bank.name}</h3>
        <table style="font-size:10pt; color:#37474F;">
        <tr><td>总题数</td><td><b>{bank.get_question_count()}</b></td></tr>
        <tr><td>已答题</td><td><b>{answered}</b></td></tr>
        <tr><td>正确数</td><td style="color:#43A047"><b>{bank.get_correct_count()}</b></td></tr>
        <tr><td>正确率</td><td><b>{bank.get_accuracy()}%</b></td></tr>
        <tr><td>错题</td><td style="color:#E53935"><b>{wrong_n}</b></td></tr>
        <tr><td>收藏</td><td style="color:#FB8C00"><b>{fav_n}</b></td></tr>
        </table>
        <hr>
        <p style="color:#90A4AE; font-size:8pt;">
        快捷键：1234选项 Enter提交 ←→翻题 F收藏
        </p>
        """)

        total_wrong = sum(len(v) for v in self.data_manager.user_progress.wrong_questions.values())
        total_fav = sum(len(v) for v in self.data_manager.user_progress.favorite_questions.values())
        self.btn_wrong.setText(f"📕 错题 ({total_wrong})")
        self.btn_fav.setText(f"⭐ 收藏 ({total_fav})")

        stats = self.quiz_engine.get_progress_stats()
        self.lbl_progress.setText(
            f"已答 {stats['answered']}/{stats['total']}  正确率 {stats['accuracy']}%"
        )
        self.lbl_pos.setText(f"第 {stats['current_index']} 题")

    def update_display(self):
        q = self.quiz_engine.get_current_question()
        if q:
            self.card.set_question(
                q,
                exam_mode=self.exam_active,
                fav_mode=(self.current_mode == "favorite"),
                show_fav_answer=getattr(self.card, 'show_fav_answers', False)
            )

    # ========== 练习/考试数据隔离 ==========
    def _save_practice_snapshot(self):
        """保存当前练习模式的答题状态快照"""
        bank = self.data_manager.get_current_bank()
        if not bank:
            return
        self._practice_snapshot = {}
        for q in bank.questions:
            self._practice_snapshot[q.id] = {
                "user_answer": q.user_answer,
                "is_correct": q.is_correct,
            }
        self._practice_bank_index = bank.current_question_index
        log.info("已保存练习模式快照（%d 题）", len(self._practice_snapshot))

    def _restore_practice_snapshot(self):
        """恢复练习模式的答题状态快照"""
        bank = self.data_manager.get_current_bank()
        if not bank or not self._practice_snapshot:
            return
        for q in bank.questions:
            if q.id in self._practice_snapshot:
                snap = self._practice_snapshot[q.id]
                q.user_answer = snap["user_answer"]
                q.is_correct = snap["is_correct"]
        bank.current_question_index = self._practice_bank_index
        self._practice_snapshot = {}
        self.data_manager.save_all_data()
        log.info("已恢复练习模式快照")

    # ========== 模式切换 ==========
    def set_mode(self, mode: str):
        # 如果正在考试中切换模式，先结束考试
        if self.exam_active and mode != "exam":
            self._end_exam(auto=False)

        self.auto_jump_timer.stop()
        self.lbl_hint.setText("")
        self.current_mode = mode

        mode_config = {
            "practice": ("📖 练习模式", "#3F51B5"),
            "wrong":    ("📕 错题本", "#E53935"),
            "favorite": ("⭐ 收藏夹", "#FB8C00"),
            "exam":     ("📝 考试中", "#E65100"),
        }
        label_text, color = mode_config.get(mode, ("练习", "#3F51B5"))
        self.mode_label.setText(label_text)
        self.mode_label.setStyleSheet(
            f"font-weight: bold; font-size: 11pt; color: {color}; "
            f"background: transparent; border: none;"
        )

        if mode == "practice":
            self.card.set_favorite_mode(False)
            bank = self.data_manager.get_current_bank()
            if bank:
                self.quiz_engine.set_mode("practice", bank.id)
                self.questions = bank.questions
                self.current_index = bank.current_question_index
        elif mode == "wrong":
            self.card.set_favorite_mode(False)
            self.quiz_engine.set_mode("wrong")
            self.questions = self.bank_manager.get_wrong_questions()
            self.current_index = 0
            for q in self.questions:
                q.user_answer = None
                q.is_correct = None
        elif mode == "favorite":
            # ★ 先清理孤立的收藏ID（题目已删除但收藏记录还在）
            self._cleanup_orphan_favorite_questions()

            self.quiz_engine.set_mode("favorite")
            self.questions = self.bank_manager.get_favorite_questions()
            self.current_index = 0
            for q in self.questions:
                q.user_answer = None
                q.is_correct = None
            prev_show = getattr(self.card, 'show_fav_answers', False)
            self.card.set_favorite_mode(True, show_answers=prev_show)

        self.quiz_engine.current_questions = self.questions
        self.quiz_engine.current_question_index = self.current_index

        self.nav_panel.set_questions(self.questions, self.current_index)
        self._update_mode_buttons()
        self.update_display()
        self.update_stats()

    # ========== 考试模式（完全数据隔离） ==========
    def _start_exam_setup(self):
        bank = self.data_manager.get_current_bank()
        if not bank or bank.get_question_count() == 0:
            QMessageBox.warning(self, "提示", "当前题库为空，无法考试")
            return

        dlg = ExamSetupDialog(bank.name, bank.get_question_count(), self)
        if dlg.exec_() != QDialog.Accepted:
            return

        minutes = dlg.exam_minutes

        # ── 关键：保存练习模式快照 ──
        self._save_practice_snapshot()

        # 初始化考试
        self.exam_active = True
        self.exam_total_seconds = minutes * 60
        self.exam_remaining = self.exam_total_seconds
        self.exam_start_time = time.time()
        self._exam_answers = {}
        self.exam_paused = False
        self.exam_pause_start = 0
        self.exam_total_paused = 0

        # 考试模式下，临时清空题目的作答状态（不影响练习快照）
        for q in bank.questions:
            q.user_answer = None
            q.is_correct = None

        self.quiz_engine.set_mode("practice", bank.id)
        self.questions = bank.questions
        self.current_index = 0
        self.quiz_engine.current_questions = self.questions
        self.quiz_engine.current_question_index = 0
        self.current_mode = "exam"

        # UI
        self.mode_label.setText("📝 考试中")
        self.mode_label.setStyleSheet(
            "font-weight: bold; font-size: 11pt; color: #E65100; "
            "background: transparent; border: none;"
        )
        self.exam_bar.setVisible(True)
        self.exam_progress.setMaximum(self.exam_total_seconds)
        self.exam_progress.setValue(self.exam_total_seconds)

        # 禁用干扰按钮
        self.btn_practice.setEnabled(False)
        self.btn_exam.setEnabled(False)
        self.btn_wrong.setEnabled(False)
        self.btn_fav.setEnabled(False)
        self.bank_combo.setEnabled(False)

        self.exam_timer.start()
        self._update_mode_buttons()

        self.nav_panel.set_questions(self.questions, self.current_index)
        self.update_display()
        self._update_exam_info()

    def _exam_tick(self):
        """每秒更新倒计时"""
        self.exam_remaining -= 1
        if self.exam_remaining <= 0:
            self._submit_exam(auto=True)
            return

        m, s = divmod(self.exam_remaining, 60)
        self.exam_time_label.setText(f"剩余时间：{m:02d}:{s:02d}")
        self.exam_progress.setValue(self.exam_remaining)

        if self.exam_remaining <= 60:
            self.exam_time_label.setStyleSheet(
                "font-size: 14pt; font-weight: bold; color: #E53935; "
                "background: transparent; border: none;"
            )
            self.exam_bar.setStyleSheet(
                "QFrame { background-color: #FFEBEE; border: 1px solid #EF9A9A; }"
            )

        self._update_exam_info()

    def _update_exam_info(self):
        answered = sum(1 for q in self.questions if q.user_answer is not None)
        total = len(self.questions)
        self.exam_answered_label.setText(f"已答 {answered}/{total}")

    def _toggle_exam_pause(self):
        """切换考试暂停/恢复状态"""
        if not self.exam_active:
            return

        if not self.exam_paused:
            # ── 暂停 ──
            self.exam_paused = True
            self.exam_pause_start = time.time()
            self.exam_timer.stop()

            self.btn_pause_exam.setText("▶ 继续")
            self.btn_pause_exam.setStyleSheet(
                "QPushButton { background-color: #4CAF50; color: white; border: none; "
                "font-weight: bold; border-radius: 6px; padding: 6px 14px; min-height: 28px; }"
                "QPushButton:hover { background-color: #388E3C; }"
            )
            self.exam_time_label.setText("⏸ 已暂停")
            self.exam_time_label.setStyleSheet(
                "font-size: 14pt; font-weight: bold; color: #FF9800; "
                "background: transparent; border: none;"
            )

            # 暂停时禁用答题
            self.card.setEnabled(False)
            self.card.setStyleSheet(
                "QFrame { background-color: #F5F5F5; border: 1px solid #E0E0E0; "
                "border-radius: 12px; opacity: 0.5; }"
            )

            log.info("考试已暂停")
        else:
            # ── 恢复 ──
            self.exam_paused = False
            pause_duration = int(time.time() - self.exam_pause_start)
            self.exam_total_paused += pause_duration

            self.btn_pause_exam.setText("⏸ 暂停")
            self.btn_pause_exam.setStyleSheet(
                "QPushButton { background-color: #FF9800; color: white; border: none; "
                "font-weight: bold; border-radius: 6px; padding: 6px 14px; min-height: 28px; }"
                "QPushButton:hover { background-color: #F57C00; }"
            )
            self.exam_time_label.setStyleSheet(
                "font-size: 14pt; font-weight: bold; color: #E65100; "
                "background: transparent; border: none;"
            )

            # 恢复答题
            self.card.setEnabled(True)
            self.card.setStyleSheet(Styles.CARD_ELEVATED)

            self.exam_timer.start()
            log.info("考试已恢复（暂停了 %d 秒）", pause_duration)

    def _submit_exam(self, auto=False):
        """交卷"""
        if not self.exam_active:
            return

        # 如果处于暂停状态，先恢复（以正确计算时间）
        if self.exam_paused:
            self.exam_paused = False
            self.exam_total_paused += int(time.time() - self.exam_pause_start)
            self.exam_timer.stop()

        if not auto:
            unanswered = sum(1 for q in self.questions if q.user_answer is None)
            if unanswered > 0:
                reply = QMessageBox.question(
                    self, "确认交卷",
                    f"还有 {unanswered} 题未作答，确定交卷吗？",
                    QMessageBox.Yes | QMessageBox.No
                )
                if reply != QMessageBox.Yes:
                    return

        self._end_exam(auto=auto)

    def _end_exam(self, auto=False):
        """结束考试：判卷 → 保存记录 → 恢复练习 → 显示结果"""
        self.exam_timer.stop()
        self.exam_active = False

        bank = self.data_manager.get_current_bank()
        bank_name = bank.name if bank else "未知题库"
        bank_id = bank.id if bank else ""

        # 判卷
        total = len(self.questions)
        answered = 0
        correct = 0
        wrong = 0
        question_records = []

        for q in self.questions:
            qr = ExamQuestionRecord(
                question_id=q.id,
                question_text=q.question_text,
                question_type=q.question_type,
                options=q.options[:] if q.options else [],
                correct_answer=q.correct_answer,
                explanation=q.explanation,
                user_answer=q.user_answer,
                is_correct=None,
            )

            if q.user_answer is not None:
                answered += 1
                is_right = self.quiz_engine._check_answer(q, q.user_answer)
                q.is_correct = is_right
                qr.is_correct = is_right
                if is_right:
                    correct += 1
                else:
                    wrong += 1
                    # 加入错题本
                    if bank:
                        self.data_manager.user_progress.add_wrong_question(bank.id, q.id)
            else:
                qr.is_correct = None

            question_records.append(qr)

        unanswered = total - answered
        accuracy = (correct / total * 100) if total > 0 else 0

        # 如果当前处于暂停状态，先计算暂停时长
        if self.exam_paused:
            self.exam_total_paused += int(time.time() - self.exam_pause_start)
            self.exam_paused = False

        elapsed = int(time.time() - self.exam_start_time) - self.exam_total_paused
        elapsed = max(0, elapsed)
        em, es = divmod(elapsed, 60)
        time_used = f"{em}分{es}秒"

        # ── 保存考试记录 ──
        exam_record = ExamRecord(
            exam_id=str(uuid.uuid4()),
            exam_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            bank_id=bank_id,
            bank_name=bank_name,
            total=total,
            answered=answered,
            correct=correct,
            wrong=wrong,
            unanswered=unanswered,
            accuracy=round(accuracy, 1),
            time_used=time_used,
            question_records=question_records,
        )
        self.data_manager.user_progress.add_exam_record(exam_record)
        self.data_manager.save_all_data()

        # ── 关键：恢复练习模式数据快照 ──
        self._restore_practice_snapshot()

        # ★ 修复：如果处于暂停状态，先恢复卡片可用性
        # if self.exam_paused:
        #     self.exam_paused = False
        #     self.exam_total_paused += int(time.time() - self.exam_pause_start)
        # 确保卡片可用（防止暂停状态残留）
        self.card.setEnabled(True)
        self.card.setStyleSheet(Styles.CARD_ELEVATED)
        self.btn_pause_exam.setText("⏸ 暂停")

        # 恢复UI
        self.exam_bar.setVisible(False)
        self.btn_practice.setEnabled(True)
        self.btn_exam.setEnabled(True)
        self.btn_wrong.setEnabled(True)
        self.btn_fav.setEnabled(True)
        self.bank_combo.setEnabled(True)
        self.exam_time_label.setStyleSheet(
            "font-size: 14pt; font-weight: bold; color: #E65100; "
            "background: transparent; border: none;"
        )
        self.exam_bar.setStyleSheet(
            "QFrame { background-color: #FFF3E0; border: 1px solid #FFE0B2; }"
        )

        # 刷新考试记录面板
        self.exam_record_panel.refresh()

        # 构造结果
        results = {
            "total": total,
            "answered": answered,
            "correct": correct,
            "wrong": wrong,
            "unanswered": unanswered,
            "accuracy": accuracy,
            "time_used": time_used,
            "question_records": [
                {
                    "question_text": qr.question_text,
                    "question_type": qr.question_type,
                    "options": qr.options,
                    "correct_answer": qr.correct_answer,
                    "explanation": qr.explanation,
                    "user_answer": qr.user_answer,
                    "is_correct": qr.is_correct,
                }
                for qr in question_records
            ],
            "wrong_list": [],
        }

        # 显示结果对话框
        dlg = ExamResultDialog(results, self)
        dlg.exec_()

        # ── 关键：关闭结果弹窗后回到练习模式（不会显示考试答案） ──
        self.set_mode("practice")

    # ========== 导航 ==========
    def jump_to(self, idx):
        self.auto_jump_timer.stop()
        self.lbl_hint.setText("")
        if self.quiz_engine.jump_to_question(idx):
            self.current_index = idx
            self.update_display()
            self.nav_panel.update_current(idx)
            if not self.exam_active:
                self.update_stats()

    def go_prev(self):
        self.auto_jump_timer.stop()
        self.lbl_hint.setText("")
        if self.quiz_engine.prev_question():
            self.current_index = self.quiz_engine.current_question_index
            self.update_display()
            self.nav_panel.update_current(self.current_index)
            if not self.exam_active:
                self.update_stats()

    def go_next(self):
        self.auto_jump_timer.stop()
        self.lbl_hint.setText("")
        if self.quiz_engine.next_question():
            self.current_index = self.quiz_engine.current_question_index
            self.update_display()
            self.nav_panel.update_current(self.current_index)
            if not self.exam_active:
                self.update_stats()

    def _auto_jump_next(self):
        self.lbl_hint.setText("")
        if self.current_mode == "wrong":
            self._refresh_wrong_and_continue()
        else:
            if self.quiz_engine.next_question():
                self.current_index = self.quiz_engine.current_question_index
                self.update_display()
                self.nav_panel.update_current(self.current_index)
                self.update_stats()

    def _refresh_wrong_and_continue(self):
        # ★ 新增：先清理已不在题库中的孤立错题ID
        self._cleanup_orphan_wrong_questions()

        new_wrong = self.bank_manager.get_wrong_questions()
        for q in new_wrong:
            q.user_answer = None
            q.is_correct = None

        self.quiz_engine.current_questions = new_wrong
        self.questions = new_wrong

        if not new_wrong:
            self.nav_panel.set_questions([], 0)
            self.update_stats()
            QMessageBox.information(self, "🎉 恭喜", "错题本已清空！")
            self.set_mode("practice")
            return

        if self.current_index >= len(new_wrong):
            self.current_index = max(0, len(new_wrong) - 1)
        self.quiz_engine.current_question_index = self.current_index
        self.nav_panel.set_questions(self.questions, self.current_index)
        self.update_display()
        self.update_stats()

    # ========== 作答处理 ==========
    def on_answer(self, user_answer):
        # ── 考试模式：只记录答案到临时存储，不判对错，不显示反馈 ──
        if self.exam_active:
            q = self.quiz_engine.get_current_question()
            if q:
                q.user_answer = user_answer
                self._exam_answers[q.id] = user_answer
                # 更新题号面板颜色
                self.nav_panel.set_questions(self.questions, self.current_index)
                self._update_exam_info()
                # 考试模式自动跳下一题
                if self.quiz_engine.next_question():
                    self.current_index = self.quiz_engine.current_question_index
                    self.nav_panel.update_current(self.current_index)
                    self.update_display()
            return

        # ── 练习模式：正常判题 ──
        result = self.quiz_engine.submit_answer(user_answer)
        if "error" in result:
            return

        is_correct = result["is_correct"]

        # 错题本模式：答对移除
        if self.current_mode == "wrong" and is_correct:
            q = self.quiz_engine.get_current_question()
            if q:
                self._remove_wrong(q.id)

        self.update_display()
        self.nav_panel.set_questions(self.questions, self.current_index)
        self.update_stats()

        if is_correct:
            self.lbl_hint.setText("✅ 正确！即将跳转…")
            self.lbl_hint.setStyleSheet(
                "color: #43A047; font-size: 10pt; background: transparent; border: none;"
            )
            self.auto_jump_timer.start(1000)
        else:
            self.lbl_hint.setText("❌ 答错了，请查看解析")
            self.lbl_hint.setStyleSheet(
                "color: #E53935; font-size: 10pt; background: transparent; border: none;"
            )

    def _remove_wrong(self, qid: str):
        """从所有题库的错题列表中移除该题"""
        removed = False
        for bank_id, ids in list(self.data_manager.user_progress.wrong_questions.items()):
            if qid in ids:
                self.data_manager.user_progress.remove_wrong_question(bank_id, qid)
                log.info("错题移除: bank=%s, q=%s", bank_id[:8], qid[:8])
                removed = True
                # 不break，遍历所有bank确保彻底移除
        if removed:
            self.data_manager.save_user_progress()
            # 立即刷新错题计数
            self._refresh_wrong_count()

    def _refresh_wrong_count(self):
        """刷新错题按钮上的计数"""
        total_wrong = sum(len(v) for v in self.data_manager.user_progress.wrong_questions.values())
        self.btn_wrong.setText(f"📕 错题 ({total_wrong})")

    def _cleanup_orphan_wrong_questions(self):
        """清理孤立的错题ID（题目已被删除但错题记录还在的情况）"""
        progress = self.data_manager.user_progress
        cleaned = False
        for bank_id in list(progress.wrong_questions.keys()):
            if bank_id not in self.data_manager.question_banks:
                # 整个题库已删除，清空其错题记录
                del progress.wrong_questions[bank_id]
                cleaned = True
                continue
            bank = self.data_manager.question_banks[bank_id]
            valid_ids = {q.id for q in bank.questions}
            orphans = [qid for qid in progress.wrong_questions[bank_id] if qid not in valid_ids]
            for qid in orphans:
                progress.wrong_questions[bank_id].remove(qid)
                cleaned = True
            # 清空空列表
            if not progress.wrong_questions[bank_id]:
                del progress.wrong_questions[bank_id]
                cleaned = True
        if cleaned:
            self.data_manager.save_user_progress()
            log.info("已清理孤立错题记录")

    def _cleanup_orphan_favorite_questions(self):
        """清理孤立的收藏ID（题目已删除但收藏记录还在）"""
        progress = self.data_manager.user_progress
        cleaned = False
        for bank_id in list(progress.favorite_questions.keys()):
            if bank_id not in self.data_manager.question_banks:
                del progress.favorite_questions[bank_id]
                cleaned = True
                continue
            bank = self.data_manager.question_banks[bank_id]
            valid_ids = {q.id for q in bank.questions}
            orphans = [qid for qid in progress.favorite_questions[bank_id] if qid not in valid_ids]
            for qid in orphans:
                progress.favorite_questions[bank_id].remove(qid)
                cleaned = True
            if not progress.favorite_questions[bank_id]:
                del progress.favorite_questions[bank_id]
                cleaned = True
        if cleaned:
            self.data_manager.save_user_progress()
            log.info("已清理孤立收藏记录")

    def toggle_fav(self, qid):
        if not qid:
            return
        self.quiz_engine.toggle_favorite(qid)

        # ★ 收藏夹模式下：取消收藏后从列表中移除该题
        if self.current_mode == "favorite":
            self._refresh_favorite_list()
            return

        self.update_display()
        self.nav_panel.set_questions(self.questions, self.current_index)
        self.update_stats()

    def _refresh_favorite_list(self):
        """收藏夹模式下刷新列表（取消收藏后移除题目）"""
        new_favorites = self.bank_manager.get_favorite_questions()

        # 进入收藏夹时答题状态重置
        for q in new_favorites:
            q.user_answer = None
            q.is_correct = None

        self.quiz_engine.current_questions = new_favorites
        self.questions = new_favorites

        if not new_favorites:
            # 收藏夹已清空
            self.nav_panel.set_questions([], 0)
            self.current_index = 0
            self.quiz_engine.current_question_index = 0
            self.update_stats()
            self.card.feedback_frame.setVisible(False)
            self.card.question_text.setText("")
            self.card.type_label.setText("")
            self.card._clear_layout(self.card.options_layout)
            self.card._clear_layout(self.card.answer_layout)
            QMessageBox.information(self, "提示", "收藏夹已清空！")
            self.set_mode("practice")
            return

        # 防止索引越界
        if self.current_index >= len(new_favorites):
            self.current_index = max(0, len(new_favorites) - 1)

        self.quiz_engine.current_question_index = self.current_index
        self.nav_panel.set_questions(self.questions, self.current_index)
        self.update_display()
        self.update_stats()

    # ========== 题库管理 ==========
    def on_bank_changed(self, idx):
        if idx >= 0:
            bid = self.bank_combo.itemData(idx)
            if bid:
                self.bank_manager.switch_bank(bid)
                self.set_mode("practice")

    def on_bank_list_click(self, item):
        bid = item.data(Qt.UserRole)
        self.bank_manager.switch_bank(bid)
        self.refresh_bank_combo()
        self.set_mode("practice")

    def on_new_bank(self):
        name, ok = QInputDialog.getText(self, "新建题库", "题库名称:")
        if ok and name:
            bid = self.bank_manager.create_bank(name)
            self.refresh_bank_combo()
            self.refresh_bank_list()
            for i in range(self.bank_combo.count()):
                if self.bank_combo.itemData(i) == bid:
                    self.bank_combo.setCurrentIndex(i)
                    break

    def on_rename_bank(self):
        items = self.bank_list.selectedItems()
        if not items:
            QMessageBox.warning(self, "提示", "请先选择题库")
            return
        bid = items[0].data(Qt.UserRole)
        bank = self.data_manager.question_banks.get(bid)
        if not bank:
            return
        new_name, ok = QInputDialog.getText(self, "重命名", "新名称:", text=bank.name)
        if ok and new_name:
            self.bank_manager.rename_bank(bid, new_name)
            self.refresh_bank_combo()
            self.refresh_bank_list()

    def on_del_bank(self):
        items = self.bank_list.selectedItems()
        if not items:
            QMessageBox.warning(self, "提示", "请先选择题库")
            return
        bid = items[0].data(Qt.UserRole)
        bank = self.data_manager.question_banks.get(bid)
        if not bank:
            return
        if QMessageBox.question(
            self, "确认", f"删除题库「{bank.name}」？",
            QMessageBox.Yes | QMessageBox.No
        ) == QMessageBox.Yes:
            self.bank_manager.delete_bank(bid)
            self.refresh_bank_combo()
            self.refresh_bank_list()
            self.set_mode("practice")

    # ========== 文件导入 ==========
    def on_import_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "选择文件", "",
            "支持的文件 (*.pdf *.docx *.txt *.png *.jpg *.jpeg);;所有 (*.*)"
        )
        if not path:
            return


        # ── 带取消功能的进度条 ──
        self._import_cancelled = False

        prog = QProgressDialog("准备中…", "取消导入", 0, 100, self)
        prog.setWindowTitle("导入题库")
        prog.setWindowModality(Qt.WindowModal)
        prog.setMinimumDuration(0)
        prog.setAutoClose(False)
        prog.setAutoReset(False)
        # ★ 关键修复：只在用户明确点击取消按钮时才设置标志
        prog.canceled.connect(self._on_import_cancel)
        prog.show()
        QApplication.processEvents()

        try:
            def cb(p, msg):
                # ★ 先检查是否被取消
                if self._import_cancelled:
                    raise InterruptedError("用户取消导入")
                prog.setValue(p)
                prog.setLabelText(msg)
                QApplication.processEvents()
                # ★ processEvents后再次检查（因为processEvents可能触发canceled信号）
                if self._import_cancelled:
                    raise InterruptedError("用户取消导入")

            questions = import_service.import_file(path, progress_cb=cb)
            # ★ 关键修复：先断开信号再关闭，防止close()触发canceled
            prog.canceled.disconnect(self._on_import_cancel)
            prog.close()

            if self._import_cancelled:
                QMessageBox.information(self, "已取消", "导入已取消。")
                return

            if not questions:
                QMessageBox.warning(self, "提示", "未提取到题目")
                return

            dicts = [q.to_dict() for q in questions]
            raw_text = ""
            try:
                ext = os.path.splitext(path)[1].lower()
                if ext == '.txt':
                    for enc in ['utf-8', 'gbk', 'gb2312', 'latin-1']:
                        try:
                            with open(path, 'r', encoding=enc) as f:
                                raw_text = f.read()
                            break
                        except (UnicodeDecodeError, UnicodeError):
                            continue
            except Exception:
                pass
            dlg = QuestionCorrectionDialog(dicts, raw_text, self)
            if dlg.exec_() == QDialog.Accepted:
                corrected = dlg.get_corrected_questions()
                self._save_imported(path, corrected)

        except InterruptedError:
            try:
                prog.canceled.disconnect(self._on_import_cancel)
            except (TypeError, RuntimeError):
                pass
            prog.close()
            QMessageBox.information(self, "已取消", "导入已取消。")
        except Exception as e:
            try:
                prog.canceled.disconnect(self._on_import_cancel)
            except (TypeError, RuntimeError):
                pass
            prog.close()
            log.exception("导入失败")
            QMessageBox.critical(self, "导入失败", str(e))

    def _on_import_cancel(self):
        """用户点击取消按钮时触发"""
        self._import_cancelled = True

    def _ask_format_method(self):
        """弹出对话框让用户选择排版方式"""
        msg = QMessageBox(self)
        msg.setWindowTitle("选择排版方式")
        msg.setText("请选择题目排版方式：")
        msg.setInformativeText(
            "• 正则排版：速度快，无需网络，适合格式规范的题库\n"
            "• AI排版：更智能，适合格式混乱的题库（需要网络和AI配置）"
        )
        msg.setIcon(QMessageBox.Question)
        btn_regex = msg.addButton("正则排版", QMessageBox.ActionRole)
        btn_ai = msg.addButton("AI排版", QMessageBox.ActionRole)
        btn_cancel = msg.addButton("取消", QMessageBox.RejectRole)
        msg.setDefaultButton(btn_regex)
        msg.exec_()

        clicked = msg.clickedButton()
        if clicked == btn_regex:
            return 'regex'
        elif clicked == btn_ai:
            return 'ai'
        else:
            return None

    def _save_imported(self, path, questions):
        """保存导入的题目到题库"""
        default_name = os.path.splitext(os.path.basename(path))[0]
        name, ok = QInputDialog.getText(
            self, "创建题库",
            f"提取 {len(questions)} 题，输入题库名称:", text=default_name
        )
        if not ok or not name:
            return
        bid = self.bank_manager.create_bank(name)
        added = 0
        for q in questions:
            q_data = {
                "question_type": q.get("question_type", 1),
                "question_text": q.get("question_text", ""),
                "options": q.get("options", []),
                "correct_answer": q.get("correct_answer", ""),
                "explanation": q.get("explanation", ""),
            }
            # 传递图片引用（如果有）
            if q.get("images"):
                q_data["images"] = q.get("images", [])

            if self.bank_manager.add_question(bid, q_data):
                added += 1
        self.refresh_bank_combo()
        self.refresh_bank_list()
        for i in range(self.bank_combo.count()):
            if self.bank_combo.itemData(i) == bid:
                self.bank_combo.setCurrentIndex(i)
                break
        QMessageBox.information(self, "✓", f"导入 {added}/{len(questions)} 题")

    # ========== 搜索 ==========
    def do_keyword_search(self):
        kw = self.search_input.text().strip()
        if not kw:
            return
        results = self.bank_manager.search_questions(kw)
        self.search_list.clear()
        if not results:
            self.search_list.addItem("未找到")
        else:
            for r in results:
                item = QListWidgetItem(f"[{r['bank_name']}] {r['question_text'][:40]}")
                item.setData(Qt.UserRole, r)
                self.search_list.addItem(item)
        self.sidebar.setCurrentIndex(3)  # 跳到搜索标签

    def on_search_click(self, item):
        r = item.data(Qt.UserRole)
        if not r:
            return
        self.bank_manager.switch_bank(r['bank_id'])
        self.refresh_bank_combo()
        self.set_mode("practice")
        bank = self.data_manager.get_current_bank()
        if bank:
            for i, q in enumerate(bank.questions):
                if q.id == r['question_id']:
                    self.jump_to(i)
                    break

    # ========== 其他 ==========
    def on_reset(self):
        bank = self.data_manager.get_current_bank()
        if not bank:
            return
        if QMessageBox.question(
            self, "确认", f"重置「{bank.name}」的所有进度？",
            QMessageBox.Yes | QMessageBox.No
        ) == QMessageBox.Yes:
            self.quiz_engine.reset_progress(bank.id)
            self.set_mode("practice")
            QMessageBox.information(self, "✓", "进度已重置")

    def show_report(self):
        rpt = statistics_service.generate_report(self.data_manager)
        html = f"""<h2 style="color:#3F51B5">📊 学习报告</h2>
        <p>总答题 {rpt['total_answered']}  |  正确 {rpt['total_correct']}  |
        正确率 <b>{rpt['overall_accuracy']}%</b></p><hr>
        <h3>题型分析</h3>"""
        for tn, st in rpt['by_type'].items():
            html += f"<p>{tn}：{st['correct']}/{st['answered']} ({st['accuracy']}%)</p>"
        if rpt['weakness_top20']:
            html += "<hr><h3>薄弱题目</h3>"
            for w in rpt['weakness_top20'][:10]:
                html += f"<p style='color:#E53935'>• {w['question_text']}</p>"
        QMessageBox.information(self, "学习报告", html)

    def on_ai_config(self):
        AIConfigDialog(self).exec_()

    def on_import_data(self):
        path, _ = QFileDialog.getOpenFileName(self, "选择备份", "", "JSON (*.json)")
        if path and self.data_manager.import_data(path):
            QMessageBox.information(self, "✓", "导入成功")
            self.load_initial_data()

    def on_export_data(self):
        path, _ = QFileDialog.getSaveFileName(self, "导出", "backup.json", "JSON (*.json)")
        if path:
            if self.data_manager.export_data(path):
                QMessageBox.information(self, "✓", f"已导出到 {path}")

    def on_clear_cache(self):
        from infra.cache import file_cache
        file_cache.clear_all()
        QMessageBox.information(self, "✓", "缓存已清除")

    def on_about(self):
        QMessageBox.about(self, "关于", """
        <h2 style="color:#3F51B5">智能答题系统 v4.0</h2>
        <p><b>核心特性</b></p>
        <ul>
        <li>🤖 双AI引擎（OCR + 在线搜题，独立配置）</li>
        <li>📝 拟真考试（倒计时、自动交卷、成绩报告）</li>
        <li>📋 一键复制整题</li>
        <li>🔒 练习/考试数据完全隔离</li>
        <li>📊 考试记录持久化存储</li>
        <li>✅ 答对自动跳转 / 答错停留查看解析</li>
        <li>📕 错题本答对自动移除</li>
        <li>🎨 响应式三栏布局（自动适配窗口大小）</li>
        <li>⌨ 快捷键 1234/Enter/←→/F</li>
        </ul>
        <p style="color:#90A4AE">By linglingsi </p>
        """)

    def show_log_dialog(self):
        from ui.log_dialog import LogViewerDialog
        if getattr(self, '_log_dialog', None) is None:
            self._log_dialog = LogViewerDialog(self)
        self._log_dialog.show()
        self._log_dialog.raise_()
        self._log_dialog.activateWindow()

    def show_donate_dialog(self):
        from ui.donate_dialog import DonateDialog
        DonateDialog(self).exec_()

    def closeEvent(self, event):
        if self.exam_active:
            reply = QMessageBox.question(
                self, "考试进行中",
                "考试尚未结束，退出将自动交卷。确定退出？",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply != QMessageBox.Yes:
                event.ignore()
                return
            self._end_exam(auto=True)

        self.auto_jump_timer.stop()
        self.exam_timer.stop()

        # ── 停止所有后台线程 ──
        if hasattr(self, '_bg_threads'):
            for thread in self._bg_threads:
                if thread and thread.isRunning():
                    log.info("正在停止后台线程...")
                    thread.quit()
                    if not thread.wait(3000):  # 等待3秒
                        log.warning("线程未响应，强制终止")
                        thread.terminate()
                        thread.wait(1000)
            self._bg_threads.clear()

        self.data_manager.save_all_data()
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    app.setStyleSheet(GLOBAL_STYLE)
    app.setApplicationName("智能答题系统")
    font = QFont("Microsoft YaHei", 10)
    app.setFont(font)

    # ── 挂接实时日志捕获（在主窗口创建前，捕获更完整）──
    from ui.log_dialog import install_log_capture
    install_log_capture()

    # ── 首次启动协议确认 ──
    if not ensure_agreement():
        sys.exit(0)

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()