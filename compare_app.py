"""
compare_app.py

Before & After visual comparison page.
Reads comparison_output.json and renders a side-by-side quality diff
between Baseline and DSPy-Optimized outputs using Streamlit.
"""

import json
import os
import re
import streamlit as st

st.set_page_config(
    page_title="TechWrite AI — Before & After",
    page_icon="⚡",
    layout="wide",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600;700&display=swap');
html, body, [class*="css"] { font-family: 'IBM Plex Sans', sans-serif; }
.hero {
background: linear-gradient(135deg, #0f0f0f 0%, #1a1a2e 50%, #16213e 100%);
border-radius: 16px; padding: 48px 40px 36px; margin-bottom: 32px;
position: relative; overflow: hidden;
}
.hero::before {
content: ''; position: absolute; top: -60px; right: -60px;
width: 320px; height: 320px;
background: radial-gradient(circle, rgba(99,102,241,0.25) 0%, transparent 70%);
pointer-events: none;
}
.hero-badge {
display: inline-block; background: rgba(99,102,241,0.2);
border: 1px solid rgba(99,102,241,0.5); color: #a5b4fc;
font-size: 11px; font-weight: 600; letter-spacing: 2px;
text-transform: uppercase; padding: 4px 12px; border-radius: 20px;
margin-bottom: 16px; font-family: 'IBM Plex Mono', monospace;
}
.hero-title { font-size: 42px; font-weight: 700; color: #ffffff; line-height: 1.1; margin: 0 0 8px 0; }
.hero-title span { color: #818cf8; }
.hero-sub { font-size: 16px; color: #9ca3af; margin: 0; font-weight: 300; }
.method-tag {
display: inline-block; padding: 3px 10px; border-radius: 4px;
font-size: 11px; font-family: 'IBM Plex Mono', monospace; font-weight: 600;
}
.method-tag-bad  { background: rgba(248,113,113,0.15); color: #f87171; border: 1px solid rgba(248,113,113,0.3); }
.method-tag-good { background: rgba(74,222,128,0.15);  color: #4ade80; border: 1px solid rgba(74,222,128,0.3); }
.panel-header {
padding: 14px 20px; border-radius: 10px 10px 0 0;
display: flex; align-items: center; gap: 10px; margin-bottom: 0;
}
.panel-header-before { background: linear-gradient(90deg,#1f1f1f,#2a1515); border: 1px solid #4b1c1c; border-bottom: none; }
.panel-header-after  { background: linear-gradient(90deg,#0d1f12,#0a1f1a); border: 1px solid #14532d; border-bottom: none; }
.panel-label { font-size: 11px; font-weight: 700; letter-spacing: 2.5px; text-transform: uppercase; font-family: 'IBM Plex Mono', monospace; }
.label-before { color: #f87171; }
.label-after  { color: #4ade80; }
.panel-model  { font-size: 13px; color: #6b7280; margin-left: auto; font-family: 'IBM Plex Mono', monospace; }
.content-box {
border-radius: 0 0 10px 10px; padding: 24px; height: 620px;
overflow-y: auto; font-size: 14px; line-height: 1.75;
}
.content-box-before { background: #111111; border: 1px solid #4b1c1c; border-top: none; color: #d1d5db; }
.content-box-after  { background: #0a120d; border: 1px solid #14532d; border-top: none; color: #d1fae5; }
.content-box pre { background: #1e1e1e; border-radius: 6px; padding: 16px; overflow-x: auto; font-family: 'IBM Plex Mono', monospace; font-size: 12.5px; }
.content-box code { font-family: 'IBM Plex Mono', monospace; }
.content-box h1, .content-box h2, .content-box h3 { margin-top: 1.4em; }
.metric-row { display: flex; gap: 12px; margin-bottom: 28px; }
.metric-card { flex: 1; border-radius: 10px; padding: 16px 18px; background: #111827; border: 1px solid #1f2937; }
.metric-label { font-size: 10px; font-weight: 600; letter-spacing: 1.5px; text-transform: uppercase; color: #6b7280; margin-bottom: 6px; font-family: 'IBM Plex Mono', monospace; }
.metric-val { font-size: 22px; font-weight: 700; font-family: 'IBM Plex Mono', monospace; }
.metric-val.red   { color: #f87171; }
.metric-val.green { color: #4ade80; }
.dim-grid { display: flex; gap: 10px; margin: 20px 0 28px; flex-wrap: wrap; }
.dim-chip { padding: 6px 14px; border-radius: 20px; font-size: 12px; font-weight: 600; font-family: 'IBM Plex Mono', monospace; }
.dim-fail { background: rgba(248,113,113,0.12); border: 1px solid rgba(248,113,113,0.4); color: #f87171; }
.dim-pass { background: rgba(74,222,128,0.12);  border: 1px solid rgba(74,222,128,0.4);  color: #4ade80; }
.vs-divider { text-align: center; font-size: 28px; font-weight: 700; color: #818cf8; display: flex; align-items: center; justify-content: center; }
.diff-section { background: #111827; border-radius: 12px; padding: 24px 28px; margin-top: 32px; border: 1px solid #1f2937; }
.diff-title { font-size: 12px; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; color: #6b7280; margin-bottom: 20px; font-family: 'IBM Plex Mono', monospace; }
.diff-row { display: flex; gap: 16px; margin-bottom: 16px; align-items: flex-start; }
.diff-icon { font-size: 20px; flex-shrink: 0; margin-top: 2px; }
.diff-content { flex: 1; }
.diff-dim { font-size: 11px; font-weight: 700; letter-spacing: 1px; text-transform: uppercase; color: #818cf8; margin-bottom: 4px; font-family: 'IBM Plex Mono', monospace; }
.diff-before-text { font-size: 12.5px; color: #f87171; background: rgba(248,113,113,0.06); padding: 6px 10px; border-radius: 6px; margin-bottom: 4px; font-family: 'IBM Plex Mono', monospace; }
.diff-after-text  { font-size: 12.5px; color: #4ade80; background: rgba(74,222,128,0.06);  padding: 6px 10px; border-radius: 6px; font-family: 'IBM Plex Mono', monospace; }
</style>
""", unsafe_allow_html=True)


# ==========================================
# Helper functions
# ==========================================
def count_code_blocks(text):
    return len(re.findall(r"```", text)) // 2

def has_imports(text):
    return bool(re.search(r"^(import |from )", text, re.MULTILINE))

def has_edge_cases(text):
    keywords = ["edge case", "exception", "try:", "except ", "ValueError",
                "raise ", "assert ", "if not ", "empty", "None"]
    return any(k.lower() in text.lower() for k in keywords)

def has_structured_headings(text):
    return len(re.findall(r"^#{1,3} ", text, re.MULTILINE)) >= 3

def outline_coverage(text, outline):
    """Check how many outline sections appear as headings in the generated text."""
    lines = [l.strip() for l in outline.split("\n") if l.strip()]
    # Strip leading numbers like "1. " from outline items
    keywords = [re.sub(r"^\d+\.\s*", "", l).lower() for l in lines]
    hits = sum(1 for kw in keywords if kw[:12] in text.lower())
    return hits, len(keywords)

def word_count(text):
    return len(text.split())

def analyze(text, outline=""):
    covered, total = outline_coverage(text, outline)
    return {
        "words":       word_count(text),
        "code_blocks": count_code_blocks(text),
        "has_imports": has_imports(text),
        "edge_cases":  has_edge_cases(text),
        "structured":  has_structured_headings(text),
        "outline_hit": f"{covered}/{total}",
        "outline_pct": covered / total if total else 0,
    }

def metric_card_html(label, b_val, o_val):
    if isinstance(b_val, bool):
        b_str, o_str = ("Yes" if b_val else "No"), ("Yes" if o_val else "No")
        b_cls = "green" if b_val else "red"
        o_cls = "green" if o_val else "red"
    else:
        b_str, o_str = str(b_val), str(o_val)
        b_cls, o_cls = "red", "green"
    return (
        '<div class="metric-card">'
        f'<div class="metric-label">{label}</div>'
        '<div style="display:flex;gap:16px;align-items:baseline;">'
        f'<div><div class="metric-val {b_cls}">{b_str}</div>'
        '<div style="font-size:10px;color:#6b7280;margin-top:2px;">BASELINE</div></div>'
        '<div style="color:#374151;font-size:20px;">&#8594;</div>'
        f'<div><div class="metric-val {o_cls}">{o_str}</div>'
        '<div style="font-size:10px;color:#6b7280;margin-top:2px;">OPTIMIZED</div></div>'
        '</div></div>'
    )

def dim_badge(label, passed):
    cls  = "dim-pass" if passed else "dim-fail"
    mark = "&#10003;" if passed else "&#10007;"
    return f'<span class="dim-chip {cls}">{mark} {label}</span>'


# ==========================================
# Load data
# ==========================================
DATA_FILE = "comparison_output.json"

st.markdown(
'<div class="hero">'
'<div class="hero-badge">IS6620 &middot; Group 5 &middot; TechWrite AI</div>'
'<h1 class="hero-title">Before <span>&amp;</span> After</h1>'
'<p class="hero-sub">Raw LLM prompt vs. DSPy-Optimized pipeline &middot; Side-by-side quality analysis</p>'
'</div>',
unsafe_allow_html=True)

if not os.path.exists(DATA_FILE):
    st.error(f"**{DATA_FILE} not found.** Please run `python generate_comparison.py` first.")
    st.stop()

with open(DATA_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

topic     = data["topic"]
outline   = data["outline"]
b_text    = data["baseline"]["text"]
o_text    = data["optimized"]["text"]
b_time    = data["baseline"].get("generation_time", "—")
o_time    = data["optimized"].get("generation_time", "—")
b_method  = data["baseline"].get("method", "Baseline")
o_method  = data["optimized"].get("method", "Optimized")
b_stats   = analyze(b_text, outline)
o_stats   = analyze(o_text, outline)


# ==========================================
# Topic + method info
# ==========================================
with st.expander("📋 Topic & Outline used for both generations", expanded=False):
    c1, c2 = st.columns([1, 2])
    with c1:
        st.markdown(f"**Topic**  \n`{topic}`")
        st.markdown("**Methods**")
        st.markdown(
            f'<span class="method-tag method-tag-bad">Before</span> {b_method}<br>'
            f'<span class="method-tag method-tag-good">After</span> {o_method}',
            unsafe_allow_html=True
        )
    with c2:
        st.markdown(f"**Outline**\n```\n{outline}\n```")

st.markdown("<br>", unsafe_allow_html=True)


# ==========================================
# Metric cards
# ==========================================
cards_html = (
    '<div class="metric-row">'
    + metric_card_html("Word Count",       b_stats["words"],       o_stats["words"])
    + metric_card_html("Code Blocks",      b_stats["code_blocks"], o_stats["code_blocks"])
    + metric_card_html("Import Stmts",     b_stats["has_imports"], o_stats["has_imports"])
    + metric_card_html("Edge Cases",       b_stats["edge_cases"],  o_stats["edge_cases"])
    + metric_card_html("Outline Coverage", b_stats["outline_hit"], o_stats["outline_hit"])
    + '</div>'
)
st.markdown(cards_html, unsafe_allow_html=True)


# ==========================================
# Quality dimension badges
# ==========================================
st.markdown("**Baseline quality flags**")
st.markdown(
    '<div class="dim-grid">'
    + dim_badge("Has Imports",         b_stats["has_imports"])
    + dim_badge("Code Blocks >= 3",    b_stats["code_blocks"] >= 3)
    + dim_badge("Edge Case Handling",  b_stats["edge_cases"])
    + dim_badge("Structured Headings", b_stats["structured"])
    + dim_badge("Follows Outline",     b_stats["outline_pct"] >= 0.8)
    + dim_badge("Word Count >= 600",   b_stats["words"] >= 600)
    + '</div>',
    unsafe_allow_html=True
)

st.markdown("**Optimized quality flags**")
st.markdown(
    '<div class="dim-grid">'
    + dim_badge("Has Imports",         o_stats["has_imports"])
    + dim_badge("Code Blocks >= 3",    o_stats["code_blocks"] >= 3)
    + dim_badge("Edge Case Handling",  o_stats["edge_cases"])
    + dim_badge("Structured Headings", o_stats["structured"])
    + dim_badge("Follows Outline",     o_stats["outline_pct"] >= 0.8)
    + dim_badge("Word Count >= 600",   o_stats["words"] >= 600)
    + '</div>',
    unsafe_allow_html=True
)

st.markdown("<br>", unsafe_allow_html=True)


# ==========================================
# Side-by-side panels
# ==========================================
left, mid, right = st.columns([10, 1, 10])

with left:
    st.markdown(
        '<div class="panel-header panel-header-before">'
        '<span class="panel-label label-before">&#9888; Before</span>'
        '<span style="color:#f87171;font-size:13px;">Raw prompt &middot; No outline &middot; No structure</span>'
        '<span class="panel-model">Naive LLM call</span>'
        '</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        f'<div class="content-box content-box-before">{b_text.replace(chr(10), "<br>")}</div>',
        unsafe_allow_html=True
    )
    st.caption(f"Generated in {b_time}s  ·  {b_stats['words']} words  ·  {b_stats['code_blocks']} code blocks  ·  outline coverage {b_stats['outline_hit']}")

with mid:
    st.markdown('<div class="vs-divider">VS</div>', unsafe_allow_html=True)

with right:
    st.markdown(
        '<div class="panel-header panel-header-after">'
        '<span class="panel-label label-after">&#10003; After</span>'
        '<span style="color:#4ade80;font-size:13px;">DSPy ChainOfThought &middot; BootstrapFewShot &middot; Structured outline</span>'
        '<span class="panel-model">Optimized pipeline</span>'
        '</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        f'<div class="content-box content-box-after">{o_text.replace(chr(10), "<br>")}</div>',
        unsafe_allow_html=True
    )
    st.caption(f"Generated in {o_time}s  ·  {o_stats['words']} words  ·  {o_stats['code_blocks']} code blocks  ·  outline coverage {o_stats['outline_hit']}")


# ==========================================
# Diff breakdown
# ==========================================
st.markdown(
'<div class="diff-section">'
'<div class="diff-title">Key Differences Explained</div>'
'<div class="diff-row"><div class="diff-icon">&#128196;</div><div class="diff-content">'
'<div class="diff-dim">Structural Adherence</div>'
'<div class="diff-before-text">Baseline: Raw prompt "Write a blog about X" — model decides its own structure freely, often skipping required sections.</div>'
'<div class="diff-after-text">Optimized: Explicit outline injected via DSPy Signature — all 6 sections enforced, progressive complexity guaranteed.</div>'
'</div></div>'
'<div class="diff-row"><div class="diff-icon">&#128230;</div><div class="diff-content">'
'<div class="diff-dim">Code Completeness</div>'
'<div class="diff-before-text">Baseline: Code blocks appear when the model feels like it — imports may be missing, setup steps omitted.</div>'
'<div class="diff-after-text">Optimized: Few-shot demos teach the model that every section needs working, importable code with setup context.</div>'
'</div></div>'
'<div class="diff-row"><div class="diff-icon">&#128737;</div><div class="diff-content">'
'<div class="diff-dim">Edge Case Handling</div>'
'<div class="diff-before-text">Baseline: Edge cases are ignored unless the model happens to include them — no prompt signal to address them.</div>'
'<div class="diff-after-text">Optimized: Outline section 4 explicitly targets edge cases; ChainOfThought reasoning enforces their inclusion.</div>'
'</div></div>'
'<div class="diff-row"><div class="diff-icon">&#129504;</div><div class="diff-content">'
'<div class="diff-dim">Chain-of-Thought Reasoning</div>'
'<div class="diff-before-text">Baseline: No intermediate reasoning — the model jumps directly to output, producing shallower explanations.</div>'
'<div class="diff-after-text">Optimized: DSPy ChainOfThought forces step-by-step reasoning before writing, resulting in deeper "why" explanations.</div>'
'</div></div>'
'</div>',
unsafe_allow_html=True)


# ==========================================
# Export buttons
# ==========================================
st.markdown("<br>", unsafe_allow_html=True)
col_a, col_b, col_c = st.columns(3)
with col_a:
    st.download_button("Download Baseline (.md)",  b_text, "baseline_output.md",  "text/markdown",    use_container_width=True)
with col_b:
    st.download_button("Download Optimized (.md)", o_text, "optimized_output.md", "text/markdown",    use_container_width=True)
with col_c:
    st.download_button("Download Full Report (.json)", json.dumps(data, ensure_ascii=False, indent=2),
                       "comparison_report.json", "application/json", use_container_width=True)
