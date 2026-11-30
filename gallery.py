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
