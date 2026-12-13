from base64 import b64encode
import os
from pathlib import Path

import requests
import streamlit as st


st.set_page_config(page_title="AI Research Assistant", page_icon="📚", layout="wide")
st.html((Path(__file__).parent / "workspace.html").read_text(encoding="utf-8"))

BASE = os.getenv("RESEARCH_BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
TOKEN = os.getenv("RESEARCH_API_TOKEN")
HEADERS = {"Authorization": f"Bearer {TOKEN}"} if TOKEN else {}

for key, default in {"chat": [], "last_upload": {}, "compare_result": None, "preview": None}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def api(method, path, *, timeout=15, **kwargs):
    response = requests.request(method, BASE + path, timeout=timeout, headers=HEADERS, **kwargs)
    response.raise_for_status()
    return response


def error_text(exc):
    if isinstance(exc, requests.HTTPError):
        try:
            detail = exc.response.json().get("detail")
            if isinstance(detail, str):
                return detail
        except ValueError:
            pass
        return f"The backend returned HTTP {exc.response.status_code}."
    return "The request timed out or the backend couldn’t be reached."


try:
    st.session_state.chat = api("GET", "/chat", timeout=5).json()["entries"]
    chat_available = True
except requests.RequestException as exc:
    chat_available = False
    st.session_state.chat = []
    st.warning(f"Couldn’t load saved chat. {error_text(exc)}")


def source_label(chunk):
    return f"{chunk['filename']} · Page {chunk['page_number']}"


def source_card(chunk, key):
    with st.container(border=True):
        st.text(source_label(chunk))
        st.write(chunk["text"])
        if chunk.get("graph_edge"):
            st.caption(f"Graph match: {chunk['graph_edge']}")
        if st.button("Preview page", key=key):
            try:
                result = api("GET", f"/documents/{chunk['document_id']}/pages/{chunk['page_number']}")
                st.session_state.preview = (source_label(chunk), result.content)
            except requests.RequestException as exc:
                st.error(error_text(exc))


with st.sidebar:
    st.subheader("Document library")
    st.caption("Add text-based PDFs. Use sample documents for a shared demo.")
    files = st.file_uploader("Choose PDFs", type=["pdf"], accept_multiple_files=True)
    st.caption("Adding a file sends its text to Gemini for indexing.")
    with st.expander("Advanced"):
        top_k = st.slider("Evidence passages", 1, 10, 3)
        build_graph = st.checkbox("Index relationships for GraphRAG", value=True)

    if st.button("Add to library", disabled=not files, type="primary", width="stretch"):
        st.session_state.last_upload = {}
        for file in files:
            with st.status(f"Indexing {file.name}…", expanded=False) as progress:
                try:
                    result = api(
                        "POST", "/upload", timeout=180,
                        files={"file": (file.name, file.getvalue(), "application/pdf")},
                        data={"graph_index": str(build_graph).lower()},
                    ).json()
                    if result.get("upload_status") == "duplicate":
                        existing = result["filename"]
                        st.session_state.last_upload[file.name] = ("Already in library", existing)
                        progress.update(label=f"Already in library: {existing}", state="complete")
                        continue
                    graph_status = {
                        "indexed": f"{result['graph_edges']} relationships indexed",
                        "off": "Vector search only",
                        "no_relationships": "No graph relationships found",
                        "unavailable": "Graph indexing failed; vector search still works",
                    }.get(result.get("graph_status"), "")
                    st.session_state.last_upload[file.name] = ("Ready", graph_status)
                    progress.update(label=f"Ready: {file.name}", state="complete")
                except requests.RequestException as exc:
                    st.session_state.last_upload[file.name] = ("Couldn’t index", error_text(exc))
                    progress.update(label=f"Couldn’t index: {file.name}", state="error")
    st.divider()
    try:
        documents = api("GET", "/documents", timeout=5).json()["documents"]
        connected = True
    except requests.RequestException as exc:
        documents, connected = [], False
        st.warning(error_text(exc))
    if connected:
        st.caption(f"{len(documents)} ready")
    if removed := st.session_state.pop("removed_notice", None):
        st.success(removed)
    for row in documents:
        st.text(row["filename"])
        st.caption(f"Ready · {row['chunk_count']} passages")
        doc_id = row["document_id"]
        if st.session_state.get("remove_document") == doc_id:
            st.warning("Remove this PDF and its indexed passages? Your original file is unchanged.")
            confirm, cancel = st.columns(2)
            if confirm.button("Remove now", key=f"confirm-{doc_id}"):
                try:
                    api("DELETE", f"/documents/{doc_id}", timeout=30)
                except requests.RequestException as exc:
                    st.error(error_text(exc))
                else:
                    chat = st.session_state.chat
                    kept = [
                        entry for entry in chat
                        if all(chunk["document_id"] != doc_id for chunk in entry["data"]["retrieved_chunks"])
                    ]
                    st.session_state.chat = kept
                    st.session_state.compare_result = None
                    st.session_state.preview = None
                    st.session_state.last_upload.pop(row["filename"], None)
                    st.session_state.remove_document = None
                    suffix = " Answers that used it were cleared." if len(kept) != len(chat) else ""
                    st.session_state.removed_notice = f"Removed {row['filename']}." + suffix
                    st.rerun()
            if cancel.button("Cancel", key=f"cancel-{doc_id}"):
                st.session_state.remove_document = None
                st.rerun()
        elif st.button("Remove PDF", key=f"remove-{doc_id}", help=f"Remove {row['filename']} from the library"):
            st.session_state.remove_document = doc_id
            st.rerun()
    for name, (state, detail) in st.session_state.last_upload.items():
        if state == "Already in library":
            st.info(f"{name} is already in the library as {detail}. No copy added.")
        elif state != "Ready":
            st.error(f"{name}: {state}. {detail}")
        elif detail:
            st.caption(f"{name}: {detail}")

with st.sidebar:
    with st.expander("Chat history"):
        st.caption("The last 50 answers are saved on this workspace’s disk. Answers are still based on each question and the PDFs, not previous messages.")
        if st.session_state.get("clear_chat_confirm"):
            st.warning("Clear all saved questions and answers? Your PDFs will stay.")
            actions = st.columns(2)
            if actions[0].button("Clear now"):
                try:
                    api("DELETE", "/chat")
                except requests.RequestException as exc:
                    st.error(error_text(exc))
                else:
                    st.session_state.clear_chat_confirm = False
                    st.session_state.chat = []
                    st.session_state.compare_result = None
                    st.session_state.preview = None
                    st.rerun()
            if actions[1].button("Keep chat"):
                st.session_state.clear_chat_confirm = False
                st.rerun()
        elif st.button("Clear chat", disabled=not chat_available or not st.session_state.chat):
            st.session_state.clear_chat_confirm = True
            st.rerun()

st.caption("WORKSPACE / DOCUMENT Q&A")
st.title("Ask your documents")
st.write("Find answers across your PDFs and check the pages behind them.")

with st.sidebar.expander("Compare retrieval"):
    st.caption("Compare the passages both methods find for the same question. This does not generate extra answers.")
    modes = {"GraphRAG + vector fallback": "graph", "Vector search": "vector"}
    mode = modes[st.radio("Use for answers", list(modes))]
    last_chat = st.session_state.chat[-1] if st.session_state.chat else None
    if st.button("Compare last question", disabled=not last_chat or not connected):
        try:
            comparison = api("GET", "/compare", timeout=45, params={"query": last_chat["question"], "top_k": last_chat["top_k"]}).json()
            st.session_state.compare_result = (last_chat["question"], comparison)
        except requests.RequestException as exc:
            st.error(error_text(exc))
    if st.session_state.compare_result:
        question, comparison = st.session_state.compare_result
        st.text(question)
        for tab, key in zip(st.tabs(["Vector search", "GraphRAG"]), ["vector", "graph"]):
            with tab:
                if key == "graph" and comparison["graph_used"] != "graph":
                    st.caption("No graph match; used vector search.")
                for chunk in comparison[key]:
                    st.text(source_label(chunk))
                    st.caption(chunk["text"][:220])

if not documents and not st.session_state.chat:
    with st.container(border=True):
        st.subheader("Start with a PDF")
        st.write("Add documents in the library. When they’re ready, ask a question here.")

question = st.chat_input("Ask about your uploaded PDFs…", disabled=not connected or not documents or not chat_available, max_chars=4000)
if question and question.strip():
    try:
        with st.spinner("Finding evidence and writing an answer…"):
            entry = api("POST", "/chat", json={"question": question, "mode": mode, "top_k": top_k}, timeout=75).json()
        st.session_state.preview = None
        st.session_state.compare_result = None
        st.session_state.chat = [*st.session_state.chat, entry][-50:]
        st.rerun()
    except requests.RequestException as exc:
        st.error(error_text(exc))

for i, entry in enumerate(st.session_state.chat):
    data = entry["data"]
    with st.chat_message("user"):
        st.write(entry["question"])
    with st.chat_message("assistant"):
        st.write(data["response"]["answer"])
        if data["retrieval_used"] == "graph":
            st.caption("GraphRAG evidence · may include vector results")
        elif data["retrieval_requested"] == "graph":
            st.caption("No graph match · used vector search")
        else:
            st.caption("Vector search")
        with st.expander("Source passages", expanded=i == len(st.session_state.chat) - 1):
            for j, chunk in enumerate(data["retrieved_chunks"]):
                source_card(chunk, f"source-{i}-{j}")

@st.dialog("Source preview", width="large", dismissible=False)
def show_preview(label, png):
    st.text(label)
    # Embed the trusted PNG bytes; the browser need not fetch a Streamlit media URL.
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):
        st.error("The server did not return a valid page image.")
    else:
        encoded = b64encode(png).decode("ascii")
        st.html(
            f'<img src="data:image/png;base64,{encoded}" alt="Original PDF page" '
            'style="display:block;width:100%;height:auto;border:1px solid #d9e1e7;border-radius:6px">'
        )
        st.caption("Original PDF page")
    if st.button("Close preview"):
        st.session_state.preview = None
        st.rerun()


if st.session_state.preview:
    show_preview(*st.session_state.preview)
