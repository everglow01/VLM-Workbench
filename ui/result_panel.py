import json
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit, QPushButton,
    QLabel, QFileDialog, QMessageBox,
)

from utils import json_exporter


def _format_usage(usage: dict | None) -> str:
    if not usage:
        return ""
    return (
        f"tokens: {usage.get('total_tokens', 0)} "
        f"(in {usage.get('prompt_tokens', 0)} / out {usage.get('completion_tokens', 0)})"
    )


class ResultPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._data = None
        self._mode = ""

        layout = QVBoxLayout(self)

        header = QHBoxLayout()
        header.addWidget(QLabel("Results (JSON):"))
        self.tokens_label = QLabel("")
        self.tokens_label.setStyleSheet("color: #888;")
        header.addWidget(self.tokens_label)
        header.addStretch()
        self.export_btn = QPushButton("Export JSON")
        self.export_btn.setEnabled(False)
        self.export_btn.clicked.connect(self._export)  # type: ignore[attr-defined]
        header.addWidget(self.export_btn)
        layout.addLayout(header)

        self.text = QTextEdit()
        self.text.setReadOnly(True)
        self.text.setStyleSheet("font-family: monospace;")
        layout.addWidget(self.text)

    def clear(self):
        self._data = None
        self.text.clear()
        self.tokens_label.setText("")
        self.export_btn.setEnabled(False)

    def show_status(self, msg: str):
        self.text.setPlainText(msg)
        self.tokens_label.setText("")
        self.export_btn.setEnabled(False)

    def show_error(self, msg: str):
        self.text.setPlainText(f"[Error]\n{msg}")
        self.tokens_label.setText("")
        self.export_btn.setEnabled(False)

    def show_result(self, data: dict, mode: str, usage: dict | None = None):
        self._data = data
        self._mode = mode
        self.text.setPlainText(json.dumps(data, indent=2, ensure_ascii=False))
        self.tokens_label.setText(_format_usage(usage))
        self.export_btn.setEnabled(True)

    def _export(self):
        if self._data is None:
            return
        default_name = json_exporter.default_filename(self._mode or "result")
        path, _ = QFileDialog.getSaveFileName(
            self, "Export JSON", default_name, "JSON (*.json)"
        )
        if not path:
            return
        try:
            json_exporter.export(self._data, path)
            QMessageBox.information(self, "Export", f"Saved to {path}")
        except Exception as e:
            QMessageBox.warning(self, "Export failed", str(e))
