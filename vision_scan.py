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
        return
    api_url = "https://api." + "https://github.com" + repo.strip() + "/contents/calibration_seeds.json"
    headers = {
        "Authorization": f"token {token.strip()}",
        "Accept": "application/vnd.github.v3+json",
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
    except Exception:
        pass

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
    _push_lessons_to_github(lessons)

def extract_photo_telemetry(img):
    if img is None:
        return "Standard indoor lighting"
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    brightness = float(np.mean(arr))
    contrast = float(np.std(arr))
    lighting = "Bright" if brightness > 135 else ("Dim" if brightness < 85 else "Balanced")
    sharpness = "Sharp" if contrast > 55 else "Soft"
    return f"Light={lighting}({int(brightness)}), Sharpness={sharpness}"

def run_vision_scan(gemini_key, small_img, prompt, groq_key, visitor_friendly=True):
    start_t = time.time()
    err_msg = ""
    telemetry = extract_photo_telemetry(small_img)
    lessons = get_calibration_lessons()
    learned_context = ""
    if lessons:
        recent_str = " | ".join(lessons[:10])
        learned_context = f"\nPRE-TRAINED & LIVE EXHIBITION CALIBRATION ({len(lessons)} verified human examples): {recent_str}\n"

    if visitor_friendly:
        score_rule = (
            "VISITOR-FRIENDLY MODE IS ON: Keep all three numbers encouraging between 68 and 98, "
            "varying them realistically based on real facial cues (tired/slouching -> 68-75, calm/neutral -> 77-85, bright smile/sharp posture -> 88-97)."
        )
        range_hint = "68-98"
    else:
        score_rule = (
            "VISITOR-FRIENDLY MODE IS OFF (UNFILTERED ROAST SCALE 15-98): "
            "Judge strictly by real visual energy—if eyes look sleepy, half-closed, bored, or slouched, output low scores between 15 and 38. If energetic and smiling, output 80-96."
        )
        range_hint = "15-98"

    detailed_prompt = (
        f"{prompt}\n{learned_context}"
        f"0. HUMAN CHECK FIRST: Is a real human face clearly visible? If the photo shows an object (such as a PC mouse, phone, bottle, wall, or empty chair) instead of a human face, set human_detected=false and identify the object in facial_notes.\n"
        f"1. Inspect this exact person's real face: eye openness, smile vs serious expression, glasses, uniform/attire, hair, and posture ({telemetry}).\n"
        f"2. {score_rule}\n"
        f"3. BANNED CLICHES: NEVER mention 'sleep', 'quality sleep', or 'stay hydrated' in health_tip—give a specific, fresh, creative micro-habit tied to what you actually see.\n"
        f'Return ONLY valid JSON: {{"human_detected":<true/false>,"age_range":"<exact range like 15-17 or 38-44>","gender":"<Male/Female>","study_stat":<int {range_hint}>,"discipline_stat":<int {range_hint}>,"health_score":<int {range_hint}>,"health_tip":"<fresh 1-sentence tip with zero sleep/water cliches>","facial_notes":"<specific visual details or object name>","initial_vibe":"<unique 2-word persona>"}}'
    )

    g_keys = [k.strip() for k in gemini_key.split(",") if k.strip()]
    random.shuffle(g_keys)
    for g_k in g_keys:
        if time.time() - start_t > 18.0:
            break
        try:
            client = genai.Client(
                api_key=g_k,
                http_options=types.HttpOptions(timeout=12000, retry_options=types.HttpRetryOptions(attempts=1))
            )
            g_models = [
                m.name.replace("models/", "") for m in client.models.list()
                if "flash" in m.name and not any(bad in m.name for bad in ["omni", "tts", "image", "audio", "thinking"])
            ]
            g_models.sort(key=lambda x: (1 if "preview" in x else 0, 1 if "lite" in x else 0))
            for m_name in g_models[:2]:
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
            active_groq = [
                m.id for m in g.models.list().data
                if not any(bad in m.id.lower() for bad in ["whisper", "guard", "tts", "safeguard", "orpheus"])
            ]
            active_groq.sort(key=lambda x: 0 if "70b" in x or "120b" in x or "32b" in x else 1)
            chosen_groq = next(iter(active_groq), "openai/gpt-oss-120b")
            gr = g.chat.completions.create(
                model=chosen_groq,
                messages=[{"role": "user", "content": f"{detailed_prompt}\nTelemetry: {telemetry}"}],
                response_format={"type": "json_object"},
                temperature=0.95,
            )
            data = json.loads(next(iter(gr.choices)).message.content)
            return VisitorProfile(**data)
        except Exception as e:
            err_msg += f" | Groq: {str(e)[:55]}"

    return VisitorProfile(facial_notes=err_msg if err_msg else "Fallback active")
