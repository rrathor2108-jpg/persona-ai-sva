import base64
import io
import json
import os
import pickle
import tempfile
import wave
import numpy as np
import streamlit as st
from PIL import Image
from styles import build_card_html
from booth_cache import get_confirmed_cache
from pass_qr import render_research_scoreboard, render_chat_hud
from survey import render_survey_tab as _survey_ui

GALLERY_FILE = os.path.join(tempfile.gettempdir(), "sva_scan_gallery.pkl")
FEEDBACK_FILE = os.path.join(tempfile.gettempdir(), "sva_visitor_feedback.json")

@st.cache_resource
def get_scan_gallery():
    if os.path.exists(GALLERY_FILE):
        try:
            with open(GALLERY_FILE, "rb") as f:
                return pickle.load(f)
        except Exception:
            pass
    return []

def _persist_gallery(gallery):
    try:
        with open(GALLERY_FILE, "wb") as f:
            pickle.dump(gallery, f)
    except Exception:
        pass

@st.cache_resource
def get_feedback_list():
    if os.path.exists(FEEDBACK_FILE):
        try:
            with open(FEEDBACK_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return []

def _persist_feedback(feedbacks):
    try:
        with open(FEEDBACK_FILE, "w", encoding="utf-8") as f:
            json.dump(feedbacks, f)
    except Exception:
        pass

def save_scan_to_gallery(p, vid, photo_img, accuracy="Unrated", voice_tag="VISUAL SCAN", sleep_hrs=None):
    gallery = get_scan_gallery()
    thumb_b64 = ""
    if photo_img is not None:
        t = photo_img.copy()
        t.thumbnail((240, 240))
        buf = io.BytesIO()
        t.convert("RGB").save(buf, format="JPEG", quality=80)
        thumb_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    entry = {"id": vid, "vibe": p.initial_vibe, "age": p.age_range, "study": p.study_stat, "discipline": p.discipline_stat, "health": p.health_score, "accuracy": accuracy, "thumb": thumb_b64, "profile": p, "voice": voice_tag, "sleep": sleep_hrs}
    for i, item in enumerate(gallery):
        if item["id"] == vid:
            if sleep_hrs is None:
                entry["sleep"] = item.get("sleep")
            gallery[i] = entry
            _persist_gallery(gallery)
            return
    gallery.insert(0, entry)
    if len(gallery) > 500:
        gallery.pop()
    _persist_gallery(gallery)

def render_survey_tab():
    _survey_ui(save_scan_to_gallery, get_scan_gallery())

def render_chat_panel(p, tts_enabled, instant_chat, groq_key, api_key, speak_fn):
    render_chat_hud(p, tts_enabled, instant_chat, groq_key, api_key, speak_fn)

def _render_top_podium(gallery):
    if not gallery:
        return
    top_study = max(gallery, key=lambda x: x.get("study", 0))
    top_health = max(gallery, key=lambda x: x.get("health", 0))
    top_disc = max(gallery, key=lambda x: x.get("discipline", x.get("study", 0)))
    st.markdown("#### Today's Top Scorers Podium")
    c1, c2, c3 = st.columns(3, gap="medium")
    leaders = [
        (c1, "#1 Study Focus", top_study, f"{top_study.get('study', 0)}%", "#2563eb"),
        (c2, "#1 Peak Vitality", top_health, f"{top_health.get('health', 0)}%", "#16a34a"),
        (c3, "#1 Highest Discipline", top_disc, f"{top_disc.get('discipline', top_disc.get('study', 0))}%", "#0f172a"),
    ]
    for col, title, item, score, accent in leaders:
        with col:
            img_tag = f'<img src="data:image/jpeg;base64,{item["thumb"]}" style="width:46px;height:46px;border-radius:10px;object-fit:cover;border:1px solid #cbd5e1;">' if item.get("thumb") else '<div style="width:46px;height:46px;border-radius:10px;background:#f1f5f9;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:11px;">SVA</div>'
            st.markdown(f'<div style="background:#fff;border:1px solid #e2e8f0;border-top:3px solid {accent};border-radius:12px;padding:12px 14px;display:flex;align-items:center;justify-content:space-between;gap:10px;box-shadow:0 4px 12px rgba(0,0,0,0.04);"><div style="display:flex;align-items:center;gap:10px;">{img_tag}<div><div style="font-size:10.5px;font-weight:700;color:#64748b;text-transform:uppercase;">{title}</div><div style="font-size:13.5px;font-weight:800;color:#0f172a;">{item["vibe"]}</div><div style="font-size:11px;color:#64748b;font-family:monospace;">{item["id"]}</div></div></div><div style="font-size:19px;font-weight:800;color:{accent};">{score}</div></div>', unsafe_allow_html=True)
    st.write("")

def render_gallery_tab(is_admin=False):
    gallery, feedbacks = get_scan_gallery(), get_feedback_list()
    render_research_scoreboard(gallery)
    _render_top_podium(gallery)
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
        st.subheader(f"All Visitor Scans ({len(gallery)} Total)")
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
                            b1, b2 = st.columns(2)
                            if b1.button("View Card", key=f"view_{item['id']}_{idx}", use_container_width=True):
                                st.session_state["selected_gallery_id"] = item["id"]
                                st.rerun()
                            if b2.button("🗑️", key=f"del_{item['id']}_{idx}", use_container_width=True):
                                gallery.pop(idx)
                                _persist_gallery(gallery)
                                get_confirmed_cache()[:] = [c for c in get_confirmed_cache() if c.get("vid") != item["id"]]
                                st.rerun()
                        elif st.button("View Profile Card", key=f"view_{item['id']}_{idx}", use_container_width=True):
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
                    _persist_feedback(feedbacks)
                    st.success("Thanks for rating Shubham's Persona AI!")
        for qr_fn in ["school_feedback_qr.png", "school_feedback_qr.jpg", "school_feedback_qr.jpeg"]:
            if os.path.exists(qr_fn):
                with st.container(border=True):
                    st.markdown("**Official Shri Vaishnav Academy Feedback QR**")
                    st.image(qr_fn, width=180, caption="Scan for School Exhibition Feedback")
                break
        if feedbacks:
            st.markdown(f"**All Visitor Reviews ({len(feedbacks)}):**")
            for fb in feedbacks:
                st.caption(f"{fb['stars']} **{fb['name']}**: {fb['comment']}")

def analyze_voice(audio_bytes):
    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wf:
            sr = wf.getframerate()
            ch = wf.getnchannels()
            samples = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        if ch > 1:
            samples = samples[::ch]
        samples = samples - float(np.mean(samples))
        active = samples[np.abs(samples) > 0.015]
        if len(active) < int(sr * 0.15):
            return "SOFT & CALM", "Quiet vocal sample (low mic volume)."
        rms = float(np.sqrt(np.mean(active ** 2)))
        seg = active[: min(len(active), int(sr * 0.6))]
        corr = np.correlate(seg, seg, mode="full")[len(seg) - 1 :]
        min_lag, max_lag = max(1, int(sr / 300)), min(len(corr) - 1, int(sr / 75))
        peak_lag = min_lag + int(np.argmax(corr[min_lag:max_lag]))
        pitch_hz = sr / float(peak_lag)
        p_lbl = "DEEP" if pitch_hz < 142 else ("HIGH" if pitch_hz > 195 else "BALANCED")
        e_lbl = "ENERGETIC" if rms > 0.055 else "CALM"
        return f"{p_lbl} & {e_lbl}", f"Pitch: ~{int(pitch_hz)}Hz ({p_lbl}), Energy: {e_lbl} (rms={rms:.3f})"
    except Exception:
        return "BALANCED", "Standard vocal cadence."
