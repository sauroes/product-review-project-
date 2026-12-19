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
:root { --bg:#0b1210; --surface:#131e1a; --surface2:#1a2923; --ink:#f2f7f4; --muted:#b3c2ba; --line:#2a3b33; --green:#35c995; }
html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .stApp { background:#0b1210 !important; color:#f2f7f4 !important; font-family:'DM Sans',sans-serif !important; }
[data-testid="stAppViewContainer"] { background:#0b1210 !important; }
[data-testid="stAppViewContainer"] p, [data-testid="stAppViewContainer"] label, [data-testid="stAppViewContainer"] span, [data-testid="stAppViewContainer"] li, [data-testid="stWidgetLabel"] p, [data-testid="stWidgetLabel"] label, [data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"] p { color:#d5e0d9 !important; }
.block-container { max-width:1180px; padding-top:2rem; padding-bottom:3rem; }
h1,h2,h3,h4 { font-family:'Manrope',sans-serif !important; letter-spacing:-.035em; color:#f5faf7 !important; }
.hero { background:linear-gradient(120deg,#102c24,#164b3a); color:#fff !important; padding:32px 36px; border:1px solid #285a47; border-radius:20px; margin-bottom:24px; box-shadow:0 14px 40px #0005; }
.hero-kicker { color:#78e0b7 !important; text-transform:uppercase; letter-spacing:.13em; font-size:11px; font-weight:700; }
.hero h1 { color:#fff !important; font-size:36px; margin:8px 0 6px; }
.hero p { color:#d8eee4 !important; margin:0; font-size:14px; }
.panel { background:#131e1a; border:1px solid #2a3b33; border-radius:16px; padding:20px 22px; margin:8px 0 16px; color:#f2f7f4 !important; }
div[data-testid="stMetric"] { background:#131e1a !important; border:1px solid #2a3b33; padding:16px 18px; border-radius:14px; }
div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] p { color:#b3c2ba !important; opacity:1 !important; }
div[data-testid="stMetricValue"], div[data-testid="stMetricValue"] div { color:#f5faf7 !important; opacity:1 !important; }
[data-testid="stTextInput"] input, [data-testid="stNumberInput"] input, [data-testid="stSelectbox"] input, textarea { background:#17231e !important; color:#f5faf7 !important; border:1px solid #3a5146 !important; }
[data-testid="stTextInput"] input::placeholder, textarea::placeholder { color:#9eafa5 !important; }
[data-testid="stSelectbox"] div, [data-testid="stRadio"] label, [data-testid="stSlider"] { color:#e3ece7 !important; }
div.stButton > button[kind="primary"] { background:#168b65 !important; color:#fff !important; border:1px solid #2bb985; border-radius:10px; font-weight:700; padding:.65rem 1.2rem; }
div.stButton > button { background:#1a2923; color:#f2f7f4 !important; border:1px solid #3a5146; border-radius:10px; }
section[data-testid="stSidebar"] { background:#101a16 !important; border-right:1px solid #2a3b33; }
section[data-testid="stSidebar"] p, section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] span, section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] { color:#d5e0d9 !important; opacity:1 !important; }
.quote { border-left:3px solid #35c995; background:#172720; color:#f2f7f4 !important; padding:14px 17px; border-radius:0 10px 10px 0; margin:10px 0; font-size:14px; }
div[data-testid="stAlert"] { background:#182720; color:#f2f7f4 !important; border:1px solid #355344; border-radius:12px; }
div[data-testid="stProgress"] > div > div { background:#35c995 !important; }
hr { border-color:#2a3b33 !important; }
[data-testid="stTabs"] button { color:#c5d4cb !important; }
[data-testid="stTabs"] button[aria-selected="true"] { color:#58d9a6 !important; border-bottom-color:#35c995 !important; }
[data-testid="stDataFrame"], [data-testid="stTable"] { background:#131e1a !important; }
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
        help="A bounded sample keeps local analysis practical on a laptop GPU. The sample is spread across the selected date window to support trend comparisons.",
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
    tab_pulse, tab_trends, tab_themes, tab_evidence, tab_fees, tab_export = st.tabs(
        ["Overview", "Trends & categories", "Themes", "Review evidence", "Fee confusion", "Export"]
    )

    with tab_pulse:
        st.markdown('<div class="panel">', unsafe_allow_html=True)
        st.markdown(outputs["product_pulse"])
        st.markdown('</div>', unsafe_allow_html=True)
        m1, m2, m3 = st.columns(3)
        m1.metric("Reviews analysed", f"{stats.get('analysed_reviews', 0):,}")
        m2.metric("Reviews classified", f"{stats.get('labelled_reviews', 0):,}")
        m3.metric("Analysis batches failed", f"{stats.get('failed_batches', 0):,}")
        if stats.get("analysed_reviews", 0) < stats.get("available_reviews", 0):
            st.info("This is a stratified sample spread across the selected date window, not a classification of every review. Increase the sample size for more evidence.")
    with tab_trends:
        st.markdown("### Review volume over time")
        all_dates = pd.DataFrame({"review_date": [r.get("review_date") for r in reviews]})
        all_dates["review_date"] = pd.to_datetime(all_dates["review_date"], errors="coerce", utc=True)
        all_dates = all_dates.dropna(subset=["review_date"])
        if not all_dates.empty:
            all_dates["Week"] = all_dates["review_date"].dt.to_period("W").astype(str)
            volume = all_dates.groupby("Week").size().rename("All collected reviews")
            st.line_chart(volume, color="#35c995")
        else:
            st.info("Review dates are unavailable, so volume trends cannot be plotted.")

        labels = pd.DataFrame(result.get("review_classifications", []))
        st.markdown("### Which types of reviews are appearing?")
        if not labels.empty:
            labels["review_date"] = pd.to_datetime(labels["review_date"], errors="coerce", utc=True)
            labels = labels.dropna(subset=["review_date"])
            labels["Week"] = labels["review_date"].dt.to_period("W").astype(str)
            category_counts = labels["category"].value_counts().rename_axis("Review type").reset_index(name="Reviews")
            st.bar_chart(category_counts.set_index("Review type"), color="#35c995")
            weekly_categories = labels.pivot_table(index="Week", columns="category", values="review_id", aggfunc="count", fill_value=0)
            st.markdown("### Category movement week by week")
            st.line_chart(weekly_categories)
            st.caption("Category trend counts come from the analysed sample. Overall weekly volume above uses all reviews in the selected date window.")
            st.markdown("### Category breakdown and what it suggests")
            summary = pd.DataFrame(result.get("category_summary", []))
            if not summary.empty:
                st.dataframe(summary.rename(columns={
                    "category": "Review type",
                    "count": "Reviews",
                    "share": "Share of classified sample (%)",
                    "dominant_sentiment": "Main sentiment",
                    "what_reviews_suggest": "What customers appear to be saying",
                }), use_container_width=True, hide_index=True)
            category_options = ["All categories"] + category_counts["Review type"].tolist()
            chosen_category = st.selectbox("Filter individual reviews by type", category_options)
            shown = labels if chosen_category == "All categories" else labels[labels["category"] == chosen_category]
            st.dataframe(shown[["review_date", "category", "sentiment", "rating", "rationale", "review_text"]], use_container_width=True, hide_index=True)
        else:
            st.warning("The model did not return review-level classifications. Run the analysis again with the updated pipeline.")
    with tab_themes:
        themes = result.get("themes", [])
        if themes:
            chart_data = pd.DataFrame([{"Theme": t["theme"], "Supporting reviews": t["review_count"]} for t in themes[:5]]).set_index("Theme")
            st.markdown("#### Theme frequency")
            st.bar_chart(chart_data, color="#35c995")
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
