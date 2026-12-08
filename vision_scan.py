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
    age_range: str = "24-30"
    gender: str = "Visitor"
    study_stat: int = 84
    discipline_stat: int = 81
    health_score: int = 86
    health_tip: str = "Take a 5-minute eye rest away from screens and stretch your shoulders!"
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
    lessons = get_calibration_lessons()
    learned_context = f"\nPRE-TRAINED CALIBRATION ({len(lessons)} examples): {' | '.join(lessons[:8])}\n" if lessons else ""
    score_rule = (
        "Keep all three numbers encouraging between 68 and 98, varying them realistically (tired -> 68-75, calm -> 77-85, bright/sharp -> 88-97)."
        if visitor_friendly else
        "Unfiltered roast scale 15-98: sleepy/slouched -> 15-38, energetic/smiling -> 80-96."
    )
    range_hint = "68-98" if visitor_friendly else "15-98"
    sample_celebs = ", ".join(random.sample(CELEB_POOL, 14))
    mode_rule = (
        "0. VOICE-ONLY BLIND GUESS MODE: No image provided. Set human_detected=true and infer persona, age_range, stats, and icon_twin purely from vocal pitch & energy!"
        if voice_only else
        "0. STRICT HUMAN FACE CHECK FIRST: Look closely at the image. If a real human face is NOT clearly visible (black sheet, blank wall, object, hand only, or empty chair), you MUST set human_detected=false and describe what is shown in facial_notes."
    )

    detailed_prompt = (
        f"{prompt}\n{learned_context}{mode_rule}\n"
        f"1. CRITICAL AGE & ROLE ACCURACY: Visitors include BOTH school students (11-18 in uniform) AND adult teachers/parents (24-60 in adult attire). Inspect real facial structure, eye contours, and clothing for accurate 4-year age brackets (e.g., 13-15, 16-18, 26-30, 32-36, 40-45).\n"
        f"2. Telemetry: {telemetry}. {score_rule}\n"
        f"3. BANNED CLICHES: NEVER mention 'sleep', 'quality sleep', or 'stay hydrated' in health_tip.\n"
        f"4. CELEBRITY / ICON TWIN MATCH: Pick a fresh match fitting their gender and energy from diverse icons such as: {sample_celebs}.\n"
        f'Return ONLY valid JSON: {{"human_detected":<true/false>,"age_range":"<4-yr range>","gender":"<Male/Female>","study_stat":<int {range_hint}>,"discipline_stat":<int {range_hint}>,"health_score":<int {range_hint}>,"health_tip":"<fresh 1-sentence tip>","facial_notes":"<visual observation or non-human object>","initial_vibe":"<2-word persona>","icon_twin":"<Celebrity/Icon Name — 2-Word Trait>"}}'
    )

    profile, err_msg = query_vision_or_text(gemini_key, groq_key, detailed_prompt, small_img, VisitorProfile, voice_only=voice_only)
    if profile is not None:
        return profile
    return VisitorProfile(human_detected=False, facial_notes=err_msg if err_msg else "Please align your face in good lighting and snap again")
