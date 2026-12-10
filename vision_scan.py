import random
import numpy as np
from pydantic import BaseModel
from ai_engine import get_calibration_lessons, record_ai_training_feedback, query_vision_or_text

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
    age_range: str = "28-34"
    gender: str = "Visitor"
    study_stat: int = 72
    discipline_stat: int = 68
    health_score: int = 74
    health_tip: str = "Your focused posture is strong—try a 20-second distant gaze break every 20 minutes to keep your eyes sharp!"
    facial_notes: str = "No human face detected"
    initial_vibe: str = "Focused Thinker"
    icon_twin: str = "Sundar Pichai — Tech Architect"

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

    telemetry = extract_photo_telemetry(small_img)
    score_rule = (
        "DYNAMIC INDIVIDUAL SCORING (NO REPEATED DEFAULTS): Never output generic '74' or '78' for everyone! "
        "Calculate each of the 3 metrics independently from real visual & audio evidence: "
        "(a) study_stat: sharp eye focus, upright head, glasses/attentive gaze -> 78-95; relaxed/casual gaze -> 58-76; distracted/looking away -> 35-56. "
        "(b) discipline_stat: neat posture, uniform/formal attire, composed expression -> 76-94; casual/relaxed posture -> 55-75; slouched -> 32-54. "
        "(c) health_score: bright skin tone, energetic voice (RMS/pitch), alert eyes -> 79-96; calm/neutral -> 60-77; tired/dim/yawning -> 34-58. "
        + ("Floor at 66 only if Visitor-Friendly is ON." if visitor_friendly else "Use the full 32-96 range honestly.")
    )
    sample_celebs = ", ".join(random.sample(CELEB_POOL, 14))
    mode_rule = (
        "0. VOICE-ONLY BLIND GUESS MODE: No image provided. Set human_detected=true and infer persona, age_range, stats, and icon_twin purely from vocal pitch & energy!"
        if voice_only else
        "0. STRICT HUMAN FACE & PRIMARY SUBJECT CHECK: If a real human face is NOT clearly visible, set human_detected=false. If background people appear, analyze ONLY the primary person closest to the center foreground."
    )

    detailed_prompt = (
        f"Biometric & Behavioral Camera Analysis. {prompt}\n{mode_rule}\n"
        f"1. CRITICAL BIOLOGICAL AGE CHECK (ADULTS vs. KIDS): Many visitors are ADULT PARENTS, TRUSTEES & TEACHERS (ages 28 to 65) wearing formal shirts, kurtis, sarees, blazers, or spectacles, while others are school students (ages 11 to 17) wearing a school uniform. "
        f"Look closely at adult facial bone structure, under-eye lines, nasolabial folds, forehead maturity, mustache/beard, and adult clothing! NEVER guess 11-14 for an adult. Output an accurate 4-year range (e.g., 12-15, 16-18, 28-32, 35-40, 42-48, 50-56, 58-64).\n"
        f"2. Telemetry: {telemetry}. {score_rule}\n"
        f"3. SPECIFIC OBSERVATION-DRIVEN AI TIP: Write 1 concise, practical micro-habit directly based on what you actually see in facial_notes and vocal energy. Never give generic diet advice.\n"
        f"4. CELEBRITY / ICON TWIN MATCH: Pick the best match fitting their gender, age group, and demeanor from icons such as: {sample_celebs}.\n"
        f'Return ONLY valid JSON: {{"human_detected":<true/false>,"age_range":"<accurate 4-yr range>","gender":"<Male/Female>","study_stat":<int 32-96>,"discipline_stat":<int 32-96>,"health_score":<int 32-96>,"health_tip":"<specific 1-sentence cue-based AI tip>","facial_notes":"<accurate visual observation of center subject>","initial_vibe":"<2-word persona>","icon_twin":"<Celebrity/Icon Name — 2-Word Trait>"}}'
    )

    profile, err_msg = query_vision_or_text(gemini_key, groq_key, detailed_prompt, small_img, VisitorProfile, voice_only=voice_only)
    if profile is not None:
        return profile
    return VisitorProfile(human_detected=False, facial_notes=err_msg if err_msg else "Please align your face in good lighting and snap again")
