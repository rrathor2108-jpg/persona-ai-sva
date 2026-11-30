import base64
import io
import os
from collections import Counter
import streamlit as st
from PIL import Image, ImageDraw
from styles import build_card_html

def build_pass_png(p, vid, voice_tag, photo_img):
    w, h = 760, 440
    card = Image.new("RGB", (w, h), "#ffffff")
    draw = ImageDraw.Draw(card)

    draw.rectangle([0, 0, w, 74], fill="#111827")
    draw.rectangle([0, 74, w, 79], fill="#eab308")

    for fn in ["school_logo.png", "school_logo.jpg", "school_logo.jpeg"]:
        if os.path.exists(fn):
            logo = Image.open(fn).convert("RGBA").resize((52, 52))
            card.paste(logo, (16, 11), logo)
            break

    draw.text((80, 14), "SHRI VAISHNAV ACADEMY, INDORE", fill="#ffffff")
    draw.text((80, 36), "AI & MULTIMODAL EXHIBITION PASS  |  BY SHUBHAM JOSHI", fill="#facc15")
    draw.text((w - 135, 26), f"ID: {vid}", fill="#ffffff")

    if photo_img is not None:
        ph = photo_img.convert("RGB").resize((175, 200))
        card.paste(ph, (24, 102))
        draw.rectangle([24, 102, 199, 302], outline="#111827", width=3)

    x0 = 224
    draw.text((x0, 102), f"PERSONA VIBE: {p.initial_vibe.upper()}", fill="#b45309")
    draw.text((x0, 134), f"EST. AGE: {p.age_range}   |   VOICE: {voice_tag}", fill="#111827")
    draw.text((x0, 168), f"STUDY INDEX: {p.study_stat}%", fill="#1e3a8a")
    draw.text((x0, 196), f"DISCIPLINE: {p.discipline_stat}%", fill="#1e3a8a")
    draw.text((x0, 224), f"VITALITY SCORE: {p.health_score}%", fill="#15803d")

    tip = (p.health_tip[:68] + "...") if len(p.health_tip) > 68 else p.health_tip
    notes = (p.facial_notes[:68] + "...") if len(p.facial_notes) > 68 else p.facial_notes
    draw.text((x0, 264), f"TIP: {tip}", fill="#374151")
    draw.text((x0, 290), f"SCAN: {notes}", fill="#6b7280")

    draw.line([(24, 345), (w - 24, 345)], fill="#e5e7eb", width=2)
    draw.text((24, 365), "VERIFIED BIOMETRIC AI PASS  •  SHRI VAISHNAV ACADEMY, INDORE", fill="#111827")
    draw.text((24, 390), "Generated live via Multimodal Vision + Vocal Telemetry", fill="#6b7280")

    buf = io.BytesIO()
    card.save(buf, format="PNG")
    return buf.getvalue()

def render_pass_download_and_qr(p, vid, voice_tag, photo_img):
    png_bytes = build_pass_png(p, vid, voice_tag, photo_img)
    base_url = st.session_state.get("public_app_url", "https://streamlit.app").rstrip("/")
    pass_url = f"{base_url}/?pass={vid}"

    c_dl, c_qr = st.columns([1.4, 1], gap="medium")
    with c_dl:
        st.download_button(
            "⬇️ Save Official Pass (PNG)",
            data=png_bytes,
            file_name=f"PersonaAI_{vid}.png",
            mime="image/png",
            type="primary",
            use_container_width=True,
        )
        st.caption("On laptop? Scan the QR on the right with your phone camera to open & save this pass directly on your phone!")
    with c_qr:
        try:
            import qrcode
            qr_img = qrcode.make(pass_url)
            qbuf = io.BytesIO()
            qr_img.save(qbuf, format="PNG")
            st.image(qbuf.getvalue(), width=130, caption=f"Scan for {vid}")
        except Exception:
            st.caption(f"Pass Link: {pass_url}")

def handle_qr_pass_landing(gallery):
    qp_vid = st.query_params.get("pass", "")
    if not qp_vid:
        return False

    match = next((x for x in gallery if x["id"] == qp_vid), None)
    st.subheader(f"Official Exhibition Pass — `{qp_vid}`")
    if match and "profile" in match:
        saved_pil = Image.open(io.BytesIO(base64.b64decode(match["thumb"]))) if match.get("thumb") else None
        st.markdown(build_card_html(match["profile"], match["id"], match.get("voice", "VISUAL SCAN"), saved_pil), unsafe_allow_html=True)
        png_bytes = build_pass_png(match["profile"], match["id"], match.get("voice", "VISUAL SCAN"), saved_pil)
        st.download_button(
            "⬇️ Download Pass to Phone Gallery (PNG)",
            data=png_bytes,
            file_name=f"PersonaAI_{match['id']}.png",
            mime="image/png",
            type="primary",
            use_container_width=True,
        )
    else:
        st.warning(f"Pass `{qp_vid}` was not found (or the gallery was cleared). Scan at the booth to generate a new pass!")

    if st.button("Open Full Persona AI Scanner", use_container_width=True):
        st.query_params.clear()
        st.rerun()
    return True

def render_research_scoreboard(gallery):
    total = len(gallery)
    rated = [x for x in gallery if x.get("accuracy") != "Unrated"]
    spot_on = sum(1 for x in rated if x.get("accuracy") == "Spot on!")
    close = sum(1 for x in rated if "Close" in str(x.get("accuracy")))
    acc_pct = f"{int(round(((spot_on + 0.5 * close) / len(rated)) * 100))}%" if rated else "Pending Survey"
    top_pair = next(iter(Counter(x["vibe"] for x in gallery).most_common(1)), ("None Yet", 0))
    top_vibe = top_pair if isinstance(top_pair, str) else next(iter(top_pair), "None Yet")
    avg_vitality = f"{int(round(sum(x['health'] for x in gallery) / total))}%" if total else "—"
    sleeps = [x["sleep"] for x in gallery if x.get("sleep") is not None]
    sleep_txt = f"Avg Sleep: {round(sum(sleeps) / len(sleeps), 1)}h" if sleeps else "Calibrate in Tab 2"

    cards = [
        ("VISITORS SCANNED", str(total), f"{len(rated)} calibrated"),
        ("AI ACCURACY SCORE", acc_pct, f"{spot_on} Spot on!"),
        ("TOP STALL PERSONA", str(top_vibe), "Most common vibe"),
        ("AVG EST. VITALITY", avg_vitality, sleep_txt),
    ]
    cols_html = "".join(
        f'<div style="flex:1;min-width:160px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px 12px;">'
        f'<div style="font-size:10px;font-weight:800;color:#64748b;letter-spacing:0.6px;">{lbl}</div>'
        f'<div style="font-size:18px;font-weight:900;color:#0f172a;margin:4px 0;word-break:break-word;">{val}</div>'
        f'<div style="font-size:11px;font-weight:600;color:#16a34a;">{sub}</div>'
        f'</div>'
        for lbl, val, sub in cards
    )
    st.markdown(
        f'<div style="border:1px solid #cbd5e1;border-radius:10px;padding:12px;background:#ffffff;margin-bottom:12px;">'
        f'<div style="font-size:12px;font-weight:900;color:#111827;margin-bottom:8px;">📊 LIVE MULTIMODAL AI BIAS & ACCURACY RESEARCH BOARD (SHRI VAISHNAV ACADEMY)</div>'
        f'<div style="display:flex;flex-wrap:wrap;gap:10px;">{cols_html}</div></div>',
        unsafe_allow_html=True,
    )
