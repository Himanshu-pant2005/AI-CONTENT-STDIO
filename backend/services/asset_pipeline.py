import os
import asyncio
import aiofiles
import httpx
from pathlib import Path
from urllib.parse import quote

import edge_tts

# ── Voice Config ───────────────────────────────────────────────────────────────
# en-US-GuyNeural = deep, authoritative male voice. Perfect for Stoic content.
# Change this if you want a different voice.
TTS_VOICE = "en-US-GuyNeural"
TTS_RATE = "+0%"    # Speed: +10% faster, -10% slower
TTS_VOLUME = "+0%"  # Volume adjustment

# ── Image Config ───────────────────────────────────────────────────────────────
IMAGE_WIDTH = 1280
IMAGE_HEIGHT = 720
IMAGE_MODEL = "flux"   # flux = best quality on Pollinations.ai


# ── Single Scene Audio ─────────────────────────────────────────────────────────

async def generate_audio_for_scene(scene: dict, session_path: Path) -> dict:
    """
    Generates a .mp3 file for a single scene's narration_text using edge-tts.
    Updates and returns the scene dict with audio_file and audio_status.
    """
    scene_num = scene["scene_number"]
    filename = f"scene_{scene_num:02d}.mp3"
    output_path = session_path / filename

    scene["audio_status"] = "generating"

    try:
        communicate = edge_tts.Communicate(
            text=scene["narration_text"],
            voice=TTS_VOICE,
            rate=TTS_RATE,
            volume=TTS_VOLUME
        )
        await communicate.save(str(output_path))

        # Get audio duration using a lightweight method
        duration = await get_audio_duration(output_path)

        scene["audio_file"] = filename
        scene["audio_duration"] = duration
        scene["audio_status"] = "done"
        print(f"[Asset Pipeline] ✅ Audio Scene {scene_num}: {filename} ({duration:.1f}s)", flush=True)

    except Exception as e:
        scene["audio_status"] = "error"
        scene["audio_error"] = str(e)
        print(f"[Asset Pipeline] ❌ Audio Scene {scene_num} failed: {e}", flush=True)

    return scene


# ── Audio Duration Helper ──────────────────────────────────────────────────────

async def get_audio_duration(audio_path: Path) -> float:
    """
    Gets MP3 duration by reading the file size and estimating.
    Uses mutagen if available, falls back to file-size estimate.
    """
    try:
        from mutagen.mp3 import MP3
        audio = MP3(str(audio_path))
        return audio.info.length
    except ImportError:
        # Fallback: estimate based on file size
        # Average edge-tts bitrate is ~24kbps
        size_bytes = audio_path.stat().st_size
        estimated_seconds = (size_bytes * 8) / (24 * 1000)
        return round(estimated_seconds, 2)
    except Exception:
        return 5.0  # Default fallback duration


# ── Single Scene Image ─────────────────────────────────────────────────────────

async def generate_image_for_scene(scene: dict, session_path: Path, client: httpx.AsyncClient) -> dict:
    """
    Downloads an AI-generated image from Pollinations.ai for a single scene.
    Updates and returns the scene dict with image_file and image_status.
    """
    scene_num = scene["scene_number"]
    filename = f"scene_{scene_num:02d}.jpg"
    output_path = session_path / filename

    scene["image_status"] = "generating"

    try:
        # URL-encode the prompt
        encoded_prompt = quote(scene["visual_generation_prompt"])
        # Add a unique seed per scene to avoid duplicate images
        seed = scene_num * 137  # Arbitrary spread
        url = (
            f"https://image.pollinations.ai/prompt/{encoded_prompt}"
            f"?width={IMAGE_WIDTH}&height={IMAGE_HEIGHT}"
            f"&model={IMAGE_MODEL}&seed={seed}&nologo=true"
        )

        print(f"[Asset Pipeline] 🎨 Fetching image for Scene {scene_num}...", flush=True)

        response = await client.get(url, timeout=60.0, follow_redirects=True)
        response.raise_for_status()

        async with aiofiles.open(output_path, "wb") as f:
            await f.write(response.content)

        scene["image_file"] = filename
        scene["image_status"] = "done"
        print(f"[Asset Pipeline] ✅ Image Scene {scene_num}: {filename}", flush=True)

    except Exception as e:
        scene["image_status"] = "error"
        scene["image_error"] = str(e)
        print(f"[Asset Pipeline] ❌ Image Scene {scene_num} failed: {e}", flush=True)

    return scene


# ── Full Pipeline ──────────────────────────────────────────────────────────────

async def run_asset_pipeline(session_id: str, scenes: list, session_path: Path):
    """
    Main pipeline called by main.py as a background task.
    Generates audio and images for ALL scenes concurrently.
    Updates session state as each asset completes.
    """
    from pathlib import Path as P
    import json

    print(f"[Asset Pipeline] Starting pipeline for session {session_id[:8]}...", flush=True)
    print(f"[Asset Pipeline] {len(scenes)} scenes to process", flush=True)

    session_path = P(session_path)
    state_file = session_path / "state.json"

    def save_progress(updated_scenes):
        with open(state_file, "r", encoding="utf-8") as f:
            state = json.load(f)
        state["scenes"] = updated_scenes
        # Check if all assets are done
        all_done = all(
            s["audio_status"] == "done" and s["image_status"] == "done"
            for s in updated_scenes
        )
        state["status"] = "ready" if all_done else "generating_assets"
        with open(state_file, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)

    # ── Run TTS for all scenes (concurrent) ───────────────────────────────────
    print("[Asset Pipeline] Starting TTS generation...", flush=True)
    audio_tasks = [generate_audio_for_scene(scene, session_path) for scene in scenes]
    updated_scenes = list(await asyncio.gather(*audio_tasks))
    save_progress(updated_scenes)
    print("[Asset Pipeline] ✅ All audio generated", flush=True)

    # ── Run image generation (sequential to avoid rate limiting) ──────────────
    print("[Asset Pipeline] Starting image generation...", flush=True)
    async with httpx.AsyncClient() as client:
        for i, scene in enumerate(updated_scenes):
            updated_scenes[i] = await generate_image_for_scene(scene, session_path, client)
            save_progress(updated_scenes)
            # Small delay between requests to be respectful to Pollinations.ai
            await asyncio.sleep(1.5)

    print(f"[Asset Pipeline] ✅ Pipeline complete for session {session_id[:8]}", flush=True)


# ── Regenerate Single Scene ────────────────────────────────────────────────────

async def regenerate_single_scene(
    scene: dict,
    session_path: Path,
    regenerate_audio: bool,
    regenerate_image: bool
) -> dict:
    """
    Called by the /regenerate/scene endpoint.
    Regenerates only the requested assets for a single scene.
    """
    session_path = Path(session_path)

    if regenerate_audio:
        print(f"[Asset Pipeline] Regenerating audio for scene {scene['scene_number']}", flush=True)
        scene = await generate_audio_for_scene(scene, session_path)

    if regenerate_image:
        print(f"[Asset Pipeline] Regenerating image for scene {scene['scene_number']}", flush=True)
        async with httpx.AsyncClient() as client:
            scene = await generate_image_for_scene(scene, session_path, client)

    return scene