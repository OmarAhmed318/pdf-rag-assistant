"""Streamlit client for the PDF RAG Assistant API running on Kaggle."""
import os

import requests
import streamlit as st


def get_config(name: str) -> str:
    """Read config from Streamlit secrets first, then environment variables."""
    try:
        value = st.secrets.get(name)
    except FileNotFoundError:  # no .streamlit/secrets.toml present
        value = None
    return (value or os.environ.get(name, "")).strip()


st.set_page_config(page_title="PDF RAG Assistant", page_icon="📄")
st.title("PDF RAG Assistant")

api_url = get_config("RAG_API_URL")
api_key = get_config("RAG_API_KEY")

with st.sidebar:
    st.header("Connection")
    api_url = st.text_input("API URL (ngrok)", value=api_url, help="Printed by the Kaggle notebook on startup").rstrip("/")
    api_key = st.text_input("API key", value=api_key, type="password")

if not api_url or not api_key:
    st.info("Set the API URL and API key in the sidebar, or in .streamlit/secrets.toml.")
    st.stop()

headers = {"Authorization": f"Bearer {api_key}"}

if "pdf_ready" not in st.session_state:
    st.session_state.pdf_ready = False

st.subheader("1. Upload a PDF")
uploaded_file = st.file_uploader("Choose a PDF file", type=["pdf"])

if uploaded_file is not None and st.button("Process PDF"):
    with st.spinner("Uploading and indexing PDF..."):
        try:
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
            response = requests.post(f"{api_url}/upload_pdf", files=files, headers=headers, timeout=180)
            if response.ok:
                st.session_state.pdf_ready = True
                st.success(f"PDF split into {response.json()['num_chunks']} chunks. Ask away.")
            else:
                st.error(f"Error {response.status_code}: {response.text}")
        except requests.exceptions.RequestException as e:
            st.error(f"Connection failed: {e}")

st.subheader("2. Ask a question")
question = st.text_input("Ask a question about the uploaded document:")

if st.button("Ask") and question:
    if not st.session_state.pdf_ready:
        st.warning("Please upload and process a PDF first.")
    else:
        with st.spinner("Thinking..."):
            try:
                response = requests.post(f"{api_url}/ask", json={"question": question}, headers=headers, timeout=120)
                if response.ok:
                    data = response.json()
                    st.subheader("Answer")
                    st.write(data["answer"])
                    with st.expander("Sources (retrieved chunks)"):
                        for i, src in enumerate(data["sources"], 1):
                            st.markdown(f"**Chunk {i}:** {src}")
                else:
                    st.error(f"Error {response.status_code}: {response.text}")
            except requests.exceptions.RequestException as e:
                st.error(f"Connection failed: {e}")
