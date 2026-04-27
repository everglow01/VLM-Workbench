from PyQt5.QtCore import QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
    QRadioButton, QButtonGroup, QLabel, QPlainTextEdit, QSplitter,
    QMessageBox, QGroupBox,
)
from PyQt5.QtCore import Qt

from core.backend_base import BaseVLMBackend
from core import config
from core.qwen_api_backend import QwenAPIBackend
from modes import REGISTRY
from ui.image_drop_widget import ImageDropWidget
from ui.result_panel import ResultPanel
from ui.api_config_dialog import ApiConfigDialog
from utils import image_utils


class AnalyzeWorker(QThread):
    finished_ok = pyqtSignal(dict)
    failed = pyqtSignal(str)

    def __init__(self, backend: BaseVLMBackend, image_path: str, prompt: str):
        super().__init__()
        self.backend = backend
        self.image_path = image_path
        self.prompt = prompt

    def run(self):
        try:
            b64 = image_utils.load_and_encode(self.image_path)
            result = self.backend.analyze(b64, self.prompt)
            self.finished_ok.emit(result)
        except Exception as e:
            self.failed.emit(f"{type(e).__name__}: {e}")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VLM Scene Understanding")
        self.resize(1100, 750)
        self._worker: AnalyzeWorker | None = None

        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)

        top_bar = QHBoxLayout()
        top_bar.addWidget(QLabel("<b>VLM Scene Understanding</b>"))
        top_bar.addStretch()
        cfg_btn = QPushButton("API Config")
        cfg_btn.clicked.connect(self._open_config)  # type: ignore[attr-defined]
        top_bar.addWidget(cfg_btn)
        outer.addLayout(top_bar)

        splitter = QSplitter(Qt.Orientation.Vertical)
        outer.addWidget(splitter, 1)

        upper = QWidget()
        upper_layout = QHBoxLayout(upper)

        self.image_widget = ImageDropWidget()
        upper_layout.addWidget(self.image_widget, 2)

        controls = QWidget()
        controls_layout = QVBoxLayout(controls)

        mode_box = QGroupBox("Mode")
        mode_layout = QVBoxLayout(mode_box)
        self.mode_group = QButtonGroup(self)
        self._mode_keys = list(REGISTRY.keys())
        for i, key in enumerate(self._mode_keys):
            rb = QRadioButton(REGISTRY[key]["label"])
            if i == 0:
                rb.setChecked(True)
            self.mode_group.addButton(rb, i)
            mode_layout.addWidget(rb)
        controls_layout.addWidget(mode_box)

        controls_layout.addWidget(QLabel("Instruction (optional):"))
        self.instruction_edit = QPlainTextEdit()
        self.instruction_edit.setPlaceholderText(
            "e.g. 'Move the red cup to the left of the blue book'"
        )
        self.instruction_edit.setMaximumHeight(140)
        controls_layout.addWidget(self.instruction_edit)

        self.analyze_btn = QPushButton("Analyze")
        self.analyze_btn.clicked.connect(self._on_analyze)  # type: ignore[attr-defined]
        controls_layout.addWidget(self.analyze_btn)

        controls_layout.addStretch()
        upper_layout.addWidget(controls, 1)
        splitter.addWidget(upper)

        self.result_panel = ResultPanel()
        splitter.addWidget(self.result_panel)
        splitter.setSizes([450, 300])

    def _current_mode_key(self) -> str:
        return self._mode_keys[self.mode_group.checkedId()]

    def _open_config(self):
        ApiConfigDialog(self).exec_()

    def _build_backend(self):
        cfg = config.load()
        if not cfg.get("api_key"):
            return None
        return QwenAPIBackend(
            api_key=cfg["api_key"],
            base_url=cfg.get("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
            model=cfg.get("model", "qwen-vl-plus"),
        )

    def _on_analyze(self):
        path = self.image_widget.current_path()
        if not path:
            QMessageBox.warning(self, "No image", "Please select an image first.")
            return

        backend = self._build_backend()
        if backend is None or not backend.is_available():
            QMessageBox.warning(
                self, "API not configured",
                "Please set the API key via 'API Config' first.",
            )
            return

        mode_key = self._current_mode_key()
        prompt = REGISTRY[mode_key]["build_prompt"](self.instruction_edit.toPlainText())

        self.analyze_btn.setEnabled(False)
        self.result_panel.show_status("Analyzing... please wait.")

        self._worker = AnalyzeWorker(backend, path, prompt)
        self._worker.finished_ok.connect(lambda d: self._on_done(d, mode_key))
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(self._worker.deleteLater)  # type: ignore[attr-defined]
        self._worker.start()

    def _on_done(self, data: dict, mode_key: str):
        self.analyze_btn.setEnabled(True)
        self.result_panel.show_result(data, mode_key)

    def _on_failed(self, msg: str):
        self.analyze_btn.setEnabled(True)
        self.result_panel.show_error(msg)
