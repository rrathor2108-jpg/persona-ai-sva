import json
import streamlit as st
from booth_cache import lock_spot_on_profile
from vision_scan import record_ai_training_feedback, extract_photo_telemetry, get_calibration_lessons

def render_survey_ui(save_fn, gallery_ref):
    p = st.session_state.get("profile")
    lessons = get_calibration_lessons()
    if p is None:
        st.info(f"Run a scan in **1. AI Persona Scanner** first to calibrate the AI! (Loaded: **{len(lessons)} training examples**)")
        return
    st.subheader(f"Human Calibration & AI Training — Visitor `{st.session_state.visitor_id}`")
    st.caption(f"Active AI Calibration Memory: **{len(lessons)} verified human examples** loaded.")
    with st.form("deep_calibration_form"):
        c1, c2 = st.columns(2, gap="large")
        with c1:
            acc = st.radio("1. How accurate was the AI's guess?", ["Spot on!", "Close, missed a few details", "Way off!"])
            gender_real = st.radio("2. Real Gender:", ["Male", "Female"], horizontal=True)
            role = st.selectbox("3. Real Group / Age Bracket:", ["Junior Student (Class 6-8)", "Senior Student (Class 9-12, SVA)", "Parent / Guardian (35-50)", "Teacher / Judge (28-60)", "Guest Visitor"])
            real_mood = st.selectbox("4. Real Energy & Mood Right Now:", ["Super Energetic & Focused", "Calm & Relaxed", "Sleepy / Low Battery", "Serious / Deep Thinker"])
            topic = st.selectbox("5. Favorite Area:", ["AI, Coding & Future Tech", "Sports, Fitness & Athletics", "Business, Startups & Finance", "Arts, Music & Cinema", "Science & Space"])
        with c2:
            sleep_hrs = st.slider("6. Hours slept last night:", 3, 12, 7)
            work_style = st.radio("7. Daily Energy Style:", ["Night Owl (Late-night focus)", "Early Bird (Morning hustle)", "Last-Minute Sprinter"])
            visual_cues = st.multiselect("8. Visual Details (Helps Train Camera):", ["Wearing Glasses", "SVA School Uniform", "Smiling", "Tired Eyes", "Formal Attire"])
            correction = st.text_input("9. What Should the AI Learn From This Scan?", placeholder="e.g., Guessed age too high, voice is deep not high...")
            goal = st.text_input("10. One 2026 Goal:", placeholder="e.g., Crack JEE, build an app, get fit...")
            vibe = st.radio("11. AI Twin Tone:", ["Witty & Roasting", "Motivational Coach", "Chill & Analytical"], horizontal=True)
        pretrain_only = st.checkbox("Admin Pre-Training Only (Train AI with non-participant without adding to public visitor wall)", value=False)
        if st.form_submit_button("Save Calibration & Train AI", type="primary", use_container_width=True):
            cues_txt = ", ".join(visual_cues) if visual_cues else "None noted"
            st.session_state.survey_data = {
                "accuracy": acc, "gender": gender_real, "role": role,
                "real_mood": real_mood, "topic": topic, "sleep_hours": f"{sleep_hrs} hrs",
                "work_style": work_style, "visual_cues": cues_txt,
                "correction": correction.strip() or "Confirmed", "goal_2026": goal.strip() or "Level up", "vibe": vibe
            }
            gh_status = record_ai_training_feedback(p, extract_photo_telemetry(st.session_state.visitor_photo), st.session_state.survey_data)
            st.info(f"Cloud Backup Status: **{gh_status}**")
            if pretrain_only:
                gallery_ref[:] = [x for x in gallery_ref if x["id"] != st.session_state.visitor_id]
                st.success(f"Pre-trained AI on {gender_real} ({role}, {real_mood})! Total AI lessons: {len(get_calibration_lessons())}.")
            else:
                save_fn(p, st.session_state.visitor_id, st.session_state.visitor_photo, accuracy=acc, voice_tag=st.session_state.voice_summary, sleep_hrs=sleep_hrs)
                if acc == "Spot on!":
                    lock_spot_on_profile(st.session_state.visitor_photo, p, st.session_state.visitor_id)
                st.session_state.messages = [{"role": "assistant", "content": f"Calibrated! You're a {real_mood} {role} into {topic}—switch back to Tab 1 to chat with me!"}]
                st.session_state.step = "chat"
                st.success(f"Saved & Trained! AI now has {len(get_calibration_lessons())} calibration examples.")
    if lessons:
        with st.expander("Export Pre-Trained AI Brain (Save to calibration_seeds.json on GitHub)"):
            st.code(json.dumps(lessons, indent=2), language="json")

def render_chat_hud(p, tts_enabled, instant_chat, groq_key, api_key, speak_fn):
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
