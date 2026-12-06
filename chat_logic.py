import random
from groq import Groq
from google import genai
from google.genai import types

def get_reply(user_msg, p, survey_data, offline_instant, groq_key, gemini_key, history):
    msg_l = user_msg.lower()
    if offline_instant:
        if "roast" in msg_l:
            return f"Study {p.study_stat}%, Discipline {p.discipline_stat}%, and '{p.initial_vibe}' energy—definitely looks like someone who revises 10 minutes before the bell!"
        if "study" in msg_l:
            return f"With {p.study_stat}% study focus, use 25-minute distraction-free sprints and review notes before sleeping."
        if "future" in msg_l:
            return f"2030 Forecast: Your '{p.initial_vibe}' mindset puts you right in the middle of AI & innovation!"
        return f"As your AI Twin ({p.initial_vibe}, Vitality {p.health_score}%), I'm calibrated and ready—ask me for a roast, study hack, or future prediction!"

    sys_prompt = (
        f"You are Persona AI, a witty, sharp Digital Twin at Shri Vaishnav Academy, Indore (created by Shubham Joshi). "
        f"Scan Stats -> Vibe: {p.initial_vibe}, Age: {p.age_range}, Study: {p.study_stat}%, Discipline: {p.discipline_stat}%, Vitality: {p.health_score}%, Visual: {p.facial_notes}. "
        f"Human Calibration Survey: {survey_data if survey_data else 'Not filled yet'}. "
        f"Reply in 2 punchy, engaging sentences tailored to their real survey answers."
    )

    err_note = ""
    q_keys = [k.strip() for k in groq_key.split(",") if k.strip()]
    random.shuffle(q_keys)
    for q_k in q_keys:
        try:
            g = Groq(api_key=q_k, timeout=12.0, max_retries=0)
            models = [m.id for m in g.models.list().data if not any(b in m.id.lower() for b in ["whisper", "guard", "tts", "safeguard", "orpheus"])]
            models.sort(key=lambda x: 0 if "70b" in x or "8b" in x else 1)
            for m_id in models[:2]:
                try:
                    msgs = [{"role": "system", "content": sys_prompt}] + [{"role": m["role"], "content": m["content"]} for m in history[-6:]]
                    res = g.chat.completions.create(model=m_id, messages=msgs, temperature=0.8, max_tokens=160)
                    reply_txt = next(iter(res.choices)).message.content.strip()
                    if reply_txt:
                        return reply_txt
                except Exception as e:
                    err_note = f"Groq({m_id}): {str(e)[:45]}"
        except Exception as e:
            err_note = f"GroqInit: {str(e)[:45]}"

    g_keys = [k.strip() for k in gemini_key.split(",") if k.strip()]
    random.shuffle(g_keys)
    for g_k in g_keys:
        try:
            client = genai.Client(api_key=g_k, http_options=types.HttpOptions(timeout=10000))
            g_models = [
                m.name.replace("models/", "") for m in client.models.list()
                if "flash" in m.name and not any(b in m.name for b in ["omni", "tts", "image", "audio", "thinking"])
            ]
            for m_name in g_models[:2]:
                try:
                    res = client.models.generate_content(
                        model=m_name,
                        contents=f"{sys_prompt}\nUser: {user_msg}",
                        config=types.GenerateContentConfig(temperature=0.8, max_output_tokens=160)
                    )
                    if res.text:
                        return res.text.strip()
                except Exception as e:
                    err_note = f"Gem({m_name}): {str(e)[:45]}"
        except Exception as e:
            err_note = f"GemInit: {str(e)[:45]}"

    return f"({p.initial_vibe} Twin): {p.health_tip} ({err_note})"
