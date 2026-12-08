import base64
import io
import json
import os
import random
import re
import tempfile
import time
import urllib.request
import streamlit as st
from google import genai
from google.genai import types

CAL_FILE = os.path.join(tempfile.gettempdir(), "sva_calibration_lessons.json")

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

def push_lessons_to_github(lessons):
    token = st.secrets.get("GITHUB_TOKEN", "") if hasattr(st, "secrets") else ""
    repo = st.secrets.get("GITHUB_REPO", "") if hasattr(st, "secrets") else ""
    if not token or not repo:
        return "Missing Secrets"
    api_url = "".join(["https://", "api.", "github.", "com/repos/", repo.strip(), "/contents/calibration_seeds.json"])
    headers = {"Authorization": f"token {token.strip()}", "Accept": "application/vnd.github+json", "User-Agent": "Persona-AI-SVA", "Content-Type": "application/json"}
    sha = None
    try:
        with urllib.request.urlopen(urllib.request.Request(api_url, headers=headers), timeout=5) as resp:
            sha = json.loads(resp.read().decode("utf-8")).get("sha")
    except Exception:
        pass
    payload = {"message": "Auto-save AI calibration lessons", "content": base64.b64encode(json.dumps(lessons, indent=2).encode("utf-8")).decode("utf-8")}
    if sha:
        payload["sha"] = sha
    try:
        urllib.request.urlopen(urllib.request.Request(api_url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="PUT"), timeout=6)
        return "Synced to GitHub!"
    except Exception as e:
        return f"GitHub Error: {str(e)}"

def record_ai_training_feedback(p, telemetry, survey_dict):
    lessons = get_calibration_lessons()
    lesson = f"Visual({telemetry}) -> AI guessed '{p.initial_vibe}' ({p.gender}, {p.age_range}, Vitality {p.health_score}%). Verdict: '{survey_dict.get('accuracy','')}' | Real: {survey_dict.get('gender','')}, {survey_dict.get('role','')}, Mood={survey_dict.get('real_mood','')}, Cues={survey_dict.get('visual_cues','')}, Sleep={survey_dict.get('sleep_hours','')}, Note={survey_dict.get('correction','')}."
    lessons.insert(0, lesson)
    del lessons[30:]
    try:
        with open(CAL_FILE, "w", encoding="utf-8") as f:
            json.dump(lessons, f)
    except Exception:
        pass
    return push_lessons_to_github(lessons)

def _parse_json_safe(raw_text, schema_cls):
    m = re.search(r"\{.*\}", raw_text, re.DOTALL)
    if not m:
        raise ValueError("No JSON object in model reply")
    return schema_cls(**json.loads(m.group(0)))

def _clean_keys(raw_str):
    cleaned = []
    for k in re.split(r"[,\n\r]+", raw_str or ""):
        k2 = k.strip().strip('"').strip("'").strip()
        if k2:
            cleaned.append(k2)
    return cleaned

def query_vision_or_text(gemini_key, groq_key, detailed_prompt, small_img, schema_cls, voice_only=False):
    start_t = time.time()
    err_msg = ""
    parts = []
    if not voice_only and small_img is not None:
        buf = io.BytesIO()
        small_img.convert("RGB").save(buf, format="JPEG", quality=85)
        parts.append(types.Part.from_bytes(data=buf.getvalue(), mime_type="image/jpeg"))
    parts.append(types.Part.from_text(text=detailed_prompt))
    user_content = types.Content(role="user", parts=parts)

    g_keys = _clean_keys(gemini_key)
    random.shuffle(g_keys)
    for g_k in g_keys:
        if time.time() - start_t > 24.0:
            break
        try:
            is_vertex = g_k.startswith("AQ.")
            client = genai.Client(
                vertexai=is_vertex,
                api_key=g_k,
                http_options=types.HttpOptions(timeout=8000, retry_options=types.HttpRetryOptions(attempts=1)),
            )
            models_to_try = ["gemini-2.5-flash-lite", "gemini-2.5-flash"]
            if not is_vertex:
                try:
                    live = [
                        m.name.replace("models/", "")
                        for m in client.models.list()
                        if "flash" in m.name and not any(bad in m.name for bad in ["omni", "tts", "image", "audio", "thinking", "2.0"])
                    ]
                    live.sort(key=lambda x: (0 if "lite" in x else 1, 1 if "preview" in x else 0))
                    if live:
                        models_to_try = live[:3]
                except Exception:
                    pass
            for m_name in models_to_try:
                try:
                    res = client.models.generate_content(
                        model=m_name,
                        contents=[user_content],
                        config=types.GenerateContentConfig(temperature=0.85),
                    )
                    return _parse_json_safe(res.text, schema_cls), ""
                except Exception as e:
                    err_msg = f"Gem({m_name}): {str(e)}"
        except Exception as e:
            err_msg = f"GemKey: {str(e)}"
    return None, err_msg
