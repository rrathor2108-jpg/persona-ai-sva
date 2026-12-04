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

def _get_logo(size=54):
    b64 = _get_logo_b64()
    if b64:
        return f'<img src="data:image/png;base64,{b64}" style="width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;border:2.5px solid #eab308;background:#ffffff;padding:2px;">'
    return f'<div style="width:{size}px;height:{size}px;border-radius:50%;background:#eab308;color:#0f172a;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:16px;border:2px solid #0f172a;">SVA</div>'

def get_sliding_bg_html():
    b64 = _get_logo_b64()
    tile_img = f"data:image/png;base64,{b64}" if b64 else ""
    return f"""
    <script>
    (function() {{
        const d = window.parent.document;
        if (!d.getElementById("sva-bg-style")) {{
            const st = d.createElement("style");
            st.id = "sva-bg-style";
            st.innerHTML = `
                @keyframes svaDiagMove {{
                    0% {{ transform: translate3d(0, 0, 0); }}
                    100% {{ transform: translate3d(-220px, -220px, 0); }}
                }}
                #sva-sliding-layer {{
                    position: fixed;
                    top: -220px; left: -220px;
                    width: calc(100vw + 440px);
                    height: calc(100vh + 440px);
                    pointer-events: none;
                    z-index: 0;
                    display: grid;
                    grid-template-columns: repeat(auto-fill, 220px);
                    grid-auto-rows: 220px;
                    animation: svaDiagMove 14s linear infinite;
                    opacity: 0.13;
                }}
                .sva-tile {{
                    display: flex;
                    flex-direction: column;
                    align-items: center;
                    justify-content: center;
                    transform: rotate(-25deg);
                    font-family: sans-serif;
                    font-weight: 900;
                    font-size: 11px;
                    letter-spacing: 1px;
                    text-align: center;
                }}
                [data-testid="stAppViewContainer"], .stMain, [data-testid="stMain"] {{
                    background-color: transparent !important;
                }}
                .block-container {{
                    position: relative;
                    z-index: 1;
                }}
            `;
            d.head.appendChild(st);
        }}

        let layer = d.getElementById("sva-sliding-layer");
        if (!layer) {{
            layer = d.createElement("div");
            layer.id = "sva-sliding-layer";
            const imgTag = "{tile_img}" ? '<img src="{tile_img}" style="width:68px;height:68px;border-radius:50%;margin-bottom:6px;">' : '<div style="width:58px;height:58px;border-radius:50%;border:3px solid currentColor;display:flex;align-items:center;justify-content:center;font-size:18px;margin-bottom:6px;">SVA</div>';
            let tiles = "";
            for (let i = 0; i < 90; i++) {{
                tiles += '<div class="sva-tile">' + imgTag + '<div>SHRI VAISHNAV ACADEMY</div><div style="font-size:9px;opacity:0.85;">BY SHUBHAM JOSHI</div></div>';
            }}
            layer.innerHTML = tiles;
            d.body.appendChild(layer);
        }}

        function syncContrast() {{
            const bg = window.parent.getComputedStyle(d.body).backgroundColor || "";
            const m = bg.match(/\\d+/g);
            const isLight = m ? ((parseInt(m[0]) + parseInt(m[1]) + parseInt(m[2])) / 3 > 128) : false;
            layer.style.color = isLight ? "#000000" : "#ffffff";
            const banner = d.querySelector(".sva-banner");
            const bTitle = d.querySelector(".sva-banner-title");
            const bSub = d.querySelector(".sva-banner-sub");
            if (banner && bTitle && bSub) {{
                banner.style.background = isLight ? "#0f172a" : "#ffffff";
                banner.style.borderColor = isLight ? "#eab308" : "#0f172a";
                bTitle.style.color = isLight ? "#ffffff" : "#0f172a";
                bSub.style.color = isLight ? "#facc15" : "#92400e";
            }}
        }}
        syncContrast();
        if (!d.svaContrastTimer) {{
            d.svaContrastTimer = setInterval(syncContrast, 800);
        }}
    }})();
    </script>
    """

CSS_STYLES = """
<style>
    .block-container { padding-top: 1.4rem !important; max-width: 1220px; }
    .sva-banner {
        background: #ffffff;
        color: #0f172a;
        border: 2px solid #0f172a;
        border-bottom: 5px solid #eab308;
        border-radius: 12px;
        padding: 14px 20px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 14px;
        box-shadow: 0 6px 18px rgba(0, 0, 0, 0.22);
        transition: background 0.25s ease, color 0.25s ease;
    }
    .sva-banner-title { font-size: 19px; font-weight: 900; letter-spacing: 0.6px; color: #0f172a; }
    .sva-banner-sub { font-size: 12.5px; font-weight: 800; color: #92400e; margin-top: 2px; }
    .sva-card {
        background: #ffffff;
        border: 2px solid #111827;
        border-radius: 14px;
        overflow: hidden;
        box-shadow: 0 10px 25px rgba(0, 0, 0, 0.22);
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
    logo = _get_logo(54)
    return f"""
    <div class="sva-banner">
        <div style="display:flex;align-items:center;gap:14px;">
            {logo}
            <div>
                <div class="sva-banner-title">PERSONA AI &bull; MULTIMODAL DIGITAL TWIN</div>
                <div class="sva-banner-sub">SHRI VAISHNAV ACADEMY, INDORE &bull; CREATED BY SHUBHAM JOSHI</div>
            </div>
        </div>
        <span style="background:#eab308;color:#0f172a;font-weight:900;font-size:11px;padding:6px 11px;border-radius:6px;">EXHIBITION 2026</span>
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
