import streamlit as st
from vision_scan import record_ai_training_feedback, extract_photo_telemetry
from booth_cache import lock_spot_on_profile

def render_survey_tab(save_fn, gallery):
    st.subheader("Human-in-the-Loop AI Calibration Survey")
    st.caption("Compare Persona AI's raw camera impression against real ground truth to calibrate future predictions.")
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
        with c2:
            real_mood = st.selectbox("5. Real Mood Right Now:", ["Energetic & Excited", "Calm & Focused", "Tired / Need Chai", "Curious / Exploring"])
            sleep_hours = st.select_slider("6. Last Night's Sleep:", options=["< 5 hrs", "6 hrs", "7 hrs", "8+ hrs"], value="7 hrs")
            visual_cues = st.multiselect("7. Visible Cues:", ["Glasses", "School Uniform", "Big Smile", "Serious Face", "Bright Lighting"])
            correction = st.text_input("8. Optional Note for AI Training:", placeholder="e.g., Just finished sports period / Teacher of Class 10")

        if st.form_submit_button("Submit & Calibrate AI Model", type="primary", use_container_width=True):
            full_note = f"Exact age {exact_age} yrs. {correction}".strip()
            survey_dict = {
                "accuracy": accuracy,
                "role": f"{role} ({exact_age}y)",
                "gender": gender,
                "real_mood": real_mood,
                "sleep_hours": sleep_hours,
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
            st.success(f"Calibration saved & synced ({sync_status})! Switch back to **Tab 1** to see your Before vs. After comparison banner.")
