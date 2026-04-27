from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QLabel,
)


class SummaryPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)

        header = QHBoxLayout()
        header.addWidget(QLabel("Summary & Q&A:"))
        self.tokens_label = QLabel("")
        self.tokens_label.setStyleSheet("color: #888;")
        header.addWidget(self.tokens_label)
        header.addStretch()
        layout.addLayout(header)

        self.text = QTextEdit()
        self.text.setReadOnly(True)
        layout.addWidget(self.text)

    def clear(self):
        self.text.clear()
        self.tokens_label.setText("")

    def show_status(self, msg: str):
        self.text.setPlainText(msg)
        self.tokens_label.setText("")

    def show_error(self, msg: str):
        self.text.setPlainText(f"[Error]\n{msg}")
        self.tokens_label.setText("")

    def show_result(self, content: str, usage: dict | None = None):
        self.text.setPlainText(content)
        if usage:
            self.tokens_label.setText(
                f"tokens: {usage.get('total_tokens', 0)} "
                f"(in {usage.get('prompt_tokens', 0)} / out {usage.get('completion_tokens', 0)})"
            )
        else:
            self.tokens_label.setText("")
