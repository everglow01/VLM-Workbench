from PyQt5.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QDialogButtonBox, QVBoxLayout,
)

from core import config


class ApiConfigDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("API Config")
        self.setMinimumWidth(480)

        cfg = config.load()

        self.api_key_edit = QLineEdit(cfg.get("api_key", ""))
        self.api_key_edit.setEchoMode(QLineEdit.Password)
        self.base_url_edit = QLineEdit(
            cfg.get("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        )
        self.model_edit = QLineEdit(cfg.get("model", "qwen-vl-plus"))
        self.summary_model_edit = QLineEdit(cfg.get("summary_model", "qwen-plus"))

        form = QFormLayout()
        form.addRow("API Key:", self.api_key_edit)
        form.addRow("Base URL:", self.base_url_edit)
        form.addRow("Vision Model:", self.model_edit)
        form.addRow("Summary Model:", self.summary_model_edit)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self._on_accept) # type: ignore
        buttons.rejected.connect(self.reject) # type: ignore

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _on_accept(self):
        config.save({
            "api_key": self.api_key_edit.text().strip(),
            "base_url": self.base_url_edit.text().strip(),
            "model": self.model_edit.text().strip(),
            "summary_model": self.summary_model_edit.text().strip(),
        })
        self.accept()
