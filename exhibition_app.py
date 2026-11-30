import random
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from styles import CSS_STYLES, get_front_banner_html, build_card_html
from vision_scan import VisitorProfile, run_vision_scan
from gallery import (
    get_scan_gallery, save_scan_to_gallery, render_survey_tab,
    render_gallery_tab, analyze_voice, get_booth_state,
    set_live_booth_frame, get_live_booth_pil, render_live_exhibition_feed,
    render_chat_panel, find_spot_on_match, get_confirmed_cache
)

st.set_page_config(page_title="Persona AI - By Shubham Joshi | Shri Vaishnav Academy", layout="wide")
st.markdown(CSS_STYLES, unsafe_allow_html=True)
components.html('<script>const d=window.parent.document;if(!d.sb){d.sb=1;d.addEventListener("keydown",e=>{if(e.code==="Space"&&!["INPUT","TEXTAREA"].includes(d.activeElement.tagName)){const b=d.querySelector(\'[data-testid="stCameraInput"] button\');if(b&&!b.disabled){e.preventDefault();b.click();}}});}</script>', height=0, width=0)

SECRET_GEMINI = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else ""
SECRET_GROQ = st.secrets.get("GROQ_API_KEY", "") if hasattr(st, "secrets") else ""
ADMIN_PIN = st.secrets.get("ADMIN_PIN", "2026") if hasattr(st, "secrets") else "2026"
booth = get_booth_state()

for k, v in {
    "step": "scan", "profile": None, "visitor_photo": None,
    "voice_summary": "BALANCED", "visitor_id": f"SVA-{random.randint(1000, 9999)}",
    "messages": [], "survey_data": {}, "last_spoken": ""
}.items():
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
    components.html(f'<script>window.parent.speechSynthesis.cancel();const m=new SpeechSynthesisUtterance("{clean}");m.rate=1.15;window.parent.speechSynthesis.speak(m);</script>', height=0, width=0)

with st.sidebar:
    st.header("Persona AI")
    tts_enabled = st.toggle("Voice Output (TTS)", value=True)
    st.divider()
    entered_pin = st.text_input("Admin PIN (Shubham Only)", type="password")
    is_admin = (entered_pin == ADMIN_PIN)
    if is_admin:
        st.success("Admin Unlocked")
        booth["maintenance"] = st.toggle("Maintenance Mode (Pause Public)", value=booth["maintenance"])
        booth["broadcast_live"] = st.toggle("Broadcast Booth Camera to Visitors", value=booth["broadcast_live"])
        mock_scan = st.toggle("Demo Mode (No API Used)", value=False)
        instant_chat = st.toggle("Offline Instant Chat", value=False)
        api_key = st.text_input("Override Gemini Key", value=SECRET_GEMINI, type="password")
        groq_key = st.text_input("Override Groq Key", value=SECRET_GROQ, type="password")
        if st.button("Clear Scans Wall", use_container_width=True):
            get_scan_gallery().clear()
            get_confirmed_cache().clear()
            st.rerun()
    else:
        mock_scan, instant_chat, api_key, groq_key = False, False, SECRET_GEMINI, SECRET_GROQ

top_l, top_r = st.columns([4.2, 1])
with top_l:
    st.markdown(get_front_banner_html(), unsafe_allow_html=True)
with top_r:
    st.write("")
    st.write("")
    if st.button("Reset for Next Visitor", type="primary", use_container_width=True):
        reset_visitor()
        st.rerun()

if booth["maintenance"] and not is_admin:
    st.warning("🛠️ **Exhibition Booth Temporarily Paused (Maintenance Mode)**")
    st.info("Persona AI is currently recharging at **Shri Vaishnav Academy, Indore**. Check back soon!")
    render_gallery_tab()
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
                if cam_mode == "Live Camera Feed":
                    img_buffer = st.camera_input("Align face & press SPACEBAR (Updates Live Exhibition Feed)")
                    if img_buffer:
                        set_live_booth_frame(Image.open(img_buffer))
                else:
                    img_buffer = st.file_uploader("Upload a portrait photo", type=["jpg", "jpeg", "png", "webp"])
                    if img_buffer:
                        st.image(img_buffer, width=320)
            elif booth["broadcast_live"]:
                render_live_exhibition_feed()
                img_buffer = "LIVE_BOOTH_FEED"
            else:
                cam_mode = st.radio("Select Image Source:", ["Live Camera Feed", "Local Photo Upload"], horizontal=True)
                if cam_mode == "Live Camera Feed":
                    img_buffer = st.camera_input("Align your face and press SPACEBAR (or click Take Photo)")
                else:
                    img_buffer = st.file_uploader("Upload a selfie or portrait photo", type=["jpg", "jpeg", "png", "webp"])
                    if img_buffer:
                        st.image(img_buffer, width=320, caption="Uploaded Photo Ready")
        with col2:
            st.markdown("**Optional Voice Check (2 sec)**")
            audio_buffer = st.audio_input("Say 'Hello!'")
            components.html('<button id="recBtn" type="button" style="width:100%;padding:10px;background:#111827;color:#fff;font-weight:700;border:none;border-radius:8px;cursor:pointer;font-family:sans-serif;">🎙️ Record / Stop Voice (or Press R)</button><script>const d=window.parent.document;function t(){const b=d.querySelector(\'[data-testid="stAudioInput"]\');if(!b)return;const bs=Array.from(b.querySelectorAll("button")).filter(x=>!x.disabled);if(!bs.length)return;const g=bs.find(x=>/record|stop|start/i.test(x.getAttribute("aria-label")||x.innerText))||bs[bs.length-1];g.click();}document.getElementById("recBtn").onclick=t;if(!d.rK){d.rK=1;d.addEventListener("keydown",e=>{if(e.code==="KeyR"&&!["INPUT","TEXTAREA"].includes(d.activeElement.tagName)){e.preventDefault();t();}});}</script>', height=46)
            st.info("Press **Spacebar** for photo & **R** anytime to start/stop or re-record voice.")
            if st.button("Analyze & Generate Pass", type="primary", use_container_width=True):
                raw_img = get_live_booth_pil() if img_buffer == "LIVE_BOOTH_FEED" else (Image.open(img_buffer) if img_buffer else None)
                if raw_img is None and not mock_scan:
                    st.warning("Please take/upload a photo first!")
                else:
                    small_img = raw_img.copy() if raw_img else None
                    if small_img:
                        small_img.thumbnail((320, 320))
                    tag, v_detail = analyze_voice(audio_buffer.getvalue()) if audio_buffer else ("VISUAL SCAN", "Visual cues only.")
                    st.session_state.visitor_photo = raw_img
                    st.session_state.voice_summary = tag
                    cached_match = find_spot_on_match(raw_img)
                    with st.spinner("Analyzing facial & vocal cues..."):
                        if cached_match:
                            st.session_state.profile, st.session_state.visitor_id = cached_match
                            st.toast("Verified 'Spot on!' profile loaded (0 API quota used)")
                        elif mock_scan:
                            st.session_state.profile = VisitorProfile()
                        else:
                            if not api_key.strip() and not groq_key.strip():
                                st.error("No API keys found! Add them in Streamlit Cloud Secrets.")
                                st.stop()
                            prompt = f"Exhibition demo at Shri Vaishnav Academy, Indore. Voice: {v_detail}. Return JSON: age_range, gender, study_stat (70-98), discipline_stat (70-98), health_score (75-98), 1-sentence health_tip, short facial_notes, 2-word initial_vibe."
                            st.session_state.profile = run_vision_scan(api_key, small_img, prompt, groq_key)
                    save_scan_to_gallery(st.session_state.profile, st.session_state.visitor_id, raw_img)
                    st.session_state.messages = [{"role": "assistant", "content": "Scan complete! Fill out **Tab 2: Calibration Survey** to personalize me, or ask me anything right now!"}]
                    st.session_state.step = "chat"
                    st.rerun()

    elif st.session_state.step in ["survey", "chat"]:
        p = st.session_state.profile
        left_col, right_col = st.columns([1.2, 1], gap="large")
        with left_col:
            st.markdown(build_card_html(p, st.session_state.visitor_id, st.session_state.voice_summary, st.session_state.visitor_photo), unsafe_allow_html=True)
        with right_col:
            render_chat_panel(p, tts_enabled, instant_chat, groq_key, api_key, speak_tts)

with tab_survey:
    render_survey_tab()

with tab_gallery:
    render_gallery_tab()
