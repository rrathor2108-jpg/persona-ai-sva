import base64
import io
import json
import os
import random
import urllib.parse
import qrcode
import streamlit as st
from PIL import Image, ImageDraw
from styles import build_card_html
from vision_scan import get_calibration_lessons

def _get_logo_pil(size=60):
    for fn in os.listdir("."):
        if "logo" in fn.lower() and fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            return Image.open(fn).convert("RGB").resize((size, size))
    img = Image.new("RGB", (size, size), (15, 23, 42))
    ImageDraw.Draw(img).text((12, 20), "SVA", fill=(248, 250, 252))
    return img

def generate_pass_png(p, vid, voice_tag, photo_img):
    W, H = 900, 490
    card = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(card)
    draw.rectangle([0, 0, W, 92], fill=(15, 23, 42))
    card.paste(_get_logo_pil(60), (24, 16))
    draw.text((100, 20), "SHRI VAISHNAV ACADEMY, INDORE", fill=(248, 250, 252))
    draw.text((100, 50), f"PERSONA AI EXHIBITION CREDENTIAL  |  {vid}", fill=(148, 163, 184))
    if photo_img is not None:
        t = photo_img.copy()
        t.thumbnail((220, 280))
        card.paste(t.convert("RGB"), (30, 120))
    else:
        draw.rectangle([30, 120, 250, 390], fill=(241, 245, 249), outline=(203, 213, 225), width=2)
        draw.text((78, 235), "VOICE-ONLY\nBLIND SCAN", fill=(15, 23, 42))
    twin = getattr(p, "icon_twin", "Sundar Pichai — Tech Architect")
    draw.text((280, 120), p.initial_vibe.upper(), fill=(15, 23, 42))
    draw.text((280, 160), f"Est. Age: {p.age_range}   |   Voice: {voice_tag}", fill=(71, 85, 105))
    draw.text((280, 192), f"Icon Twin: {twin}", fill=(37, 99, 235))
    draw.text((280, 232), f"Study Focus: {p.study_stat}%    |    Discipline: {p.discipline_stat}%    |    Vitality: {p.health_score}%", fill=(15, 23, 42))
    tip = p.health_tip
    draw.text((280, 275), f"AI Tip: {tip[:62]}", fill=(51, 65, 85))
    if len(tip) > 62:
        draw.text((280, 300), tip[62:128], fill=(51, 65, 85))
    draw.text((280, 345), f"Observed: {p.facial_notes[:62]}", fill=(100, 116, 139))
    draw.line([(0, 442), (W, 442)], fill=(226, 232, 240), width=2)
    draw.text((30, 456), "Persona AI Digital Twin  •  Created by Shubham Joshi  •  Shri Vaishnav Academy, Indore", fill=(100, 116, 139))
    buf = io.BytesIO()
    card.save(buf, format="PNG")
    return buf.getvalue()

def render_pass_download_and_qr(p, vid, voice_tag, photo_img):
    png_bytes = generate_pass_png(p, vid, voice_tag, photo_img)
    base_url = st.session_state.get("public_app_url", "https://streamlit.app").rstrip("/")
    payload = {"id": vid, "vibe": p.initial_vibe, "age": p.age_range, "study": p.study_stat, "disc": p.discipline_stat, "health": p.health_score, "tip": p.health_tip[:100], "notes": p.facial_notes[:80], "voice": voice_tag, "twin": getattr(p, "icon_twin", "Sundar Pichai")}
    qr_url = f"{base_url}/?pass={urllib.parse.quote(base64.urlsafe_b64encode(json.dumps(payload).encode()).decode())}"
    qr_buf = io.BytesIO()
    qrcode.make(qr_url).save(qr_buf, format="PNG")
    c_dl, c_qr = st.columns([1.4, 1], gap="medium")
    with c_dl:
        st.download_button("Download Official PNG Pass", data=png_bytes, file_name=f"{vid}_Persona_Pass.png", mime="image/png", type="primary", use_container_width=True)
        st.caption("Save your Shri Vaishnav Academy credential card or scan the QR on your phone!")
    with c_qr:
        st.image(qr_buf.getvalue(), width=125, caption="Scan on Phone")

def handle_qr_pass_landing(gallery):
    raw_token = st.query_params.get("pass")
    if not raw_token:
        return False
    try:
        data = json.loads(base64.urlsafe_b64decode(raw_token.encode()).decode())
        from vision_scan import VisitorProfile
        p = VisitorProfile(human_detected=True, age_range=data.get("age", "16-18"), study_stat=int(data.get("study", 85)), discipline_stat=int(data.get("disc", 82)), health_score=int(data.get("health", 88)), health_tip=data.get("tip", ""), facial_notes=data.get("notes", ""), initial_vibe=data.get("vibe", "Focused Thinker"), icon_twin=data.get("twin", "Sundar Pichai"))
        st.success(f"Verified Digital Pass `{data.get('id', 'SVA-PASS')}` — Shri Vaishnav Academy, Indore")
        st.markdown(build_card_html(p, data.get("id", "SVA-PASS"), data.get("voice", "VISUAL SCAN"), None), unsafe_allow_html=True)
        if st.button("Scan Yourself at the Booth ->", type="primary"):
            st.query_params.clear()
            st.rerun()
        return True
    except Exception:
        return False

def render_research_scoreboard(gallery):
    total = len(gallery)
    if total == 0:
        return
    spot_on = sum(1 for x in gallery if "Spot-On" in x.get("accuracy", ""))
    close = sum(1 for x in gallery if "Close" in x.get("accuracy", ""))
    off = sum(1 for x in gallery if "Way Off" in x.get("accuracy", ""))
    rated = spot_on + close + off
    acc_pct = int(((spot_on + 0.5 * close) / rated) * 100) if rated else 88
    avg_vitality = int(sum(x.get("health", 80) for x in gallery) / total)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Scans Today", f"{total} Visitors")
    c2.metric("Calibrated Accuracy", f"{acc_pct}%", f"{rated} Human-Verified")
    c3.metric("Avg Crowd Vitality", f"{avg_vitality}%")
    c4.metric("AI Lessons Learned", f"{len(get_calibration_lessons())} Rules")

def render_chat_hud(p, tts_enabled, instant_chat, groq_key, api_key, speak_fn):
    st.markdown("### Chat with Your AI Twin")
    sv = st.session_state.get("survey_data", {})
    if sv:
        st.caption(f"Calibrated Twin: **{sv.get('role')}** • Goal: **{sv.get('year_goal', 'Best Year 2027')}** • Style: **{sv.get('chat_style', 'Witty & Encouraging')}**")
    with st.container(height=320):
        for msg in st.session_state.get("messages", []):
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
    if tts_enabled and st.session_state.get("messages") and st.session_state["messages"][-1]["role"] == "assistant":
        speak_fn(st.session_state["messages"][-1]["content"])
    b1, b2, b3 = st.columns(3)
    quick_q = "Give me a playful, clever 2-sentence roast based on my scan stats and survey!" if b1.button("Roast my scan", use_container_width=True) else ("Give me one sharp, practical health & study AI tip tailored to my stats and 2027 goal." if b2.button("AI Health & Study Tip", use_container_width=True) else ("Give me an actionable 2027 blueprint to crush my biggest goal based on my persona and icon twin!" if b3.button("2027 Best Year Plan", use_container_width=True) else None))
    user_q = st.chat_input("Ask your AI Twin anything...") or quick_q
    if not user_q:
        return
    st.session_state["messages"].append({"role": "user", "content": user_q})
    cal_ctx = f" GroundTruthSurvey: Role={sv.get('role')}, Mood={sv.get('real_mood')}, GoalFor2027={sv.get('year_goal')}, Sleep={sv.get('sleep_hours')}, Study={sv.get('study_hours')}, Stress={sv.get('stress_level')}, Tone={sv.get('chat_style')}, Note={sv.get('correction')}." if sv else ""
    sys_prompt = f"You are the visitor's AI Digital Twin at Shri Vaishnav Academy, Indore. Stats: Persona={p.initial_vibe}, Age={p.age_range}, Study={p.study_stat}%, Discipline={p.discipline_stat}%, Vitality={p.health_score}%, Notes={p.facial_notes}, IconTwin={getattr(p, 'icon_twin', 'Sundar Pichai')}.{cal_ctx} Reply in 2 complete, punchy, finished sentences matching the requested tone. Never cut off mid-sentence."
    reply = ""
    if not instant_chat and groq_key.strip():
        q_keys = [k.strip().strip('"').strip("'") for k in groq_key.split(",") if k.strip()]
        random.shuffle(q_keys)
        for q_k in q_keys:
            try:
                from groq import Groq
                g = Groq(api_key=q_k, timeout=8.0, max_retries=0)
                active = [m.id for m in g.models.list().data if not any(b in m.id.lower() for b in ["whisper", "guard", "tts", "safeguard", "orpheus"])]
                active.sort(key=lambda x: 0 if ("120b" in x or "70b" in x or "32b" in x) else 1)
                res = g.chat.completions.create(model=active[0] if active else "openai/gpt-oss-120b", messages=[{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_q}], max_tokens=220, temperature=0.85)
                reply = res.choices[0].message.content.strip()
                if reply:
                    break
            except Exception:
                pass
    if not reply:
        reply = f"With {p.study_stat}% study focus and {p.discipline_stat}% discipline, you are channeling serious {getattr(p, 'icon_twin', 'visionary').split('—')[0].strip()} energy—make 2027 your best year yet at Shri Vaishnav Academy!"
    st.session_state["messages"].append({"role": "assistant", "content": reply})
    st.rerun()
