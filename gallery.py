import base64
import io
import os
import time
import wave
import numpy as np
import streamlit as st
from PIL import Image
from styles import _get_logo

@st.cache_resource
def get_scan_gallery():
    return []

@st.cache_resource
def get_feedback_list():
    return []

@st.cache_resource
def get_booth_state():
    return {
        "maintenance": False,
        "broadcast_live": False,
        "live_frame_b64": "",
        "updated_at": ""
    }

def set_live_booth_frame(pil_img):
    if pil_img is None:
        return
    t = pil_img.copy()
    t.thumbnail((640, 480))
    buf = io.BytesIO()
    t.convert("RGB").save(buf, format="JPEG", quality=80)
    state = get_booth_state()
    state["live_frame_b64"] = base64.b64encode(buf.getvalue()).decode("utf-8")
    state["updated_at"] = time.strftime("%I:%M:%S %p")

def get_live_booth_pil():
    b64 = get_booth_state().get("live_frame_b64", "")
    if not b64:
        return None
    return Image.open(io.BytesIO(base64.b64decode(b64)))

def render_live_exhibition_feed():
    state = get_booth_state()
    logo_html = _get_logo(48)
    st.markdown(f"""
    <div style="display:flex;align-items:center;justify-content:space-between;background:#111827;color:#ffffff;padding:12px 16px;border-radius:10px;margin-bottom:10px;">
        <div style="display:flex;align-items:center;gap:12px;">
            {logo_html}
            <div>
                <div style="font-weight:900;font-size:15px;letter-spacing:0.8px;">🔴 LIVE FEED OF EXHIBITION</div>
                <div style="font-size:11px;color:#d1d5db;font-family:monospace;">SHRI VAISHNAV ACADEMY, INDORE &bull; BOOTH CAM</div>
            </div>
        </div>
        <span style="background:#dc2626;color:#fff;font-size:11px;font-weight:800;padding:4px 8px;border-radius:4px;">LIVE</span>
    </div>
    """, unsafe_allow_html=True)

    if state["live_frame_b64"]:
        st.image(f"data:image/jpeg;base64,{state['live_frame_b64']}", use_container_width=True, caption=f"Booth Camera Feed (Updated {state['updated_at']})")
    else:
        st.info("Waiting for Shubham's booth camera to capture the first live frame...")

    if st.button("Refresh Live Feed", use_container_width=True):
        st.rerun()

def save_scan_to_gallery(p, vid, photo_img, accuracy="Unrated"):
    gallery = get_scan_gallery()
    thumb_b64 = ""
    if photo_img is not None:
        t = photo_img.copy()
        t.thumbnail((140, 140))
        buf = io.BytesIO()
        t.convert("RGB").save(buf, format="JPEG", quality=75)
        thumb_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    entry = {
        "id": vid, "vibe": p.initial_vibe, "age": p.age_range,
        "study": p.study_stat, "health": p.health_score,
        "accuracy": accuracy, "thumb": thumb_b64
    }
    for i, item in enumerate(gallery):
        if item["id"] == vid:
            gallery[i] = entry
            return
    gallery.insert(0, entry)
    if len(gallery) > 20:
        gallery.pop()

def render_survey_tab():
    p = st.session_state.get("profile")
    if p is None:
        st.info("Run a quick face/photo scan in the **1. AI Persona Scanner** tab first so we can compare the AI's guess against your real self!")
        return

    st.subheader(f"Human-in-the-Loop Calibration — Visitor `{st.session_state.visitor_id}`")
    st.caption(f"The AI initially assumed you are **'{p.initial_vibe}'** (Vitality: **{p.health_score}%**, Study Index: **{p.study_stat}%**). Calibrate your real traits below to train your AI Twin!")

    with st.form("deep_calibration_form"):
        c1, c2 = st.columns(2, gap="large")
        with c1:
            acc = st.radio("1. How accurate was the AI's first impression?", ["Spot on!", "Close, missed a few details", "Way off!"])
            role = st.selectbox("2. Who are you visiting as today?", ["Student (Shri Vaishnav Academy)", "Parent / Guardian", "Teacher / Judge", "Guest Visitor"])
            topic = st.selectbox("3. What excites you most?", ["AI, Coding & Future Tech", "Sports, Fitness & Athletics", "Business, Startups & Finance", "Arts, Music & Cinema", "Science & Space"])
        with c2:
            sleep_hrs = st.slider("4. How many hours did you sleep last night?", 3, 12, 7)
            work_style = st.radio("5. Your real-world energy style:", ["Night Owl (Late-night focus)", "Early Bird (Morning hustle)", "Last-Minute Sprinter"])
            goal = st.text_input("6. One goal you want to crush in 2026:", placeholder="e.g., Crack JEE, build an app, get fit...")
            vibe = st.radio("7. AI Twin Personality:", ["Witty & Roasting", "Motivational Coach", "Chill & Analytical"], horizontal=True)

        if st.form_submit_button("Save Calibration & Launch AI Twin", type="primary", use_container_width=True):
            st.session_state.survey_data = {
                "accuracy": acc, "role": role, "topic": topic,
                "sleep_hours": f"{sleep_hrs} hrs", "work_style": work_style,
                "goal_2026": goal.strip() or "Level up every day", "vibe": vibe
            }
            save_scan_to_gallery(p, st.session_state.visitor_id, st.session_state.visitor_photo, accuracy=acc)
            st.session_state.messages = [{
                "role": "assistant",
                "content": f"Calibration locked in! You're a {role} into {topic} running on {sleep_hrs}h of sleep—switch back to Tab 1 to chat with your calibrated AI Twin!"
            }]
            st.session_state.step = "chat"
            st.success("Calibration saved! Switch to the **1. AI Persona Scanner** tab to chat with your AI Twin.")

def render_gallery_tab():
    gallery = get_scan_gallery()
    feedbacks = get_feedback_list()
    col_wall, col_fb = st.columns([1.4, 1], gap="large")

    with col_wall:
        st.subheader("Recent Visitor Scans")
        if not gallery:
            st.info("No scans yet! Run a scan in the first tab to see it here.")
        else:
            cols = st.columns(2)
            for idx, item in enumerate(gallery):
                with cols[idx % 2]:
                    with st.container(border=True):
                        if item["thumb"]:
                            st.image(f"data:image/jpeg;base64,{item['thumb']}", width=95)
                        st.markdown(f"**{item['vibe']}** (`{item['id']}`)")
                        st.caption(f"Age: {item['age']} | Vitality: {item['health']}%")
                        st.write(f"Verdict: **{item['accuracy']}**")

    with col_fb:
        with st.container(border=True):
            st.subheader("Rate Persona AI (For Shubham)")
            with st.form("mini_feedback_form", clear_on_submit=True):
                visitor_name = st.text_input("Your Name (Optional)", placeholder="e.g., Aarav / Parent")
                stars = st.select_slider(
                    "How cool was the AI Twin?",
                    options=["⭐", "⭐⭐", "⭐⭐⭐", "⭐⭐⭐⭐", "⭐⭐⭐⭐⭐"],
                    value="⭐⭐⭐⭐⭐"
                )
                comment = st.text_input("Quick Review", placeholder="Loved the roast & voice!")
                if st.form_submit_button("Submit Feedback", type="primary", use_container_width=True):
                    feedbacks.insert(0, {
                        "name": visitor_name.strip() or "Exhibition Guest",
                        "stars": stars,
                        "comment": comment.strip() or "Awesome project!"
                    })
                    st.success("Thanks for rating Shubham's Persona AI!")

        for qr_fn in ["school_feedback_qr.png", "school_feedback_qr.jpg", "school_feedback_qr.jpeg"]:
            if os.path.exists(qr_fn):
                with st.container(border=True):
                    st.markdown("**Official Shri Vaishnav Academy Feedback QR**")
                    st.image(qr_fn, width=180, caption="Scan for School Exhibition Feedback")
                break

        if feedbacks:
            st.markdown("**Recent Visitor Reviews:**")
            for fb in feedbacks:
                st.caption(f"{fb['stars']} **{fb['name']}**: {fb['comment']}")

def analyze_voice(audio_bytes):
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            samples = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        rms = float(np.sqrt(np.mean(samples**2)))
        zcr = float(np.mean(np.abs(np.diff(np.sign(samples)))))
        p_lbl = "HIGH" if zcr > 0.14 else ("DEEP" if zcr < 0.06 else "BALANCED")
        e_lbl = "ENERGETIC" if rms > 0.03 else "CALM"
        return f"{p_lbl} & {e_lbl}", f"Tone: {p_lbl}, Energy: {e_lbl}"
    except Exception:
        return "BALANCED", "Standard vocal cadence."
