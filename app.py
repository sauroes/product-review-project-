import json
import pandas as pd
import streamlit as st

from src.pipeline import (
    DEFAULT_SAMPLE_SIZE,
    analyze_reviews,
    build_outputs,
    check_ollama,
    filter_recent_reviews,
    load_reviews_from_db,
    prepare_uploaded_reviews,
)

st.set_page_config(page_title="Groww | Product Pulse", page_icon="📈", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
:root { --ink:#17211f; --muted:#53635c; --line:#dce5df; --green:#087f5b; }
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .stApp,
[data-testid="stAppViewContainer"] p, [data-testid="stAppViewContainer"] label,
[data-testid="stAppViewContainer"] span, [data-testid="stAppViewContainer"] li,
[data-testid="stAppViewContainer"] div { font-family:'DM Sans',sans-serif; }
.stApp { background:#f7f9f7 !important; color:#17211f !important; }
[data-testid="stAppViewContainer"] { color:#17211f !important; }
[data-testid="stAppViewContainer"] p, [data-testid="stAppViewContainer"] label,
[data-testid="stAppViewContainer"] span, [data-testid="stAppViewContainer"] li,
[data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label,
[data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"] p {
  color:#26352f !important;
}
.block-container { max-width:1180px; padding-top:2rem; padding-bottom:3rem; }
h1,h2,h3 { font-family:'Manrope',sans-serif !important; letter-spacing:-.035em; color:#17211f !important; }
.hero { background:linear-gradient(120deg,#102b25,#174b3c); color:white !important; padding:30px 34px; border-radius:20px; margin-bottom:22px; }
.hero-kicker { color:#a9d8c2 !important; text-transform:uppercase; letter-spacing:.13em; font-size:11px; font-weight:700; }
.hero h1 { color:white !important; font-size:34px; margin:8px 0 6px; }
.hero p { color:#e1eee8 !important; margin:0; font-size:14px; }
.panel { background:white; border:1px solid var(--line); border-radius:16px; padding:20px 22px; margin:8px 0 16px; color:#17211f !important; }
div[data-testid="stMetric"] { background:white; border:1px solid var(--line); padding:15px 17px; border-radius:14px; }
div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p { color:#53635c !important; opacity:1 !important; }
div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] div { color:#17211f !important; opacity:1 !important; }
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input {
  background:#ffffff !important; color:#17211f !important; border:1px solid #cbd8d0 !important;
}
[data-testid="stSelectbox"] div, [data-testid="stRadio"] label, [data-testid="stSlider"] {
  color:#26352f !important;
}
div.stButton > button[kind="primary"] { background:#087f5b; color:white !important; border:0; border-radius:10px; font-weight:700; padding:.65rem 1.2rem; }
div.stButton > button { border-radius:10px; }
section[data-testid="stSidebar"] { background:#f0f4f1 !important; border-right:1px solid var(--line); }
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] span, section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] {
  color:#26352f !important; opacity:1 !important;
}
.quote { border-left:3px solid #0a956a; background:#f3f8f5; color:#17211f !important; padding:13px 16px; border-radius:0 10px 10px 0; margin:9px 0; font-size:14px; }
div[data-testid="stAlert"] { border-radius:12px; }
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <div class="hero-kicker">Customer intelligence · Local AI</div>
  <h1>Groww Product Pulse</h1>
  <p>Turn customer reviews into evidence-backed product signals. Analysis runs locally through Ollama.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("### Workspace")
    st.caption("Analysis configuration")
    base_url = st.text_input("Ollama server", "http://localhost:11434")
    model = st.text_input("Local model", "qwen2.5:7b")
    weeks = st.slider("Review window", 1, 12, 12, format="%d weeks")
    source = st.radio("Data source", ["Collected Google Play reviews", "Upload CSV"])
    sample_size = st.select_slider(
        "Reviews to analyse",
        options=[60, 120, 180, 240, 360],
        value=DEFAULT_SAMPLE_SIZE,
        help="A bounded sample keeps local analysis practical on a laptop GPU. Newest reviews are selected first.",
    )
    st.divider()
    connected = check_ollama(base_url)
    if connected:
        st.success("Ollama connected")
    else:
        st.error("Ollama not reachable")
        st.caption("Keep the Ollama server terminal running.")

reviews = []
if source == "Collected Google Play reviews":
    df = load_reviews_from_db()
    if df.empty:
        st.warning("No local review database found. Run the collector from the project folder.")
    else:
        reviews = filter_recent_reviews(df, weeks)
        st.caption(f"{len(df):,} reviews stored locally · {len(reviews):,} unique reviews in the selected date window")
else:
    uploaded = st.file_uploader("Upload a review CSV", type=["csv"])
    if uploaded:
        raw = pd.read_csv(uploaded)
        if len(raw.columns) == 0:
            st.error("The CSV has no columns.")
        else:
            st.markdown('<div class="panel">CSV preview</div>', unsafe_allow_html=True)
            st.dataframe(raw.head(5), use_container_width=True, hide_index=True)
            cols = list(raw.columns)
            text_col = st.selectbox("Review text column", cols)
            date_col = st.selectbox("Date column", ["—"] + cols)
            rating_col = st.selectbox("Rating column", ["—"] + cols)
            author_col = st.selectbox("Author column", ["—"] + cols)
            if st.button("Load CSV reviews"):
                st.session_state["uploaded_reviews"] = prepare_uploaded_reviews(
                    raw, text_col, None if date_col == "—" else date_col,
                    None if rating_col == "—" else rating_col,
                    None if author_col == "—" else author_col, weeks,
                )
            reviews = st.session_state.get("uploaded_reviews", [])

if "result" not in st.session_state:
    st.session_state.pop("outputs", None)

analysed_count = min(len(reviews), sample_size)
c1, c2, c3 = st.columns(3)
c1.metric("Reviews in date window", f"{len(reviews):,}")
c2.metric("Reviews per analysis", f"{analysed_count:,}")
c3.metric("Analysis engine", model)

left, right = st.columns([3, 1])
with left:
    st.markdown("### Analysis")
    st.caption("Reviews are analysed in small batches. The report states the exact sample size used.")
with right:
    run_analysis = st.button("Run analysis", type="primary", use_container_width=True, disabled=(not connected or not reviews))

if run_analysis:
    progress = st.progress(0, text="Preparing review batches...")
    status = st.empty()

    def update_progress(value, message):
        progress.progress(min(1.0, max(0.0, value)), text=message)
        status.caption(message)

    try:
        with st.spinner("Local model is analysing customer feedback. This can take several minutes."):
            result = analyze_reviews(
                reviews, base_url, model, sample_size=sample_size,
                progress_callback=update_progress,
            )
            outputs = build_outputs(result, reviews)
        st.session_state["result"] = result
        st.session_state["outputs"] = outputs
        progress.progress(1.0, text="Analysis complete")
        status.empty()
    except Exception as exc:
        st.error(f"Analysis failed: {exc}")

if "result" in st.session_state and "outputs" in st.session_state:
    result = st.session_state["result"]
    outputs = st.session_state["outputs"]
    stats = result.get("analysis_stats", {})
    st.divider()
    st.markdown("## Weekly Product Pulse")
    st.caption(
        f"{stats.get('analysed_reviews', 0):,} analysed of {stats.get('available_reviews', 0):,} available · "
        f"{stats.get('batch_count', 0)} batches · {stats.get('failed_batches', 0)} failed"
    )
    tab_pulse, tab_themes, tab_evidence, tab_fees, tab_export = st.tabs(
        ["Pulse", "Themes", "Review evidence", "Fee confusion", "Export"]
    )

    with tab_pulse:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown(outputs["product_pulse"])
        st.markdown('</div>', unsafe_allow_html=True)
        if stats.get("analysed_reviews", 0) < stats.get("available_reviews", 0):
            st.info("This report is based on a bounded sample, not every available review. Increase the sample size in the sidebar to analyse more.")
    with tab_themes:
        themes = result.get("themes", [])
        if themes:
            for idx, theme in enumerate(themes[:5], start=1):
                st.markdown('<div class="panel">', unsafe_allow_html=True)
                st.markdown(f"**{idx}. {theme['theme']}**")
                st.caption(f"{theme['review_count']} supporting reviews · {theme['sentiment']} sentiment")
                st.write(theme["summary"])
                st.markdown('</div>', unsafe_allow_html=True)
        else:
            st.warning("No recurring themes met the evidence threshold. Try a larger sample.")
    with tab_evidence:
        quotes = result.get("quotes", [])
        if quotes:
            for quote in quotes:
                st.markdown(f'<div class="quote">“{quote["quote"]}”</div>', unsafe_allow_html=True)
        else:
            st.info("No exact quotes passed source-text verification. No quotes have been invented.")
    with tab_fees:
        st.markdown("### Recurring fee / charge confusion")
        st.write(result.get("fee_confusion", "Not identified."))
        st.caption(f"Evidence review IDs: {', '.join(map(str, result.get('fee_evidence_ids', []))) or 'None'}")
        st.warning("This identifies confusion mentioned in reviews; it is not an official explanation of Groww fees.")
    with tab_export:
        st.markdown("### Review before exporting")
        approved = st.checkbox("I have reviewed and approve this report.")
        if approved:
            st.download_button(
                "Download Product Pulse (Markdown)", outputs["markdown"],
                file_name="groww_product_pulse.md", mime="text/markdown",
            )
            st.download_button(
                "Download analysis data (JSON)", json.dumps(result, indent=2, ensure_ascii=False),
                file_name="groww_product_pulse.json", mime="application/json",
            )
        else:
            st.caption("Exports unlock after you approve the report.")

st.markdown("---")
st.caption("Prototype · Public Google Play reviews · Local Ollama analysis · Human approval required for export")
