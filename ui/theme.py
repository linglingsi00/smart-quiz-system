# ui/theme.py — 统一视觉设计系统 v6.0
# 设计基调：现代 · 轻量 · 清爽 · 柔和 · 留白足 · 克制中性 · 微动效
# 排版层级：32 / 24 / 20 / 16 / 14 / 12 + 对应行高
from PyQt5.QtGui import QFont, QColor, QLinearGradient
from PyQt5.QtWidgets import QGraphicsDropShadowEffect
from PyQt5.QtCore import Qt


# ═══════════════════════════════════════════════════
#  COLORS — 色彩体系（专业 · 付费感 · 柔和）
# ═══════════════════════════════════════════════════
class Colors:
    # ── 品牌主色 (Primary) — 沉稳专业的靛蓝 ──
    PRIMARY            = "#5B6CFF"   # 主色（更鲜亮一点，有付费感）
    PRIMARY_HOVER      = "#7A8BFF"   # 悬停
    PRIMARY_PRESSED    = "#4454D9"   # 按下
    PRIMARY_LIGHT      = "#EEF0FF"   # 浅底色（选中/高亮背景）
    PRIMARY_SUBTLE     = "#F5F6FE"   # 极浅底色
    PRIMARY_GRADIENT_START = "#5B6CFF"
    PRIMARY_GRADIENT_END   = "#7B8CFF"

    # ── 辅助色 (Semantic) ──
    SUCCESS            = "#22C55E"   # 成功绿
    SUCCESS_HOVER      = "#3EDD72"
    SUCCESS_LIGHT      = "#ECFDF3"
    SUCCESS_BORDER     = "#BBF0CA"

    WARNING            = "#F59E0B"   # 警告橙
    WARNING_HOVER      = "#FBB138"
    WARNING_LIGHT      = "#FFFBEB"
    WARNING_BORDER     = "#FDE6A8"

    DANGER             = "#EF4444"   # 危险红
    DANGER_HOVER       = "#F56363"
    DANGER_LIGHT       = "#FEF2F2"
    DANGER_BORDER      = "#FCC8C5"

    INFO               = "#0EA5E9"   # 信息蓝
    INFO_HOVER         = "#38BDF8"
    INFO_LIGHT         = "#F0FAFE"
    INFO_BORDER        = "#BAE6FD"

    # ── 中性色 (Neutral / Surface) ──
    APP_BG             = "#F5F6FA"   # 全局应用背景（冷调浅灰，干净）
    SURFACE            = "#FFFFFF"   # 卡片/面板
    SURFACE_HOVER      = "#F9FAFB"   # 悬停
    SURFACE_ALT        = "#F8F9FB"   # 交替底色（斑马纹等）
    SURFACE_RAISED     = "#FCFCFD"   # 微浮层

    # ── 文本色 (Text) — 严格层级 32/24/20/16/14/12 ──
    TEXT_PRIMARY       = "#0F172A"   # 主标题/核心文字（slate-900）
    TEXT_SECONDARY     = "#475569"   # 常规正文/次要信息（slate-600）
    TEXT_TERTIARY      = "#94A3B8"   # 占位/禁用/提示（slate-400）
    TEXT_INVERSE       = "#FFFFFF"   # 深色底上的反白文字

    # ── 边框 (Border) ──
    BORDER_LIGHTER     = "#F1F5F9"   # 极轻分割（卡片内部）
    BORDER_LIGHT       = "#E2E8F0"   # 轻边框（slate-200）
    BORDER_DEFAULT     = "#CBD5E1"   # 默认输入框/控件边框（slate-300）
    BORDER_STRONG      = "#94A3B8"   # 加深（hover/focus）

    # ── 分隔线 ──
    DIVIDER            = "#E2E8F0"


# ═══════════════════════════════════════════════════
#  TYPOGRAPHY — 排版层级 32/24/20/16/14/12
# ═══════════════════════════════════════════════════
class Typography:
    FONT_FAMILY = (
        '-apple-system, BlinkMacSystemFont, "Segoe UI", '
        '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", '
        '"Helvetica Neue", sans-serif'
    )
    FONT_MONO = '"Consolas", "Cascadia Code", "SF Mono", "Fira Code", monospace'

    # 字号层级（px）— 严格 32/24/20/16/14/12
    H1         = 32   # 页面大标题
    H2         = 24   # 区块标题
    H3         = 20   # 卡片标题
    BODY       = 16   # 正文标准
    CAPTION    = 14   # 说明文字/标签
    MICRO      = 12   # 极小文字/辅助标记

    # 对应行高（倍数）
    LINE_HEIGHTS = {
        32: 1.3,
        24: 1.35,
        20: 1.4,
        16: 1.55,
        14: 1.6,
        12: 1.65,
    }

    # 字重
    WEIGHT_REGULAR  = 400
    WEIGHT_MEDIUM   = 500
    WEIGHT_SEMIBOLD = 600
    WEIGHT_BOLD     = 700

    @classmethod
    def get_font(cls, size_px: int, bold: bool = False) -> QFont:
        font = QFont()
        font.setFamily(cls.FONT_FAMILY)
        font.setPixelSize(size_px)
        if bold:
            font.setBold(True)
        return font


# ═══════════════════════════════════════════════════
#  SPACING — 间距体系（8px 基准）
# ═══════════════════════════════════════════════════
class Spacing:
    XS   = 4
    SM   = 8
    MD   = 12
    LG   = 16
    XL   = 20
    XXL  = 24
    XXXL = 32

    # 常用组合
    CARD_PADDING      = (20, 16, 20, 16)   # left, top, right, bottom
    DIALOG_PADDING    = (24, 24, 24, 24)
    SECTION_GAP       = 20
    ITEM_GAP          = 12
    INPUT_PADDING_H   = 12
    INPUT_PADDING_V   = 8


# ═══════════════════════════════════════════════════
#  RADIUS — 圆角体系
# ═══════════════════════════════════════════════════
class Radius:
    SM   = 4
    MD   = 6
    LG   = 8
    XL   = 12
    XXL  = 16
    FULL = 999


# ═══════════════════════════════════════════════════
#  SHADOWS — 投影（极克制，仅关键层使用）
# ═══════════════════════════════════════════════════
class Shadows:
    @staticmethod
    def card(parent=None):
        """卡片常驻微投影"""
        shadow = QGraphicsDropShadowEffect(parent)
        shadow.setBlurRadius(12)
        shadow.setColor(QColor(15, 23, 42, 10))
        shadow.setOffset(0, 2)
        return shadow

    @staticmethod
    def elevated(parent=None):
        """浮层/弹窗投影"""
        shadow = QGraphicsDropShadowEffect(parent)
        shadow.setBlurRadius(28)
        shadow.setColor(QColor(15, 23, 42, 16))
        shadow.setOffset(0, 6)
        return shadow

    @staticmethod
    def nav(parent=None):
        """导航栏底部投影"""
        shadow = QGraphicsDropShadowEffect(parent)
        shadow.setBlurRadius(8)
        shadow.setColor(QColor(15, 23, 42, 6))
        shadow.setOffset(0, 1)
        return shadow


# ═══════════════════════════════════════════════════
#  THEME — 全局 QSS 与组件片段
# ═══════════════════════════════════════════════════
class Theme:
    """全局 QSS 样式表 + 可复用组件片段"""

    # ── 全局基础 ──
    GLOBAL_QSS = f"""
    /* ===== 全局基底 ===== */
    QMainWindow, QDialog {{
        background-color: {Colors.APP_BG};
    }}
    QWidget {{
        font-family: {Typography.FONT_FAMILY};
        font-size: {Typography.BODY}px;
        color: {Colors.TEXT_PRIMARY};
    }}

    /* ===== 基础标签 ===== */
    QLabel {{
        color: {Colors.TEXT_PRIMARY};
        background: transparent;
        border: none;
    }}

    /* ===== 通用按钮 (Default) ===== */
    QPushButton {{
        border: 1px solid {Colors.BORDER_DEFAULT};
        border-radius: {Radius.MD}px;
        padding: {Spacing.INPUT_PADDING_V}px {Spacing.LG}px;
        background-color: {Colors.SURFACE};
        color: {Colors.TEXT_SECONDARY};
        font-size: {Typography.BODY}px;
        font-weight: 500;
        min-height: 36px;
    }}
    QPushButton:hover {{
        background-color: {Colors.SURFACE_HOVER};
        border-color: {Colors.PRIMARY_HOVER};
        color: {Colors.PRIMARY_HOVER};
    }}
    QPushButton:pressed {{
        background-color: {Colors.BORDER_LIGHTER};
        border-color: {Colors.PRIMARY_PRESSED};
        color: {Colors.PRIMARY_PRESSED};
    }}
    QPushButton:disabled {{
        background-color: {Colors.APP_BG};
        color: {Colors.TEXT_TERTIARY};
        border-color: {Colors.BORDER_LIGHTER};
    }}

    /* ===== 输入框 (LineEdit / ComboBox / SpinBox) ===== */
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        border: 1px solid {Colors.BORDER_DEFAULT};
        border-radius: {Radius.MD}px;
        padding: {Spacing.INPUT_PADDING_V}px {Spacing.INPUT_PADDING_H}px;
        background-color: {Colors.SURFACE};
        color: {Colors.TEXT_PRIMARY};
        font-size: {Typography.BODY}px;
        min-height: 36px;
        selection-background-color: {Colors.PRIMARY_LIGHT};
        selection-color: {Colors.PRIMARY_PRESSED};
    }}
    QLineEdit:hover, QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover {{
        border-color: {Colors.PRIMARY_HOVER};
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
        border-color: {Colors.PRIMARY};
        background-color: {Colors.SURFACE};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 24px;
    }}

    /* ===== 多行文本编辑 ===== */
    QPlainTextEdit, QTextEdit {{
        border: 1px solid {Colors.BORDER_DEFAULT};
        border-radius: {Radius.LG}px;
        padding: {Spacing.MD}px;
        background-color: {Colors.SURFACE};
        color: {Colors.TEXT_PRIMARY};
        font-size: {Typography.BODY}px;
        selection-background-color: {Colors.PRIMARY_LIGHT};
        selection-color: {Colors.PRIMARY_PRESSED};
    }}
    QPlainTextEdit:focus, QTextEdit:focus {{
        border-color: {Colors.PRIMARY};
    }}

    /* ===== 滚动条 ===== */
    QScrollBar:vertical {{
        border: none;
        background: transparent;
        width: 6px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {Colors.BORDER_STRONG};
        border-radius: 3px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {Colors.TEXT_TERTIARY};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar:horizontal {{
        border: none;
        background: transparent;
        height: 6px;
        margin: 0;
    }}
    QScrollBar::handle:horizontal {{
        background: {Colors.BORDER_STRONG};
        border-radius: 3px;
        min-width: 30px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: {Colors.TEXT_TERTIARY};
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0;
    }}

    /* ===== Tab 标签页 ===== */
    QTabWidget::pane {{
        border: none;
        background: transparent;
    }}
    QTabBar::tab {{
        padding: {Spacing.SM}px {Spacing.LG}px;
        margin-right: 4px;
        margin-bottom: {Spacing.SM}px;
        border-radius: {Radius.MD}px;
        background: transparent;
        color: {Colors.TEXT_SECONDARY};
        font-size: {Typography.BODY}px;
        font-weight: 500;
    }}
    QTabBar::tab:selected {{
        background-color: {Colors.SURFACE};
        color: {Colors.PRIMARY};
        font-weight: 600;
    }}
    QTabBar::tab:hover:!selected {{
        background-color: {Colors.BORDER_LIGHTER};
        color: {Colors.TEXT_PRIMARY};
    }}

    /* ===== 列表/树控件 ===== */
    QListWidget, QTreeWidget, QTableWidget {{
        border: 1px solid {Colors.BORDER_LIGHT};
        border-radius: {Radius.LG}px;
        background-color: {Colors.SURFACE};
        outline: none;
        padding: 4px;
    }}
    QListWidget::item, QTreeWidget::item {{
        padding: {Spacing.SM}px {Spacing.MD}px;
        border-radius: {Radius.SM}px;
        color: {Colors.TEXT_PRIMARY};
        margin-bottom: 2px;
    }}
    QListWidget::item:selected, QTreeWidget::item:selected {{
        background-color: {Colors.PRIMARY_LIGHT};
        color: {Colors.PRIMARY_PRESSED};
    }}
    QListWidget::item:hover:!selected, QTreeWidget::item:hover:!selected {{
        background-color: {Colors.APP_BG};
    }}
    QHeaderView::section {{
        background-color: {Colors.SURFACE_ALT};
        border: none;
        border-right: 1px solid {Colors.BORDER_LIGHT};
        border-bottom: 1px solid {Colors.BORDER_LIGHT};
        padding: 6px 8px;
        font-weight: 600;
        color: {Colors.TEXT_SECONDARY};
    }}

    /* ===== 进度条 ===== */
    QProgressBar {{
        border: none;
        border-radius: {Radius.SM}px;
        background-color: {Colors.BORDER_LIGHTER};
        height: 6px;
        color: transparent;
    }}
    QProgressBar::chunk {{
        background-color: {Colors.PRIMARY};
        border-radius: {Radius.SM}px;
    }}

    /* ===== 菜单 ===== */
    QMenuBar {{
        background-color: {Colors.SURFACE};
        border-bottom: 1px solid {Colors.BORDER_LIGHT};
        padding: 4px {Spacing.MD}px;
    }}
    QMenuBar::item {{
        padding: 6px {Spacing.MD}px;
        border-radius: {Radius.SM}px;
        font-size: {Typography.BODY}px;
    }}
    QMenu {{
        background-color: {Colors.SURFACE};
        border: 1px solid {Colors.BORDER_LIGHT};
        border-radius: {Radius.LG}px;
        padding: 4px;
    }}
    QMenu::item {{
        padding: {Spacing.SM}px 24px {Spacing.SM}px {Spacing.MD}px;
        border-radius: {Radius.SM}px;
    }}
    QMenu::item:selected {{
        background-color: {Colors.APP_BG};
        color: {Colors.PRIMARY};
    }}
    QMenu::separator {{
        height: 1px;
        background: {Colors.BORDER_LIGHTER};
        margin: 4px 0;
    }}

    /* ===== 单选/复选 ===== */
    QRadioButton, QCheckBox {{
        font-size: {Typography.BODY}px;
        color: {Colors.TEXT_PRIMARY};
        spacing: 8px;
    }}
    QRadioButton::indicator, QCheckBox::indicator {{
        width: 18px;
        height: 18px;
        border: 1px solid {Colors.BORDER_STRONG};
        border-radius: 9px;
        background: {Colors.SURFACE};
    }}
    QCheckBox::indicator {{
        border-radius: {Radius.SM}px;
    }}
    QRadioButton::indicator:checked, QCheckBox::indicator:checked {{
        background: {Colors.PRIMARY};
        border-color: {Colors.PRIMARY};
    }}
    QRadioButton::indicator:hover, QCheckBox::indicator:hover {{
        border-color: {Colors.PRIMARY_HOVER};
    }}

    /* ===== 分组框 ===== */
    QGroupBox {{
        font-weight: 600;
        color: {Colors.TEXT_SECONDARY};
        border: 1px solid {Colors.BORDER_LIGHT};
        border-radius: {Radius.LG}px;
        margin-top: {Spacing.LG}px;
        padding-top: {Spacing.LG}px;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        subcontrol-position: top left;
        padding: 0 6px;
        left: {Spacing.SM}px;
    }}

    /* ===== 工具提示 ===== */
    QToolTip {{
        background-color: {Colors.TEXT_PRIMARY};
        color: {Colors.TEXT_INVERSE};
        border: none;
        border-radius: {Radius.SM}px;
        padding: 4px {Spacing.SM}px;
        font-size: {Typography.CAPTION}px;
    }}

    /* ===== 分割器 ===== */
    QSplitter::handle {{
        background-color: {Colors.BORDER_LIGHT};
    }}
    QSplitter::handle:horizontal {{
        width: 2px;
    }}
    QSplitter::handle:vertical {{
        height: 2px;
    }}
    """

    # ─────────────────────────────────────────────
    #  组件 QSS 片段（供 Python 代码动态引用）
    # ─────────────────────────────────────────────

    # ── 按钮变体 ──

    @staticmethod
    def primary_btn() -> str:
        return f"""
        QPushButton {{
            background-color: {Colors.PRIMARY};
            color: {Colors.TEXT_INVERSE};
            border: none;
            border-radius: {Radius.MD}px;
            font-size: {Typography.BODY}px;
            font-weight: 600;
            padding: {Spacing.SM}px {Spacing.XL}px;
            min-height: 40px;
        }}
        QPushButton:hover {{ background-color: {Colors.PRIMARY_HOVER}; }}
        QPushButton:pressed {{ background-color: {Colors.PRIMARY_PRESSED}; }}
        QPushButton:disabled {{ background-color: {Colors.BORDER_STRONG}; color: {Colors.SURFACE}; }}
        """

    @staticmethod
    def success_btn() -> str:
        return f"""
        QPushButton {{
            background-color: {Colors.SUCCESS};
            color: {Colors.TEXT_INVERSE};
            border: none;
            border-radius: {Radius.MD}px;
            font-size: {Typography.BODY}px;
            font-weight: 600;
            padding: {Spacing.SM}px {Spacing.XL}px;
            min-height: 40px;
        }}
        QPushButton:hover {{ background-color: {Colors.SUCCESS_HOVER}; }}
        QPushButton:pressed {{ background-color: #16A34A; }}
        """

    @staticmethod
    def warning_btn() -> str:
        return f"""
        QPushButton {{
            background-color: {Colors.WARNING};
            color: {Colors.TEXT_INVERSE};
            border: none;
            border-radius: {Radius.MD}px;
            font-size: {Typography.BODY}px;
            font-weight: 600;
            padding: {Spacing.SM}px {Spacing.XL}px;
            min-height: 40px;
        }}
        QPushButton:hover {{ background-color: {Colors.WARNING_HOVER}; }}
        """

    @staticmethod
    def danger_btn() -> str:
        return f"""
        QPushButton {{
            background-color: {Colors.DANGER};
            color: {Colors.TEXT_INVERSE};
            border: none;
            border-radius: {Radius.MD}px;
            font-size: {Typography.BODY}px;
            font-weight: 600;
            padding: {Spacing.SM}px {Spacing.XL}px;
            min-height: 40px;
        }}
        QPushButton:hover {{ background-color: {Colors.DANGER_HOVER}; }}
        """

    @staticmethod
    def ghost_btn() -> str:
        return f"""
        QPushButton {{
            background-color: transparent;
            color: {Colors.PRIMARY};
            border: 1px solid {Colors.PRIMARY};
            border-radius: {Radius.MD}px;
            font-size: {Typography.BODY}px;
            font-weight: 500;
            padding: 6px {Spacing.LG}px;
            min-height: 36px;
        }}
        QPushButton:hover {{
            background-color: {Colors.PRIMARY_LIGHT};
            border-color: {Colors.PRIMARY_HOVER};
            color: {Colors.PRIMARY_HOVER};
        }}
        """

    @staticmethod
    def tool_btn() -> str:
        """小工具按钮（复制/收藏等，灰底白字风格）"""
        return f"""
        QPushButton {{
            font-size: {Typography.CAPTION}px;
            font-weight: 500;
            color: {Colors.TEXT_SECONDARY};
            background-color: {Colors.SURFACE_HOVER};
            border: 1px solid {Colors.BORDER_DEFAULT};
            border-radius: {Radius.MD}px;
            padding: 0 {Spacing.MD}px;
            min-height: 34px;
        }}
        QPushButton:hover {{
            background-color: {Colors.BORDER_LIGHTER};
            border-color: {Colors.BORDER_STRONG};
            color: {Colors.TEXT_PRIMARY};
        }}
        QPushButton:pressed {{
            background-color: {Colors.BORDER_LIGHT};
        }}
        """

    # ── 卡片 ──

    @staticmethod
    def card() -> str:
        return f"""
        QFrame {{
            background-color: {Colors.SURFACE};
            border: 1px solid {Colors.BORDER_LIGHT};
            border-radius: {Radius.XL}px;
        }}
        """

    # ── 标题 ──

    @staticmethod
    def heading(level: int = 1) -> str:
        sizes = {1: Typography.H1, 2: Typography.H2, 3: Typography.H3, 4: Typography.BODY}
        sz = sizes.get(level, Typography.H3)
        return f"""
        QLabel {{
            font-size: {sz}px;
            font-weight: 700;
            color: {Colors.TEXT_PRIMARY};
            background: transparent;
            border: none;
        }}
        """

    # ── 状态面板（反馈/信息栏） ──

    @staticmethod
    def status_success() -> str:
        return f"""
        QFrame {{
            background-color: {Colors.SUCCESS_LIGHT};
            border: 1px solid {Colors.SUCCESS_BORDER};
            border-radius: {Radius.LG}px;
        }}
        """

    @staticmethod
    def status_warning() -> str:
        return f"""
        QFrame {{
            background-color: {Colors.WARNING_LIGHT};
            border: 1px solid {Colors.WARNING_BORDER};
            border-radius: {Radius.LG}px;
        }}
        """

    @staticmethod
    def status_danger() -> str:
        return f"""
        QFrame {{
            background-color: {Colors.DANGER_LIGHT};
            border: 1px solid {Colors.DANGER_BORDER};
            border-radius: {Radius.LG}px;
        }}
        """

    @staticmethod
    def status_info() -> str:
        return f"""
        QFrame {{
            background-color: {Colors.INFO_LIGHT};
            border: 1px solid {Colors.INFO_BORDER};
            border-radius: {Radius.LG}px;
        }}
        """

    @staticmethod
    def status_neutral() -> str:
        return f"""
        QFrame {{
            background-color: {Colors.APP_BG};
            border: 1px solid {Colors.BORDER_DEFAULT};
            border-radius: {Radius.LG}px;
        }}
        """

    # ── 选项卡片（题目选项） ──

    @staticmethod
    def option_inner() -> str:
        """选项内部单选/复选控件样式"""
        return f"""
        QRadioButton, QCheckBox {{
            font-size: {Typography.H3}px;
            background: transparent;
            border: none;
            color: {Colors.TEXT_PRIMARY};
            spacing: 12px;
        }}
        QRadioButton::indicator, QCheckBox::indicator {{
            width: 20px;
            height: 20px;
            border: 1px solid {Colors.BORDER_STRONG};
            border-radius: 10px;
            background: {Colors.SURFACE};
        }}
        QCheckBox::indicator {{
            border-radius: {Radius.SM}px;
        }}
        QRadioButton::indicator:checked, QCheckBox::indicator:checked {{
            background: {Colors.PRIMARY};
            border-color: {Colors.PRIMARY};
        }}
        QRadioButton::indicator:hover, QCheckBox::indicator:hover {{
            border-color: {Colors.PRIMARY_HOVER};
        }}
        QRadioButton::indicator:disabled, QCheckBox::indicator:disabled {{
            background: {Colors.APP_BG};
            border-color: {Colors.BORDER_LIGHT};
        }}
        """

    @staticmethod
    def option_frame(selected: bool = False) -> str:
        """选项外层卡片边框"""
        if selected:
            return f"""
            QFrame#optFrame {{
                background-color: {Colors.PRIMARY_LIGHT};
                border: 1px solid {Colors.PRIMARY};
                border-radius: {Radius.LG}px;
            }}
            """
        return f"""
        QFrame#optFrame {{
            background-color: {Colors.SURFACE};
            border: 1px solid {Colors.BORDER_DEFAULT};
            border-radius: {Radius.LG}px;
        }}
        QFrame#optFrame:hover {{
            border-color: {Colors.PRIMARY_HOVER};
        }}
        """

    # ── 分割线 ──

    @staticmethod
    def divider() -> str:
        return f"""
        QFrame {{
            background-color: {Colors.DIVIDER};
            max-height: 1px;
            border: none;
        }}
        """

    @staticmethod
    def section_label() -> str:
        """区块小标签（如"请选择正确组合"）"""
        return f"""
        QLabel {{
            font-size: {Typography.CAPTION}px;
            color: {Colors.TEXT_TERTIARY};
            font-weight: 600;
            background: transparent;
            border: none;
        }}
        """
