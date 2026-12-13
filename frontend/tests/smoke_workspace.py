from pathlib import Path
from unittest.mock import patch, Mock
from streamlit.testing.v1 import AppTest

chunk={"document_id":"00000000-0000-0000-0000-000000000001","filename":"booking.pdf","page_number":1,"text":"Booking Service depends on Payment Service.","graph_edge":"booking service → depends on → payment service"}
docs = [{"document_id": chunk["document_id"], "filename":"booking.pdf","chunk_count":1}]
entries = []
def request(method, url, **kw):
    path=url.rsplit("/",1)[-1]
    if path == "documents":
        return Mock(json=lambda: {"documents": list(docs)})
    if method == "DELETE" and path == chunk["document_id"]:
        docs.clear()
        entries.clear()
        return Mock()
    if path == "chat" and method == "GET":
        return Mock(json=lambda: {"entries": list(entries)})
    if path == "chat" and method == "POST":
        assert kw["json"]["mode"] == "graph"
        entry = {"question": kw["json"]["question"], "top_k": kw["json"]["top_k"], "data": {"retrieval_used":"graph","retrieval_requested":"graph","response":{"answer":"Booking depends on Payments."},"retrieved_chunks":[chunk]}}
        entries.append(entry)
        return Mock(json=lambda: entry)
    if path == "compare":
        assert kw["params"]["query"] == "What does Booking depend on?"
        return Mock(json=lambda: {"graph_used":"graph","graph":[chunk],"vector":[chunk]})
    if path == "1":
        return Mock(content=b"\x89PNG\r\n\x1a\n")
    raise AssertionError(url)

def button(at,label):
    return next(b for b in at.button if b.label == label)

with patch("requests.request", side_effect=request):
    at=AppTest.from_file(str(Path(__file__).resolve().parents[1] / "streamlit_app.py")).run()
    assert not at.exception, at.exception
    assert any(e.body=="1 ready" for e in at.caption)
    assert any(e.label=="Advanced" for e in at.expander)
    assert button(at,"Add to library").disabled
    assert at.radio[0].value == "GraphRAG + vector fallback"
    at.chat_input[0].set_value("What does Booking depend on?").run()
    assert not at.exception, at.exception
    assert any(e.body=="Booking depends on Payments." for e in at.markdown)
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "streamlit_app.py")).run()
    assert any(e.body=="Booking depends on Payments." for e in at.markdown)
    button(at,"Compare last question").click().run()
    assert not at.exception, at.exception
    assert any(e.label=="GraphRAG" for e in at.tabs)
    button(at,"Preview page").click().run()
    assert not at.exception, at.exception
    assert any("data:image/png;base64," in node.proto.body for node in at.get("html"))
    button(at,"Close preview").click().run()
    button(at,"Remove PDF").click().run()
    assert button(at,"Remove now")
    button(at,"Cancel").click().run()
    assert len(docs) == 1
    button(at,"Remove PDF").click().run()
    button(at,"Remove now").click().run()
    assert not at.exception, at.exception
    assert not docs and at.chat_input[0].disabled
    assert any("Removed booking.pdf" in e.value for e in at.success)
    assert not at.chat_message
print("Streamlit interaction test passed: library, chat, comparison, source preview and confirmed removal.")
