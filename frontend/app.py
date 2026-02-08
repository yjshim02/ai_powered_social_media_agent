import base64
import json
import os
import requests
import streamlit as st
from PIL import Image
from io import BytesIO

# ── Page config (must be first) ──────────────────────────────────
st.set_page_config(page_title="AI Post Gen", layout="wide", initial_sidebar_state="expanded")

API_URL = os.getenv("API_URL", "http://localhost:8000")

# ── Fonts ─────────────────────────────────────────────────────────
st.markdown(
    '<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">'
    '<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet">',
    unsafe_allow_html=True,
)

# ── CSS Theme (no comments, no @import) ──────────────────────────
_css = """
<style>
html, body, [data-testid="stApp"] { font-family: 'Inter', sans-serif !important; }
[data-testid="stApp"], .main .block-container { background: #0a0a0a !important; color: #e2e8f0 !important; }
.main .block-container { padding-top: 1.5rem !important; max-width: 100% !important; }
[data-testid="stSidebar"] { background: rgba(22,22,22,0.9) !important; border-right: 1px solid rgba(255,255,255,0.07) !important; }
[data-testid="stSidebar"] * { color: #cbd5e1 !important; }
[data-testid="stSidebar"] label { font-size: 0.78rem !important; font-weight: 600 !important; color: #94a3b8 !important; text-transform: uppercase !important; letter-spacing: 0.04em !important; }
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea,
[data-testid="stSidebar"] [data-baseweb="select"] > div { background: rgba(255,255,255,0.04) !important; border: 1px solid rgba(255,255,255,0.1) !important; border-radius: 0.5rem !important; color: #e2e8f0 !important; }
[data-testid="stSidebar"] input:focus, [data-testid="stSidebar"] textarea:focus { border-color: #7f0df2 !important; box-shadow: 0 0 0 2px rgba(127,13,242,0.2) !important; }
[data-testid="stSidebar"] .stButton > button { background: #7f0df2 !important; color: white !important; border: none !important; border-radius: 0.75rem !important; font-weight: 700 !important; padding: 0.85rem 1.5rem !important; width: 100% !important; box-shadow: 0 4px 20px rgba(127,13,242,0.2) !important; font-size: 0.88rem !important; }
[data-testid="stSidebar"] .stButton > button:hover { opacity: 0.9 !important; }
.main input, .main textarea { background: rgba(255,255,255,0.04) !important; border: 1px solid rgba(255,255,255,0.1) !important; border-radius: 0.5rem !important; color: #e2e8f0 !important; }
.main .stButton > button { border-radius: 0.5rem !important; font-weight: 600 !important; font-size: 0.8rem !important; }
div[data-testid="stVerticalBlockBorderWrapper"] { border-color: rgba(255,255,255,0.08) !important; border-radius: 12px !important; }
[data-testid="stExpander"] { background: #161616 !important; border: 1px solid rgba(255,255,255,0.08) !important; border-radius: 12px !important; }
[data-testid="stExpander"] * { color: #cbd5e1 !important; }
[data-testid="stJson"] { background: transparent !important; }
#MainMenu, footer, header { display: none !important; }
hr { border-color: rgba(255,255,255,0.06) !important; }
code { color: #00d4ff !important; }
</style>
"""
st.markdown(_css, unsafe_allow_html=True)


# ── HELPERS ──────────────────────────────────────────────────────

def score_label(score: int) -> str:
    if score >= 90: return "EXCELLENT"
    if score >= 80: return "HIGH"
    if score >= 65: return "GOOD"
    if score >= 50: return "MID"
    return "LOW"


def render_image(b64_str: str | None):
    """Display a base64 image or placeholder."""
    if not b64_str:
        st.markdown(
            '<div style="background:linear-gradient(135deg,#1a1a2e,#16213e,#0f3460);'
            'border-radius:8px;height:180px;display:flex;align-items:center;justify-content:center;">'
            '<span style="color:rgba(255,255,255,0.12);font-size:2rem;font-weight:700;">AI Generated</span></div>',
            unsafe_allow_html=True,
        )
        return
    try:
        img_bytes = base64.b64decode(b64_str)
        img = Image.open(BytesIO(img_bytes))
        st.image(img, use_container_width=True)
    except Exception:
        # SVG fallback
        try:
            svg = base64.b64decode(b64_str).decode("utf-8", errors="ignore")
            st.markdown(svg, unsafe_allow_html=True)
        except Exception:
            st.markdown(
                '<div style="background:#1a1a2e;border-radius:8px;height:180px;display:flex;'
                'align-items:center;justify-content:center;">'
                '<span style="color:rgba(255,255,255,0.15);font-size:1.5rem;font-weight:700;">No Image</span></div>',
                unsafe_allow_html=True,
            )


def render_variant_card(v: dict, index: int, is_top: bool):
    """Render a single variant card using native Streamlit components + minimal HTML."""
    judge = v.get("judge")
    overall = judge["overall_score"] if judge else 0
    overall_10 = round(overall / 10, 1)

    # Top scored badge
    if is_top:
        st.markdown(
            '<div style="display:flex;align-items:center;gap:6px;margin-bottom:8px;">'
            '<span style="background:#facc15;color:#0f172a;padding:2px 10px;border-radius:4px;'
            'font-size:10px;font-weight:700;letter-spacing:0.03em;">⭐ TOP SCORED</span></div>',
            unsafe_allow_html=True,
        )

    # Image
    render_image(v.get("background_image_b64"))

    # Text overlay
    st.markdown(
        '<span style="font-size:9px;font-weight:700;color:#00d4ff;text-transform:uppercase;'
        'letter-spacing:0.1em;">TEXT OVERLAY</span>',
        unsafe_allow_html=True,
    )
    st.markdown(f"**{v.get('text_overlay', '')}**")

    # Caption
    st.markdown(
        '<span style="font-size:9px;font-weight:700;color:#64748b;text-transform:uppercase;'
        'letter-spacing:0.1em;margin-top:8px;display:block;">CAPTION</span>',
        unsafe_allow_html=True,
    )
    st.markdown(f"*\"{v.get('caption', '')}\"*")

    # Metrics
    if judge:
        brand_fit = judge.get("brand_fit", 0)
        clarity = judge.get("clarity", 0)
        cta = judge.get("cta_effectiveness", 0)
        visual = judge.get("visual_readability", 0)

        color = "#34d399" if overall >= 85 else ("#fbbf24" if overall >= 70 else "#94a3b8")
        st.markdown(
            f'<div style="display:flex;align-items:center;justify-content:space-between;margin:12px 0 6px;">'
            f'<span style="font-size:9px;font-weight:700;color:#64748b;text-transform:uppercase;">PERFORMANCE</span>'
            f'<span style="font-size:12px;font-weight:700;color:{color};">{overall_10}/10</span></div>',
            unsafe_allow_html=True,
        )

        badges = f"BRAND: {brand_fit}%  ·  CLARITY: {score_label(clarity)}  ·  CTA: {score_label(cta)}  ·  VISUAL: {score_label(visual)}"
        st.markdown(
            f'<div style="font-size:9px;font-weight:600;color:#64748b;letter-spacing:0.03em;'
            f'background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.06);'
            f'border-radius:6px;padding:8px 10px;">{badges}</div>',
            unsafe_allow_html=True,
        )

    st.markdown("")  # spacing

    # Select button
    if st.button(f"Select Variant {index + 1}", key=f"select_{index}", use_container_width=True):
        st.session_state.selected_idx = index
        st.session_state.refined = None


# ── SESSION STATE ────────────────────────────────────────────────
for key in ("variants", "brand_profile", "selected_idx", "refined"):
    if key not in st.session_state:
        st.session_state[key] = None


# ── SIDEBAR ──────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(
        '<div style="display:flex;align-items:center;gap:8px;margin-bottom:2px;">'
        '<span class="material-symbols-outlined" style="color:#7f0df2;font-size:28px;">auto_awesome</span>'
        '<span style="font-size:1.2rem;font-weight:700;color:#f1f5f9;">AI Media Agent</span>'
        '</div>'
        '<p style="font-size:10px;color:#64748b;font-weight:600;text-transform:uppercase;'
        'letter-spacing:0.12em;margin-bottom:16px;">Brand Aware Engine</p>',
        unsafe_allow_html=True,
    )

    st.markdown(
        '<p style="font-size:10px;font-weight:700;color:#64748b !important;text-transform:uppercase;'
        'letter-spacing:0.1em;margin-bottom:8px;">Configuration</p>',
        unsafe_allow_html=True,
    )

    url = st.text_input("Brand Reference URL", placeholder="https://example.com/post")
    intent = st.text_area(
        "Post Intent",
        value="Announce Hack-Nation during Super Bowl season and invite teams to apply.",
        height=100,
    )
    event = st.text_input("Event Context", placeholder="e.g. Super Bowl, Product Launch")
    platform = st.selectbox("Platform Target", ["LinkedIn", "Instagram"])
    st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
    generate_btn = st.button("✦  Generate Posts", type="primary")


# ── HEADER BAR ───────────────────────────────────────────────────
st.markdown(
    '<div style="display:flex;align-items:center;justify-content:space-between;'
    'padding:10px 0 16px;border-bottom:1px solid rgba(255,255,255,0.06);margin-bottom:24px;">'
    '<div style="display:flex;align-items:center;gap:12px;">'
    '<span style="color:#64748b;font-size:0.82rem;">Project: '
    '<span style="color:#f1f5f9;font-weight:500;">Social Campaign</span></span>'
    '<span style="padding:2px 10px;border-radius:4px;font-size:9px;font-weight:700;'
    'background:rgba(0,212,255,0.1);color:#00d4ff;text-transform:uppercase;'
    'letter-spacing:0.05em;border:1px solid rgba(0,212,255,0.2);">Live Context</span>'
    '</div>'
    '<div style="display:flex;align-items:center;gap:6px;">'
    '<div style="width:26px;height:26px;border-radius:50%;background:#1e293b;display:flex;'
    'align-items:center;justify-content:center;font-size:9px;font-weight:700;color:#94a3b8;">JD</div>'
    '<div style="width:26px;height:26px;border-radius:50%;background:#7f0df2;display:flex;'
    'align-items:center;justify-content:center;font-size:9px;font-weight:700;color:white;">AI</div>'
    '</div></div>',
    unsafe_allow_html=True,
)


# ── GENERATE ─────────────────────────────────────────────────────
if generate_btn:
    if not url.strip():
        st.error("Please enter a Brand Reference URL in the sidebar.")
    else:
        with st.spinner("Generating… (3 variants × 2 critique loops each)"):
            payload = {"intent": intent, "url": url, "event": event, "platform": platform}
            r = requests.post(f"{API_URL}/generate", json=payload, timeout=600)
            r.raise_for_status()
            data = r.json()
            st.session_state.brand_profile = data["brand_profile"]
            st.session_state.variants = data["variants"]
            st.session_state.selected_idx = None
            st.session_state.refined = None


# ── BRAND PROFILE ────────────────────────────────────────────────
if st.session_state.brand_profile:
    st.markdown(
        '<div style="display:flex;align-items:center;gap:8px;margin-bottom:8px;">'
        '<span class="material-symbols-outlined" style="color:#00d4ff;font-size:20px;">terminal</span>'
        '<span style="font-size:0.95rem;font-weight:600;color:#f1f5f9;">Inferred Brand Profile</span>'
        '</div>',
        unsafe_allow_html=True,
    )
    with st.expander("View JSON", expanded=True):
        st.json(st.session_state.brand_profile)
    st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)


# ── VARIANTS ─────────────────────────────────────────────────────
if st.session_state.variants:
    st.markdown(
        '<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:16px;">'
        '<div style="display:flex;align-items:center;gap:8px;">'
        '<span class="material-symbols-outlined" style="color:#7f0df2;font-size:20px;">dynamic_feed</span>'
        '<span style="font-size:0.95rem;font-weight:600;color:#f1f5f9;">Generated Variants</span></div>'
        '<span style="font-size:0.72rem;color:#64748b;">Showing 3 variants · Ranked by score</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    cols = st.columns(3, gap="medium")
    for i, v in enumerate(st.session_state.variants):
        with cols[i]:
            with st.container(border=True):
                is_top = (i == 0 and v.get("judge"))
                render_variant_card(v, i, is_top)


# ── REFINEMENT ───────────────────────────────────────────────────
if st.session_state.selected_idx is not None:
    st.markdown("<div style='height:24px;'></div>", unsafe_allow_html=True)
    st.markdown(
        '<div style="display:flex;align-items:center;gap:8px;margin-bottom:8px;">'
        '<span class="material-symbols-outlined" style="color:#7f0df2;font-size:20px;">chat_bubble</span>'
        '<span style="font-size:0.95rem;font-weight:600;color:#e2e8f0;">Refine Results</span>'
        '<span style="font-size:0.72rem;color:#64748b;margin-left:8px;">'
        f'Variant {st.session_state.selected_idx + 1} selected</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    ref_cols = st.columns([5, 1])
    with ref_cols[0]:
        feedback = st.text_input(
            "feedback",
            placeholder="Make the captions shorter and add more emojis...",
            label_visibility="collapsed",
        )
    with ref_cols[1]:
        refine_clicked = st.button("✦  Refine", key="refine_btn", use_container_width=True)

    st.markdown(
        '<div style="display:flex;gap:20px;margin-top:2px;margin-bottom:8px;">'
        '<span style="font-size:10px;color:#64748b;">💡 "Try adding a more professional tone"</span>'
        '<span style="font-size:10px;color:#64748b;">💡 "Focus on the CTA clarity"</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    if refine_clicked and feedback:
        selected = st.session_state.variants[st.session_state.selected_idx]
        payload = dict(selected)
        payload["event"] = event
        payload["intent"] = intent
        with st.spinner("Refining…"):
            r = requests.post(
                f"{API_URL}/refine",
                json={"selected_post": payload, "feedback": feedback},
                timeout=600,
            )
            r.raise_for_status()
            st.session_state.refined = r.json()


# ── REFINED OUTPUT ───────────────────────────────────────────────
if st.session_state.refined:
    st.markdown("<div style='height:16px;'></div>", unsafe_allow_html=True)
    st.markdown(
        '<div style="display:flex;align-items:center;gap:8px;margin-bottom:12px;">'
        '<span class="material-symbols-outlined" style="color:#34d399;font-size:20px;">auto_fix_high</span>'
        '<span style="font-size:0.95rem;font-weight:600;color:#f1f5f9;">Refined Output</span>'
        '</div>',
        unsafe_allow_html=True,
    )

    v = st.session_state.refined["variant"]
    rcol1, rcol2 = st.columns([1, 2])
    with rcol1:
        with st.container(border=True):
            render_image(v.get("background_image_b64"))
            st.markdown(
                '<span style="font-size:9px;font-weight:700;color:#00d4ff;text-transform:uppercase;'
                'letter-spacing:0.1em;">TEXT OVERLAY</span>',
                unsafe_allow_html=True,
            )
            st.markdown(f"**{v.get('text_overlay', '')}**")

    with rcol2:
        with st.container(border=True):
            st.markdown(
                '<span style="font-size:9px;font-weight:700;color:#64748b;text-transform:uppercase;'
                'letter-spacing:0.1em;">CAPTION</span>',
                unsafe_allow_html=True,
            )
            st.markdown(f"*\"{v.get('caption', '')}\"*")

            judge = v.get("judge")
            if judge:
                overall = judge["overall_score"]
                overall_10 = round(overall / 10, 1)
                color = "#34d399" if overall >= 85 else ("#fbbf24" if overall >= 70 else "#94a3b8")
                st.markdown(
                    f'<div style="margin:16px 0 8px;display:flex;align-items:center;justify-content:space-between;">'
                    f'<span style="font-size:9px;font-weight:700;color:#64748b;text-transform:uppercase;">PERFORMANCE</span>'
                    f'<span style="font-size:12px;font-weight:700;color:{color};">{overall_10}/10</span></div>',
                    unsafe_allow_html=True,
                )
                badges = (
                    f"BRAND: {judge.get('brand_fit', 0)}%  ·  "
                    f"CLARITY: {score_label(judge.get('clarity', 0))}  ·  "
                    f"CTA: {score_label(judge.get('cta_effectiveness', 0))}  ·  "
                    f"VISUAL: {score_label(judge.get('visual_readability', 0))}"
                )
                st.markdown(
                    f'<div style="font-size:9px;font-weight:600;color:#64748b;'
                    f'background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.06);'
                    f'border-radius:6px;padding:8px 10px;">{badges}</div>',
                    unsafe_allow_html=True,
                )

                rationale = judge.get("rationale", "")
                if rationale:
                    st.markdown(
                        f'<p style="font-size:0.75rem;color:#94a3b8;line-height:1.5;margin-top:12px;">{rationale}</p>',
                        unsafe_allow_html=True,
                    )

            critiques = v.get("critiques", [])
            if critiques:
                with st.expander("Critique log"):
                    st.json(critiques)
