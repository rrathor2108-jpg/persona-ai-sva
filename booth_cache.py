import base64
import io
import time
import numpy as np
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
from styles import _get_logo

@st.cache_resource
def get_confirmed_cache():
    return []

@st.cache_resource
def get_booth_state():
    return {
        "maintenance": False, "broadcast_live": False,
        "live_stream_b64": "", "stream_time": "",
        "latest_capture_b64": "", "capture_time": ""
    }

def compute_img_fingerprint(pil_img):
    if pil_img is None:
        return None
    arr = np.asarray(pil_img.convert("L").resize((16, 16)), dtype=np.float32)
    return (arr > float(np.mean(arr))).flatten()

def lock_spot_on_profile(pil_img, profile, vid):
    fp = compute_img_fingerprint(pil_img)
    st.session_state["locked_spot_on"] = (profile, vid)
    if fp is None:
        return
    cache = get_confirmed_cache()
    for i, item in enumerate(cache):
        if item.get("vid") == vid:
            cache[i] = {"fp": fp, "profile": profile, "vid": vid}
            return
    cache.insert(0, {"fp": fp, "profile": profile, "vid": vid})

def find_spot_on_match(pil_img):
    if "locked_spot_on" in st.session_state:
        return st.session_state["locked_spot_on"]
    fp = compute_img_fingerprint(pil_img)
    if fp is None:
        return None
    for item in get_confirmed_cache():
        if int(np.sum(fp != item["fp"])) <= 42:
            return (item["profile"], item["vid"])
    return None

def set_latest_capture(pil_img):
    if pil_img is None:
        return
    t = pil_img.copy()
    t.thumbnail((640, 480))
    buf = io.BytesIO()
    t.convert("RGB").save(buf, format="JPEG", quality=82)
    state = get_booth_state()
    state["latest_capture_b64"] = base64.b64encode(buf.getvalue()).decode("utf-8")
    state["capture_time"] = time.strftime("%I:%M:%S %p")

def get_live_booth_pil():
    state = get_booth_state()
    b64 = state.get("latest_capture_b64") or state.get("live_stream_b64", "")
    return Image.open(io.BytesIO(base64.b64decode(b64))) if b64 else None

def render_live_exhibition_feed():
    state = get_booth_state()
    logo_html = _get_logo(46)
    st.markdown(f'<div style="display:flex;align-items:center;justify-content:space-between;background:#111827;color:#fff;padding:12px 16px;border-radius:10px;margin-bottom:12px;"><div style="display:flex;align-items:center;gap:12px;">{logo_html}<div><div style="font-weight:900;font-size:15px;">🔴 LIVE FEED OF EXHIBITION</div><div style="font-size:11px;color:#d1d5db;font-family:monospace;">SHRI VAISHNAV ACADEMY, INDORE &bull; BOOTH CAM</div></div></div><span style="background:#dc2626;color:#fff;font-size:11px;font-weight:800;padding:4px 8px;border-radius:4px;">LIVE</span></div>', unsafe_allow_html=True)

    c_live, c_snap = st.columns(2, gap="medium")
    with c_live:
        st.markdown("**🎥 Latest Live Stream**")
        if state["live_stream_b64"]:
            st.image(f"data:image/jpeg;base64,{state['live_stream_b64']}", use_container_width=True, caption=f"Live Stream ({state['stream_time']})")
        else:
            st.info("Waiting for live webcam stream...")
    with c_snap:
        st.markdown("**📸 Latest Captured Scan**")
        if state["latest_capture_b64"]:
            st.image(f"data:image/jpeg;base64,{state['latest_capture_b64']}", use_container_width=True, caption=f"Latest Capture ({state['capture_time']})")
        else:
            st.info("No visitor captured yet!")

    if st.button("Refresh Live Feed", use_container_width=True):
        st.rerun()
    components.html('<script>setTimeout(()=>window.parent.document.querySelectorAll("button").forEach(b=>{if(b.innerText.includes("Refresh Live Feed"))b.click();}),2500);</script>', height=0, width=0)
