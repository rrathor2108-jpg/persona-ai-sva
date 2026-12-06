import random
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from styles import CSS_STYLES, get_front_banner_html, build_card_html, get_sliding_bg_html
from vision_scan import VisitorProfile, run_vision_scan
from booth_cache import (
    get_confirmed_cache, sync_booth_state, set_latest_capture,
    get_live_booth_pil, render_live_exhibition_feed,
    find_spot_on_match, render_admin_booth_cam, render_voice_widget,
    watch_public_status
)
from gallery import (
    get_scan_gallery, save_scan_to_gallery, render_survey_tab,
    render_gallery_tab, analyze_voice, render_chat_panel
)
from pass_qr import render_pass_download_and_qr, handle_qr_pass_landing

st.set_page_config(page_title="Persona AI - By Shubham Joshi | Shri Vaishnav Academy", layout="wide")
st.markdown(CSS_STYLES, unsafe_allow_html=True)
st.markdown(get_sliding_bg_html(), unsafe_allow_html=True)

SECRET_GEMINI = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else ""
SECRET_GROQ = st.secrets.get("GROQ_API_KEY", "") if hasattr(st, "secrets") else ""
ADMIN_PIN = st.secrets.get("ADMIN_PIN", "2026") if hasattr(st, "secrets") else "2026"
PUBLIC_URL = st.secrets.get("APP_URL", "https://streamlit.app") if hasattr(st, "secrets") else "https://streamlit.app"
st.session_state["public_app_url"] = PUBLIC_URL
booth = sync_booth_state(save=False)

defaults = {
    "step": "scan", "profile": None, "visitor_photo": None,
    "voice_summary": "BALANCED", "visitor_id": f"SVA-{random.randint(1000, 9999)}",
    "messages": [], "survey_data": {}, "last_spoken": ""
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

def reset_visitor():
    st.session_state.step = "scan"
    st.session_state.profile = None
    st.session_state.visitor_photo = None
    st.session_state.voice_summary = "BALANCED"
    st.session_state.visitor_id = f"SVA-{random.randint(1000, 9999)}"
    st.session_state.messages = []
    st.session_state.survey_data = {}
    st.session_state.last_spoken = ""

def speak_tts(text):
    if not text or text == st.session_state.last_spoken:
        return
    st.session_state.last_spoken = text
    clean = text.replace('"', '\\"').replace("\n", " ")
    js = f'<script>window.parent.speechSynthesis.cancel();const m=new SpeechSynthesisUtterance("{clean}");m.rate=1.15;window.parent.speechSynthesis.speak(m);</script>'
    components.html(js, height=0, width=0)

with st.sidebar:
    st.header("Persona AI")
    tts_enabled = st.toggle("Voice Output (TTS)", value=True)
    st.divider()
    entered_pin = st.text_input("Admin PIN (Shubham Only)", type="password")
    is_admin = (entered_pin == ADMIN_PIN)
    if is_admin:
        st.success("Admin Unlocked")
        visitor_friendly = st.toggle("Visitor-Friendly Scores (68%+)", value=True)
        booth["maintenance"] = st.toggle("Maintenance Mode (Pause Public)", value=booth["maintenance"])
        booth["broadcast_live"] = st.toggle("Broadcast Booth Camera to Visitors", value=booth["broadcast_live"])
        sync_booth_state(save=True)
        st.session_state["public_app_url"] = st.text_input("App URL for Pass QR", value=st.session_state["public_app_url"])
        mock_scan = st.toggle("Demo Mode (No API Used)", value=False)
        instant_chat = st.toggle("Offline Instant Chat", value=False)
        api_key = st.text_input("Override Gemini Key", value=SECRET_GEMINI, type="password")
        groq_key = st.text_input("Override Groq Key", value=SECRET_GROQ, type="password")
        if st.button("Clear Scans Wall", use_container_width=True):
            get_scan_gallery().clear()
            get_confirmed_cache().clear()
            st.rerun()
    else:
        visitor_friendly, mock_scan, instant_chat, api_key, groq_key = True, False, False, SECRET_GEMINI, SECRET_GROQ

top_l, top_r = st.columns([4.2, 1])
with top_l:
    st.markdown(get_front_banner_html(), unsafe_allow_html=True)
with top_r:
    st.write("")
    if st.button("Reset for Next Visitor", type="primary", use_container_width=True):
        reset_visitor()
        st.rerun()

if handle_qr_pass_landing(get_scan_gallery()):
    st.stop()

if not is_admin:
    watch_public_status(booth["maintenance"], booth["broadcast_live"])

if booth["maintenance"] and not is_admin:
    st.warning("🛠️ **Exhibition Booth Temporarily Paused (Maintenance Mode)**")
    st.info("Persona AI is currently recharging at **Shri Vaishnav Academy, Indore**. Check back soon!")
    render_gallery_tab(is_admin)
    st.stop()

tab_scan, tab_survey, tab_gallery = st.tabs([
    "1. AI Persona Scanner", "2. Calibration Survey",
    f"3. Previous Scans & Feedback ({len(get_scan_gallery())})"
])

with tab_scan:
    if st.session_state.step == "scan":
        col1, col2 = st.columns([2.2, 1], gap="large")
        with col1:
            if is_admin:
                cam_mode = st.radio("Select Image Source (Admin Booth):", ["Live Camera Feed", "Local Photo Upload"], horizontal=True)
                img_buffer = render_admin_booth_cam(booth) if cam_mode == "Live Camera Feed" else st.file_uploader("Upload a portrait photo", type=["jpg", "jpeg", "png", "webp"])
                if cam_mode != "Live Camera Feed" and img_buffer:
                    st.image(img_buffer, width=320)
            elif booth["broadcast_live"]:
                render_live_exhibition_feed()
                img_buffer = "LIVE_BOOTH_FEED"
            else:
                cam_mode = st.radio("Select Image Source:", ["Live Camera Feed", "Local Photo Upload"], horizontal=True)
                img_buffer = st.camera_input("Align your face and click Take Photo") if cam_mode == "Live Camera Feed" else st.file_uploader("Upload a selfie", type=["jpg", "jpeg", "png", "webp"])
                if cam_mode != "Live Camera Feed" and img_buffer:
                    st.image(img_buffer, width=320)
        with col2:
            audio_buffer = render_voice_widget()
            if st.button("Analyze & Generate Pass", type="primary", use_container_width=True):
                raw_img = get_live_booth_pil() if img_buffer == "LIVE_BOOTH_FEED" else (Image.open(img_buffer) if img_buffer else None)
                if raw_img is None and not mock_scan:
                    st.warning("Please take/upload a photo first!")
                else:
                    set_latest_capture(raw_img, is_official_scan=True)
                    small_img = raw_img.copy() if raw_img else None
                    if small_img:
                        small_img.thumbnail((320, 320))
                    tag, v_detail = analyze_voice(audio_buffer.getvalue()) if audio_buffer else ("VISUAL SCAN", "Visual cues only.")
                    st.session_state.visitor_photo = raw_img
                    st.session_state.voice_summary = tag
                    with st.status("Building your Persona Pass...", expanded=True) as status:
                        st.write("1. Capturing facial frame & acoustic voice pitch...")
                        cached_match = find_spot_on_match(raw_img)
                        if cached_match:
                            st.write("2. Verified repeat visitor profile found...")
                            st.session_state.profile, st.session_state.visitor_id = cached_match
                        elif mock_scan:
                            st.write("2. Generating demo profile...")
                            st.session_state.profile = VisitorProfile()
                        else:
                            if not api_key.strip() and not groq_key.strip():
                                st.error("No API keys found! Add them in Streamlit Cloud Secrets.")
                                st.stop()
                            st.write("2. Analyzing expression, posture & vocal energy...")
                            prompt = f"Exhibition demo at Shri Vaishnav Academy, Indore. Voice: {v_detail}. Return JSON: human_detected, age_range, gender, study_stat, discipline_stat, health_score, 1-sentence health_tip, short facial_notes, 2-word initial_vibe."
                            st.session_state.profile = run_vision_scan(api_key, small_img, prompt, groq_key, visitor_friendly=visitor_friendly)
                        st.write("3. Finalizing official pass & AI Twin...")
                        status.update(label="Pass Ready!", state="complete", expanded=False)
                    if not getattr(st.session_state.profile, "human_detected", True):
                        st.warning(f"🤖 **No Human Face Detected!** ({st.session_state.profile.facial_notes}) — Nice try, step in front of the camera for a real scan!")
                        st.stop()
                    save_scan_to_gallery(st.session_state.profile, st.session_state.visitor_id, raw_img, voice_tag=tag)
                    st.session_state.messages = [{"role": "assistant", "content": "Scan complete! Fill out **Tab 2: Calibration Survey** to personalize me, or ask me anything right now!"}]
                    st.session_state.step = "chat"
                    st.rerun()
    elif st.session_state.step in ["survey", "chat"]:
        p = st.session_state.profile
        left_col, right_col = st.columns([1.2, 1], gap="large")
        with left_col:
            st.markdown(build_card_html(p, st.session_state.visitor_id, st.session_state.voice_summary, st.session_state.visitor_photo), unsafe_allow_html=True)
            st.write("")
            render_pass_download_and_qr(p, st.session_state.visitor_id, st.session_state.voice_summary, st.session_state.visitor_photo)
        with right_col:
            render_chat_panel(p, tts_enabled, instant_chat, groq_key, api_key, speak_tts)

with tab_survey:
    render_survey_tab()

with tab_gallery:
    render_gallery_tab(is_admin)
