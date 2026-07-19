# ui/import_stats_dialog.py - 导入统计对话框
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QTextEdit, QFrame)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from utils import analyze_questions_statistics, format_statistics_report
from ui.theme import Colors, Typography, Spacing, Radius, Theme


class ImportStatisticsDialog(QDialog):
    """导入统计对话框 - 显示题目导入质量分析"""

    ACTION_SAVE = "save"
    ACTION_REVIEW = "review"
    ACTION_CANCEL = "cancel"
    
    def __init__(self, questions, parent=None):
        super().__init__(parent)
        self.questions = questions
        self.stats = analyze_questions_statistics(questions)
        self.selected_action = self.ACTION_CANCEL
        self._init_ui()
        
    def _init_ui(self):
        self.setWindowTitle("📊 导入统计")
        self.setMinimumSize(680, 560)
        self.setModal(True)
        self.setStyleSheet(f"QDialog {{ background-color: {Colors.APP_BG}; }}")
        
        layout = QVBoxLayout(self)
        layout.setSpacing(Spacing.LG)
        layout.setContentsMargins(*Spacing.DIALOG_PADDING)
        
        # 标题
        title = QLabel("📊 导入统计报告")
        title.setStyleSheet(Theme.heading(2))
        layout.addWidget(title)
        
        # 分隔线
        line = QFrame()
        line.setStyleSheet(Theme.divider())
        layout.addWidget(line)
        
        # 摘要卡片
        summary_frame = QFrame()
        summary_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.SURFACE};
                border: 1px solid {Colors.BORDER_LIGHT};
                border-radius: {Radius.LG}px;
            }}
        """)
        summary_layout = QHBoxLayout(summary_frame)
        summary_layout.setContentsMargins(Spacing.XL, Spacing.LG, Spacing.XL, Spacing.LG)
        summary_layout.setSpacing(Spacing.XXXL)

        summary_items = [
            ("总题数", str(self.stats['total'])),
            ("含答案", f"{self.stats['has_answer']}/{self.stats['total']}"),
            ("低置信度", str(self.stats['low_confidence'])),
        ]
        for title_text, value_text in summary_items:
            item_layout = QVBoxLayout()
            item_layout.setSpacing(Spacing.XS)

            item_title = QLabel(title_text)
            item_title.setStyleSheet(f"color:{Colors.TEXT_TERTIARY}; font-size:{Typography.CAPTION}px; background:transparent; border:none;")
            item_value = QLabel(value_text)
            item_value.setStyleSheet(f"color:{Colors.TEXT_PRIMARY}; font-size:{Typography.H2}px; font-weight:700; background:transparent; border:none;")

            item_layout.addWidget(item_title)
            item_layout.addWidget(item_value)
            summary_layout.addLayout(item_layout)

        summary_layout.addStretch()
        layout.addWidget(summary_frame)

        # 统计报告文本
        report_text = format_statistics_report(self.stats)
        self.report = QTextEdit()
        self.report.setPlainText(report_text)
        self.report.setReadOnly(True)
        self.report.setStyleSheet(f"""
            QTextEdit {{
                border: 1px solid {Colors.BORDER_DEFAULT};
                border-radius: {Radius.LG}px;
                padding: {Spacing.MD}px;
                background-color: {Colors.SURFACE};
                color: {Colors.TEXT_SECONDARY};
                font-family: {Typography.FONT_MONO};
                font-size: {Typography.BODY}px;
            }}
        """)
        layout.addWidget(self.report, 1)
        
        # 质量评分视觉指示
        quality_score = (
            (self.stats['has_answer'] / max(1, self.stats['total'])) * 0.5 +
            (self.stats['has_explanation'] / max(1, self.stats['total'])) * 0.3 +
            ((self.stats['total'] - self.stats['low_confidence']) / max(1, self.stats['total'])) * 0.2
        ) * 100
        
        # 根据分数决定渐变色
        if quality_score >= 80:
            grad_stops = "stop:0 #34C759, stop:1 #30D158"
        elif quality_score >= 60:
            grad_stops = "stop:0 #FF9F0A, stop:0.5 #FFB340, stop:1 #34C759"
        else:
            grad_stops = "stop:0 #FF453A, stop:0.5 #FF9F0A, stop:1 #30D158"
            
        score_frame = QFrame()
        score_frame.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, {grad_stops});
                border-radius: {Radius.LG}px;
                padding: {Spacing.LG}px;
            }}
        """)
        score_layout = QVBoxLayout(score_frame)
        
        score_label = QLabel(f"质量评分：{quality_score:.1f}/100")
        score_label.setStyleSheet(f"""
            QLabel {{
                color: {Colors.TEXT_INVERSE};
                font-size: {Typography.H3}px;
                font-weight: 700;
                background: transparent;
            }}
        """)
        score_label.setAlignment(Qt.AlignCenter)
        score_layout.addWidget(score_label)
        
        # 评价文本
        if quality_score >= 90:
            assessment = "✅ 优秀！题目质量很高，可以直接使用"
        elif quality_score >= 75:
            assessment = "👍 良好，建议检查低置信度题目"
        elif quality_score >= 60:
            assessment = "⚠️  一般，建议进行人工校对"
        else:
            assessment = "❌ 较差，强烈建议全面校对"
        
        assessment_label = QLabel(assessment)
        assessment_label.setStyleSheet(f"""
            QLabel {{
                color: {Colors.TEXT_INVERSE};
                font-size: {Typography.BODY}px;
                background: transparent;
            }}
        """)
        assessment_label.setAlignment(Qt.AlignCenter)
        score_layout.addWidget(assessment_label)
        
        layout.addWidget(score_frame)
        
        # 决策建议
        decision_frame = QFrame()
        decision_frame.setStyleSheet(Theme.status_warning())
        decision_layout = QVBoxLayout(decision_frame)
        decision_layout.setContentsMargins(Spacing.LG, Spacing.LG, Spacing.LG, Spacing.LG)
        decision_layout.setSpacing(Spacing.SM)

        decision_title = QLabel("下一步")
        decision_title.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: {Typography.BODY}px; font-weight: 700; background: transparent; border: none;")
        decision_layout.addWidget(decision_title)

        if self.stats['low_confidence'] > 0 or self.stats['has_answer'] < self.stats['total']:
            next_step_text = "建议先进入人工校对，优先处理缺少答案或低置信度题目。"
        else:
            next_step_text = "导入质量较稳定，可以直接保存到题库；如需微调也可先进入人工校对。"

        decision_label = QLabel(next_step_text)
        decision_label.setWordWrap(True)
        decision_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: {Typography.BODY}px; background: transparent; border: none;")
        decision_layout.addWidget(decision_label)
        layout.addWidget(decision_frame)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(Spacing.MD)
        
        export_btn = QPushButton("📄 导出报告")
        export_btn.clicked.connect(self._export_report)
        export_btn.setStyleSheet(Theme.tool_btn())
        btn_layout.addWidget(export_btn)

        btn_layout.addStretch()

        review_btn = QPushButton("人工校对")
        review_btn.clicked.connect(lambda: self._finish(self.ACTION_REVIEW))
        review_btn.setStyleSheet(Theme.ghost_btn())
        btn_layout.addWidget(review_btn)
        
        save_btn = QPushButton("直接保存")
        save_btn.clicked.connect(lambda: self._finish(self.ACTION_SAVE))
        save_btn.setDefault(True)
        save_btn.setStyleSheet(Theme.success_btn())
        btn_layout.addWidget(save_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        cancel_btn.setStyleSheet(Theme.tool_btn())
        btn_layout.addWidget(cancel_btn)
        
        layout.addLayout(btn_layout)

    def reject(self):
        self.selected_action = self.ACTION_CANCEL
        super().reject()

    def _finish(self, action):
        self.selected_action = action
        self.accept()
        
    def _export_report(self):
        """导出统计报告"""
        from PyQt5.QtWidgets import QFileDialog
        from datetime import datetime
        
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "导出统计报告",
            f"导入统计_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            "文本文件 (*.txt);;所有文件 (*.*)"
        )
        
        if filename:
            try:
                report_text = format_statistics_report(self.stats)
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(report_text)
                    f.write("\n\n" + "="*60 + "\n")
                    f.write(f"导出时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.information(self, "成功", f"统计报告已导出到：\n{filename}")
            except Exception as e:
                from PyQt5.QtWidgets import QMessageBox
                QMessageBox.critical(self, "错误", f"导出失败：{str(e)}")
    
    def get_stats(self):
        """获取统计数据"""
        return self.stats

    def get_selected_action(self):
        """获取用户在导入摘要中的后续操作选择"""
        return self.selected_action