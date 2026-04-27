import json
import time
from pathlib import Path


def default_filename(mode: str) -> str:
    ts = time.strftime("%Y%m%d_%H%M%S")
    return f"vlm_result_{mode}_{ts}.json"


def export(data: dict, path: str) -> None:
    Path(path).write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
