# ui/agreement_dialog.py - 首次启动使用声明与免责协议
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QTextBrowser, QCheckBox, QPushButton, QMessageBox)
from PyQt5.QtCore import Qt

AGREEMENT_VERSION = "4.0.0"  # 协议有改动时递增，可强制用户重新同意

AGREEMENT_TEXT = """\
<h3>软件使用声明与免责协议</h3>
<p style="color:gray;">版本 4.0.0</p>

<p>请在使用本软件前仔细阅读本协议。当你下载、安装、运行或以任何方式使用本软件，
即表示你已阅读、理解并同意本协议的全部条款。如不同意，请立即停止使用并删除本软件。</p>

<h4>一、软件性质</h4>
<p>本软件是一款用于题目录入、识别、整理、练习与复习的辅助工具，按"现状"提供，
不附带任何明示或默示的担保。部分功能依赖人工智能模型与第三方服务，结果具有不确定性。</p>

<h4>二、用户上传内容与知识产权</h4>
<p>用户对自行导入、录入本软件的一切内容的来源合法性、权属及使用权限独立承担全部责任，
并承诺不侵犯任何第三方合法权益、不违反任何法律法规。本软件不对用户内容做主动审核，
亦不对其合法性、准确性、完整性承担任何责任。因用户内容引发的任何纠纷、索赔或法律责任，
均由用户自行承担；若因此导致开发者遭受第三方索赔或损失（含合理律师费），用户应全额赔偿。</p>

<h4>三、人工智能与识别结果</h4>
<p>本软件的识别、排版、校正、答案与解析等结果由人工智能生成或辅助生成，
可能存在错误、遗漏、重复或偏差，仅供参考，不构成标准答案或专业意见。
用户应自行核对并自担风险，开发者不对因依赖该等结果导致的任何后果负责。</p>

<h4>四、第三方服务与数据</h4>
<p>用户自行配置并调用的第三方人工智能服务，其可用性、收费、数据处理及服务条款均由该第三方负责。
用户配置的 API 密钥等凭据由用户自行保管。用户应自行做好本地数据备份，
开发者不对因软件故障、误操作、设备损坏等导致的数据丢失承担责任。</p>

<h4>五、责任限制</h4>
<p>在适用法律允许的最大范围内，开发者不对任何间接的、附带的、特殊的或后果性的损害承担责任。
本软件为免费提供，开发者就本软件相关的全部责任上限为零。</p>

<h4>六、其他</h4>
<p>开发者保留随时修改本软件及本协议的权利。本协议任何条款无效不影响其余条款效力。
本协议适用中华人民共和国法律。</p>

<p style="color:#666;">—— 请将本协议滚动阅读至底部，方可勾选同意。 ——</p>
"""


class AgreementDialog(QDialog):
    """首次启动的协议确认对话框：必须滚动到底 + 勾选才能继续。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("使用声明与免责协议")
        self.setMinimumSize(640, 560)
        # 去掉右上角关闭按钮，避免用户绕过；只能通过下方按钮决定去留
        self.setWindowFlags(self.windowFlags() & ~Qt.WindowCloseButtonHint)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("请阅读以下协议（需滚动到底部）："))

        self.browser = QTextBrowser()
        self.browser.setOpenExternalLinks(True)
        self.browser.setHtml(AGREEMENT_TEXT)
        self.browser.verticalScrollBar().valueChanged.connect(self._on_scroll)
        layout.addWidget(self.browser)

        self.agree_check = QCheckBox("我已阅读并完全理解上述全部条款，自愿接受本协议的约束")
        self.agree_check.setEnabled(False)  # 滚动到底后才可勾选
        self.agree_check.stateChanged.connect(self._on_check_changed)
        layout.addWidget(self.agree_check)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.reject_btn = QPushButton("不同意并退出")
        self.reject_btn.clicked.connect(self.reject)
        btn_layout.addWidget(self.reject_btn)

        self.accept_btn = QPushButton("同意并继续")
        self.accept_btn.setEnabled(False)
        self.accept_btn.clicked.connect(self.accept)
        btn_layout.addWidget(self.accept_btn)
        layout.addLayout(btn_layout)

        # 内容过短无法滚动时，直接放开勾选，避免卡死
        self._maybe_unlock_short_content()

    def _maybe_unlock_short_content(self):
        bar = self.browser.verticalScrollBar()
        # 延迟到布局完成后判断；这里用 0 最大值兜底
        if bar.maximum() == 0:
            self.agree_check.setEnabled(True)

    def _on_scroll(self, value):
        bar = self.browser.verticalScrollBar()
        # 容差 2px，滚到接近底部即视为读完
        if value >= bar.maximum() - 2:
            self.agree_check.setEnabled(True)

    def _on_check_changed(self, state):
        self.accept_btn.setEnabled(state == Qt.Checked)

    def reject(self):
        # 拒绝时确认一次，防误触
        reply = QMessageBox.question(
            self, "确认",
            "不同意协议将无法使用本软件，确定退出吗？",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            super().reject()