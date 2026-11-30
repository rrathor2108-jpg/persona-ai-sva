def get_reply(user_text, p, survey, instant_chat, groq_key, api_key, messages):
    q = user_text.lower()
    topic = survey.get("topic", "Science & Tech")
    vibe = survey.get("vibe", "Funny")

    def fallback():
        if "roast" in q:
            return f"Honestly, {p.health_score}% vitality? You survived on pure {topic} and zero sleep! Still better discipline than {p.discipline_stat}% of the hall."
        if "hack" in q or "study" in q or "tip" in q:
            return f"Beating {p.study_stat}% of students in academics! Apply your {topic} focus in 25-minute sprints—and follow my tip: {p.health_tip}"
        if "future" in q or "predict" in q:
            return f"A '{p.initial_vibe}' obsessed with {topic}? I see you leading a major project by 2030—once you fix that {p.health_score}% energy bar!"
        return f"Haha classic {vibe} answer! Recalibrating my circuits to match your {topic} energy."

    if instant_chat or not groq_key.strip():
        return fallback()

    sys_inst = (
        f"You are Persona AI, a witty and insightful AI Twin created by Shubham Joshi at Shri Vaishnav Academy, Indore. "
        f"Initial camera scan assumed: '{p.initial_vibe}', Est. Age {p.age_range}, Study {p.study_stat}%, Discipline {p.discipline_stat}%, Vitality {p.health_score}%. "
        f"Human Calibration Survey answers: {survey}. "
        f"Always finish your complete thought in 2 to 3 crisp, engaging sentences without cutting off."
    )

    try:
        from groq import Groq
        g = Groq(api_key=groq_key.strip(), timeout=12.0)
        active_groq = [
            m.id for m in g.models.list().data
            if not any(bad in m.id.lower() for bad in ["whisper", "guard", "tts", "safeguard", "orpheus", "qwen3"])
        ]
        active_groq.sort(key=lambda x: 0 if "llama" in x.lower() or "120b" in x.lower() else 1)
        chosen_groq = next(iter(active_groq), "openai/gpt-oss-120b")

        res = g.chat.completions.create(
            model=chosen_groq,
            messages=[{"role": "system", "content": sys_inst}] + messages,
            max_tokens=450,
            temperature=0.8,
        )
        return next(iter(res.choices)).message.content.strip()
    except Exception:
        return fallback()
