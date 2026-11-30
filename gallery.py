import base64
import io
import os
import wave
import numpy as np
import streamlit as st
from PIL import Image
from styles import build_card_html
from booth_cache import (
    get_confirmed_cache, get_booth_state, lock_spot_on_profile,
    find_spot_on_match, set_latest_capture, get_live_booth_pil, render_live_exhibition_feed
)

@st.cache_resource
def get_scan_gallery():
    return []

@st.cache_resource
def get_feedback_list():
    return []

def save_scan_to_gallery(p, vid, photo_img, accuracy="Unrated", voice_tag="VISUAL SCAN"):
    gallery = get_scan_gallery()
    thumb_b64 = ""
    if photo_img is not None:
        t = photo_img.copy()
        t.thumbnail((240, 240))
        buf = io.BytesIO()
        t.convert("RGB").save(buf, format="JPEG", quality=80)
        thumb_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    entry = {
        "id": vid, "vibe": p.initial_vibe, "age": p.age_range,
        "study": p.study_stat, "health": p.health_score,
        "accuracy": accuracy, "thumb": thumb_b64,
        "profile": p, "voice": voice_tag
    }
    for i, item in enumerate(gallery):
        if item["id"] == vid:
            gallery[i] = entry
            return
    gallery.insert(0, entry)
    if len(gallery) > 25:
        gallery.pop()

def render_survey_tab():
    p = st.session_state.get("profile")
    if p is None:
        st.info("Run a scan in **1. AI Persona Scanner** first so we can calibrate your AI Twin!")
        return
    st.subheader(f"Human Calibration Survey — Visitor `{st.session_state.visitor_id}`")
    with st.form("deep_calibration_form"):
        c1, c2 = st.columns(2, gap="large")
        with c1:
            acc = st.radio("1. How accurate was the AI's guess?", ["Spot on!", "Close, missed a few details", "Way off!"])
            role = st.selectbox("2. Visiting as:", ["Student (Shri Vaishnav Academy)", "Parent / Guardian", "Teacher / Judge", "Guest Visitor"])
            topic = st.selectbox("3. Favorite Area:", ["AI, Coding & Future Tech", "Sports, Fitness & Athletics", "Business, Startups & Finance", "Arts, Music & Cinema", "Science & Space"])
        with c2:
            sleep_hrs = st.slider("4. Hours slept last night:", 3, 12, 7)
            work_style = st.radio("5. Daily Energy Style:", ["Night Owl (Late-night focus)", "Early Bird (Morning hustle)", "Last-Minute Sprinter"])
            goal = st.text_input("6. One 2026 Goal:", placeholder="e.g., Crack JEE, build an app, get fit...")
            vibe = st.radio("7. AI Twin Tone:", ["Witty & Roasting", "Motivational Coach", "Chill & Analytical"], horizontal=True)
        if st.form_submit_button("Save Calibration & Train AI Twin", type="primary", use_container_width=True):
            st.session_state.survey_data = {"accuracy": acc, "role": role, "topic": topic, "sleep_hours": f"{sleep_hrs} hrs", "work_style": work_style, "goal_2026": goal.strip() or "Level up", "vibe": vibe}
            save_scan_to_gallery(p, st.session_state.visitor_id, st.session_state.visitor_photo, accuracy=acc, voice_tag=st.session_state.voice_summary)
            if acc == "Spot on!":
                lock_spot_on_profile(st.session_state.visitor_photo, p, st.session_state.visitor_id)
            st.session_state.messages = [{"role": "assistant", "content": f"Calibrated! You're a {role} into {topic} running on {sleep_hrs}h of sleep—switch back to Tab 1 to chat with me!"}]
            st.session_state.step = "chat"
            st.success("Saved! " + ("Profile locked ('Spot on!') — future scans by you use 0 API quota!" if acc == "Spot on!" else "Switch to Tab 1 to chat!"))

def render_gallery_tab(is_admin=False):
    gallery, feedbacks = get_scan_gallery(), get_feedback_list()

    selected_vid = st.session_state.get("selected_gallery_id")
    if selected_vid:
        match = next((x for x in gallery if x["id"] == selected_vid), None)
        if match and "profile" in match:
            st.markdown(f"### Inspecting Visitor Pass: `{match['id']}`")
            saved_pil = Image.open(io.BytesIO(base64.b64decode(match["thumb"]))) if match["thumb"] else None
            st.markdown(build_card_html(match["profile"], match["id"], match.get("voice", "VISUAL SCAN"), saved_pil), unsafe_allow_html=True)
            if st.button("Close Full Pass View", type="primary"):
                st.session_state["selected_gallery_id"] = None
                st.rerun()
            st.divider()

    col_wall, col_fb = st.columns([1.4, 1], gap="large")
    with col_wall:
        st.subheader("Recent Visitor Scans (Click to View Full Card)")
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
                        st.caption(f"Age: {item['age']} | Vitality: {item['health']}% | {item['accuracy']}")
                        if is_admin:
                            b1, b2 = st.columns([2, 1])
                            if b1.button("View Card", key=f"view_{item['id']}_{idx}", use_container_width=True):
                                st.session_state["selected_gallery_id"] = item["id"]
                                st.rerun()
                            if b2.button("🗑️", key=f"del_{item['id']}_{idx}", use_container_width=True):
                                gallery.pop(idx)
                                cache = get_confirmed_cache()
                                cache[:] = [c for c in cache if c.get("vid") != item["id"]]
                                if st.session_state.get("selected_gallery_id") == item["id"]:
                                    st.session_state["selected_gallery_id"] = None
                                st.rerun()
                        else:
                            if st.button("View Profile Card", key=f"view_{item['id']}_{idx}", use_container_width=True):
                                st.session_state["selected_gallery_id"] = item["id"]
                                st.rerun()

    with col_fb:
        with st.container(border=True):
            st.subheader("Rate Persona AI (For Shubham)")
            with st.form("mini_feedback_form", clear_on_submit=True):
                visitor_name = st.text_input("Your Name (Optional)", placeholder="e.g., Aarav / Parent")
                stars = st.select_slider("Rating:", options=["⭐", "⭐⭐", "⭐⭐⭐", "⭐⭐⭐⭐", "⭐⭐⭐⭐⭐"], value="⭐⭐⭐⭐⭐")
                comment = st.text_input("Quick Review", placeholder="Loved the roast & voice!")
                if st.form_submit_button("Submit Feedback", type="primary", use_container_width=True):
                    feedbacks.insert(0, {"name": visitor_name.strip() or "Exhibition Guest", "stars": stars, "comment": comment.strip() or "Awesome project!"})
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

def render_chat_panel(p, tts_enabled, instant_chat, groq_key, api_key, speak_fn):
    from chat_logic import get_reply
    with st.container(border=True):
        st.subheader("Persona AI — Live Twin HUD")
        st.caption("Tip: Complete **Tab 2 (Calibration Survey)** to train your AI Twin on your real traits!")
        with st.container(height=270):
            for m in st.session_state.messages:
                with st.chat_message(m["role"]):
                    st.write(m["content"])
        if tts_enabled and st.session_state.messages[-1]["role"] == "assistant":
            speak_fn(st.session_state.messages[-1]["content"])
        c1, c2, c3 = st.columns(3)
        clicked = None
        if c1.button("Roast my scan", use_container_width=True):
            clicked = "Roast my scan!"
        if c2.button("Study hack", use_container_width=True):
            clicked = "Give me a study hack"
        if c3.button("Predict future", use_container_width=True):
            clicked = "Predict my future"
        final_in = clicked or st.chat_input("Or type a question...")
        if final_in:
            st.session_state.messages.append({"role": "user", "content": final_in})
            reply = get_reply(final_in, p, st.session_state.survey_data, instant_chat, groq_key, api_key, st.session_state.messages)
            st.session_state.messages.append({"role": "assistant", "content": reply})
            st.rerun()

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
