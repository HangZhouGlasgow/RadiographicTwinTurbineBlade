# Turbine Radiographic Twin.py
import os
import re
import glob
from PIL import Image
import streamlit as st
from streamlit.components.v1 import html

# =========================
# CONFIG
# =========================
IMG_DIR = r"/Users/hzz2q/Library/CloudStorage/OneDrive-UniversityofGlasgow/Work File/Radiography/Processed Images/Enhanced/Resized_2500x1500_BlackBG"
PATTERN = "* Degree_enhanced.png"  # "0 Degree_enhanced.png", ..., "350 Degree_enhanced.png"
DISPLAY_WIDTH = 900   # smaller image width for page fit
STEP_DEG = 10
MIN_DEG, MAX_DEG = 0, 350

st.set_page_config(page_title="Turbine Radiographic Twin", page_icon="🌀", layout="wide")

# =========================
# HELPERS
# =========================
def extract_deg(name: str) -> int:
    m = re.search(r"(\d+)\s*Degree", name)
    return int(m.group(1)) if m else -1

@st.cache_data(show_spinner=False)
def index_paths(img_dir: str, pattern: str):
    paths = glob.glob(os.path.join(img_dir, pattern))
    paths = sorted(paths, key=lambda p: extract_deg(os.path.basename(p)))
    index = {extract_deg(os.path.basename(p)): p for p in paths if extract_deg(os.path.basename(p)) >= 0}
    return index

@st.cache_data(show_spinner=False)
def load_thumb(path: str, width: int):
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if w > width:
        new_h = int(h * (width / float(w)))
        img = img.resize((width, new_h), Image.LANCZOS)
    return img

def wrap_angle(a: int) -> int:
    # wrap in [0, 350] stepping by 10
    if a < MIN_DEG: return MAX_DEG
    if a > MAX_DEG: return MIN_DEG
    return a

def set_query_angle(a: int):
    # keep URL in sync (works in Streamlit ≥1.30); fall back for older versions
    try:
        st.query_params["angle"] = str(a)
    except Exception:
        st.experimental_set_query_params(angle=a)

# =========================
# LOAD INDEX
# =========================
index = index_paths(IMG_DIR, PATTERN)
available_angles = sorted(index.keys())
if not available_angles:
    st.error("No images found. Check IMG_DIR and PATTERN.")
    st.stop()

# =========================
# STATE / INITIAL ANGLE
# =========================
# Read from URL if present
qp = {}
try:
    qp = dict(st.query_params)
except Exception:
    # older Streamlit
    qp = {}

if "angle" in qp and str(qp["angle"]).isdigit():
    default_angle = wrap_angle(int(qp["angle"]))
else:
    default_angle = available_angles[0] if available_angles else 0

if "angle" not in st.session_state:
    st.session_state.angle = default_angle

# =========================
# UI
# =========================
st.title("Turbine Radiographic Twin")
st.caption("Drag the slider or use the arrow buttons / keyboard (← →) to rotate in 10° steps (0° → 350°).")

# Sidebar slider — smooth update while dragging (Streamlit re-runs on movement)
with st.sidebar:
    angle = st.slider(
        "Rotation angle (°)",
        min_value=MIN_DEG,
        max_value=MAX_DEG,
        step=STEP_DEG,
        value=st.session_state.angle,
        help="Drag to rotate. Frames are preloaded for smooth, instant updates."
    )

# Snap to nearest available file (in case any angle is missing)
if angle not in available_angles:
    angle = min(available_angles, key=lambda a: abs(a - angle))

# Handle arrow buttons under the slider
btn_col1, btn_col2 = st.sidebar.columns(2)
with btn_col1:
    if st.button("⟵ Prev"):
        angle = wrap_angle(angle - STEP_DEG)
with btn_col2:
    if st.button("Next ⟶"):
        angle = wrap_angle(angle + STEP_DEG)

# Persist angle and sync URL
st.session_state.angle = angle
set_query_angle(angle)

# =========================
# IMAGE DISPLAY
# =========================
st.markdown(f"**Angle:** {angle}°")
path = index.get(angle)
if path and os.path.exists(path):
    img = load_thumb(path, DISPLAY_WIDTH)
    st.image(img, use_container_width=False)
else:
    st.warning(f"No image found for {angle}°")

# =========================
# KEYBOARD SUPPORT (← →)
# =========================
# Inject a tiny JS that listens to keydown and updates ?angle= in the URL, then reloads
# so Python sees the new angle and re-renders.
js = f"""
<script>
(function() {{
  const minDeg = {MIN_DEG}, maxDeg = {MAX_DEG}, step = {STEP_DEG};
  function getAngle() {{
    const url = new URL(window.location);
    const a = parseInt(url.searchParams.get('angle'));
    return isNaN(a) ? {angle} : a;
  }}
  function setAngle(a) {{
    // wrap 0..350
    if (a < minDeg) a = maxDeg;
    if (a > maxDeg) a = minDeg;
    const url = new URL(window.location);
    url.searchParams.set('angle', a);
    // reload to trigger Streamlit rerun with new query param
    window.location.href = url.toString();
  }}
  window.addEventListener('keydown', (e) => {{
    if (e.key === 'ArrowLeft') {{
      e.preventDefault();
      setAngle(getAngle() - step);
    }} else if (e.key === 'ArrowRight') {{
      e.preventDefault();
      setAngle(getAngle() + step);
    }}
  }}, false);
}})();
</script>
"""
html(js, height=0)