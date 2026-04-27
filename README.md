# 🎯 VLM Scene Understanding

A small but punchy PyQt5 desktop app that turns any image into structured scene knowledge — powered by **Qwen-VL** through the DashScope OpenAI-compatible API.

It runs two analysis modes (🚗 Autonomous Driving and 🤖 Embodied Intelligence), and pairs the raw JSON output with a natural-language summary + Q&A produced by a second, cheaper text model. Drop in an image, click **Analyze**, get both views side-by-side.

---

## ✨ Features

- 🖼️ **Drag-and-drop image upload** (also click to browse)
- 🚗🤖 **Two task modes** with mode-specific prompts and JSON schemas
- 💬 **Optional task instruction** + **scene question** boxes
- 🔁 **Two-stage pipeline**: vision model → structured JSON → text model → human-readable summary & answer
- 📊 **Token usage** displayed per call, so you can eyeball your spend
- ⛔ **Cancel** in-flight requests (UI returns instantly; pending result is discarded)
- 🧠 **Friendly error messages** — auth, rate-limit, timeout, network etc. are translated, not dumped raw
- ⌨️ **Keyboard shortcuts**: `Ctrl+O` open image, `Ctrl+Enter` analyze, `Ctrl+E` export JSON
- 💾 **Export results** to a timestamped `.json` file
- 🔌 **Pluggable backend** — local fine-tuned models can be wired in later by implementing one base class

---

## 🏗️ Tech Stack

| Layer | What we use |
|---|---|
| UI | PyQt5 |
| API client | `openai` SDK (talking to DashScope's compatible endpoint) |
| Vision model | `qwen-vl-plus` (swap to `qwen-vl-max` for demos) |
| Summary model | `qwen-plus` (text-only, ~10× cheaper than VL) |
| Image | Pillow (auto-resize to ≤ 1280px long edge, JPEG → base64) |
| HTTP | httpx with `trust_env=False` (skip system proxy) |
| Concurrency | `QThread` per stage |

---

## 📂 Project Structure

```
VLM_Qt/
├── main.py                       # Entry point
├── core/
│   ├── backend_base.py           # Abstract VLM backend
│   ├── qwen_api_backend.py       # Qwen-VL via OpenAI SDK + lenient JSON parser
│   ├── summary_backend.py        # qwen-plus text backend
│   └── config.py                 # ~/.config/vlm_scene/config.json I/O
├── modes/
│   ├── autonomous_driving.py     # Driving prompt + schema
│   ├── embodied_intel.py         # Embodied-AI prompt + schema
│   └── summary.py                # Summary / Q&A prompt builder
├── ui/
│   ├── main_window.py            # Layout, two workers, cancel, shortcuts, error map
│   ├── image_drop_widget.py      # Drag-drop / click-to-pick QLabel
│   ├── result_panel.py           # JSON view + token label + export
│   ├── summary_panel.py          # Plain-text summary + token label
│   └── api_config_dialog.py      # Edit API key / models / base URL
├── utils/
│   ├── image_utils.py            # Load + downscale + base64 encode
│   └── json_exporter.py          # Pretty JSON dump with timestamped filename
├── requirements.txt
└── README.md
```

Config lives **outside the repo** at `~/.config/vlm_scene/config.json` so secrets never end up in git.

---

## 🚀 Quick Start

### 1. Install dependencies

PyQt5 is best installed via the system package manager (avoids Qt plugin headaches on Linux):

```bash
sudo apt install python3-pyqt5    # Ubuntu / Debian
pip install -r requirements.txt   # openai, Pillow, httpx
```

Or use a venv if you prefer:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pyqt5 openai Pillow httpx
```

### 2. Get a DashScope API key

Sign up at [DashScope](https://dashscope.aliyuncs.com/) and grab a key (`sk-...`).

### 3. Run

```bash
python main.py
```

First launch: click **API Config** in the top-right, paste your key, click OK.
The config is written to `~/.config/vlm_scene/config.json`.

---

## 🎮 Usage

1. **Drop an image** onto the left panel (or click to pick one).
2. **Pick a mode** — Autonomous Driving or Embodied Intelligence.
3. *(Optional)* type a **task instruction** — e.g. *"focus on right-side pedestrians"* or *"move the red cup left of the blue book"*.
4. *(Optional)* type a **scene question** — e.g. *"How many cars are visible?"*.
5. Click **Analyze** (or press `Ctrl+Enter`).
6. Watch the two panels fill in:
   - **Left**: structured JSON from the vision model
   - **Right**: natural-language summary + answer to your question

While a request is in-flight, the button becomes **Cancel**. Click it to drop the result; the UI bounces back immediately.

---

## ⚙️ Configuration

`~/.config/vlm_scene/config.json`:

```json
{
  "api_key": "sk-xxxxxxxxxxxx",
  "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
  "model": "qwen-vl-plus",
  "summary_model": "qwen-plus"
}
```

You can edit it via the **API Config** dialog or by hand. Want to record a demo with a beefier model? Switch `model` to `qwen-vl-max` — that's the only change required. The same OpenAI client speaks to any DashScope-compatible model just by changing the model name.

---

## 🔄 How It Works

```
┌─────────────┐
│  Click      │
│  Analyze    │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────┐
│ Worker A (QThread)          │
│ ─ resize + base64 the image │
│ ─ qwen-vl-plus              │
│ ─ lenient-parse JSON        │
└────────────┬────────────────┘
             │ (data, usage)
             ▼
┌─────────────────────────────┐
│  ResultPanel (JSON view)    │  ← shown immediately
└────────────┬────────────────┘
             │ auto-relay
             ▼
┌─────────────────────────────┐
│ Worker B (QThread)          │
│ ─ qwen-plus (text only)     │
│ ─ prompt = JSON + question  │
└────────────┬────────────────┘
             │ (text, usage)
             ▼
┌─────────────────────────────┐
│  SummaryPanel               │
└─────────────────────────────┘
```

Why two stages? The JSON already distills everything visual the second model needs. Reusing a vision model for the rewrite would be 10× the cost and not measurably better.

The vision model output is parsed with a **3-tier lenient JSON parser**: direct `json.loads` → fenced ` ```json ... ``` ` block → first balanced `{...}/[...]` span → fall back to raw text. So when the model wraps its answer in chatty markdown, you still get structured fields.

---

## 🧩 Adding a New Mode

Two steps, no UI changes needed:

1. Create `modes/your_mode.py` with a `build_prompt(instruction: str = "") -> str` function.
2. Register it in `modes/__init__.py`'s `REGISTRY` dict.

The radio buttons populate from the registry, so a new mode appears automatically.

---

## 🔌 Adding a Local Fine-tuned Backend

When you're ready to ditch the cloud:

1. Subclass `BaseVLMBackend` in a new file (e.g. `core/local_backend.py`).
2. Implement `analyze(image_b64, prompt) -> (dict, usage_or_None)` and `is_available()`.
3. In `main_window._build_vision_backend`, branch on a config flag and instantiate your class.

The whole UI is decoupled — the worker just calls `backend.analyze(...)`.

---

## 🛣️ Roadmap

Things on the table, roughly ordered by ROI:

- 🎨 **Structured result rendering** — replace raw JSON dump with cards / risk badges per mode
- 📦 **Local fine-tuned model backend** — vLLM or HF Transformers, the whole point of the strategy pattern
- 🟦 **Bounding-box overlay** — coax Qwen-VL to return normalized coords, draw boxes on the original image
- 🔁 **Multi-backend comparison** — same image / question, plus vs max vs local, side-by-side
- 🌊 **Streaming output** — show tokens as they arrive (especially nice with `qwen-vl-max`)
- 💾 **History drawer** — every run auto-archived under `~/.local/share/vlm_scene/history/` with image + JSON + summary
- ✏️ **Custom mode editor** — define new modes in the UI without touching code
- 🎬 **Video frame analysis** — extract frames, batch them, render a timeline
- 📦 **Result cache** — `hash(image+prompt) → cached.json` to save tokens during dev

PRs / suggestions welcome 🍻

---

## 🐛 Known Quirks

- **Cancel doesn't truly abort the HTTP request** — the OpenAI SDK is synchronous. The UI recovers instantly, but the server still does the work; we just throw the result away. Live with it for now.
- **DashScope `usage` field** is returned for both models, but format may shift; the code defensively reads attributes and falls back to `None` if they're missing.
- **Image > 1280px on long edge gets resized** — Qwen-VL has pixel limits and big base64 strings make HTTP bodies fat. If you need the full-resolution model view, raise `MAX_EDGE` in `utils/image_utils.py`.

---

Made with PyQt5, a lot of `print()` statements that were later deleted, and ☕.
