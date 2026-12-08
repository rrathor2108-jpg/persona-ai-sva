import random
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from styles import CSS_STYLES, get_front_banner_html, build_card_html, get_sliding_bg_html
from animations import get_animations_css
from vision_scan import VisitorProfile, run_vision_scan
from booth_cache import get_confirmed_cache, sync_booth_state, set_latest_capture, get_live_booth_pil, render_live_exhibition_feed, find_spot_on_match, render_admin_booth_cam, render_voice_widget, watch_public_status
from gallery import get_scan_gallery, save_scan_to_gallery, render_survey_tab, render_gallery_tab, analyze_voice, render_chat_panel
from pass_qr import render_pass_download_and_qr, handle_qr_pass_landing
from chatbot_raw import render_raw_chatbot_tab

st.set_page_config(page_title="Persona AI - By Shubham Joshi | Shri Vaishnav Academy, Indore", layout="wide")
st.markdown(CSS_STYLES, unsafe_allow_html=True)
st.markdown(get_animations_css(), unsafe_allow_html=True)
st.markdown(get_sliding_bg_html(), unsafe_allow_html=True)

SECRET_GEMINI = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else ""
SECRET_GROQ = st.secrets.get("GROQ_API_KEY", "") if hasattr(st, "secrets") else ""
ADMIN_PIN = st.secrets.get("ADMIN_PIN", "2026") if hasattr(st, "secrets") else "2026"
PUBLIC_URL = st.secrets.get("APP_URL", "https://streamlit.app") if hasattr(st, "secrets") else "https://streamlit.app"
st.session_state["public_app_url"] = PUBLIC_URL
booth = sync_booth_state(save=False)

for k, v in {"step": "scan", "profile": None, "visitor_photo": None, "voice_summary": "BALANCED", "visitor_id": f"SVA-{random.randint(1000, 9999)}", "messages": [], "survey_data": {}, "last_spoken": ""}.items():
    if k not in st.session_state:
        st.session_state[k] = v

def reset_visitor():
    st.session_state.update({"step": "scan", "profile": None, "visitor_photo": None, "voice_summary": "BALANCED", "visitor_id": f"SVA-{random.randint(1000, 9999)}", "messages": [], "survey_data": {}, "last_spoken": ""})
    st.session_state.pop("raw_chat_messages", None)

def speak_tts(text):
    if not text or text == st.session_state.last_spoken:
        return
    st.session_state.last_spoken = text
    clean = text.replace("**", "").replace("*", "").replace("\\", "").replace('"', '\\"').replace("'", "\\'").replace("\n", " ")
    components.html(f'<script>const w=window.parent||window,s=w.speechSynthesis;if(s){{if(!w.svaUnlock){{w.svaUnlock=()=>{{s.resume();if(w.svaPending){{const q=w.svaPending;w.svaPending="";s.speak(q);}}}};w.document.addEventListener("click",w.svaUnlock,true);}}s.cancel();s.resume();const m=new w.SpeechSynthesisUtterance("{clean}");m.rate=1.08;const vs=s.getVoices();const v=vs.find(x=>/en/i.test(x.lang));if(v)m.voice=v;w.svaPending=m;s.speak(m);setTimeout(()=>{{if(s.speaking)w.svaPending="";}},250);}}</script>', height=0, width=0)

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
components.html('<script>const d=window.parent.document;if(d.svaGlobalKeys)d.removeEventListener("keydown",d.svaGlobalKeys,true);d.svaGlobalKeys=function(e){const t=(d.activeElement&&d.activeElement.tagName)||"";if(["INPUT","TEXTAREA","SELECT"].includes(t))return;if(e.code==="KeyN"){e.preventDefault();const b=Array.from(d.querySelectorAll("button")).find(x=>!x.disabled&&/reset for next visitor/i.test(x.innerText));if(b){b.click();b.blur();}}};d.addEventListener("keydown",d.svaGlobalKeys,true);</script>', height=0, width=0)

if handle_qr_pass_landing(get_scan_gallery()):
    st.stop()
if not is_admin:
    watch_public_status(booth["maintenance"], booth["broadcast_live"])
if booth["maintenance"] and not is_admin:
    st.warning("🛠️ **Exhibition Booth Temporarily Paused (Maintenance Mode)**")
    st.info("Persona AI is currently recharging at **Shri Vaishnav Academy, Indore**. Check back soon!")
    render_gallery_tab(is_admin)
    st.stop()

tab_scan, tab_raw_chat, tab_survey, tab_gallery = st.tabs([
    "1. AI Persona Scanner",
    "2. Raw AI Chatbot",
    "3. Calibration Survey",
    f"4. Previous Scans & Feedback ({len(get_scan_gallery())})",
])

with tab_scan:
    if st.session_state.step == "scan":
        col1, col2 = st.columns([2.2, 1], gap="large")
        with col1:
            if not is_admin and booth["broadcast_live"]:
                render_live_exhibition_feed()
                img_buffer = "LIVE_BOOTH_FEED"
            else:
                cam_mode = st.radio("Select Scan Mode:", ["Live Camera Feed", "Local Photo Upload", "Voice-Only Blind Guess"], horizontal=True)
                if cam_mode == "Voice-Only Blind Guess":
                    st.info("🎙️ **Voice-Only Blind Mode:** Record 2 seconds of speech on the right and press **Enter** — AI will guess your persona purely from vocal pitch & energy!")
                    img_buffer = "VOICE_ONLY"
                elif cam_mode == "Live Camera Feed":
                    img_buffer = render_admin_booth_cam(booth) if is_admin else st.camera_input("Align your face and click Take Photo")
                else:
                    img_buffer = st.file_uploader("Upload a photo", type=["jpg", "jpeg", "png", "webp"])
                    if img_buffer:
                        st.image(img_buffer, width=320)
        with col2:
            audio_buffer = render_voice_widget()
            if st.button("Analyze & Generate Pass", type="primary", use_container_width=True):
                is_voice_only = (img_buffer == "VOICE_ONLY")
                if is_voice_only and not audio_buffer and not mock_scan:
                    st.warning("Press R to record your voice first for Voice-Only Blind Guess!")
                    st.stop()
                raw_img = None if is_voice_only else (get_live_booth_pil() if img_buffer == "LIVE_BOOTH_FEED" else (Image.open(img_buffer) if img_buffer else None))
                if raw_img is None and not is_voice_only and not mock_scan:
                    st.warning("Please take/upload a photo first!")
                else:
                    if raw_img is not None:
                        set_latest_capture(raw_img, is_official_scan=True)
                    small_img = raw_img.copy() if raw_img else None
                    if small_img:
                        small_img.thumbnail((512, 512))
                    tag, v_detail = analyze_voice(audio_buffer.getvalue()) if audio_buffer else ("VISUAL SCAN", "Visual cues only.")
                    st.session_state.visitor_photo = raw_img
                    st.session_state.voice_summary = tag
                    with st.status("Building your Persona Pass...", expanded=True) as status:
                        st.write("1. Processing facial frame & acoustic voice telemetry...")
                        cached_match = None if is_voice_only else find_spot_on_match(raw_img)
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
                            st.write("2. Analyzing expression, vocal cadence & icon twin match...")
                            prompt = f"Exhibition demo at Shri Vaishnav Academy, Indore. Voice: {v_detail}. Return JSON: human_detected, age_range, gender, study_stat, discipline_stat, health_score, 1-sentence health_tip, short facial_notes, 2-word initial_vibe, icon_twin."
                            st.session_state.profile = run_vision_scan(api_key, small_img, prompt, groq_key, visitor_friendly=visitor_friendly, voice_only=is_voice_only)
                        st.write("3. Finalizing official pass & AI Twin...")
                        status.update(label="Pass Ready!", state="complete", expanded=False)
                    if not is_voice_only and not getattr(st.session_state.profile, "human_detected", True):
                        st.warning(f"🤖 **No Human Face Detected!** ({st.session_state.profile.facial_notes}) — Nice try, step in front of the camera for a real scan!")
                        st.stop()
                    save_scan_to_gallery(st.session_state.profile, st.session_state.visitor_id, raw_img, voice_tag=tag)
                    st.session_state.messages = [{"role": "assistant", "content": "Scan complete! Fill out **Tab 3: Calibration Survey** to see your Before vs. After calibration, or ask me anything right now!"}]
                    st.session_state.step = "chat"
                    st.rerun()
    elif st.session_state.step in ["survey", "chat"]:
        p = st.session_state.profile
        left_col, right_col = st.columns([1.2, 1], gap="large")
        with left_col:
            st.markdown(build_card_html(p, st.session_state.visitor_id, st.session_state.voice_summary, st.session_state.visitor_photo, st.session_state.survey_data), unsafe_allow_html=True)
            st.write("")
            render_pass_download_and_qr(p, st.session_state.visitor_id, st.session_state.voice_summary, st.session_state.visitor_photo)
        with right_col:
            render_chat_panel(p, tts_enabled, instant_chat, groq_key, api_key, speak_tts)

with tab_raw_chat:
    render_raw_chatbot_tab(tts_enabled, instant_chat, groq_key, speak_tts)

with tab_survey:
    render_survey_tab()

with tab_gallery:
    render_gallery_tab(is_admin)
