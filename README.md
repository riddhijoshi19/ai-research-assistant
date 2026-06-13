# 📚 AI Research Assistant

A multi-document Retrieval-Augmented Generation (RAG) system that enables users to upload PDFs, perform semantic search, and receive citation-backed answers generated using Google's Gemini models.

---

## 🚀 Features

✅ Upload and process PDF documents

✅ Extract and chunk document content

✅ Generate vector embeddings using Gemini Embeddings

✅ Store embeddings in ChromaDB

✅ Perform semantic similarity search

✅ Retrieve relevant document chunks

✅ Generate citation-backed answers with Gemini

✅ Multi-document retrieval support

✅ Streamlit-based user interface

---

## 🏗️ Architecture

```text
PDF Upload
    │
    ▼
PyMuPDF Text Extraction
    │
    ▼
Recursive Text Chunking
    │
    ▼
Gemini Embeddings
    │
    ▼
ChromaDB Vector Store
    │
    ▼
Similarity Search
    │
    ▼
Relevant Chunks Retrieval
    │
    ▼
Gemini 2.5 Flash
    │
    ▼
Answer + Citations
```

---

## 🛠️ Tech Stack

### Backend

* FastAPI
* Python

### AI / RAG

* Gemini 2.5 Flash
* Gemini Embeddings
* ChromaDB
* LangChain Text Splitters

### Document Processing

* PyMuPDF

### Frontend

* Streamlit

---

## 📂 Project Structure

```text
backend/
│
├── app/
│   ├── api/
│   ├── services/
│   ├── db/
│   └── storage/
│
└── requirements.txt

frontend/
│
├── streamlit_app.py
└── requirements.txt
```

---

## 🔍 Example Workflow

1. Upload one or more PDFs
2. Documents are parsed and chunked
3. Gemini generates embeddings
4. Embeddings are stored in ChromaDB
5. User asks a question
6. Relevant chunks are retrieved
7. Gemini generates a grounded answer
8. Citations are returned with the response

---

## 📈 Future Improvements

* User Authentication
* PostgreSQL Metadata Registry
* Hybrid Search (Keyword + Vector)
* Conversational Memory
* Source Comparison Across Documents
* Cloud Deployment
* LangChain Refactor

---

## 🎯 Key Concepts Demonstrated

* Retrieval-Augmented Generation (RAG)
* Vector Databases
* Semantic Search
* Embedding Models
* Chunking Strategies
* Similarity Search
* Prompt Engineering
* LLM Grounding
* FastAPI Development

---

## 👨‍💻 Author

Riddhi Joshi

AI & Data Science Engineer

Mumbai, India
