import io
import json
import time
import numpy as np
from google import genai
from google.genai import types
from pydantic import BaseModel

class VisitorProfile(BaseModel):
    age_range: str = "18-24"
    gender: str = "Visitor"
    study_stat: int = 88
    discipline_stat: int = 85
    health_score: int = 89
    health_tip: str = "Stay hydrated and take a 10-minute breather today!"
    facial_notes: str = "Composed expression, attentive focus"
    initial_vibe: str = "Curious Explorer"

def _extract_photo_telemetry(img):
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    brightness = float(np.mean(arr))
    contrast = float(np.std(arr))
    lighting = "Bright & Clear" if brightness > 135 else ("Moody/Low-Light" if brightness < 85 else "Natural Studio")
    sharpness = "High Focus" if contrast > 55 else "Soft Focus"
    return f"Lighting: {lighting} (lum={int(brightness)}), Framing: {sharpness}"

def run_vision_scan(gemini_key, small_img, prompt, groq_key, visitor_friendly=True):
    start_t = time.time()
    err_msg = ""
    if visitor_friendly:
        score_rule = (
            "Analyze the real visual cues accurately (tiredness, posture, focus, smile, glasses) and map them realistically across 68 to 98: "
            "sleepy/slouching = 68-74, neutral/casual = 76-84, alert/smiling/sharp = 87-97. Never repeat identical numbers across stats."
        )
        range_hint = "68-98"
    else:
        score_rule = (
            "Analyze the real visual cues with unfiltered honesty across the full 15 to 98 scale: "
            "sleepy/half-closed eyes/slouching = 15-35, neutral/average = 50-72, alert/smiling/sharp = 82-97. Never repeat identical numbers across stats."
        )
        range_hint = "15-98"

    detailed_prompt = (
        prompt
        + " Carefully inspect this specific person's real facial expression, eye contact, smile, tiredness, glasses, posture, and attire. "
        + f"Do NOT reuse fixed numbers—{score_rule} "
        + f'Return ONLY valid JSON with exact keys: {{"age_range":"<e.g. 14-16 or 35-42>","gender":"<Male/Female>","study_stat":<int {range_hint}>,"discipline_stat":<int {range_hint}>,"health_score":<int {range_hint}>,"health_tip":"<1 tailored sentence>","facial_notes":"<specific visual observation>","initial_vibe":"<2-word persona>"}}'
    )

    if gemini_key.strip():
        try:
            client = genai.Client(
                api_key=gemini_key.strip(),
                http_options=types.HttpOptions(
                    timeout=14000,
                    retry_options=types.HttpRetryOptions(attempts=1)
                )
            )
            g_models = []
            for m in client.models.list():
                name = m.name.replace("models/", "")
                if "flash" in name and not any(bad in name for bad in ["omni", "tts", "image", "audio", "thinking"]):
                    g_models.append(name)
            g_models.sort(key=lambda x: (1 if "preview" in x else 0, 0 if "lite" in x else 1))

            tried = 0
            for m_name in g_models:
                if tried >= 2:
                    break
                tried += 1
                try:
                    res = client.models.generate_content(
                        model=m_name,
                        contents=[small_img, detailed_prompt],
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            response_schema=VisitorProfile,
                            temperature=0.95,
                        )
                    )
                    return VisitorProfile.model_validate_json(res.text)
                except Exception as e:
                    err_msg = f"Gem({m_name}): {str(e)[:45]}"
                    continue
        except Exception as e:
            err_msg = f"GemInit: {str(e)[:45]}"

    remaining = 28.5 - (time.time() - start_t)
    if groq_key.strip() and remaining > 2.0:
        try:
            from groq import Groq
            telemetry = _extract_photo_telemetry(small_img)
            g = Groq(api_key=groq_key.strip(), timeout=remaining, max_retries=0)

            active_groq = []
            for m in g.models.list().data:
                mid = m.id
                if not any(bad in mid.lower() for bad in ["whisper", "guard", "tts", "safeguard", "orpheus"]):
                    active_groq.append(mid)
            active_groq.sort(key=lambda x: 0 if "70b" in x or "120b" in x or "32b" in x else 1)
            chosen_groq = next(iter(active_groq), "openai/gpt-oss-120b")

            groq_prompt = (
                f"{detailed_prompt}\n"
                f"Live Camera Biometric Telemetry: {telemetry}. "
                f"Create a fresh, creative, non-generic visitor profile tailored to these exact camera & voice signals!"
            )
            gr = g.chat.completions.create(
                model=chosen_groq,
                messages=[{"role": "user", "content": groq_prompt}],
                response_format={"type": "json_object"},
                temperature=0.95,
            )
            first_choice = next(iter(gr.choices))
            data = json.loads(first_choice.message.content)
            return VisitorProfile(**data)
        except Exception as e:
            err_msg += f" | Groq: {str(e)[:55]}"

    return VisitorProfile(facial_notes=err_msg if err_msg else "Fallback active")
