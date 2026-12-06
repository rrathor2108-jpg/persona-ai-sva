import base64
import io
import os

def _get_logo_b64():
    for fn in os.listdir("."):
        low = fn.lower()
        if "logo" in low and low.endswith((".png", ".jpg", ".jpeg", ".webp")):
            with open(fn, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
    return ""

def _get_logo(size=52):
    b64 = _get_logo_b64()
    if b64:
        return f'<img src="data:image/png;base64,{b64}" style="width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;border:1.5px solid #d4af37;background:#ffffff;padding:2px;">'
    return f'<div style="width:{size}px;height:{size}px;border-radius:50%;background:#18181b;color:#f4f4f5;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:15px;border:1.5px solid #d4af37;">SVA</div>'

def get_sliding_bg_html():
    b64 = _get_logo_b64()
    if not b64:
        return ""
    return f"""
    <style>
    .stApp::before {{
        content: "";
        position: fixed;
        inset: 0;
        pointer-events: none;
        opacity: 0.05;
        background-image: url("data:image/png;base64,{b64}");
        background-repeat: repeat;
        background-size: 180px 180px;
        animation: svaDrift 32s linear infinite;
    }}
    </style>
    """

CSS_STYLES = """
<style>
    .block-container {
        padding-top: 1.4rem !important;
        max-width: 1200px;
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    @keyframes svaDrift {
        0% { background-position: 0px 0px; }
        100% { background-position: 360px 360px; }
    }
    @keyframes svaPassSlideIn {
        0% { opacity: 0; transform: translateY(12px); }
        100% { opacity: 1; transform: translateY(0); }
    }
    .sva-banner {
        background: var(--text-color);
        color: var(--background-color);
        border: 1px solid rgba(212, 175, 55, 0.55);
        border-radius: 14px;
        padding: 14px 20px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 16px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
    }
    .sva-banner-title { font-size: 18px; font-weight: 700; letter-spacing: -0.02em; color: var(--background-color); }
    .sva-banner-sub { font-size: 12.5px; font-weight: 500; color: #d4af37; margin-top: 2px; }
    .sva-card {
        background: #ffffff;
        border: 1px solid #e4e4e7;
        border-radius: 16px;
        overflow: hidden;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.08);
        animation: svaPassSlideIn 0.45s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }
    .sva-card-top {
        background: #18181b;
        border-bottom: 2px solid #d4af37;
        color: #fafafa;
        padding: 13px 18px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
    .sva-stat-box { transition: transform 0.18s ease, border-color 0.18s ease; border: 1px solid transparent; }
    .sva-stat-box:hover { transform: translateY(-2px); border-color: #d4d4d8; }
    [data-testid="stStatusWidget"] { border-radius: 14px !important; border: 1px solid #e4e4e7 !important; }
</style>
"""

def get_front_banner_html():
    logo = _get_logo(50)
    return f"""
    <div class="sva-banner">
        <div style="display:flex;align-items:center;gap:14px;">
            {logo}
            <div>
                <div class="sva-banner-title">Persona AI &mdash; Multimodal Digital Twin</div>
                <div class="sva-banner-sub">Shri Vaishnav Academy, Indore &bull; Built by Shubham Joshi</div>
            </div>
        </div>
        <span style="background:rgba(212,175,55,0.16);color:#d4af37;border:1px solid rgba(212,175,55,0.45);font-weight:600;font-size:11.5px;padding:5px 11px;border-radius:999px;">Exhibition 2026</span>
    </div>
    """

def build_card_html(p, vid, voice_tag, photo_img, survey_data=None):
    logo = _get_logo(36)
    if photo_img is not None:
        t = photo_img.copy()
        t.thumbnail((220, 240))
        buf = io.BytesIO()
        t.convert("RGB").save(buf, format="JPEG", quality=88)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        photo_html = f'<img src="data:image/jpeg;base64,{b64}" style="width:124px;height:146px;object-fit:cover;border-radius:12px;border:1px solid #d4d4d8;">'
    else:
        photo_html = '<div style="width:124px;height:146px;border-radius:12px;background:#18181b;color:#d4af37;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:8px;border:1px solid #d4af37;"><div style="font-size:26px;">🎙️</div><div style="font-size:11px;font-weight:700;margin-top:6px;">VOICE-ONLY BLIND SCAN</div></div>'

    twin_name = getattr(p, "icon_twin", "Dr. APJ Abdul Kalam — Visionary Builder")
    cal_html = ""
    if survey_data:
        real_role = survey_data.get("role", "Verified Visitor")
        real_mood = survey_data.get("real_mood", "Calibrated")
        sleep_h = survey_data.get("sleep_hours", "7 hrs")
        cal_html = (
            f'<div style="margin-top:10px;padding:10px 14px;background:#f0fdf4;border:1px solid #bbf7d0;border-radius:12px;display:flex;justify-content:space-between;align-items:center;gap:12px;">'
            f'<div><div style="font-size:10.5px;font-weight:800;color:#15803d;text-transform:uppercase;">Before vs. After Human Calibration</div>'
            f'<div style="font-size:12px;color:#14532d;margin-top:2px;"><b>Raw AI Guess:</b> {p.age_range} ({p.initial_vibe}) &nbsp;&rarr;&nbsp; <b>Calibrated Truth:</b> {real_role} &bull; {real_mood} ({sleep_h})</div></div>'
            f'<span style="background:#16a34a;color:#fff;font-size:10.5px;font-weight:700;padding:4px 9px;border-radius:999px;white-space:nowrap;">Calibrated</span></div>'
        )

    return f"""
    <div class="sva-card">
        <div class="sva-card-top">
            <div style="display:flex;align-items:center;gap:11px;">
                {logo}
                <div>
                    <div style="font-weight:700;font-size:13.5px;letter-spacing:-0.01em;">Shri Vaishnav Academy, Indore</div>
                    <div style="font-size:11px;color:#a1a1aa;">Visitor Biometric &amp; Behavioral Dossier</div>
                </div>
            </div>
            <div style="font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12px;font-weight:600;color:#d4af37;background:#27272a;padding:4px 10px;border-radius:8px;">{vid}</div>
        </div>
        <div style="padding:18px;display:flex;gap:18px;align-items:center;background:#ffffff;">
            {photo_html}
            <div style="flex:1;">
                <div style="font-size:11px;font-weight:600;color:#71717a;text-transform:uppercase;letter-spacing:0.06em;">Observed Persona</div>
                <div style="font-size:22px;font-weight:800;color:#18181b;letter-spacing:-0.02em;margin:2px 0 4px 0;">{p.initial_vibe}</div>
                <div style="display:inline-block;background:#fefce8;color:#854d0e;border:1px solid #fde047;font-size:11.5px;font-weight:700;padding:3px 10px;border-radius:999px;margin-bottom:8px;">&#9733; Energy Twin: {twin_name}</div>
                <div style="font-size:12.5px;color:#52525b;margin-bottom:10px;">Est. Age: <b style="color:#18181b;">{p.age_range}</b> &nbsp;&bull;&nbsp; Voice: <b style="color:#18181b;">{voice_tag}</b></div>
                <div style="display:flex;gap:10px;margin-bottom:10px;">
                    <div class="sva-stat-box" style="flex:1;background:#f8fafc;padding:8px 10px;border-radius:10px;text-align:center;">
                        <div style="font-size:10.5px;font-weight:600;color:#64748b;">Study Focus</div>
                        <div style="font-size:17px;font-weight:800;color:#0f172a;">{p.study_stat}%</div>
                    </div>
                    <div class="sva-stat-box" style="flex:1;background:#f8fafc;padding:8px 10px;border-radius:10px;text-align:center;">
                        <div style="font-size:10.5px;font-weight:600;color:#64748b;">Discipline</div>
                        <div style="font-size:17px;font-weight:800;color:#0f172a;">{p.discipline_stat}%</div>
                    </div>
                    <div class="sva-stat-box" style="flex:1;background:#f8fafc;padding:8px 10px;border-radius:10px;text-align:center;">
                        <div style="font-size:10.5px;font-weight:600;color:#64748b;">Vitality</div>
                        <div style="font-size:17px;font-weight:800;color:#15803d;">{p.health_score}%</div>
                    </div>
                </div>
                <div style="font-size:12.5px;color:#27272a;background:#fafafa;padding:9px 12px;border-radius:10px;border:1px solid #e4e4e7;">
                    <b style="color:#18181b;">Note:</b> {p.health_tip}
                </div>
            </div>
        </div>
        <div style="background:#fafafa;border-top:1px solid #f4f4f5;padding:9px 18px;font-size:11.5px;color:#71717a;display:flex;justify-content:space-between;">
            <span><b>Telemetry:</b> {p.facial_notes}</span>
            <span>Shubham Joshi</span>
        </div>
    </div>
    {cal_html}
    """
