import base64
import json
import os
import random
import tempfile
import time
import urllib.request
import numpy as np
import streamlit as st
from google import genai
from google.genai import types
from pydantic import BaseModel

CAL_FILE = os.path.join(tempfile.gettempdir(), "sva_calibration_lessons.json")

class VisitorProfile(BaseModel):
    human_detected: bool = True
    age_range: str = "18-24"
    gender: str = "Visitor"
    study_stat: int = 84
    discipline_stat: int = 81
    health_score: int = 86
    health_tip: str = "Take a 5-minute eye rest away from screens and stretch your shoulders!"
    facial_notes: str = "Attentive gaze, relaxed posture"
    initial_vibe: str = "Focused Thinker"
    icon_twin: str = "Dr. APJ Abdul Kalam — Visionary Builder"

@st.cache_resource
def get_calibration_lessons():
    lessons = []
    for path in ["calibration_seeds.json", CAL_FILE]:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    for item in json.load(f):
                        if item not in lessons:
                            lessons.append(item)
            except Exception:
                pass
    return lessons

def _push_lessons_to_github(lessons):
    token = st.secrets.get("GITHUB_TOKEN", "") if hasattr(st, "secrets") else ""
    repo = st.secrets.get("GITHUB_REPO", "") if hasattr(st, "secrets") else ""
    if not token or not repo:
        return "Missing GITHUB_TOKEN or GITHUB_REPO"
    api_url = "https://api." + "https://github.com" + repo.strip() + "/contents/calibration_seeds.json"
    headers = {
        "Authorization": f"Bearer {token.strip()}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "Persona-AI-SVA",
        "Content-Type": "application/json",
    }
    sha = None
    try:
        req = urllib.request.Request(api_url, headers=headers)
        with urllib.request.urlopen(req, timeout=6) as resp:
            sha = json.loads(resp.read().decode("utf-8")).get("sha")
    except Exception:
        pass
    payload = {
        "message": "Auto-save AI calibration lessons",
        "content": base64.b64encode(json.dumps(lessons, indent=2).encode("utf-8")).decode("utf-8"),
    }
    if sha:
        payload["sha"] = sha
    try:
        put_req = urllib.request.Request(api_url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="PUT")
        urllib.request.urlopen(put_req, timeout=8)
        return "OK"
    except Exception as e:
        return f"GitHub Sync Note: {str(e)[:60]}"

def record_ai_training_feedback(p, telemetry, survey_dict):
    lessons = get_calibration_lessons()
    acc = survey_dict.get("accuracy", "")
    g_real = survey_dict.get("gender", "")
    role = survey_dict.get("role", "Visitor")
    mood = survey_dict.get("real_mood", "")
    cues = survey_dict.get("visual_cues", "")
    corr = survey_dict.get("correction", "")
    sleep = survey_dict.get("sleep_hours", "7 hrs")
    lesson = (
        f"Visual({telemetry}) -> AI guessed '{p.initial_vibe}' ({p.gender}, {p.age_range}, Vitality {p.health_score}%). "
        f"Verdict: '{acc}' | Real: {g_real}, {role}, Mood={mood}, Cues={cues}, Sleep={sleep}, Note={corr}."
    )
    lessons.insert(0, lesson)
    del lessons[30:]
    try:
        with open(CAL_FILE, "w", encoding="utf-8") as f:
            json.dump(lessons, f)
    except Exception:
        pass
    return _push_lessons_to_github(lessons)

def extract_photo_telemetry(img):
    if img is None:
        return "Voice-Only Blind Mode (No Image)"
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    brightness = float(np.mean(arr))
    contrast = float(np.std(arr))
    lighting = "Bright" if brightness > 135 else ("Dim" if brightness < 85 else "Balanced")
    sharpness = "Sharp" if contrast > 55 else "Soft"
    return f"Light={lighting}({int(brightness)}), Sharpness={sharpness}"

def run_vision_scan(gemini_key, small_img, prompt, groq_key, visitor_friendly=True, voice_only=False):
    start_t = time.time()
    err_msg = ""
    telemetry = extract_photo_telemetry(small_img)
    lessons = get_calibration_lessons()
    learned_context = f"\nPRE-TRAINED CALIBRATION ({len(lessons)} examples): {' | '.join(lessons[:8])}\n" if lessons else ""

    if visitor_friendly:
        score_rule = "Keep all three numbers encouraging between 68 and 98, varying them realistically (tired -> 68-75, calm -> 77-85, bright/sharp -> 88-97)."
        range_hint = "68-98"
    else:
        score_rule = "Unfiltered roast scale 15-98: sleepy/slouched -> 15-38, energetic/smiling -> 80-96."
        range_hint = "15-98"

    if voice_only:
        mode_rule = "0. VOICE-ONLY BLIND GUESS MODE: No image was provided. Always set human_detected=true and infer their persona, age_range, stats, and icon_twin purely from their vocal pitch & energy telemetry!"
    else:
        mode_rule = "0. HUMAN CHECK FIRST: If the photo shows an object (like a PC mouse, bottle, wall, or empty chair) instead of a human face, set human_detected=false and name the object in facial_notes."

    detailed_prompt = (
        f"{prompt}\n{learned_context}{mode_rule}\n"
        f"1. Telemetry: {telemetry}. {score_rule}\n"
        f"2. BANNED CLICHES: NEVER mention 'sleep', 'quality sleep', or 'stay hydrated' in health_tip.\n"
        f"3. Match them with a motivating 'icon_twin' (e.g., 'Dr. APJ Abdul Kalam — Visionary Builder', 'Virat Kohli — High-Intensity Competitor', 'Ratan Tata — Calm Strategist', 'Kalpana Chawla — Fearless Explorer', 'Sundar Pichai — Tech Architect').\n"
        f'Return ONLY valid JSON: {{"human_detected":<true/false>,"age_range":"<e.g. 15-17>","gender":"<Male/Female>","study_stat":<int {range_hint}>,"discipline_stat":<int {range_hint}>,"health_score":<int {range_hint}>,"health_tip":"<fresh 1-sentence tip>","facial_notes":"<visual or vocal observation>","initial_vibe":"<2-word persona>","icon_twin":"<Famous Icon — 2-Word Trait>"}}'
    )

    g_keys = [k.strip() for k in gemini_key.split(",") if k.strip()]
    random.shuffle(g_keys)
    for g_k in g_keys:
        if time.time() - start_t > 18.0:
            break
        try:
            client = genai.Client(api_key=g_k, http_options=types.HttpOptions(timeout=12000, retry_options=types.HttpRetryOptions(attempts=1)))
            g_models = [m.name.replace("models/", "") for m in client.models.list() if "flash" in m.name and not any(bad in m.name for bad in ["omni", "tts", "image", "audio", "thinking"])]
            g_models.sort(key=lambda x: (1 if "preview" in x else 0, 1 if "lite" in x else 0))
            contents_payload = [detailed_prompt] if (voice_only or small_img is None) else [small_img, detailed_prompt]
            for m_name in g_models[:2]:
                try:
                    res = client.models.generate_content(model=m_name, contents=contents_payload, config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=VisitorProfile, temperature=0.95))
                    return VisitorProfile.model_validate_json(res.text)
                except Exception as e:
                    err_msg = f"Gem({m_name}): {str(e)[:45]}"
        except Exception as e:
            err_msg = f"GemKey: {str(e)[:45]}"

    q_keys = [k.strip() for k in groq_key.split(",") if k.strip()]
    random.shuffle(q_keys)
    for q_k in q_keys:
        remaining = 28.5 - (time.time() - start_t)
        if remaining <= 2.0:
            break
        try:
            from groq import Groq
            g = Groq(api_key=q_k, timeout=remaining, max_retries=0)
            active_groq = [m.id for m in g.models.list().data if not any(bad in m.id.lower() for bad in ["whisper", "guard", "tts", "safeguard", "orpheus"])]
            active_groq.sort(key=lambda x: 0 if "70b" in x or "120b" in x or "32b" in x else 1)
            chosen_groq = next(iter(active_groq), "openai/gpt-oss-120b")
            gr = g.chat.completions.create(model=chosen_groq, messages=[{"role": "user", "content": detailed_prompt}], response_format={"type": "json_object"}, temperature=0.95)
            data = json.loads(next(iter(gr.choices)).message.content)
            return VisitorProfile(**data)
        except Exception as e:
            err_msg += f" | Groq: {str(e)[:55]}"

    return VisitorProfile(facial_notes=err_msg if err_msg else "Fallback active")
