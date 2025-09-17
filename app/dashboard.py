"""CRL QA Dashboard - Phase 0"""
import streamlit as st

st.set_page_config(
    page_title="CRL-QA Workbench",
    page_icon="📄",
    layout="wide"
)

st.title("CRL-QA Workbench")
st.info("Phase 0: Project skeleton ready. Sprint 1 will add parsing functionality.")

with st.sidebar:
    st.header("Navigation")
    page = st.radio("Select", ["Upload", "Review", "Metrics"])

if page == "Upload":
    st.header("Upload CRL")
    uploaded_file = st.file_uploader("Choose a PDF", type="pdf")
    if uploaded_file:
        st.success(f"Uploaded: {uploaded_file.name}")
elif page == "Review":
    st.header("Review Extractions")
    st.write("Coming in Sprint 2...")
else:
    st.header("Metrics")
    st.write("Coming in Sprint 3...")
