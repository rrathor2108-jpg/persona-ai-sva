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
    st.markdown(
        f'<div style="display:flex;align-items:center;justify-content:space-between;background:#111827;color:#fff;padding:12px 16px;border-radius:10px;margin-bottom:12px;">'
        f'<div style="display:flex;align-items:center;gap:12px;">{logo_html}<div>'
        f'<div style="font-weight:900;font-size:15px;">🔴 LIVE FEED OF EXHIBITION</div>'
        f'<div style="font-size:11px;color:#d1d5db;font-family:monospace;">SHRI VAISHNAV ACADEMY, INDORE &bull; BOOTH CAM</div>'
        f'</div></div><span style="background:#dc2626;color:#fff;font-size:11px;font-weight:800;padding:4px 8px;border-radius:4px;">LIVE</span></div>',
        unsafe_allow_html=True,
    )

    c_live, c_snap = st.columns(2, gap="medium")
    with c_live:
        st.markdown("**🎥 Latest Live Stream**")
        if state["live_stream_b64"]:
            st.image(
                f"data:image/jpeg;base64,{state['live_stream_b64']}",
                use_container_width=True,
                caption=f"Live Stream ({state['stream_time']})",
            )
        else:
            st.info("Waiting for live webcam stream...")
    with c_snap:
        st.markdown("**📸 Latest Captured Scan**")
        if state["latest_capture_b64"]:
            st.image(
                f"data:image/jpeg;base64,{state['latest_capture_b64']}",
                use_container_width=True,
                caption=f"Latest Capture ({state['capture_time']})",
            )
        else:
            st.info("No visitor captured yet!")

    if st.button("Refresh Live Feed", use_container_width=True):
        st.rerun()
    components.html(
        '<script>setTimeout(()=>window.parent.document.querySelectorAll("button").forEach(b=>{if(b.innerText.includes("Refresh Live Feed"))b.click();}),3500);</script>',
        height=0,
        width=0,
    )

def render_admin_booth_cam(booth):
    img_buffer = st.camera_input("Align face & press SPACEBAR to capture")
    if img_buffer:
        set_latest_capture(Image.open(img_buffer))

    if booth["broadcast_live"]:
        st.caption("🔴 Broadcasting live feed every 4s (uses a separate stream so capture camera doesn't freeze)...")
        stream_in = st.text_input("live_stream_pipe", label_visibility="collapsed")
        if stream_in.startswith("data:image/jpeg;base64,"):
            booth["live_stream_b64"] = stream_in.split(",", 1).pop()
            booth["stream_time"] = time.strftime("%I:%M:%S %p")

        components.html(
            '''
            <div style="display:flex;align-items:center;gap:10px;background:#0f172a;color:#fff;padding:8px 12px;border-radius:8px;font-family:sans-serif;font-size:12px;">
                <video id="boothStreamVid" autoplay playsinline muted style="width:96px;height:72px;border-radius:6px;object-fit:cover;background:#000;"></video>
                <div>
                    <div style="font-weight:700;">Booth Broadcast Stream</div>
                    <div id="boothStreamStatus" style="color:#94a3b8;">Starting camera...</div>
                </div>
            </div>
            <script>
            (async () => {
                const d = window.parent.document;
                const vid = document.getElementById("boothStreamVid");
                const status = document.getElementById("boothStreamStatus");
                const inp = d.querySelector('input[aria-label="live_stream_pipe"]');
                if (inp) inp.style.cssText = "opacity:0;height:1px;position:fixed;left:-9999px;";

                try {
                    const stream = await navigator.mediaDevices.getUserMedia({ video: { width: 320, height: 240 }, audio: false });
                    vid.srcObject = stream;
                    status.innerText = "Streaming live (every 4s)";
                } catch (err) {
                    status.innerText = "Camera busy/blocked — capture still works";
                    return;
                }

                if (d.boothStreamInterval) clearInterval(d.boothStreamInterval);
                d.boothStreamInterval = setInterval(() => {
                    const curInp = d.querySelector('input[aria-label="live_stream_pipe"]');
                    if (!curInp || !vid || vid.readyState < 2) return;
                    const c = document.createElement("canvas");
                    c.width = 320;
                    c.height = 240;
                    c.getContext("2d").drawImage(vid, 0, 0, 320, 240);
                    const url = c.toDataURL("image/jpeg", 0.55);
                    const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, "value").set;
                    setter.call(curInp, url);
                    curInp.dispatchEvent(new Event("input", { bubbles: true }));
                    curInp.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }));
                }, 4000);
            })();
            </script>
            ''',
            height=92,
        )
    return img_buffer

def render_voice_widget():
    st.markdown("**Optional Voice Check (2 sec)**")
    audio_buffer = st.audio_input("Say 'Hello!'")
    components.html(
        '<button id="recBtn" type="button" style="width:100%;padding:10px;background:#111827;color:#fff;font-weight:700;border:none;border-radius:8px;cursor:pointer;font-family:sans-serif;">🎙️ Record / Stop Voice (or Press R)</button>'
        '<script>const d=window.parent.document;if(!d.sb){d.sb=1;d.addEventListener("keydown",e=>{if(e.code==="Space"&&!["INPUT","TEXTAREA"].includes(d.activeElement.tagName)){const b=d.querySelector(\'[data-testid="stCameraInput"] button\');if(b&&!b.disabled){e.preventDefault();b.click();}}});}'
        'function t(){const b=d.querySelector(\'[data-testid="stAudioInput"]\');if(!b)return;const bs=Array.from(b.querySelectorAll("button")).filter(x=>!x.disabled);if(!bs.length)return;const g=bs.find(x=>/record|stop|start/i.test(x.getAttribute("aria-label")||x.innerText))||bs[bs.length-1];g.click();}'
        'document.getElementById("recBtn").onclick=t;if(!d.rK){d.rK=1;d.addEventListener("keydown",e=>{if(e.code==="KeyR"&&!["INPUT","TEXTAREA"].includes(d.activeElement.tagName)){e.preventDefault();t();}});}</script>',
        height=46,
        width=0,
    )
    st.info("Press **Spacebar** for photo & **R** anytime to start/stop or re-record voice.")
    return audio_buffer
