import requests
import streamlit as st

BACKEND_URL = "http://127.0.0.1:8000"

st.set_page_config(
    page_title="AI Research Assistant",
    page_icon="📚",
    layout="wide"
)

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []


def check_backend_health() -> bool:
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False


def upload_pdf(uploaded_file):
    files = {
        "file": (
            uploaded_file.name,
            uploaded_file.getvalue(),
            "application/pdf"
        )
    }

    return requests.post(f"{BACKEND_URL}/upload", files=files)


def ask_question(query: str, top_k: int):
    return requests.get(
        f"{BACKEND_URL}/ask",
        params={"query": query, "top_k": top_k},
        timeout=60
    )


st.title("📚 AI Research Assistant")
st.write("Upload PDFs and ask questions across your documents.")

if check_backend_health():
    st.success("Backend connected")
else:
    st.error("Backend is not running. Start FastAPI first.")

with st.sidebar:
    st.header("Upload Documents")

    uploaded_file = st.file_uploader("Upload a PDF", type=["pdf"])

    if uploaded_file is not None:
        if st.button("Process PDF"):
            with st.spinner("Uploading, chunking, embedding, and storing PDF..."):
                response = upload_pdf(uploaded_file)

            if response.status_code == 200:
                data = response.json()
                st.success("PDF processed successfully!")

                st.write("**Filename:**", data["filename"])
                st.write("**Pages:**", data["page_count"])
                st.write("**Chunks:**", data["chunk_count"])
                st.write("**Embedding dimension:**", data["embedding_dimension"])
            else:
                st.error(response.text)

    st.divider()

    top_k = st.slider("Chunks to retrieve", 1, 10, 3)

    if st.button("Clear Chat"):
        st.session_state.chat_history = []
        st.rerun()


st.subheader("Ask your documents")

query = st.chat_input("Ask a question about your uploaded PDFs...")

if query:
    with st.spinner("Searching documents and generating answer..."):
        response = ask_question(query, top_k)

    if response.status_code == 200:
        data = response.json()

        answer = data["response"]["answer"]
        citations = data["response"]["citations"]
        retrieved_chunks = data["retrieved_chunks"]

        st.session_state.chat_history.append({
            "query": query,
            "answer": answer,
            "citations": citations,
            "retrieved_chunks": retrieved_chunks
        })
    else:
        st.error(response.text)


for chat in st.session_state.chat_history:
    with st.chat_message("user"):
        st.write(chat["query"])

    with st.chat_message("assistant"):
        st.write(chat["answer"])

        st.markdown("### Sources")

        for citation in chat["citations"]:
            st.markdown(
                f"""
                - **File:** `{citation.get("filename", "unknown")}`  
                  **Page:** {citation["page_number"]} | **Chunk:** {citation["chunk_id"]} | **Distance:** {round(citation["distance"], 4)}
                """
            )

        with st.expander("View retrieved chunks"):
            for chunk in chat["retrieved_chunks"]:
                st.markdown(
                    f"""
                    **File:** `{chunk.get("filename", "unknown")}`  
                    **Page:** {chunk["page_number"]}  
                    **Chunk:** {chunk["chunk_id"]}  
                    **Distance:** {round(chunk["distance"], 4)}
                    """
                )
                st.write(chunk["text"])
                st.divider()