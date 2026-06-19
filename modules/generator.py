# modules/generator.py

import os
from groq import Groq
from dotenv import load_dotenv
from modules.config import get_secret


load_dotenv()

# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────
GROQ_MODEL  = "llama-3.3-70b-versatile"
MAX_TOKENS  = 1024
TEMPERATURE = 0.2   # low = focused, factual answers


# ─────────────────────────────────────────────
# FUNCTION 1 — Build the prompt
# ─────────────────────────────────────────────
def build_prompt(question: str, chunks: list[dict]) -> str:
    """
    Builds a structured prompt that:
    - Injects all retrieved chunks as context
    - Appends the user question at the end
    """

    # Build context block from chunks
    context_blocks = []
    for i, chunk in enumerate(chunks):
        context_blocks.append(
            f"--- Chunk {i + 1} (similarity: {chunk['similarity']}) ---\n"
            f"{chunk['text']}"
        )
    context = "\n\n".join(context_blocks)

    # Build full prompt
    prompt = f"""CONTEXT:
{context}

QUESTION:
{question}

ANSWER:"""

    return prompt


# ─────────────────────────────────────────────
# FUNCTION 2 — Generate answer (MAIN)
# ─────────────────────────────────────────────
def generate_answer(question: str, chunks: list[dict]) -> str:
    """
    Master function that:
    1. Validates inputs
    2. Builds structured prompt
    3. Calls LLaMA 3.3 70B via Groq
    4. Returns clean answer string
    """

    # Step 1 — Validate inputs
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not chunks:
        raise ValueError("No chunks provided to generate answer from.")

    # Step 2 — Build prompt
    prompt = build_prompt(question, chunks)

    # Step 3 — Initialize Groq client
    client = Groq(api_key=get_secret("GROQ_API_KEY"))

    # Step 4 — Generate answer
    response = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a precise RAG assistant. "
                    "Answer ONLY from the provided context. "
                    "If the answer is not in the context, say: "
                    "'I couldn't find that information on this page.' "
                    "Never hallucinate or use outside knowledge. "
                    "Be concise and direct."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=TEMPERATURE,
        max_tokens=MAX_TOKENS,
    )

    # Step 5 — Extract and return answer
    answer = response.choices[0].message.content.strip()
    return answer


# # ─────────────────────────────────────────────
# # QUICK TEST — run this file directly to test
# # ─────────────────────────────────────────────
# if __name__ == "__main__":
#     import sys
#     sys.path.append(os.path.dirname(
#         os.path.dirname(os.path.abspath(__file__))))

#     from modules.retriever import retrieve_chunks

#     # Test question
#     test_question = "What are the main applications of artificial intelligence?"
#     print(f"❓ Question: {test_question}\n")

#     # Step 1 — Retrieve relevant chunks
#     print("🔍 Retrieving relevant chunks...")
#     chunks = retrieve_chunks(test_question, top_k=5)
#     print(f"✅ Retrieved {len(chunks)} chunks\n")

#     # Step 2 — Generate answer
#     print("🤖 Generating answer with LLaMA 3.3 70B via Groq...\n")
#     answer = generate_answer(test_question, chunks)

#     print("=" * 60)
#     print("📝 ANSWER:")
#     print("=" * 60)
#     print(answer)
#     print("=" * 60)

#     # Step 3 — Show supporting chunks
#     print("\n📚 SUPPORTING CHUNKS:")
#     print("-" * 60)
#     for i, chunk in enumerate(chunks):
#         print(f"\nChunk {i + 1} | Similarity: {chunk['similarity']}")
#         print(f"Preview: {chunk['text'][:200]}...")
#         print("-" * 60)