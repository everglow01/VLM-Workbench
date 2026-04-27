from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QDragEnterEvent, QDropEvent, QMouseEvent, QPixmap, QResizeEvent
from PyQt5.QtWidgets import QLabel, QFileDialog

SUPPORTED = (".jpg", ".jpeg", ".png", ".webp", ".bmp")


class ImageDropWidget(QLabel):
    image_selected = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(400, 300)
        self.setStyleSheet("border: 2px dashed #888; color: #666;")
        self.setText("Drop image here\nor click to upload")
        self._path: str | None = None

    def current_path(self) -> str | None:
        return self._path

    def mousePressEvent(self, ev: QMouseEvent) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select image",
            "",
            "Images (*.jpg *.jpeg *.png *.webp *.bmp)",
        )
        if path:
            self._set_image(path)

    def dragEnterEvent(self, a0: QDragEnterEvent) -> None:
        if a0.mimeData().hasUrls():
            a0.acceptProposedAction()

    def dropEvent(self, a0: QDropEvent) -> None:
        urls = a0.mimeData().urls()
        if not urls:
            return
        path = urls[0].toLocalFile()
        if path.lower().endswith(SUPPORTED):
            self._set_image(path)

    def _set_image(self, path: str) -> None:
        pix = QPixmap(path)
        if pix.isNull():
            return
        self._path = path
        self.setPixmap(
            pix.scaled(
                self.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )
        self.image_selected.emit(path)

    def resizeEvent(self, a0: QResizeEvent) -> None:
        super().resizeEvent(a0)
        if self._path:
            pix = QPixmap(self._path)
            if not pix.isNull():
                self.setPixmap(
                    pix.scaled(
                        self.size(),
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
