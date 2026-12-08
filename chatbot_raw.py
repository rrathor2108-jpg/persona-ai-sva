import random
import streamlit as st

def render_raw_chatbot_tab(tts_enabled, instant_chat, groq_key, speak_fn):
    st.subheader("Persona AI — Chat Assistant")

    if "raw_chat_messages" not in st.session_state:
        st.session_state["raw_chat_messages"] = [
            {
                "role": "assistant",
                "content": "Hi! I am **Persona AI** at **Shri Vaishnav Academy, Indore**. Ask me anything—study tips, coding, career ideas, or a fun roast!"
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
        "Give me a clever, lighthearted 2-sentence roast about procrastinating before exams!"
        if c1.button("Roast me", use_container_width=True)
        else (
            "Give me one sharp, practical productivity tip for 2027 in 2 sentences!"
            if c2.button("2027 Productivity Tip", use_container_width=True)
            else (
                "Explain how multimodal AI works in 2 simple sentences!"
                if c3.button("How does this AI work?", use_container_width=True)
                else None
            )
        )
    )

    user_q = st.chat_input("Ask Persona AI anything...") or quick_q
    if not user_q:
        return

    st.session_state["raw_chat_messages"].append({"role": "user", "content": user_q})
    sys_prompt = (
        "You are Persona AI, a sharp, witty, helpful AI assistant created by Shubham Joshi at "
        "Shri Vaishnav Academy, Indore. Answer the user's question directly and helpfully in "
        "2 to 3 complete, punchy sentences. Do NOT mention scanning or cameras."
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
        reply = "I am ready to help! Ask me any question about studies, tech, or 2027 goals."

    st.session_state["raw_chat_messages"].append({"role": "assistant", "content": reply})
    st.rerun()
