import json
import pandas as pd
import streamlit as st

from src.pipeline import analyze_reviews, build_outputs, check_ollama, filter_recent_reviews, load_reviews_from_db, prepare_uploaded_reviews

st.set_page_config(page_title="Groww Review Pulse", page_icon="📊", layout="wide")
st.title("Groww Review Pulse")
st.caption("Public Groww Play Store reviews analysed locally with Ollama.")

with st.sidebar:
    st.header("Analysis settings")
    base_url = st.text_input("Ollama URL", "http://localhost:11434")
    model = st.text_input("Ollama model", "qwen2.5:7b")
    weeks = st.slider("Review window (weeks)", 1, 12, 12)
    source = st.radio("Review source", ["Local automatic database", "Upload CSV"])

reachable = check_ollama(base_url)
st.write("Ollama:", "Connected" if reachable else "Not reachable — start Ollama first.")
reviews = []

if source == "Local automatic database":
    df = load_reviews_from_db()
    if df.empty:
        st.warning("No local database yet. Run: python scripts/fetch_reviews.py --count 200")
    else:
        st.success(f"{len(df)} reviews stored locally.")
        st.dataframe(df.head(10), use_container_width=True)
        reviews = filter_recent_reviews(df, weeks)
else:
    uploaded = st.file_uploader("Upload review CSV", type=["csv"])
    if uploaded:
        raw = pd.read_csv(uploaded)
        cols = list(raw.columns)
        st.dataframe(raw.head(5), use_container_width=True)
        text_col = st.selectbox("Review text column", cols)
        date_col = st.selectbox("Date column (optional)", ["—"] + cols)
        rating_col = st.selectbox("Rating column (optional)", ["—"] + cols)
        author_col = st.selectbox("Author column (optional)", ["—"] + cols)
        if st.button("Prepare uploaded reviews"):
            st.session_state["uploaded_reviews"] = prepare_uploaded_reviews(
                raw, text_col, None if date_col == "—" else date_col,
                None if rating_col == "—" else rating_col,
                None if author_col == "—" else author_col, weeks
            )
        reviews = st.session_state.get("uploaded_reviews", [])

st.metric("Reviews in selected window", len(reviews))
if st.button("Analyse with local Ollama", type="primary", disabled=(not reachable or not reviews)):
    with st.spinner("Analysing reviews locally..."):
        try:
            result = analyze_reviews(reviews, base_url, model)
            st.session_state["result"] = result
            st.session_state["outputs"] = build_outputs(result, reviews)
        except Exception as exc:
            st.error(f"Analysis failed: {exc}")

if "result" in st.session_state:
    result = st.session_state["result"]
    outputs = st.session_state["outputs"]
    st.divider()
    st.header("Weekly Product Pulse")
    st.write(outputs["product_pulse"])
    st.subheader("Top themes")
    st.dataframe(pd.DataFrame(result.get("themes", [])[:3]), use_container_width=True)
    st.subheader("Verbatim quotes (checked against source reviews)")
    for quote in outputs["verified_quotes"]:
        st.info(quote)
    st.subheader("Recurring fee / charge confusion")
    st.write(result.get("fee_confusion", "Not identified."))
    st.warning("A verified customer-facing fee explainer is not yet implemented. It needs official Groww source links and factual checks.")
    approved = st.checkbox("I have reviewed and approve this report.")
    if approved:
        st.download_button("Download Markdown report", outputs["markdown"], file_name="groww_product_pulse.md", mime="text/markdown")
        st.download_button("Download JSON", json.dumps(result, indent=2, ensure_ascii=False), file_name="groww_product_pulse.json", mime="application/json")

st.caption("Human approval is required before export. This prototype does not send emails.")
