import base64
import io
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

CELEB_POOL = [
    "Sudha Murty — Graceful Educator", "Kiran Mazumdar-Shaw — Biotech Pioneer", "Indra Nooyi — Executive Strategist",
    "Falguni Nayar — Visionary Founder", "PV Sindhu — Championship Mindset", "Smriti Mandhana — Effortless Precision",
    "Kalpana Chawla — Fearless Explorer", "Priyanka Chopra — Global Trailblazer", "Deepika Padukone — Poised Dynamo",
    "Alia Bhatt — Expressive Creator", "Marie Curie — Relentless Scientist", "Taylor Swift — Master Storyteller",
    "Dr. APJ Abdul Kalam — Visionary Builder", "Ratan Tata — Calm Strategist", "Sundar Pichai — Tech Architect",
    "Satya Nadella — Empathetic Leader", "MS Dhoni — Ice-Cool Finisher", "Virat Kohli — High-Intensity Competitor",
    "Neeraj Chopra — Golden Focus", "Sachin Tendulkar — Timeless Mastery", "Shah Rukh Khan — Charismatic Wit",
    "Ranveer Singh — Boundless Energy", "Aamir Khan — Detail Perfectionist", "Vikram Sarabhai — Space Visionary",
    "Homi Bhabha — Bold Innovator", "Elon Musk — First-Principles Builder", "Albert Einstein — Curious Genius",
    "Steve Jobs — Design Obsessive", "Cristiano Ronaldo — Relentless Discipline", "Nikhil Kamath — Sharp Thinker"
]

class VisitorProfile(BaseModel):
    human_detected: bool = False
    age_range: str = "24-30"
    gender: str = "Visitor"
    study_stat: int = 84
    discipline_stat: int = 81
    health_score: int = 86
    health_tip: str = "Take a 5-minute eye rest away from screens and stretch your shoulders!"
    facial_notes: str = "No human face detected"
    initial_vibe: str = "Focused Thinker"
    icon_twin: str = "Sundar Pichai — Tech Architect"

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
        return "Missing GITHUB_TOKEN or GITHUB_REPO in Secrets"
    api_url = "".join(["https://", "api.", "github.", "com/repos/", repo.strip(), "/contents/calibration_seeds.json"])
    headers = {"Authorization": f"token {token.strip()}", "Accept": "application/vnd.github+json", "User-Agent": "Persona-AI-SVA", "Content-Type": "application/json"}
    sha = None
    try:
        with urllib.request.urlopen(urllib.request.Request(api_url, headers=headers), timeout=6) as resp:
            sha = json.loads(resp.read().decode("utf-8")).get("sha")
    except Exception:
        pass
    payload = {"message": "Auto-save AI calibration lessons", "content": base64.b64encode(json.dumps(lessons, indent=2).encode("utf-8")).decode("utf-8")}
    if sha:
        payload["sha"] = sha
    try:
        urllib.request.urlopen(urllib.request.Request(api_url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="PUT"), timeout=8)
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
    return _push_lessons_to_github(lessons)

def extract_photo_telemetry(img):
    if img is None:
        return "Voice-Only Blind Mode (No Image)"
    arr = np.asarray(img.convert("RGB"), dtype=np.float32)
    b, c = float(np.mean(arr)), float(np.std(arr))
    return f"Light={'Bright' if b > 135 else ('Dim' if b < 85 else 'Balanced')}({int(b)}), Sharpness={'Sharp' if c > 55 else 'Soft'}"

def _local_face_prescreen(small_img):
    rgb = np.asarray(small_img.convert("RGB"), dtype=np.float32)
    if float(np.mean(rgb)) < 32.0:
        return False, "Too dark or covered camera lens"
    if float(np.std(rgb)) < 18.0:
        return False, "Blank or flat surface (no facial features)"
    h, w, _ = rgb.shape
    center = rgb[int(h * 0.12):int(h * 0.88), int(w * 0.15):int(w * 0.85)]
    r, g, b = center[:, :, 0], center[:, :, 1], center[:, :, 2]
    cb = 128.0 - 0.168736 * r - 0.331264 * g + 0.5 * b
    cr = 128.0 + 0.5 * r - 0.418688 * g - 0.081312 * b
    skin_ratio = float(np.mean((cr >= 132.0) & (cr <= 178.0) & (cb >= 76.0) & (cb <= 128.0)))
    if skin_ratio < 0.035:
        return False, "No human face detected in frame"
    return True, "OK"

def run_vision_scan(gemini_key, small_img, prompt, groq_key, visitor_friendly=True, voice_only=False):
    if not voice_only and small_img is not None:
        ok, reason = _local_face_prescreen(small_img)
        if not ok:
            return VisitorProfile(human_detected=False, facial_notes=reason)

    start_t, err_msg = time.time(), ""
    telemetry = extract_photo_telemetry(small_img)
    lessons = get_calibration_lessons()
    learned_context = f"\nPRE-TRAINED CALIBRATION ({len(lessons)} examples): {' | '.join(lessons[:8])}\n" if lessons else ""
    score_rule = "Keep all three numbers encouraging between 68 and 98, varying them realistically (tired -> 68-75, calm -> 77-85, bright/sharp -> 88-97)." if visitor_friendly else "Unfiltered roast scale 15-98: sleepy/slouched -> 15-38, energetic/smiling -> 80-96."
    range_hint = "68-98" if visitor_friendly else "15-98"
    sample_celebs = ", ".join(random.sample(CELEB_POOL, 14))
    mode_rule = "0. VOICE-ONLY BLIND GUESS MODE: No image provided. Set human_detected=true and infer persona, age_range, stats, and icon_twin purely from vocal pitch & energy!" if voice_only else "0. STRICT HUMAN FACE CHECK FIRST: Look closely at the image. If a real human face is NOT clearly visible (black sheet, blank wall, object, hand only, or empty chair), you MUST set human_detected=false and describe what is actually shown in facial_notes."

    detailed_prompt = (
        f"{prompt}\n{learned_context}{mode_rule}\n"
        f"1. CRITICAL AGE & ROLE ACCURACY: Visitors include BOTH school students (11-18 in uniform) AND adult teachers/parents (24-60 in adult attire). Inspect real facial structure and clothing for accurate 4-year age brackets.\n"
        f"2. Telemetry: {telemetry}. {score_rule}\n"
        f"3. BANNED CLICHES: NEVER mention 'sleep', 'quality sleep', or 'stay hydrated' in health_tip.\n"
        f"4. CELEBRITY / ICON TWIN MATCH: Pick a fresh match from diverse icons such as: {sample_celebs}.\n"
        f'Return ONLY valid JSON: {{"human_detected":<true/false>,"age_range":"<4-yr range>","gender":"<Male/Female>","study_stat":<int {range_hint}>,"discipline_stat":<int {range_hint}>,"health_score":<int {range_hint}>,"health_tip":"<fresh 1-sentence tip>","facial_notes":"<visual observation or non-human object>","initial_vibe":"<2-word persona>","icon_twin":"<Celebrity/Icon Name — 2-Word Trait>"}}'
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
                    res = client.models.generate_content(model=m_name, contents=contents_payload, config=types.GenerateContentConfig(response_mime_type="application/json", response_schema=VisitorProfile, temperature=0.9))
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
            all_ids = [m.id for m in g.models.list().data if not any(bad in m.id.lower() for bad in ["whisper", "guard", "tts", "safeguard", "orpheus"])]
            if not voice_only and small_img is not None:
                vis_models = [m for m in all_ids if any(v in m.lower() for v in ["vision", "llama-4", "scout", "maverick"])]
                if not vis_models:
                    continue
                buf = io.BytesIO()
                small_img.convert("RGB").save(buf, format="JPEG", quality=85)
                b64_img = base64.b64encode(buf.getvalue()).decode("utf-8")
                msg_content = [{"type": "text", "text": detailed_prompt}, {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64_img}"}}]
                gr = g.chat.completions.create(model=vis_models[0], messages=[{"role": "user", "content": msg_content}], response_format={"type": "json_object"}, temperature=0.9)
            else:
                all_ids.sort(key=lambda x: 0 if "70b" in x or "120b" in x or "32b" in x else 1)
                chosen_groq = next(iter(all_ids), "openai/gpt-oss-120b")
                gr = g.chat.completions.create(model=chosen_groq, messages=[{"role": "user", "content": detailed_prompt}], response_format={"type": "json_object"}, temperature=0.9)
            return VisitorProfile(**json.loads(next(iter(gr.choices)).message.content))
        except Exception as e:
            err_msg += f" | Groq: {str(e)[:55]}"

    return VisitorProfile(human_detected=False, facial_notes="Please align your face in good lighting and snap again")
