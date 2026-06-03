import os
import json
import re
import traceback
import sys
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))

# ── Configure Gemini ───────────────────────────────────────────────────────────
api_key = os.getenv("GEMINI_API_KEY")
print(f"[Script Engine] API key loaded: {bool(api_key)}", flush=True)
client = genai.Client(api_key=api_key)


# ── Core Prompt Builder ────────────────────────────────────────────────────────

def build_prompt(topic: str, duration_minutes: int, niche: str, style: str) -> str:
    scene_count = int((duration_minutes * 60) / 18)

    prompt = f"""
You are an expert YouTube scriptwriter specializing in the "{niche}" niche.
Your scripts consistently achieve 70%+ audience retention and are fully monetization-compliant.

TASK:
Write a complete, engaging YouTube video script about: "{topic}"
Target duration: {duration_minutes} minutes ({scene_count} scenes approximately)
Visual style: {style}

CRITICAL RULES:
1. The first scene (scene_number: 1) MUST be a powerful hook. Start with a shocking fact, a paradox, or a question that creates intense curiosity. NO "Welcome to our channel" intros.
2. Every scene must flow naturally into the next — create curiosity loops.
3. Narration must sound like a human narrator, NOT an essay. Short punchy sentences. Varied rhythm.
4. Visual prompts must be cinematic, specific, and consistent with a dark ancient aesthetic.
5. The last scene must include a natural Call-To-Action (subscribe, comment a question).
6. DO NOT include any music cues, [PAUSE], or stage directions in narration_text.
7. All content must be 100% advertiser-friendly and monetization-safe.

OUTPUT FORMAT:
Return ONLY a valid JSON array. No explanations, no markdown, no code blocks.
Each element must follow this EXACT schema:

[
  {{
    "scene_number": 1,
    "narration_text": "The exact words the narrator will speak. Natural, punchy, human.",
    "visual_generation_prompt": "Highly detailed image generation prompt. Always end with: cinematic 16:9, dark ancient aesthetic, photorealistic, high detail",
    "is_hook": true,
    "scene_type": "hook"
  }},
  {{
    "scene_number": 2,
    "narration_text": "...",
    "visual_generation_prompt": "...",
    "is_hook": false,
    "scene_type": "content"
  }}
]

scene_type must be one of: "hook", "content", "transition", "cta"

EXAMPLE narration_text:
"Two thousand years ago, a slave wrote words that would outlast every empire he served under. Not because he was powerful. Not because he was free. But because he understood something most kings never did."

EXAMPLE visual_generation_prompt:
"Ancient Roman slave writing on parchment by candlelight, stone walls, dramatic chiaroscuro lighting, dust particles in air, worn hands gripping a quill, cinematic 16:9, dark ancient aesthetic, photorealistic, high detail"

Now write the full script for: "{topic}"
"""
    return prompt


# ── JSON Extractor ─────────────────────────────────────────────────────────────

def extract_json_from_response(text: str) -> list:
    text = text.strip()
    json_match = re.search(r'\[[\s\S]*\]', text)
    if json_match:
        json_str = json_match.group(0)
        try:
            return json.loads(json_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"Found JSON but failed to parse: {e}\n\nRaw: {json_str[:500]}")
    raise ValueError(f"No valid JSON array found in response.\n\nRaw: {text[:500]}")


# ── Scene Validator ────────────────────────────────────────────────────────────

def validate_scenes(scenes: list) -> list:
    required_fields = ["scene_number", "narration_text", "visual_generation_prompt"]
    validated = []

    for i, scene in enumerate(scenes):
        for field in required_fields:
            if field not in scene:
                raise ValueError(f"Scene {i+1} missing field: '{field}'")

        scene["scene_number"] = int(scene.get("scene_number", i + 1))
        scene["narration_text"] = str(scene["narration_text"]).strip()
        scene["visual_generation_prompt"] = str(scene["visual_generation_prompt"]).strip()
        scene["is_hook"] = bool(scene.get("is_hook", False))
        scene["scene_type"] = str(scene.get("scene_type", "content"))
        scene["audio_file"] = None
        scene["image_file"] = None
        scene["audio_status"] = "pending"
        scene["image_status"] = "pending"
        scene["audio_duration"] = None

        validated.append(scene)

    return validated


# ── Main Entry Point ───────────────────────────────────────────────────────────

async def generate_scene_script(
    topic: str,
    duration_minutes: int,
    niche: str,
    style: str
) -> list:

    print(f"[Script Engine] Generating: '{topic}' ({duration_minutes} min)", flush=True)

    print("[Script Engine] Step A: Building prompt...", flush=True)
    prompt = build_prompt(topic, duration_minutes, niche, style)
    print(f"[Script Engine] Step A: OK — {len(prompt)} chars", flush=True)

    print("[Script Engine] Step B: Checking API key...", flush=True)
    key = os.getenv("GEMINI_API_KEY")
    print(f"[Script Engine] Step B: present={bool(key)}, starts={key[:8] if key else 'NONE'}", flush=True)

    print("[Script Engine] Step C: Calling Gemini...", flush=True)
    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.8,
                top_p=0.95,
                max_output_tokens=8192,
            )
        )
        print("[Script Engine] Step C: OK", flush=True)
    except Exception as e:
        print(f"[Script Engine] EXCEPTION: {type(e).__name__}: {e}", flush=True)
        traceback.print_exc(file=sys.stdout)
        sys.stdout.flush()
        raise RuntimeError(f"Gemini API call failed: {type(e).__name__}: {e}")

    print("[Script Engine] Step D: Extracting text...", flush=True)
    raw_text = response.text
    print(f"[Script Engine] Step D: OK — {len(raw_text)} chars", flush=True)
    print(f"[Script Engine] Preview: {raw_text[:200]}", flush=True)

    print("[Script Engine] Step E: Extracting JSON...", flush=True)
    scenes_raw = extract_json_from_response(raw_text)
    print(f"[Script Engine] Step E: OK — {len(scenes_raw)} scenes", flush=True)

    print("[Script Engine] Step F: Validating...", flush=True)
    scenes = validate_scenes(scenes_raw)
    print(f"[Script Engine] ✅ {len(scenes)} scenes ready", flush=True)

    return scenes