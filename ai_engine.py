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
        return "Missing GITHUB_TOKEN or GITHUB_REPO in Secrets"
    api_url = "".join(["https://", "api.", "github.", "com/repos/", repo.strip(), "/contents/calibration_seeds.json"])
    headers = {
        "Authorization": f"token {token.strip()}",
        "Accept": "application/vnd.github+json",
        "User-Agent": "Persona-AI-SVA",
        "Content-Type": "application/json",
    }
    sha = None
    try:
        with urllib.request.urlopen(urllib.request.Request(api_url, headers=headers), timeout=6) as resp:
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
        urllib.request.urlopen(urllib.request.Request(api_url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="PUT"), timeout=8)
        return "Synced to GitHub!"
    except Exception as e:
        return f"GitHub Error: {str(e)}"

def record_ai_training_feedback(p, telemetry, survey_dict):
    lessons = get_calibration_lessons()
    lesson = (
        f"Visual({telemetry}) -> AI guessed '{p.initial_vibe}' ({p.gender}, {p.age_range}, Vitality {p.health_score}%). "
        f"Verdict: '{survey_dict.get('accuracy','')}' | Real: {survey_dict.get('gender','')}, {survey_dict.get('role','')}, "
        f"Mood={survey_dict.get('real_mood','')}, Cues={survey_dict.get('visual_cues','')}, "
        f"Sleep={survey_dict.get('sleep_hours','')}, Note={survey_dict.get('correction','')}."
    )
    lessons.insert(0, lesson)
    del lessons[30:]
    try:
        with open(CAL_FILE, "w", encoding="utf-8") as f:
            json.dump(lessons, f)
    except Exception:
        pass
    return push_lessons_to_github(lessons)

def _parse_json_safe(raw_text, schema_cls):
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text.strip())
    return schema_cls(**json.loads(cleaned))

def query_vision_or_text(gemini_key, groq_key, detailed_prompt, small_img, schema_cls, voice_only=False):
    start_t = time.time()
    err_msg = ""
    contents_payload = [detailed_prompt] if (voice_only or small_img is None) else [small_img, detailed_prompt]

    g_keys = [k.strip() for k in gemini_key.split(",") if k.strip()]
    random.shuffle(g_keys)
    for g_k in g_keys:
        if time.time() - start_t > 24.0:
            break
        try:
            client = genai.Client(api_key=g_k, http_options=types.HttpOptions(timeout=7000, retry_options=types.HttpRetryOptions(attempts=1)))
            live_models = [
                m.name.replace("models/", "")
                for m in client.models.list()
                if "flash" in m.name and not any(bad in m.name for bad in ["omni", "tts", "image", "audio", "thinking", "2.0"])
            ]
            live_models.sort(key=lambda x: (0 if "2.5-flash" in x else 1, 0 if "lite" in x else 1))
            if not live_models:
                live_models = ["gemini-2.5-flash-lite", "gemini-2.5-flash"]
            for m_name in live_models[:4]:
                try:
                    res = client.models.generate_content(
                        model=m_name,
                        contents=contents_payload,
                        config=types.GenerateContentConfig(
                            response_mime_type="application/json",
                            temperature=0.85,
                        ),
                    )
                    return _parse_json_safe(res.text, schema_cls), ""
                except Exception as e:
                    err_msg = f"Gem({m_name}): {str(e)[:50]}"
                    if any(code in str(e).lower() for code in ["api_key", "invalid_api_key", "permission"]):
                        break
        except Exception as e:
            err_msg = f"GemKey: {str(e)[:50]}"

    q_keys = [k.strip() for k in groq_key.split(",") if k.strip()]
    random.shuffle(q_keys)
    for q_k in q_keys:
        remaining = 29.0 - (time.time() - start_t)
        if remaining <= 2.5:
            break
        try:
            from groq import Groq
            g = Groq(api_key=q_k, timeout=remaining, max_retries=0)
            all_ids = [
                m.id for m in g.models.list().data
                if not any(bad in m.id.lower() for bad in ["whisper", "guard", "tts", "safeguard", "orpheus"])
            ]
            if not voice_only and small_img is not None:
                vis_models = [m for m in all_ids if any(v in m.lower() for v in ["vision", "llama-4", "scout", "maverick", "vl"])]
                if not vis_models:
                    err_msg += " | Groq: No active vision model"
                    break
                buf = io.BytesIO()
                small_img.convert("RGB").save(buf, format="JPEG", quality=85)
                b64_img = base64.b64encode(buf.getvalue()).decode("utf-8")
                msg_content = [
                    {"type": "text", "text": detailed_prompt},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}},
                ]
                gr = g.chat.completions.create(
                    model=vis_models[0],
                    messages=[{"role": "user", "content": msg_content}],
                    response_format={"type": "json_object"},
                    temperature=0.85,
                )
            else:
                all_ids.sort(key=lambda x: 0 if ("70b" in x or "120b" in x) else 1)
                chosen = next(iter(all_ids), "llama-3.3-70b-versatile")
                gr = g.chat.completions.create(
                    model=chosen,
                    messages=[{"role": "user", "content": detailed_prompt}],
                    response_format={"type": "json_object"},
                    temperature=0.85,
                )
            return _parse_json_safe(next(iter(gr.choices)).message.content, schema_cls), ""
        except Exception as e:
            err_msg += f" | Groq: {str(e)[:55]}"

    return None, err_msg
