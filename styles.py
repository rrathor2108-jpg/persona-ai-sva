import base64
import io
import os
from PIL import Image, ImageDraw

def _get_logo_b64():
    for fn in os.listdir("."):
        if "logo" in fn.lower() and fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            with open(fn, "rb") as f:
                return base64.b64encode(f.read()).decode("utf-8")
    return ""

def _get_spaced_tile_b64():
    for fn in os.listdir("."):
        if "logo" in fn.lower() and fn.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
            img = Image.open(fn).convert("RGBA").resize((186, 186))
            mask = Image.new("L", (186, 186), 0)
            ImageDraw.Draw(mask).ellipse((2, 2, 184, 184), fill=255)
            circle_logo = Image.new("RGBA", (186, 186), (0, 0, 0, 0))
            circle_logo.paste(img, (0, 0), mask)
            tile = Image.new("RGBA", (210, 210), (0, 0, 0, 0))
            tile.paste(circle_logo, (12, 12), circle_logo)
            buf = io.BytesIO()
            tile.save(buf, format="PNG")
            return base64.b64encode(buf.getvalue()).decode("utf-8")
    return ""

def _get_logo(size=48):
    b64 = _get_logo_b64()
    if b64:
        return f'<img src="data:image/png;base64,{b64}" style="width:{size}px;height:{size}px;border-radius:50%;object-fit:cover;border:1.5px solid #cbd5e1;background:#fff;padding:2px;">'
    return f'<div style="width:{size}px;height:{size}px;border-radius:50%;background:#0f172a;color:#f8fafc;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:14px;">SVA</div>'

def get_sliding_bg_html():
    b64 = _get_spaced_tile_b64()
    if not b64:
        return ""
    return f'<style>.stApp::before{{content:"";position:fixed;inset:0;pointer-events:none;opacity:0.055;background-image:url("data:image/png;base64,{b64}");background-repeat:repeat;background-size:210px 210px;animation:svaDrift 21s linear infinite;}}</style>'

CSS_STYLES = """<style>
.block-container{padding-top:1.3rem!important;max-width:1180px;font-family:"Inter",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;}
@keyframes svaDrift{0%{background-position:0 0;}100%{background-position:420px 420px;}}
@keyframes svaCardEnter{0%{opacity:0;transform:translateY(14px) scale(0.99);}100%{opacity:1;transform:translateY(0) scale(1);}}
@keyframes svaBarFill{0%{transform:scaleX(0);}100%{transform:scaleX(1);}}
.sva-banner{background:var(--secondary-background-color);border:1px solid rgba(148,163,184,0.28);border-radius:14px;padding:13px 18px;display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;box-shadow:0 2px 10px rgba(0,0,0,0.04);}
.sva-banner-title{font-size:17px;font-weight:700;letter-spacing:-0.02em;color:var(--text-color);}
.sva-banner-sub{font-size:12px;font-weight:500;opacity:0.72;margin-top:2px;}
.sva-pass{background:#fff;color:#0f172a;border:1px solid #e2e8f0;border-radius:18px;overflow:hidden;box-shadow:0 18px 38px -12px rgba(15,23,42,0.14),0 4px 12px rgba(15,23,42,0.05);animation:svaCardEnter 0.5s cubic-bezier(0.16,1,0.3,1) forwards;}
.sva-pass-head{background:#0f172a;color:#f8fafc;padding:14px 20px;display:flex;align-items:center;justify-content:space-between;}
.sva-bar-track{width:100%;height:6px;background:#e2e8f0;border-radius:999px;overflow:hidden;margin-top:6px;}
.sva-bar-fill{height:100%;border-radius:999px;transform-origin:left;animation:svaBarFill 0.85s cubic-bezier(0.22,1,0.36,1) 0.15s both;}
[data-testid="stStatusWidget"]{border-radius:14px!important;border:1px solid #e2e8f0!important;}
</style>"""

def get_front_banner_html():
    logo = _get_logo(46)
    return f'<div class="sva-banner"><div style="display:flex;align-items:center;gap:13px;">{logo}<div><div class="sva-banner-title">Persona AI &mdash; Multimodal Digital Twin</div><div class="sva-banner-sub">Shri Vaishnav Academy, Indore &bull; Shubham Joshi</div></div></div><span style="font-size:11.5px;font-weight:600;padding:5px 12px;border-radius:999px;border:1px solid rgba(148,163,184,0.35);opacity:0.85;">Exhibition 2026</span></div>'

def build_card_html(p, vid, voice_tag, photo_img, survey_data=None):
    logo = _get_logo(36)
    if photo_img is not None:
        t = photo_img.copy()
        t.thumbnail((240, 260))
        buf = io.BytesIO()
        t.convert("RGB").save(buf, format="JPEG", quality=90)
        b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
        photo_html = f'<img src="data:image/jpeg;base64,{b64}" style="width:128px;height:156px;object-fit:cover;border-radius:12px;border:1px solid #cbd5e1;flex-shrink:0;">'
    else:
        photo_html = '<div style="width:128px;height:156px;border-radius:12px;background:#f1f5f9;color:#0f172a;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:10px;border:1px solid #cbd5e1;flex-shrink:0;"><div style="font-size:12px;font-weight:700;">AUDIO ONLY</div><div style="font-size:11px;color:#64748b;margin-top:4px;">Blind Acoustic Scan</div></div>'

    twin_name = getattr(p, "icon_twin", "Dr. APJ Abdul Kalam — Visionary Builder")
    cal_html = ""
    if survey_data:
        cal_html = f'<div style="margin-top:10px;padding:11px 15px;background:#f8fafc;border:1px solid #cbd5e1;border-left:4px solid #16a34a;border-radius:12px;display:flex;justify-content:space-between;align-items:center;gap:12px;"><div><div style="font-size:10.5px;font-weight:700;color:#15803d;text-transform:uppercase;">Human-Calibrated Comparison</div><div style="font-size:12.5px;color:#1e293b;margin-top:2px;"><b>Initial Guess:</b> {p.age_range} ({p.initial_vibe}) &rarr; <b>Ground Truth:</b> {survey_data.get("role","Visitor")}, {survey_data.get("real_mood","Calibrated")} ({survey_data.get("sleep_hours","7 hrs")})</div></div><span style="background:#dcfce7;color:#166534;font-size:11px;font-weight:700;padding:4px 10px;border-radius:999px;">Verified</span></div>'

    return f'<div class="sva-pass"><div class="sva-pass-head"><div style="display:flex;align-items:center;gap:11px;">{logo}<div><div style="font-weight:700;font-size:13.5px;">Shri Vaishnav Academy, Indore</div><div style="font-size:11px;color:#94a3b8;">Exhibition Visitor Credential &bull; Multimodal Analysis</div></div></div><div style="font-family:monospace;font-size:12px;font-weight:600;color:#f8fafc;background:#1e293b;padding:4px 10px;border-radius:8px;border:1px solid #334155;">{vid}</div></div><div style="padding:20px;display:flex;gap:18px;align-items:stretch;background:#fff;">{photo_html}<div style="flex:1;display:flex;flex-direction:column;justify-content:space-between;"><div><div style="display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:6px;"><div style="font-size:21px;font-weight:800;color:#0f172a;letter-spacing:-0.025em;">{p.initial_vibe}</div><span style="font-size:11px;font-weight:600;color:#475569;background:#f1f5f9;padding:3px 9px;border-radius:999px;">Match: {twin_name}</span></div><div style="font-size:12.5px;color:#64748b;margin:4px 0 12px 0;">Est. Age <b style="color:#0f172a;">{p.age_range}</b> &bull; Vocal Cadence <b style="color:#0f172a;">{voice_tag}</b></div></div><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:12px;"><div style="background:#f8fafc;padding:9px 11px;border-radius:10px;border:1px solid #f1f5f9;"><div style="display:flex;justify-content:space-between;font-size:11px;font-weight:600;color:#475569;"><span>Study</span><b style="color:#0f172a;">{p.study_stat}%</b></div><div class="sva-bar-track"><div class="sva-bar-fill" style="width:{p.study_stat}%;background:#2563eb;"></div></div></div><div style="background:#f8fafc;padding:9px 11px;border-radius:10px;border:1px solid #f1f5f9;"><div style="display:flex;justify-content:space-between;font-size:11px;font-weight:600;color:#475569;"><span>Discipline</span><b style="color:#0f172a;">{p.discipline_stat}%</b></div><div class="sva-bar-track"><div class="sva-bar-fill" style="width:{p.discipline_stat}%;background:#0f172a;"></div></div></div><div style="background:#f8fafc;padding:9px 11px;border-radius:10px;border:1px solid #f1f5f9;"><div style="display:flex;justify-content:space-between;font-size:11px;font-weight:600;color:#475569;"><span>Vitality</span><b style="color:#15803d;">{p.health_score}%</b></div><div class="sva-bar-track"><div class="sva-bar-fill" style="width:{p.health_score}%;background:#16a34a;"></div></div></div></div><div style="font-size:12.5px;color:#334155;background:#f8fafc;padding:9px 12px;border-radius:10px;border:1px solid #e2e8f0;"><b style="color:#0f172a;">Insight:</b> {p.health_tip}</div></div></div><div style="background:#f8fafc;border-top:1px solid #e2e8f0;padding:9px 20px;font-size:11.5px;color:#64748b;display:flex;justify-content:space-between;"><span><b style="color:#475569;">Observed Cues:</b> {p.facial_notes}</span><span>Shubham Joshi</span></div></div>{cal_html}'
