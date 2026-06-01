# 🎬 AI Content Studio
> Semi-Automated YouTube Video Production — 100% Free & Local

---

## What This Does
Takes a video topic → generates a full structured script via Gemini → auto-produces voiceovers (edge-tts) and images (Pollinations.ai) → lets you review/edit everything in a React dashboard → renders a final upload-ready MP4 with FFmpeg.

**Cost: ₹0. Forever.**

---

## Prerequisites

### 1. Install FFmpeg (Windows)
- Go to: https://www.gyan.dev/ffmpeg/builds/
- Download `ffmpeg-release-essentials.zip`
- Extract to `C:\ffmpeg`
- Add `C:\ffmpeg\bin` to your System PATH:
  - Search "Environment Variables" in Start Menu
  - Under System Variables → find `Path` → Edit → New → `C:\ffmpeg\bin`
- Verify: open a new terminal and run `ffmpeg -version`

### 2. Python 3.10+ (already installed)
### 3. Node.js 18+ (already installed)
### 4. Git (already installed)

---

## Setup

### Backend
```bash
cd ai-content-studio/backend

# Create virtual environment
python -m venv venv

# Activate it (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r ../requirements.txt

# Set up environment
copy ..\.env.example ..\env
# Edit .env and add your Gemini API key

# Run the server
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend
```bash
cd ai-content-studio/frontend

# Install dependencies
npm install

# Run dev server
npm run dev
```

Then open: http://localhost:5173

---

## Project Structure
```
ai-content-studio/
├── backend/
│   ├── main.py                   # FastAPI server + all routes
│   ├── services/
│   │   ├── script_engine.py      # Gemini → structured JSON scenes
│   │   ├── asset_pipeline.py     # TTS + image generation (async)
│   │   └── video_assembler.py    # FFmpeg render logic
│   ├── sessions/                 # Per-session assets (gitignored)
│   └── output/                   # Final rendered videos (gitignored)
├── frontend/                     # React + Vite + Tailwind dashboard
├── requirements.txt
├── .env.example
└── README.md
```

---

## Workflow
1. Enter topic + duration in the dashboard
2. Click "Generate Script" — Gemini writes a structured scene-by-scene script
3. Wait ~2 minutes — voiceovers and images auto-generate for every scene
4. Review each scene: edit text, replay audio, swap images
5. Click "Render Video" — FFmpeg assembles the final MP4
6. Upload to YouTube

---

## Phase Build Log
- **Phase 1** — Foundation, FastAPI skeleton, session management ✅
- **Phase 2** — Gemini script engine 🔄
- **Phase 3** — Asset pipeline (TTS + images) 🔄
- **Phase 4** — React dashboard 🔄
- **Phase 5** — FFmpeg video assembler 🔄
- **Phase 6** — YT monetization audit 🔄
