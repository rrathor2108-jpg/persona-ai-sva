import random
import streamlit as st

def render_raw_chatbot_tab(tts_enabled, instant_chat, groq_key, speak_fn):
    st.subheader("Raw AI Assistant (Pre-Scan Mode)")
    st.info("Tip: Scan your face & voice in **Tab 1: AI Persona Scanner** first to unlock your personalized **Digital Twin**! Or chat with the raw, uncalibrated AI right here first.")

    if "raw_chat_messages" not in st.session_state:
        st.session_state["raw_chat_messages"] = [
            {
                "role": "assistant",
                "content": "Hi! I am the raw, pre-scan AI at **Shri Vaishnav Academy, Indore**—I haven't seen your face or heard your voice yet, so ask me anything or head to **Tab 1** to scan your Persona!"
            }
        ]

    with st.container(height=360):
        for msg in st.session_state["raw_chat_messages"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

    if tts_enabled and st.session_state["raw_chat_messages"][-1]["role"] == "assistant":
        speak_fn(st.session_state["raw_chat_messages"][-1]["content"])

    c1, c2, c3 = st.columns(3)
    quick_q = (
        "Explain in 2 sentences why scanning my face and voice makes you smarter than a regular chatbot!"
        if c1.button("Why scan my persona?", use_container_width=True)
        else (
            "Give me a fun 2027 student productivity challenge in 2 sentences!"
            if c2.button("2027 Student Challenge", use_container_width=True)
            else (
                "What is Human-in-the-Loop AI in 2 simple sentences?"
                if c3.button("What is Human-in-the-Loop?", use_container_width=True)
                else None
            )
        )
    )

    user_q = st.chat_input("Chat with raw AI before scanning...") or quick_q
    if not user_q:
        return

    st.session_state["raw_chat_messages"].append({"role": "user", "content": user_q})
    sys_prompt = (
        "You are a friendly, witty raw AI assistant at Shubham Joshi's Persona AI exhibition stall at "
        "Shri Vaishnav Academy, Indore. You have NOT scanned this visitor's face or voice yet, so remind them "
        "playfully when relevant that scanning in Tab 1 unlocks their personalized Digital Twin. "
        "Reply in 2 complete, punchy, finished sentences."
    )

    reply = ""
    if not instant_chat and groq_key.strip():
        q_keys = [k.strip().strip('"').strip("'") for k in groq_key.split(",") if k.strip()]
        random.shuffle(q_keys)
        for q_k in q_keys:
            try:
                from groq import Groq
                g = Groq(api_key=q_k, timeout=8.0, max_retries=0)
                active = [
                    m.id for m in g.models.list().data
                    if not any(b in m.id.lower() for b in ["whisper", "guard", "tts", "safeguard", "orpheus"])
                ]
                active.sort(key=lambda x: 0 if ("120b" in x or "70b" in x or "32b" in x) else 1)
                res = g.chat.completions.create(
                    model=active[0] if active else "openai/gpt-oss-120b",
                    messages=[{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_q}],
                    max_tokens=220,
                    temperature=0.85,
                )
                reply = res.choices[0].message.content.strip()
                if reply:
                    break
            except Exception:
                pass

    if not reply:
        reply = "Right now I am running in raw pre-scan mode without your camera or voice data—jump over to **Tab 1: AI Persona Scanner** whenever you are ready to unlock your full Digital Twin!"

    st.session_state["raw_chat_messages"].append({"role": "assistant", "content": reply})
    st.rerun()
