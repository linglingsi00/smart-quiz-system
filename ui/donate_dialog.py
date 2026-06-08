# ui/donate_dialog.py - 赞助/打赏弹窗
import os
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QFrame, QWidget)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QPixmap

# 按你的资源实际路径调整
_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WECHAT_QR = os.path.join(_BASE, "resources", "donate_wechat.png")
ALIPAY_QR = os.path.join(_BASE, "resources", "donate_alipay.png")

DONATE_STATEMENT = (
    "本软件完全免费，所有功能均可正常使用，赞助纯属自愿，随缘即可。\n"
    "赞助仅代表对开发者的鼓励与支持，不构成任何商品或服务的购买，"
    "不享有任何额外功能、特权或售后承诺，开发者亦不提供发票。\n"
    "赞助为自愿无偿赠与，原则上恕不退款，请量力而行、理性赞助。\n"
    "无论是否赞助，都非常感谢你使用本软件 ❤"
)


class DonateDialog(QDialog):
    """收款码 + 自愿赞助声明。"""

    QR_SIZE = 240

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("赞助支持")
        self.setMinimumWidth(560)

        layout = QVBoxLayout(self)

        title = QLabel("☕ 请开发者喝杯咖啡")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 16pt; font-weight: bold; margin: 6px;")
        layout.addWidget(title)

        qr_layout = QHBoxLayout()
        qr_layout.addStretch()
        qr_layout.addWidget(self._make_qr_block("微信支付", WECHAT_QR))
        qr_layout.addSpacing(24)
        qr_layout.addWidget(self._make_qr_block("支付宝", ALIPAY_QR))
        qr_layout.addStretch()
        layout.addLayout(qr_layout)

        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        layout.addWidget(line)

        statement = QLabel(DONATE_STATEMENT)
        statement.setWordWrap(True)
        statement.setStyleSheet("color: #666; font-size: 9.5pt; padding: 4px;")
        layout.addWidget(statement)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.accept)
        btn_layout.addWidget(close_btn)
        layout.addLayout(btn_layout)

    def _make_qr_block(self, name: str, path: str) -> QWidget:
        container = QWidget()
        v = QVBoxLayout(container)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)

        img = QLabel()
        img.setAlignment(Qt.AlignCenter)
        img.setFixedSize(self.QR_SIZE, self.QR_SIZE)
        pix = QPixmap(path)
        if pix.isNull():
            img.setText(f"未找到{name}收款码图片\n{os.path.basename(path)}")
            img.setWordWrap(True)
            img.setStyleSheet("border:1px solid #ccc; color:#999;")
        else:
            img.setPixmap(pix.scaled(
                self.QR_SIZE, self.QR_SIZE,
                Qt.KeepAspectRatio, Qt.SmoothTransformation
            ))
        v.addWidget(img, alignment=Qt.AlignCenter)

        label = QLabel(name)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet("font-size: 11pt;")
        v.addWidget(label)
        return container