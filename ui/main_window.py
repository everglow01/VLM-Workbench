import json

from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QKeySequence
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton,
    QRadioButton, QButtonGroup, QLabel, QPlainTextEdit, QSplitter,
    QMessageBox, QGroupBox, QShortcut,
)

import openai

from core.backend_base import BaseVLMBackend
from core import config
from core.qwen_api_backend import QwenAPIBackend
from core.summary_backend import QwenTextBackend
from modes import REGISTRY
from modes import summary as summary_mode
from ui.image_drop_widget import ImageDropWidget
from ui.result_panel import ResultPanel
from ui.summary_panel import SummaryPanel
from ui.api_config_dialog import ApiConfigDialog
from utils import image_utils


def _friendly_error(exc: Exception) -> str:
    if isinstance(exc, openai.AuthenticationError):
        return "Invalid API key. Please check your API Config."
    if isinstance(exc, openai.RateLimitError):
        return "Rate limit or quota exceeded. Please wait and try again."
    if isinstance(exc, openai.APITimeoutError):
        return "Request timed out. Check network or try a smaller image."
    if isinstance(exc, openai.APIConnectionError):
        return "Cannot reach the API server. Check your network."
    if isinstance(exc, openai.BadRequestError):
        return f"Bad request: {exc}"
    if isinstance(exc, FileNotFoundError):
        return f"Image file not found: {exc}"
    return f"{type(exc).__name__}: {exc}"


class AnalyzeWorker(QThread):
    finished_ok = pyqtSignal(dict, object)  # data, usage_or_None
    failed = pyqtSignal(str)

    def __init__(self, backend: BaseVLMBackend, image_path: str, prompt: str):
        super().__init__()
        self.backend = backend
        self.image_path = image_path
        self.prompt = prompt
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            b64 = image_utils.load_and_encode(self.image_path)
            data, usage = self.backend.analyze(b64, self.prompt)
            if self._cancelled:
                return
            self.finished_ok.emit(data, usage)
        except Exception as e:
            if self._cancelled:
                return
            self.failed.emit(_friendly_error(e))


class SummaryWorker(QThread):
    finished_ok = pyqtSignal(str, object)  # text, usage_or_None
    failed = pyqtSignal(str)

    def __init__(self, backend: QwenTextBackend, prompt: str):
        super().__init__()
        self.backend = backend
        self.prompt = prompt
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        try:
            text, usage = self.backend.summarize(self.prompt)
            if self._cancelled:
                return
            self.finished_ok.emit(text, usage)
        except Exception as e:
            if self._cancelled:
                return
            self.failed.emit(_friendly_error(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VLM Scene Understanding")
        self.resize(1400, 900)

        self._worker_a: AnalyzeWorker | None = None
        self._worker_b: SummaryWorker | None = None
        self._busy = False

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

        v_splitter = QSplitter(Qt.Orientation.Vertical)
        outer.addWidget(v_splitter, 1)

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
        self.instruction_edit.setMaximumHeight(110)
        controls_layout.addWidget(self.instruction_edit)

        controls_layout.addWidget(QLabel("Question about the scene (optional):"))
        self.question_edit = QPlainTextEdit()
        self.question_edit.setPlaceholderText(
            "e.g. 'How many pedestrians are visible?'"
        )
        self.question_edit.setMaximumHeight(110)
        controls_layout.addWidget(self.question_edit)

        self.analyze_btn = QPushButton("Analyze")
        self.analyze_btn.clicked.connect(self._on_button_click)  # type: ignore[attr-defined]
        controls_layout.addWidget(self.analyze_btn)

        controls_layout.addStretch()
        upper_layout.addWidget(controls, 1)
        v_splitter.addWidget(upper)

        h_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.result_panel = ResultPanel()
        self.summary_panel = SummaryPanel()
        h_splitter.addWidget(self.result_panel)
        h_splitter.addWidget(self.summary_panel)
        h_splitter.setSizes([700, 700])
        v_splitter.addWidget(h_splitter)
        v_splitter.setSizes([500, 400])

        self._setup_shortcuts()

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self._open_image) # pyright: ignore[reportCallIssue]
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self._shortcut_analyze)  # type: ignore
        QShortcut(QKeySequence("Ctrl+E"), self, activated=self.result_panel._export)  # type: ignore[attr-defined]

    def _open_image(self):
        self.image_widget.mousePressEvent(None)  # type: ignore[arg-type]

    def _shortcut_analyze(self):
        if not self._busy:
            self._on_analyze()

    def _current_mode_key(self) -> str:
        return self._mode_keys[self.mode_group.checkedId()]

    def _open_config(self):
        ApiConfigDialog(self).exec_()

    def _build_vision_backend(self) -> QwenAPIBackend | None:
        cfg = config.load()
        if not cfg.get("api_key"):
            return None
        return QwenAPIBackend(
            api_key=cfg["api_key"],
            base_url=cfg.get("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
            model=cfg.get("model", "qwen-vl-plus"),
        )

    def _build_summary_backend(self) -> QwenTextBackend | None:
        cfg = config.load()
        if not cfg.get("api_key"):
            return None
        return QwenTextBackend(
            api_key=cfg["api_key"],
            base_url=cfg.get("base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
            model=cfg.get("summary_model", "qwen-plus"),
        )

    def _set_busy(self, busy: bool):
        self._busy = busy
        self.analyze_btn.setText("Cancel" if busy else "Analyze")

    def _on_button_click(self):
        if self._busy:
            self._on_cancel()
        else:
            self._on_analyze()

    def _on_analyze(self):
        path = self.image_widget.current_path()
        if not path:
            QMessageBox.warning(self, "No image", "Please select an image first.")
            return

        backend = self._build_vision_backend()
        if backend is None or not backend.is_available():
            QMessageBox.warning(
                self, "API not configured",
                "Please set the API key via 'API Config' first.",
            )
            return

        mode_key = self._current_mode_key()
        prompt = REGISTRY[mode_key]["build_prompt"](self.instruction_edit.toPlainText())
        question = self.question_edit.toPlainText()

        self._set_busy(True)
        self.result_panel.show_status("Analyzing image... please wait.")
        self.summary_panel.clear()

        self._worker_a = AnalyzeWorker(backend, path, prompt)
        self._worker_a.finished_ok.connect(
            lambda d, u: self._on_stage_a_done(d, u, mode_key, question)
        )
        self._worker_a.failed.connect(self._on_stage_a_failed)
        self._worker_a.finished.connect(self._worker_a.deleteLater)  # type: ignore[attr-defined]
        self._worker_a.start()

    def _on_cancel(self):
        if self._worker_a is not None:
            self._worker_a.cancel()
        if self._worker_b is not None:
            self._worker_b.cancel()
        self._set_busy(False)
        self.result_panel.show_status("(cancelled)")
        self.summary_panel.show_status("(cancelled)")

    def _on_stage_a_done(self, data: dict, usage: dict | None, mode_key: str, question: str):
        self.result_panel.show_result(data, mode_key, usage)
        self._start_stage_b(data, question)

    def _on_stage_a_failed(self, msg: str):
        self._set_busy(False)
        self.result_panel.show_error(msg)
        self.summary_panel.clear()

    def _start_stage_b(self, data: dict, question: str):
        backend = self._build_summary_backend()
        if backend is None:
            self._set_busy(False)
            self.summary_panel.show_error("Summary backend not configured.")
            return

        json_text = json.dumps(data, indent=2, ensure_ascii=False)
        prompt = summary_mode.build_prompt(json_text, question)

        self.summary_panel.show_status("Generating summary...")

        self._worker_b = SummaryWorker(backend, prompt)
        self._worker_b.finished_ok.connect(self._on_stage_b_done)
        self._worker_b.failed.connect(self._on_stage_b_failed)
        self._worker_b.finished.connect(self._worker_b.deleteLater)  # type: ignore[attr-defined]
        self._worker_b.start()

    def _on_stage_b_done(self, text: str, usage: dict | None):
        self._set_busy(False)
        self.summary_panel.show_result(text, usage)

    def _on_stage_b_failed(self, msg: str):
        self._set_busy(False)
        self.summary_panel.show_error(msg)
