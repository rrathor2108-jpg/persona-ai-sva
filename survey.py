import streamlit as st
from vision_scan import get_calibration_lessons, record_ai_training_feedback, extract_photo_telemetry
from booth_cache import lock_spot_on_profile

def render_survey_tab(save_fn, gallery):
    lessons = get_calibration_lessons()
    h_l, h_r = st.columns([3.2, 1])
    with h_l:
        st.subheader("Human-in-the-Loop AI & Chatbot Calibration Survey")
        st.caption("Your real ground truth trains both the Vision Scanner and your Live AI Twin Chatbot.")
    with h_r:
        st.metric("AI Lessons Saved", f"{len(lessons)} Rules")

    if lessons:
        with st.expander(f"View Saved AI Training Lessons ({len(lessons)} active rules)"):
            for idx, rule in enumerate(lessons[:10], 1):
                st.caption(f"**{idx}.** {rule}")

    p = st.session_state.get("profile")
    if not p:
        st.info("Run a scan in **Tab 1: AI Persona Scanner** first so you have a live AI prediction to calibrate!")
        return

    with st.container(border=True):
        st.markdown(
            f"**AI's Raw Impression (`{st.session_state.get('visitor_id', 'SVA')}`):** "
            f"**{p.initial_vibe}** &bull; Est. Age **{p.age_range}** ({p.gender}) &bull; "
            f"Vitality **{p.health_score}%** &bull; Voice **{st.session_state.get('voice_summary', 'VISUAL SCAN')}**"
        )

    with st.form("sva_calibration_form"):
        c1, c2 = st.columns(2, gap="large")
        with c1:
            accuracy = st.radio("1. How accurate was the AI's initial guess?", ["Spot-On!", "Close, slight miss", "Way Off!"], horizontal=True)
            role = st.selectbox("2. Actual Visitor Group:", ["School Student (11-18)", "Teacher / Judge (28-60)", "Parent / Guest (30-60)", "College Student (18-24)"])
            exact_age = st.number_input("3. Exact Age (Years):", min_value=5, max_value=95, value=16, step=1)
            gender = st.radio("4. Gender:", ["Male", "Female"], horizontal=True)
            real_mood = st.selectbox("5. Real Mood Right Now:", ["Energetic & Excited", "Calm & Focused", "Tired / Need Chai", "Curious / Exploring"])
            year_goal = st.selectbox("6. Biggest Goal for 2027:", ["Top Board / Exam Rank", "Build Coding / AI Projects", "Sports & Peak Fitness", "Public Speaking & Leadership", "Career Growth & Balance"])
        with c2:
            chat_style = st.selectbox("7. Train AI Twin Chat Persona:", ["Witty & Encouraging", "Savage Roast Mode", "Strict Study Coach", "Calm Mentor"])
            sleep_hours = st.select_slider("8. Last Night's Sleep:", options=["< 5 hrs", "6 hrs", "7 hrs", "8+ hrs"], value="7 hrs")
            study_hours = st.select_slider("9. Daily Study / Work Hours:", options=["< 2 hrs", "2-4 hrs", "4-6 hrs", "6+ hrs"], value="2-4 hrs")
            stress_level = st.select_slider("10. Current Stress / Energy:", options=["Low Stress", "Balanced", "High Focus", "Exam Rush"], value="Balanced")
            visual_cues = st.multiselect("11. Visible Cues:", ["Glasses", "School Uniform", "Big Smile", "Serious Face", "Bright Lighting"])
            correction = st.text_input("12. Custom Goal / Training Note:", placeholder="e.g., Crack JEE / Win State Championship / Best Year 2027")

        if st.form_submit_button("Submit & Train Vision + Chatbot AI", type="primary", use_container_width=True):
            full_note = f"Age {exact_age}y, 2027Goal={year_goal}, Study={study_hours}, State={stress_level}, Tone={chat_style}. {correction}".strip()
            survey_dict = {
                "accuracy": accuracy,
                "role": f"{role} ({exact_age}y)",
                "gender": gender,
                "real_mood": real_mood,
                "year_goal": year_goal,
                "sleep_hours": sleep_hours,
                "study_hours": study_hours,
                "stress_level": stress_level,
                "chat_style": chat_style,
                "visual_cues": ", ".join(visual_cues) or "None",
                "correction": full_note,
            }
            st.session_state["survey_data"] = survey_dict
            telemetry = extract_photo_telemetry(st.session_state.get("visitor_photo"))
            sync_status = record_ai_training_feedback(p, telemetry, survey_dict)
            save_fn(
                p,
                st.session_state["visitor_id"],
                st.session_state.get("visitor_photo"),
                accuracy=accuracy,
                voice_tag=st.session_state.get("voice_summary", "VISUAL SCAN"),
                sleep_hrs=sleep_hours,
            )
            if "Spot-On" in accuracy:
                lock_spot_on_profile(st.session_state.get("visitor_photo"), p, st.session_state["visitor_id"])
            st.success(f"Vision + Chatbot calibrated for your 2027 goal! Total lessons saved: {len(get_calibration_lessons())} ({sync_status}). Switch to Tab 1 to chat with your trained AI Twin!")
