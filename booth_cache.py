import base64
import io
import json
import os
import pickle
import tempfile
import time
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image, ImageOps
from styles import _get_logo

STATE_FILE = os.path.join(tempfile.gettempdir(), "sva_booth_state.json")
CACHE_FILE = os.path.join(tempfile.gettempdir(), "sva_spot_on_cache.pkl")

@st.cache_resource
def get_confirmed_cache():
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "rb") as f:
                return pickle.load(f)
        except Exception:
            pass
    return []

def _save_confirmed_cache(cache):
    try:
        with open(CACHE_FILE, "wb") as f:
            pickle.dump(cache, f)
    except Exception:
        pass

@st.cache_resource
def get_booth_state():
    return {"maintenance": False, "broadcast_live": False, "live_stream_b64": "", "stream_time": "", "latest_capture_b64": "", "capture_time": ""}

def sync_booth_state(save=False):
    state = get_booth_state()
    if save:
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(state, f)
        except Exception:
            pass
    elif os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                state.update(json.load(f))
        except Exception:
            pass
    return state

def compute_img_fingerprint(pil_img):
    if pil_img is None:
        return None
    img = ImageOps.exif_transpose(pil_img.convert("RGB"))
    w, h = img.size
    face_box = img.crop((int(w * 0.2), int(h * 0.12), int(w * 0.8), int(h * 0.88)))
    gray = np.asarray(face_box.convert("L").resize((16, 16)), dtype=np.float32)
    bits = (gray > float(np.median(gray))).astype(np.float32).flatten()
    rgb = np.asarray(face_box.resize((16, 16)), dtype=np.float32) / 255.0
    color_sig = np.concatenate([np.mean(rgb, axis=(0, 1)), np.std(rgb, axis=(0, 1))])
    return {"bits": bits, "color": color_sig}

def lock_spot_on_profile(pil_img, profile, vid):
    fp = compute_img_fingerprint(pil_img)
    if fp is None:
        return
    cache = get_confirmed_cache()
    for i, item in enumerate(cache):
        if item.get("vid") == vid:
            cache[i] = {"fp": fp, "profile": profile, "vid": vid}
            _save_confirmed_cache(cache)
            return
    cache.insert(0, {"fp": fp, "profile": profile, "vid": vid})
    _save_confirmed_cache(cache)

def find_spot_on_match(pil_img):
    fp = compute_img_fingerprint(pil_img)
    if fp is None:
        return None
    best_match = None
    best_score = 999.0
    for item in get_confirmed_cache():
        stored = item.get("fp")
        if not isinstance(stored, dict):
            continue
        bit_dist = float(np.sum(fp["bits"] != stored["bits"]))
        col_dist = float(np.linalg.norm(fp["color"] - stored["color"])) * 100.0
        total_score = bit_dist + col_dist
        if bit_dist <= 82 and col_dist <= 22.0 and total_score < best_score:
            best_score = total_score
            best_match = (item["profile"], item["vid"])
    return best_match

def set_latest_capture(pil_img, is_official_scan=False):
    if pil_img is None:
        return
    t = pil_img.copy()
    t.thumbnail((640, 480))
    buf = io.BytesIO()
    t.convert("RGB").save(buf, format="JPEG", quality=82)
    b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
    now = time.strftime("%I:%M:%S %p")
    state = sync_booth_state(save=False)
    state["live_stream_b64"] = b64
    state["stream_time"] = now
    if is_official_scan or not state["latest_capture_b64"]:
        state["latest_capture_b64"] = b64
        state["capture_time"] = now
    sync_booth_state(save=True)

def get_live_booth_pil():
    state = sync_booth_state(save=False)
    b64 = state.get("latest_capture_b64") or state.get("live_stream_b64", "")
    return Image.open(io.BytesIO(base64.b64decode(b64))) if b64 else None

@st.fragment(run_every=1)
def _live_feed_images():
    state = sync_booth_state(save=False)
    c_live, c_snap = st.columns(2, gap="medium")
    with c_live:
        st.markdown("**🎥 Latest Booth Feed**")
        if state["live_stream_b64"]:
            st.image(f"data:image/jpeg;base64,{state['live_stream_b64']}", use_container_width=True, caption=f"Updated {state['stream_time']}")
        else:
            st.info("Waiting for Shubham's booth camera to snap a photo...")
    with c_snap:
        st.markdown("**📸 Latest Captured Scan**")
        if state["latest_capture_b64"]:
            st.image(f"data:image/jpeg;base64,{state['latest_capture_b64']}", use_container_width=True, caption=f"Captured {state['capture_time']}")
        else:
            st.info("No visitor scanned yet!")

def render_live_exhibition_feed():
    logo_html = _get_logo(46)
    st.markdown(f'<div style="display:flex;align-items:center;justify-content:space-between;background:#111827;color:#fff;padding:12px 16px;border-radius:10px;margin-bottom:12px;"><div style="display:flex;align-items:center;gap:12px;">{logo_html}<div><div style="font-weight:900;font-size:15px;">🔴 LIVE FEED OF EXHIBITION</div><div style="font-size:11px;color:#d1d5db;font-family:monospace;">SHRI VAISHNAV ACADEMY, INDORE &bull; BOOTH CAM</div></div></div><span style="background:#dc2626;color:#fff;font-size:11px;font-weight:800;padding:4px 8px;border-radius:4px;">LIVE</span></div>', unsafe_allow_html=True)
    _live_feed_images()

def render_admin_booth_cam(booth):
    img_buffer = st.camera_input("Press SPACEBAR (or button below) to lock visitor photo for scan")
    if img_buffer:
        img_buffer.seek(0)
        set_latest_capture(Image.open(img_buffer).copy(), is_official_scan=False)
        img_buffer.seek(0)
    if not booth["broadcast_live"]:
        components.html('<script>const d=window.parent.document;if(d.autoPulse){clearInterval(d.autoPulse);d.autoPulse=null;}d.keepCapturedPhoto=false;</script>', height=0, width=0)
        return img_buffer
    components.html('''<div style="display:flex;gap:8px;margin-bottom:8px;"><button id="lockSnapBtn" type="button" style="flex:1;padding:9px;background:#dc2626;color:#fff;font-weight:800;border:none;border-radius:8px;cursor:pointer;font-family:sans-serif;">📸 Lock Visitor Photo (Spacebar)</button><button id="resumeLiveBtn" type="button" style="flex:1;padding:9px;background:#111827;color:#fff;font-weight:700;border:none;border-radius:8px;cursor:pointer;font-family:sans-serif;">🎥 Resume 1s Live Stream</button></div><script>const d=window.parent.document;function lockForScan(){d.keepCapturedPhoto=true;const b=d.querySelector('[data-testid="stCameraInput"]');if(!b)return;const t=Array.from(b.querySelectorAll('button')).find(x=>!x.disabled&&/take photo/i.test(x.innerText));if(t){t.click();t.blur();}}function resumeStream(){d.keepCapturedPhoto=false;const b=d.querySelector('[data-testid="stCameraInput"]');if(!b)return;const c=Array.from(b.querySelectorAll('button')).find(x=>!x.disabled&&/clear photo/i.test(x.innerText));if(c){c.click();c.blur();}}document.getElementById("lockSnapBtn").onclick=lockForScan;document.getElementById("resumeLiveBtn").onclick=resumeStream;if(d.autoPulse)clearInterval(d.autoPulse);d.autoPulse=setInterval(()=>{if(d.keepCapturedPhoto)return;const b=d.querySelector('[data-testid="stCameraInput"]');if(!b)return;const bs=Array.from(b.querySelectorAll('button')).filter(x=>!x.disabled);const t=bs.find(x=>/take photo/i.test(x.innerText));const c=bs.find(x=>/clear photo/i.test(x.innerText));if(t)t.click();else if(c)c.click();},1000);</script>''', height=48)
    return img_buffer

def render_voice_widget():
    st.markdown("**Optional Voice Check (2 sec)**")
    audio_buffer = st.audio_input("Say 'Hello!'")
    components.html('''<button id="recBtn" type="button" style="width:100%;padding:10px;background:#111827;color:#fff;font-weight:700;border:none;border-radius:8px;cursor:pointer;font-family:sans-serif;">🎙️ Record / Stop Voice (or Press R)</button><script>const d=window.parent.document;function clickCam(){d.keepCapturedPhoto=true;const b=d.querySelector('[data-testid="stCameraInput"]');if(!b)return;const t=Array.from(b.querySelectorAll("button")).find(x=>!x.disabled);if(t){t.click();t.blur();}}function clickMic(){const b=d.querySelector('[data-testid="stAudioInput"]');if(!b)return;const bs=Array.from(b.querySelectorAll("button")).filter(x=>!x.disabled);if(!bs.length)return;const g=bs.find(x=>/record|stop|start/i.test(x.getAttribute("aria-label")||x.innerText))||bs[bs.length-1];g.click();g.blur();}function clickAnalyze(){const b=Array.from(d.querySelectorAll("button")).find(x=>!x.disabled&&/analyze & generate pass/i.test(x.innerText));if(b){b.click();b.blur();}}function clickNext(){const b=Array.from(d.querySelectorAll("button")).find(x=>!x.disabled&&/reset for next visitor/i.test(x.innerText));if(b){b.click();b.blur();}}document.getElementById("recBtn").onclick=()=>{clickMic();document.getElementById("recBtn").blur();};if(d.svaKeyHandler)d.removeEventListener("keydown",d.svaKeyHandler,true);d.svaKeyHandler=function(e){const tag=(d.activeElement&&d.activeElement.tagName)||"";if(["INPUT","TEXTAREA","SELECT"].includes(tag))return;if(e.code==="Space"){e.preventDefault();e.stopPropagation();clickCam();}else if(e.code==="KeyR"){e.preventDefault();e.stopPropagation();clickMic();}else if(e.code==="Enter"||e.code==="NumpadEnter"){e.preventDefault();e.stopPropagation();clickAnalyze();}else if(e.code==="KeyN"){e.preventDefault();e.stopPropagation();clickNext();}};d.addEventListener("keydown",d.svaKeyHandler,true);</script>''', height=46)
    st.info("Shortcuts: **Space** = Photo | **R** = Voice | **Enter** = Analyze | **N** = Next Visitor")
    return audio_buffer

@st.fragment(run_every=3)
def watch_public_status(expected_maint, expected_bcast):
    state = sync_booth_state(save=False)
    if state["maintenance"] != expected_maint or state["broadcast_live"] != expected_bcast:
        st.rerun()
