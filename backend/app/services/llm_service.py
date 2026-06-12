import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def build_rag_prompt(query: str, retrieved_chunks: list[dict]) -> str:
    context_parts = []

    for chunk in retrieved_chunks:
        context_parts.append(
            f"""
Source: {chunk.get('filename', 'unknown')}, Page {chunk['page_number']}, Chunk {chunk['chunk_id']}
Text:
{chunk['text']}
"""
        )

    context = "\n---\n".join(context_parts)

    return f"""
You are an AI research assistant.

Answer the user's question using ONLY the provided context.

Rules:
- Do not use outside knowledge.
- If the answer is not present, say: "I could not find enough information in the uploaded documents."
- Add citations in this format: [filename, Page X, Chunk Y].
- Keep the answer concise and clear.

User Question:
{query}

Context:
{context}

Answer:
"""


def generate_answer(query: str, retrieved_chunks: list[dict]) -> dict:
    prompt = build_rag_prompt(query, retrieved_chunks)

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )

        answer = response.text

    except Exception as e:
        answer = f"LLM generation failed: {str(e)}"

    citations = [
        {
            "filename": chunk.get("filename", "unknown"),
            "page_number": chunk["page_number"],
            "chunk_id": chunk["chunk_id"],
            "distance": chunk["distance"]
        }
        for chunk in retrieved_chunks
    ]

    return {
        "answer": answer,
        "citations": citations
    }