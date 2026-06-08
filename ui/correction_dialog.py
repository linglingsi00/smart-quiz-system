# ui/correction_dialog.py - 智能校正界面
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QTextEdit, QPushButton, QListWidget, QListWidgetItem,
                             QSplitter, QGroupBox, QCheckBox, QComboBox,
                             QTabWidget, QTableWidget, QTableWidgetItem, QHeaderView,
                             QMessageBox, QProgressBar, QApplication, QWidget)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QColor
import json
import re
from infra.logger import get_logger

log = get_logger("correction_dialog")


class QuestionCorrectionDialog(QDialog):
    """题目校正对话框"""

    correction_completed = pyqtSignal(list)

    def __init__(self, extracted_questions: list, original_text: str, parent=None):
        super().__init__(parent)
        self.extracted_questions = extracted_questions
        self.original_text = original_text
        self.corrected_questions = []
        self.current_index = -1
        self.current_question = None

        self.setup_ui()
        self.load_questions()

    def setup_ui(self):
        self.setWindowTitle("题目校正 - 智能识别结果")
        self.setGeometry(100, 100, 1200, 800)

        layout = QVBoxLayout()

        # 顶部信息栏
        info_layout = QHBoxLayout()
        info_layout.addWidget(QLabel(f"共提取到 {len(self.extracted_questions)} 道题目"))
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(max(len(self.extracted_questions), 1))
        info_layout.addWidget(self.progress_bar)
        layout.addLayout(info_layout)

        # 主分割器
        splitter = QSplitter(Qt.Horizontal)

        # 左侧：题目列表
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.addWidget(QLabel("提取的题目列表:"))

        self.question_list = QListWidget()
        self.question_list.currentRowChanged.connect(self.on_question_selected)
        left_layout.addWidget(self.question_list)

        # 筛选
        filter_group = QGroupBox("筛选")
        filter_layout = QVBoxLayout()
        self.filter_confidence = QCheckBox("只显示低置信度题目 (<0.7)")
        self.filter_confidence.stateChanged.connect(self.apply_filters)
        filter_layout.addWidget(self.filter_confidence)

        self.filter_type = QComboBox()
        self.filter_type.addItems(["所有题型", "单选题", "多选题", "判断题", "填空题", "简答题"])
        self.filter_type.currentIndexChanged.connect(self.apply_filters)
        filter_layout.addWidget(QLabel("题型筛选:"))
        filter_layout.addWidget(self.filter_type)
        filter_group.setLayout(filter_layout)
        left_layout.addWidget(filter_group)

        splitter.addWidget(left_widget)

        # 右侧：编辑区域
        right_widget = QTabWidget()

        # 编辑标签页
        edit_tab = QWidget()
        edit_layout = QVBoxLayout(edit_tab)

        type_layout = QHBoxLayout()
        type_layout.addWidget(QLabel("题型:"))
        self.type_combo = QComboBox()
        self.type_combo.addItems(["单选题", "多选题", "判断题", "填空题", "简答题"])
        self.type_combo.currentIndexChanged.connect(self.on_type_changed)
        type_layout.addWidget(self.type_combo)
        type_layout.addStretch()
        self.confidence_label = QLabel("置信度: 0.0")
        type_layout.addWidget(self.confidence_label)
        edit_layout.addLayout(type_layout)

        edit_layout.addWidget(QLabel("题干:"))
        self.question_edit = QTextEdit()
        self.question_edit.setMaximumHeight(120)
        edit_layout.addWidget(self.question_edit)

        # 选项
        self.options_group = QGroupBox("选项")
        options_inner = QVBoxLayout()
        self.options_table = QTableWidget()
        self.options_table.setColumnCount(2)
        self.options_table.setHorizontalHeaderLabels(["选项", "内容"])
        self.options_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        options_inner.addWidget(self.options_table)

        opt_btn_layout = QHBoxLayout()
        add_opt_btn = QPushButton("添加选项")
        add_opt_btn.clicked.connect(self.add_option)
        opt_btn_layout.addWidget(add_opt_btn)
        rm_opt_btn = QPushButton("删除选中")
        rm_opt_btn.clicked.connect(self.remove_option)
        opt_btn_layout.addWidget(rm_opt_btn)
        options_inner.addLayout(opt_btn_layout)
        self.options_group.setLayout(options_inner)
        edit_layout.addWidget(self.options_group)

        # 答案
        edit_layout.addWidget(QLabel("正确答案:"))
        self.answer_edit = QTextEdit()
        self.answer_edit.setMaximumHeight(80)
        edit_layout.addWidget(self.answer_edit)
        self.answer_hint = QLabel("")
        self.answer_hint.setStyleSheet("color: gray; font-size: 10pt;")
        edit_layout.addWidget(self.answer_hint)

        edit_layout.addWidget(QLabel("解析:"))
        self.explanation_edit = QTextEdit()
        self.explanation_edit.setMaximumHeight(120)
        edit_layout.addWidget(self.explanation_edit)

        right_widget.addTab(edit_tab, "编辑")

        # # 原文标签页
        # source_tab = QWidget()
        # source_layout = QVBoxLayout(source_tab)
        # source_layout.addWidget(QLabel("原文相关内容:"))
        # self.source_text = QTextEdit()
        # self.source_text.setReadOnly(True)
        # source_layout.addWidget(self.source_text)
        # right_widget.addTab(source_tab, "原文")

        # AI建议标签页
        ai_tab = QWidget()
        ai_layout = QVBoxLayout(ai_tab)
        self.ai_suggest_btn = QPushButton("获取AI修正建议")
        self.ai_suggest_btn.clicked.connect(self.get_ai_suggestion)
        ai_layout.addWidget(self.ai_suggest_btn)
        self.ai_suggestion_text = QTextEdit()
        self.ai_suggestion_text.setReadOnly(True)
        ai_layout.addWidget(self.ai_suggestion_text)
        self.apply_ai_btn = QPushButton("应用AI建议")
        self.apply_ai_btn.clicked.connect(self.apply_ai_suggestion)
        self.apply_ai_btn.setEnabled(False)
        ai_layout.addWidget(self.apply_ai_btn)
        right_widget.addTab(ai_tab, "AI建议")

        splitter.addWidget(right_widget)
        layout.addWidget(splitter)

        # 底部按钮
        btn_layout = QHBoxLayout()
        self.prev_btn = QPushButton("上一题")
        self.prev_btn.clicked.connect(self.prev_question)
        btn_layout.addWidget(self.prev_btn)

        self.next_btn = QPushButton("下一题")
        self.next_btn.clicked.connect(self.next_question)
        btn_layout.addWidget(self.next_btn)

        # ── 插入 / 删除（紧挨上一题、下一题，位于左半部分右侧）──
        self.insert_btn = QPushButton("插入新题")
        self.insert_btn.setToolTip("在当前选中题目之后插入一道空白新题，其后题号自动顺延")
        self.insert_btn.clicked.connect(self.insert_question)
        btn_layout.addWidget(self.insert_btn)

        self.delete_btn = QPushButton("删除题目")
        self.delete_btn.setToolTip("删除当前选中题目，其后题号自动前移")
        self.delete_btn.clicked.connect(self.delete_question)
        btn_layout.addWidget(self.delete_btn)

        btn_layout.addStretch()



        save_btn = QPushButton("保存修改")
        save_btn.clicked.connect(self.save_current_question)
        btn_layout.addWidget(save_btn)

        self.auto_correct_btn = QPushButton("自动校正全部")
        self.auto_correct_btn.clicked.connect(self.auto_correct_all)
        btn_layout.addWidget(self.auto_correct_btn)

        finish_btn = QPushButton("完成校正")
        finish_btn.clicked.connect(self.finish_correction)
        btn_layout.addWidget(finish_btn)

        layout.addLayout(btn_layout)
        self.setLayout(layout)
        self.update_ui_state()

    def load_questions(self):
        self.question_list.clear()
        type_names = ["单选题", "多选题", "判断题", "填空题", "简答题"]

        for i, q in enumerate(self.extracted_questions):
            confidence = q.get("confidence", 0.5)
            q_type = q.get("question_type", 1)
            type_name = type_names[q_type - 1] if 1 <= q_type <= 5 else "未知"
            question_text = q.get("question_text", "")
            display = question_text[:50] + "..." if len(question_text) > 50 else question_text

            item_text = f"{i + 1}. [{type_name}] {display} (置信度: {confidence:.2f})"
            item = QListWidgetItem(item_text)

            if confidence < 0.3:
                item.setForeground(QColor("red"))
            elif confidence < 0.7:
                item.setForeground(QColor("orange"))
            else:
                item.setForeground(QColor("green"))

            item.setData(Qt.UserRole, i)
            self.question_list.addItem(item)

        if self.question_list.count() > 0:
            self.question_list.setCurrentRow(0)

    def on_question_selected(self, index):
        if index < 0 or index >= len(self.extracted_questions):
            return
        self.save_current_question()
        self.current_index = index
        self.current_question = self.extracted_questions[index]
        self.load_question_data()
        self.update_ui_state()

    def load_question_data(self):
        if not self.current_question:
            return

        q_type = self.current_question.get("question_type", 1)
        self.type_combo.setCurrentIndex(q_type - 1 if 1 <= q_type <= 5 else 0)
        self.question_edit.setText(self.current_question.get("question_text", ""))
        self.load_options()

        answer = self.current_question.get("correct_answer", "")
        if isinstance(answer, list):
            answer = ', '.join(str(a) for a in answer)
        self.answer_edit.setText(str(answer))
        self.explanation_edit.setText(self.current_question.get("explanation", ""))

        confidence = self.current_question.get("confidence", 0.5)
        self.confidence_label.setText(f"置信度: {confidence:.2f}")
        # self.load_source_context()

    def load_options(self):
        self.options_table.setRowCount(0)
        options = self.current_question.get("options", [])
        for i, option in enumerate(options):
            self.options_table.insertRow(i)
            letter_item = QTableWidgetItem(chr(65 + i))
            letter_item.setFlags(letter_item.flags() & ~Qt.ItemIsEditable)
            self.options_table.setItem(i, 0, letter_item)
            self.options_table.setItem(i, 1, QTableWidgetItem(str(option)))
        self.update_options_visibility()

    def update_options_visibility(self):
        q_type = self.type_combo.currentIndex() + 1
        if q_type in [1, 2]:
            self.options_group.setVisible(True)
            self.answer_hint.setText("请输入选项字母（如：A 或 A,B,C）")
        elif q_type == 3:
            self.options_group.setVisible(False)
            self.answer_hint.setText("请输入：正确/错误 或 对/错")
        elif q_type == 4:
            self.options_group.setVisible(False)
            self.answer_hint.setText("请输入填空的答案")
        elif q_type == 5:
            self.options_group.setVisible(False)
            self.answer_hint.setText("请输入参考答案")

    def load_source_context(self):
        if not self.current_question or not self.original_text:
            self.source_text.setText("无原文数据")
            return

        question_text = self.current_question.get("question_text", "")
        if not question_text:
            return

        import difflib
        matcher = difflib.SequenceMatcher(
            None, question_text.lower(), self.original_text.lower()
        )
        match = matcher.find_longest_match(0, len(question_text), 0, len(self.original_text))

        if match.size > 10:
            start = max(0, match.b - 200)
            end = min(len(self.original_text), match.b + match.size + 200)
            context = self.original_text[start:end]
            self.source_text.setText(f"[位置 {start}-{end}]\n\n{context}")
        else:
            self.source_text.setText("未在原文中找到相关内容")

    def on_type_changed(self):
        self.update_options_visibility()

    def add_option(self):
        row = self.options_table.rowCount()
        if row >= 26:
            QMessageBox.warning(self, "提示", "最多26个选项")
            return
        self.options_table.insertRow(row)
        letter_item = QTableWidgetItem(chr(65 + row))
        letter_item.setFlags(letter_item.flags() & ~Qt.ItemIsEditable)
        self.options_table.setItem(row, 0, letter_item)
        self.options_table.setItem(row, 1, QTableWidgetItem(""))

    def remove_option(self):
        rows = set(item.row() for item in self.options_table.selectedItems())
        for row in sorted(rows, reverse=True):
            self.options_table.removeRow(row)
        for i in range(self.options_table.rowCount()):
            self.options_table.item(i, 0).setText(chr(65 + i))

    def get_current_options(self):
        options = []
        for i in range(self.options_table.rowCount()):
            item = self.options_table.item(i, 1)
            if item:
                options.append(item.text())
        return options

    def save_current_question(self):
        if self.current_index < 0 or not self.current_question:
            return

        self.current_question["question_text"] = self.question_edit.toPlainText().strip()
        self.current_question["question_type"] = self.type_combo.currentIndex() + 1
        self.current_question["options"] = self.get_current_options()
        self.current_question["correct_answer"] = self.answer_edit.toPlainText().strip()
        self.current_question["explanation"] = self.explanation_edit.toPlainText().strip()
        self.current_question["confidence"] = max(
            self.current_question.get("confidence", 0.5), 0.8
        )
        self.current_question["corrected"] = True
        self.update_list_item(self.current_index)

    def update_list_item(self, index):
        if index < 0 or index >= self.question_list.count():
            return
        q = self.extracted_questions[index]
        confidence = q.get("confidence", 0.5)
        q_type = q.get("question_type", 1)
        type_names = ["单选题", "多选题", "判断题", "填空题", "简答题"]
        type_name = type_names[q_type - 1] if 1 <= q_type <= 5 else "未知"
        text = q.get("question_text", "")
        display = text[:50] + "..." if len(text) > 50 else text
        item_text = f"{index + 1}. [{type_name}] {display} (置信度: {confidence:.2f})"
        if q.get("corrected"):
            item_text += " ✓"
        item = self.question_list.item(index)
        item.setText(item_text)
        if confidence < 0.3:
            item.setForeground(QColor("red"))
        elif confidence < 0.7:
            item.setForeground(QColor("orange"))
        else:
            item.setForeground(QColor("green"))

    def prev_question(self):
        if self.current_index > 0:
            self.question_list.setCurrentRow(self.current_index - 1)

    def next_question(self):
        if self.current_index < len(self.extracted_questions) - 1:
            self.question_list.setCurrentRow(self.current_index + 1)

    def insert_question(self):
        # 先保存当前编辑，避免插入后丢失未保存修改
        self.save_current_question()

        # 选中题之后插入；无选中则插到末尾
        if 0 <= self.current_index < len(self.extracted_questions):
            insert_pos = self.current_index + 1
        else:
            insert_pos = len(self.extracted_questions)

        new_q = {
            "question_text": "（新题，请填写题干）",
            "question_type": 1,
            "options": [],
            "correct_answer": "无",
            "explanation": "无",
            "confidence": 0.8,
            "corrected": True,
        }
        self.extracted_questions.insert(insert_pos, new_q)
        self._rebuild_and_select(insert_pos)
        log.info("插入新题于位置 %d，当前共 %d 题", insert_pos + 1, len(self.extracted_questions))

    def delete_question(self):
        if not self.extracted_questions:
            QMessageBox.information(self, "提示", "没有可删除的题目。")
            return
        if not (0 <= self.current_index < len(self.extracted_questions)):
            QMessageBox.information(self, "提示", "请先在左侧列表选中一道题目。")
            return

        idx = self.current_index
        preview = (self.extracted_questions[idx].get("question_text", "") or "").strip().replace("\n", " ")
        if len(preview) > 30:
            preview = preview[:30] + "…"
        reply = QMessageBox.question(
            self, "确认删除",
            f"确定删除第 {idx + 1} 题吗？\n\n{preview}\n\n删除后其后题目题号将自动前移。",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        del self.extracted_questions[idx]

        if not self.extracted_questions:
            new_sel = -1
        elif idx >= len(self.extracted_questions):
            new_sel = len(self.extracted_questions) - 1
        else:
            new_sel = idx
        self._rebuild_and_select(new_sel)
        log.info("删除第 %d 题，剩余 %d 题", idx + 1, len(self.extracted_questions))

    def _rebuild_and_select(self, select_index: int):
        """结构变更后重建列表（题号按位置重排），并恢复选中。"""
        # 置 -1，避免重建过程中 currentRowChanged 触发对旧索引的误保存
        self.current_index = -1
        self.current_question = None

        self.question_list.blockSignals(True)
        self._reload_list_items()
        self.question_list.blockSignals(False)

        self.progress_bar.setMaximum(max(len(self.extracted_questions), 1))

        if 0 <= select_index < len(self.extracted_questions):
            self.question_list.setCurrentRow(select_index)
            # setCurrentRow 已被 blockSignals 之外触发；确保编辑区同步加载
            if self.current_index != select_index:
                self.on_question_selected(select_index)
        else:
            self.question_list.clearSelection()
            self.current_index = -1
            self.current_question = None
            self._clear_editor()
            self.update_ui_state()

    def _reload_list_items(self):
        """仅重建列表项（不改变选中），题号来自位置 i+1，因此自动重排。"""
        self.question_list.clear()
        type_names = ["单选题", "多选题", "判断题", "填空题", "简答题"]
        for i, q in enumerate(self.extracted_questions):
            confidence = q.get("confidence", 0.5)
            q_type = q.get("question_type", 1)
            type_name = type_names[q_type - 1] if 1 <= q_type <= 5 else "未知"
            text = q.get("question_text", "")
            display = text[:50] + "..." if len(text) > 50 else text
            item_text = f"{i + 1}. [{type_name}] {display} (置信度: {confidence:.2f})"
            if q.get("corrected"):
                item_text += " ✓"
            item = QListWidgetItem(item_text)
            if confidence < 0.3:
                item.setForeground(QColor("red"))
            elif confidence < 0.7:
                item.setForeground(QColor("orange"))
            else:
                item.setForeground(QColor("green"))
            item.setData(Qt.UserRole, i)
            self.question_list.addItem(item)

    def _clear_editor(self):
        """列表为空时清空右侧编辑区。"""
        self.question_edit.clear()
        self.answer_edit.clear()
        self.explanation_edit.clear()
        self.options_table.setRowCount(0)
        self.confidence_label.setText("置信度: 0.00")

    def update_ui_state(self):
        self.prev_btn.setEnabled(self.current_index > 0)
        self.next_btn.setEnabled(self.current_index < len(self.extracted_questions) - 1)
        self.progress_bar.setValue(self.current_index + 1)

    def apply_filters(self):
        filter_conf = self.filter_confidence.isChecked()
        filter_type = self.filter_type.currentIndex()

        for i in range(self.question_list.count()):
            item = self.question_list.item(i)
            q = self.extracted_questions[i]
            show = True
            if filter_conf and q.get("confidence", 0.5) >= 0.7:
                show = False
            if filter_type > 0 and q.get("question_type", 1) != filter_type:
                show = False
            item.setHidden(not show)

    def get_ai_suggestion(self):
        if not self.current_question:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.ai_suggest_btn.setEnabled(False)

        try:
            from ai_api import ai_assistant
            prompt = f"""请分析以下题目并提供修正建议：

题干：{self.current_question.get('question_text', '')}
题型：{self.current_question.get('question_type', 1)}
选项：{self.current_question.get('options', [])}
答案：{self.current_question.get('correct_answer', '')}
解析：{self.current_question.get('explanation', '')}

请提供修正建议。"""

            result = ai_assistant.search_question(prompt)
            if result and result.get("success"):
                self.ai_suggestion_text.setText(result["answer"])
                self.apply_ai_btn.setEnabled(True)
            else:
                self.ai_suggestion_text.setText("AI建议获取失败")
        except Exception as e:
            self.ai_suggestion_text.setText(f"获取AI建议出错: {e}")
        finally:
            self.ai_suggest_btn.setEnabled(True)
            QApplication.restoreOverrideCursor()

    def apply_ai_suggestion(self):
        QMessageBox.information(self, "提示", "请根据AI建议手动修改题目内容。")
        self.apply_ai_btn.setEnabled(False)

    def auto_correct_all(self):
        # ── 先检测AI配置是否可用 ──
        from config import SEARCH_AI_CONFIG
        if not SEARCH_AI_CONFIG.API_KEY or not SEARCH_AI_CONFIG.BASE_URL or not SEARCH_AI_CONFIG.MODEL:
            QMessageBox.warning(
                self, "AI未配置",
                "搜题模型尚未配置，无法使用自动校正功能。\n\n"
                "请先在 设置 → AI模型配置 中配置搜题模型的 API Key、Base URL 和 Model。"
            )
            return

        reply = QMessageBox.question(
            self, "自动校正",
            "确定要自动校正所有低置信度题目吗？\n"
            "这将调用AI逐题校正，可能需要较长时间。",
            QMessageBox.Yes | QMessageBox.No
        )
        if reply != QMessageBox.Yes:
            return

        QApplication.setOverrideCursor(Qt.WaitCursor)
        corrected_count = 0
        failed_count = 0

        try:
            from ai_api import ai_assistant
            low_conf_indices = [
                i for i, q in enumerate(self.extracted_questions)
                if q.get("confidence", 0.5) < 0.7
            ]

            if not low_conf_indices:
                QMessageBox.information(self, "提示", "没有低置信度题目需要校正。")
                return

            total = len(low_conf_indices)

            for progress_idx, i in enumerate(low_conf_indices):
                q = self.extracted_questions[i]

                # 更新进度条
                pct = int((progress_idx + 1) / total * 100)
                self.progress_bar.setValue(pct)
                QApplication.processEvents()

                prompt = f"""请校正以下题目，返回JSON格式：
{{
    "question_text": "校正后的题干",
    "question_type": 题型编号(1单选2多选3判断4填空5简答),
    "options": ["校正后的选项A", "选项B", ...],
    "correct_answer": "校正后的答案(选择题用字母如A/AB)",
    "explanation": "校正后的解析"
}}

原题目：
题干：{q.get('question_text', '')}
选项：{q.get('options', [])}
答案：{q.get('correct_answer', '')}
解析：{q.get('explanation', '')}

注意：如果无法确定答案，correct_answer填"无"；无解析填"无"。
只返回JSON，不要其他内容。"""

                try:
                    result = ai_assistant.search_question(prompt)
                    if result and result.get("success"):
                        json_match = re.search(r'\{.*\}', result["answer"], re.DOTALL)
                        if json_match:
                            corrected = json.loads(json_match.group(0))
                            # 验证返回数据的合法性
                            if corrected.get("question_text") and len(corrected["question_text"].strip()) >= 5:
                                self.extracted_questions[i].update(corrected)
                                self.extracted_questions[i]["confidence"] = 0.8
                                self.extracted_questions[i]["corrected"] = True
                                corrected_count += 1
                                self.update_list_item(i)
                            else:
                                failed_count += 1
                        else:
                            failed_count += 1
                    else:
                        failed_count += 1
                except Exception as e:
                    log.warning("自动校正第%d题失败: %s", i + 1, e)
                    failed_count += 1

            msg = f"自动校正完成！\n\n成功校正：{corrected_count} 题"
            if failed_count:
                msg += f"\n校正失败：{failed_count} 题（建议手动检查）"
            QMessageBox.information(self, "完成", msg)

        except Exception as e:
            QMessageBox.warning(self, "失败", f"自动校正出错: {e}")
        finally:
            self.progress_bar.setValue(0)
            QApplication.restoreOverrideCursor()

    def finish_correction(self):
        self.save_current_question()
        valid = [q for q in self.extracted_questions
                 if q.get("question_text") and len(q.get("question_text", "").strip()) >= 5]
        if not valid:
            QMessageBox.warning(self, "警告", "没有有效的题目！")
            return
        self.corrected_questions = valid
        self.accept()

    def get_corrected_questions(self):
        return self.corrected_questions