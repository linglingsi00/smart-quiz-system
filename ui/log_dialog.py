# ui/log_dialog.py - 实时运行日志面板
import logging
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QPlainTextEdit,
                             QPushButton, QComboBox, QLabel, QCheckBox, QApplication)
from PyQt5.QtCore import Qt, QObject, pyqtSignal
from PyQt5.QtGui import QFont


class _QtLogBridge(QObject):
    """信号桥：日志可能来自任意线程，统一通过信号转发到UI线程"""
    new_record = pyqtSignal(str, int)  # (格式化文本, levelno)


class _QtLogHandler(logging.Handler):
    """把日志推送到Qt信号的logging处理器"""
    def __init__(self, bridge: _QtLogBridge):
        super().__init__()
        self.bridge = bridge

    def emit(self, record):
        try:
            msg = self.format(record)
            self.bridge.new_record.emit(msg, record.levelno)
        except Exception:
            pass


# ── 全局单例：处理器只装一次，环形缓冲保留最近日志供面板回填 ──
_bridge = None
_handler = None
_ring_buffer = []
_MAX_BUFFER = 2000


def install_log_capture():
    """在程序启动时调用一次，挂接到 root logger。返回信号桥。"""
    global _bridge, _handler
    if _handler is not None:
        return _bridge
    _bridge = _QtLogBridge()
    _handler = _QtLogHandler(_bridge)
    _handler.setFormatter(logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S"
    ))
    _handler.setLevel(logging.DEBUG)
    _bridge.new_record.connect(_append_buffer)
    logging.getLogger().addHandler(_handler)
    return _bridge


def _append_buffer(msg, levelno):
    _ring_buffer.append((msg, levelno))
    if len(_ring_buffer) > _MAX_BUFFER:
        del _ring_buffer[:len(_ring_buffer) - _MAX_BUFFER]


class LogViewerDialog(QDialog):
    """运行日志查看器（非模态，可边操作边看）"""

    LEVEL_COLORS = {
        logging.DEBUG: "#90A4AE",
        logging.INFO: "#37474F",
        logging.WARNING: "#FB8C00",
        logging.ERROR: "#E53935",
        logging.CRITICAL: "#B71C1C",
    }
    LEVEL_OPTIONS = [
        ("全部", logging.DEBUG),
        ("信息及以上", logging.INFO),
        ("警告及以上", logging.WARNING),
        ("仅错误", logging.ERROR),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("运行日志")
        self.setMinimumSize(780, 480)
        self._paused = False
        self._min_level = logging.DEBUG
        self._setup_ui()

        # 回填历史日志
        for msg, lvl in list(_ring_buffer):
            self._render(msg, lvl)
        self._scroll_to_bottom()

        # 接入实时信号
        if _bridge:
            _bridge.new_record.connect(self._on_record)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        # 工具行
        bar = QHBoxLayout()
        bar.setSpacing(8)
        bar.addWidget(QLabel("级别"))
        self.level_combo = QComboBox()
        for name, _ in self.LEVEL_OPTIONS:
            self.level_combo.addItem(name)
        self.level_combo.currentIndexChanged.connect(self._on_level_changed)
        bar.addWidget(self.level_combo)

        self.autoscroll_check = QCheckBox("自动滚动")
        self.autoscroll_check.setChecked(True)
        bar.addWidget(self.autoscroll_check)

        bar.addStretch()

        self.pause_btn = QPushButton("⏸ 暂停")
        self.pause_btn.clicked.connect(self._toggle_pause)
        bar.addWidget(self.pause_btn)

        copy_btn = QPushButton("复制全部")
        copy_btn.clicked.connect(self._copy_all)
        bar.addWidget(copy_btn)

        clear_btn = QPushButton("清空")
        clear_btn.clicked.connect(self._clear)
        bar.addWidget(clear_btn)
        layout.addLayout(bar)

        # 日志区
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.view.setMaximumBlockCount(_MAX_BUFFER)  # 限制行数，防止内存膨胀
        self.view.setFont(QFont("Consolas", 9))
        self.view.setStyleSheet(
            "QPlainTextEdit { background:#1E1E1E; color:#DDD; border:1px solid #333; "
            "border-radius:6px; padding:6px; }"
        )
        layout.addWidget(self.view, 1)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.close)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _on_level_changed(self, idx):
        self._min_level = self.LEVEL_OPTIONS[idx][1]

    def _toggle_pause(self):
        self._paused = not self._paused
        self.pause_btn.setText("▶ 继续" if self._paused else "⏸ 暂停")

    def _copy_all(self):
        QApplication.clipboard().setText(self.view.toPlainText())

    def _clear(self):
        self.view.clear()

    def _on_record(self, msg, levelno):
        if self._paused or levelno < self._min_level:
            return
        self._render(msg, levelno)
        self._scroll_to_bottom()

    def _render(self, msg, levelno):
        if levelno < self._min_level:
            return
        color = self.LEVEL_COLORS.get(levelno, "#DDD")
        safe = (msg.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
        self.view.appendHtml(f'<span style="color:{color};">{safe}</span>')

    def _scroll_to_bottom(self):
        if self.autoscroll_check.isChecked():
            bar = self.view.verticalScrollBar()
            bar.setValue(bar.maximum())

    def closeEvent(self, event):
        # 断开信号，避免关闭后仍向已销毁控件推送
        if _bridge:
            try:
                _bridge.new_record.disconnect(self._on_record)
            except (TypeError, RuntimeError):
                pass
        super().closeEvent(event)