import base64
import io
from PIL import Image

MAX_EDGE = 1280


def load_and_encode(path: str) -> str:
    """Load an image, downscale if needed, return JPEG base64 string."""
    img = Image.open(path)
    if img.mode != "RGB":
        img = img.convert("RGB")

    w, h = img.size
    longest = max(w, h)
    if longest > MAX_EDGE:
        scale = MAX_EDGE / longest
        img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    return base64.b64encode(buf.getvalue()).decode("ascii")
