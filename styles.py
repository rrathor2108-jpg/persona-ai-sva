import base64
import io
import os

def _get_logo_b64():
    for fn in ["school_logo.png", "school_logo.jpg", "school_logo.jpeg"]:
        if os.path.exists(fn):
            with open(fn, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
    return ""

def _get_logo(size=54):
    b64 = _get_logo_b64()
    if b64:
        return f'<img src="data:image/png;base64,{b64}" style="width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;border:2px solid #eab308;background:#fff;">'
    return f'<div style="width:{size}px;height:{size}px;border-radius:50%;background:#111827;color:#eab308;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:16px;border:2px solid #eab308;">SVA</div>'

def get_sliding_bg_html():
    b64 = _get_logo_b64()
    if b64:
        svg = (
            f'<svg xmlns="http://w3.org" width="180" height="180" viewBox="0 0 180 180">'
            f'<g transform="rotate(-25 90 90)" opacity="0.065">'
            f'<image href="data:image/png;base64,{b64}" x="52" y="34" width="76" height="76"/>'
            f'<text x="90" y="132" font-family="sans-serif" font-size="11" font-weight="900" fill="#111827" text-anchor="middle" letter-spacing="1.5">SHRI VAISHNAV ACADEMY</text>'
            f'</g></svg>'
        )
    else:
        svg = (
            '<svg xmlns="http://w3.org" width="180" height="180" viewBox="0 0 180 180">'
            '<g transform="rotate(-25 90 90)" opacity="0.065">'
            '<text x="90" y="88" font-family="sans-serif" font-size="22" font-weight="900" fill="#111827" text-anchor="middle">SVA</text>'
            '<text x="90" y="112" font-family="sans-serif" font-size="10" font-weight="800" fill="#111827" text-anchor="middle" letter-spacing="1.5">PERSONA AI</text>'
            '</g></svg>'
        )
    encoded_svg = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    return f"""
    <style>
    @keyframes svaDiagonalSlide {{
        0% {{ background-position: 0px 0px; }}
        100% {{ background-position: 360px 360px; }}
    }}
    [data-testid="stAppViewContainer"] {{
        background-color: #f8fafc;
        background-image: url("data:image/svg+xml;base64,{encoded_svg}");
        background-repeat: repeat;
        background-size: 180px 180px;
        animation: svaDiagonalSlide 18s linear infinite;
    }}
    [data-testid="stHeader"] {{
        background: transparent !important;
    }}
    </style>
    """

CSS_STYLES = """
<style>
    .block-container { padding-top: 1.4rem !important; max-width: 1220px; }
    .sva-banner {
        background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
        border-bottom: 4px solid #eab308;
        border-radius: 12px;
        padding: 14px 20px;
        color: #ffffff;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 14px;
        box-shadow: 0 6px 18px rgba(15, 23, 42, 0.14);
    }
    .sva-card {
        background: #ffffff;
        border: 2px solid #111827;
        border-radius: 14px;
        overflow: hidden;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.10);
        font-family: 'Segoe UI', sans-serif;
    }
    .sva-card-top {
        background: #111827;
        border-bottom: 3px solid #eab308;
        color: #ffffff;
        padding: 12px 16px;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }
</style>
"""

def get_front_banner_html():
    logo = _get_logo(52)
    return f"""
    <div class="sva-banner">
        <div style="display:flex;align-items:center;gap:14px;">
            {logo}
            <div>
                <div style="font-size:19px;font-weight:900;letter-spacing:0.6px;">PERSONA AI &bull; MULTIMODAL DIGITAL TWIN</div>
                <div style="font-size:12px;color:#facc15;font-weight:700;">SHRI VAISHNAV ACADEMY, INDORE &bull; CREATED BY SHUBHAM JOSHI</div>
            </div>
        </div>
        <span style="background:#eab308;color:#111827;font-weight:900;font-size:11px;padding:5px 10px;border-radius:6px;">EXHIBITION 2026</span>
    </div>
    """

def build_card_html(p, vid, voice_tag, photo_img):
    logo = _get_logo(38)
    photo_html = ""
    if photo_img is not None:
        t = photo_img.copy()
        t.thumbnail((220, 240))
        buf = io.BytesIO()
        t.convert("RGB").save(buf, format="JPEG", quality=85)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        photo_html = f'<img src="data:image/jpeg;base64,{b64}" style="width:125px;height:145px;object-fit:cover;border-radius:10px;border:2px solid #111827;">'

    return f"""
    <div class="sva-card">
        <div class="sva-card-top">
            <div style="display:flex;align-items:center;gap:10px;">
                {logo}
                <div>
                    <div style="font-weight:900;font-size:13px;">SHRI VAISHNAV ACADEMY, INDORE</div>
                    <div style="font-size:10px;color:#facc15;font-family:monospace;">OFFICIAL BIOMETRIC AI DOSSIER</div>
                </div>
            </div>
            <div style="font-family:monospace;font-size:12px;font-weight:800;background:#1f2937;padding:4px 8px;border-radius:6px;">{vid}</div>
        </div>
        <div style="padding:16px;display:flex;gap:16px;align-items:center;background:#ffffff;">
            {photo_html}
            <div style="flex:1;">
                <div style="font-size:11px;font-weight:800;color:#b45309;letter-spacing:0.8px;">DETECTED PERSONA VIBE</div>
                <div style="font-size:21px;font-weight:900;color:#111827;margin-bottom:6px;">{p.initial_vibe.upper()}</div>
                <div style="font-size:12px;color:#374151;margin-bottom:10px;"><b>Est. Age:</b> {p.age_range} &nbsp;|&nbsp; <b>Voice:</b> {voice_tag}</div>
                <div style="display:flex;gap:8px;margin-bottom:10px;">
                    <div style="flex:1;background:#eff6ff;padding:6px 8px;border-radius:8px;text-align:center;">
                        <div style="font-size:10px;font-weight:800;color:#1d4ed8;">STUDY</div>
                        <div style="font-size:16px;font-weight:900;color:#1e3a8a;">{p.study_stat}%</div>
                    </div>
                    <div style="flex:1;background:#fefce8;padding:6px 8px;border-radius:8px;text-align:center;">
                        <div style="font-size:10px;font-weight:800;color:#a16207;">DISCIPLINE</div>
                        <div style="font-size:16px;font-weight:900;color:#713f12;">{p.discipline_stat}%</div>
                    </div>
                    <div style="flex:1;background:#f0fdf4;padding:6px 8px;border-radius:8px;text-align:center;">
                        <div style="font-size:10px;font-weight:800;color:#15803d;">VITALITY</div>
                        <div style="font-size:16px;font-weight:900;color:#14532d;">{p.health_score}%</div>
                    </div>
                </div>
                <div style="font-size:12px;color:#111827;background:#f8fafc;padding:8px 10px;border-radius:8px;border-left:3px solid #eab308;">
                    <b>AI Tip:</b> {p.health_tip}
                </div>
            </div>
        </div>
        <div style="background:#f1f5f9;padding:8px 16px;font-size:11px;color:#475569;display:flex;justify-content:space-between;">
            <span><b>VISUAL:</b> {p.facial_notes}</span>
            <span><b>By Shubham Joshi</b></span>
        </div>
    </div>
    """
