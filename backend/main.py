import os
import uuid
import json
import asyncio
from pathlib import Path
from dotenv import load_dotenv

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional

# Load environment variables from .env file
load_dotenv()

# ── Directory Setup ────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
SESSIONS_DIR = BASE_DIR / "sessions"
OUTPUT_DIR = BASE_DIR / "output"

SESSIONS_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# ── FastAPI App ────────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI Content Studio",
    description="Semi-Automated YouTube Video Production — 100% Free & Local",
    version="1.0.0"
)

# ── CORS (Allow React frontend on localhost:5173 to talk to this backend) ──────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Serve static session assets (audio + images) to the frontend ───────────────
app.mount("/sessions", StaticFiles(directory=str(SESSIONS_DIR)), name="sessions")
app.mount("/output", StaticFiles(directory=str(OUTPUT_DIR)), name="output")


# ── Pydantic Request/Response Models ──────────────────────────────────────────

class ScriptRequest(BaseModel):
    topic: str
    duration_minutes: int = 10          # Target video length
    niche: str = "stoic philosophy"     # Locked niche for prompt optimization
    style: str = "cinematic dark"       # Visual style identity

class RegenerateRequest(BaseModel):
    session_id: str
    scene_number: int
    regenerate_audio: bool = False
    regenerate_image: bool = False
    updated_narration: Optional[str] = None   # If user edited the text

class RenderRequest(BaseModel):
    session_id: str
    burn_subtitles: bool = True
    output_filename: Optional[str] = None


# ── Session Helpers ────────────────────────────────────────────────────────────

def get_session_path(session_id: str) -> Path:
    return SESSIONS_DIR / session_id

def load_session(session_id: str) -> dict:
    """Load a session's state.json file."""
    state_file = get_session_path(session_id) / "state.json"
    if not state_file.exists():
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found.")
    with open(state_file, "r", encoding="utf-8") as f:
        return json.load(f)

def save_session(session_id: str, state: dict):
    """Save/overwrite a session's state.json file."""
    state_file = get_session_path(session_id) / "state.json"
    with open(state_file, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.get("/")
def root():
    return {
        "message": "AI Content Studio API is running.",
        "docs": "http://localhost:8000/docs"
    }


@app.get("/health")
def health_check():
    """Simple health check for the frontend to ping on startup."""
    return {"status": "ok", "gemini_key_set": bool(os.getenv("GEMINI_API_KEY"))}


@app.post("/generate/script")
async def generate_script(request: ScriptRequest, background_tasks: BackgroundTasks):
    import traceback
    import sys

    print("=" * 60, flush=True)
    print("[DIAGNOSTIC] /generate/script HIT", flush=True)
    print(f"[DIAGNOSTIC] Request: {request}", flush=True)
    print("=" * 60, flush=True)

    try:
        print("[DIAGNOSTIC] Step 1: Importing script_engine...", flush=True)
        from services.script_engine import generate_scene_script
        print("[DIAGNOSTIC] Step 1: OK", flush=True)

        print("[DIAGNOSTIC] Step 2: Importing asset_pipeline...", flush=True)
        from services.asset_pipeline import run_asset_pipeline
        print("[DIAGNOSTIC] Step 2: OK", flush=True)

        print("[DIAGNOSTIC] Step 3: Creating session folder...", flush=True)
        session_id = str(uuid.uuid4())
        session_path = get_session_path(session_id)
        session_path.mkdir(parents=True, exist_ok=True)
        print(f"[DIAGNOSTIC] Step 3: OK — session_id={session_id}", flush=True)

        print("[DIAGNOSTIC] Step 4: Calling Gemini...", flush=True)
        scenes = await generate_scene_script(
            topic=request.topic,
            duration_minutes=request.duration_minutes,
            niche=request.niche,
            style=request.style
        )
        print(f"[DIAGNOSTIC] Step 4: OK — {len(scenes)} scenes returned", flush=True)

        print("[DIAGNOSTIC] Step 5: Saving session state...", flush=True)
        state = {
            "session_id": session_id,
            "topic": request.topic,
            "niche": request.niche,
            "style": request.style,
            "status": "generating_assets",
            "scenes": scenes,
            "render_output": None
        }
        save_session(session_id, state)
        print("[DIAGNOSTIC] Step 5: OK", flush=True)

        print("[DIAGNOSTIC] Step 6: Adding background task...", flush=True)
        background_tasks.add_task(run_asset_pipeline, session_id, scenes, session_path)
        print("[DIAGNOSTIC] Step 6: OK", flush=True)

        print("[DIAGNOSTIC] ALL STEPS PASSED ✅", flush=True)
        return {
            "session_id": session_id,
            "scene_count": len(scenes),
            "status": "generating_assets",
            "message": "Script generated. Assets are being created in the background."
        }

    except Exception as e:
        print("=" * 60, flush=True)
        print(f"[DIAGNOSTIC] ❌ EXCEPTION CAUGHT: {type(e).__name__}: {e}", flush=True)
        print("[DIAGNOSTIC] FULL TRACEBACK:", flush=True)
        traceback.print_exc(file=sys.stdout)
        sys.stdout.flush()
        print("=" * 60, flush=True)
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {str(e)}")


@app.get("/session/{session_id}")
def get_session(session_id: str):
    """
    Poll this endpoint from the frontend to check asset generation progress.
    Returns full session state including per-scene asset paths.
    """
    return load_session(session_id)


@app.post("/regenerate/scene")
async def regenerate_scene(request: RegenerateRequest):
    """
    Phase 3: Regenerate audio and/or image for a single scene.
    Called when user edits narration text or dislikes an asset.
    """
    from services.asset_pipeline import regenerate_single_scene

    state = load_session(request.session_id)
    session_path = get_session_path(request.session_id)

    # Find the scene
    scene = next(
        (s for s in state["scenes"] if s["scene_number"] == request.scene_number),
        None
    )
    if not scene:
        raise HTTPException(status_code=404, detail=f"Scene {request.scene_number} not found.")

    # If user updated the narration text, save it
    if request.updated_narration:
        scene["narration_text"] = request.updated_narration

    # Regenerate the requested assets
    updated_scene = await regenerate_single_scene(
        scene=scene,
        session_path=session_path,
        regenerate_audio=request.regenerate_audio,
        regenerate_image=request.regenerate_image
    )

    # Update state
    for i, s in enumerate(state["scenes"]):
        if s["scene_number"] == request.scene_number:
            state["scenes"][i] = updated_scene
            break

    save_session(request.session_id, state)
    return {"status": "ok", "updated_scene": updated_scene}


@app.post("/render")
async def render_video(request: RenderRequest):
    """
    Phase 5: Assemble all approved scene assets into a final video using FFmpeg.
    """
    from services.video_assembler import assemble_video

    state = load_session(request.session_id)

    if state["status"] == "generating_assets":
        raise HTTPException(
            status_code=400,
            detail="Assets are still being generated. Please wait."
        )

    # Update status to rendering
    state["status"] = "rendering"
    save_session(request.session_id, state)

    output_filename = request.output_filename or f"video_{request.session_id[:8]}.mp4"
    output_path = OUTPUT_DIR / output_filename

    session_path = get_session_path(request.session_id)

    try:
        await assemble_video(
            scenes=state["scenes"],
            session_path=session_path,
            output_path=output_path,
            burn_subtitles=request.burn_subtitles
        )
    except Exception as e:
        state["status"] = "ready"   # Reset so user can try again
        save_session(request.session_id, state)
        raise HTTPException(status_code=500, detail=f"Render failed: {str(e)}")

    # Update state with output path
    state["status"] = "done"
    state["render_output"] = output_filename
    save_session(request.session_id, state)

    return {
        "status": "done",
        "output_file": output_filename,
        "download_url": f"/output/{output_filename}"
    }


@app.get("/output/{filename}")
def download_video(filename: str):
    """Serve the final rendered video for download."""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Output file not found.")
    return FileResponse(
        path=str(file_path),
        media_type="video/mp4",
        filename=filename
    )


@app.get("/sessions/list")
def list_sessions():
    """List all sessions — useful for the frontend to show history."""
    sessions = []
    for session_dir in SESSIONS_DIR.iterdir():
        if session_dir.is_dir():
            state_file = session_dir / "state.json"
            if state_file.exists():
                with open(state_file, "r") as f:
                    state = json.load(f)
                sessions.append({
                    "session_id": state.get("session_id"),
                    "topic": state.get("topic"),
                    "status": state.get("status"),
                    "scene_count": len(state.get("scenes", []))
                })
    return {"sessions": sessions}