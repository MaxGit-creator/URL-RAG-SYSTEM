# modules/retriever.py

import os
import weaviate
import weaviate.classes as wvc
from weaviate.classes.query import MetadataQuery
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv
from modules.config import get_secret

load_dotenv()

# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────
COLLECTION_NAME = "WebPage"
EMBEDDING_MODEL = "all-mpnet-base-v2"
TOP_K = 5  # number of chunks to retrieve

# Load model once at module level
# _retriever_model = SentenceTransformer(EMBEDDING_MODEL)

_retriever_model = None


def get_model():
    global _retriever_model
    if _retriever_model is None:
        _retriever_model = SentenceTransformer(EMBEDDING_MODEL)
    return _retriever_model


def embed_query(query: str) -> list[float]:
    model = get_model()
    embedding = model.encode(query, normalize_embeddings=True)
    return embedding.tolist()



# ─────────────────────────────────────────────
# FUNCTION 2 — Connect to Weaviate Cloud
# ─────────────────────────────────────────────
def connect_weaviate():
    """
    Connects to Weaviate Cloud using credentials
    from .env file. Returns the client object.
    """
    from modules.config import get_secret

    weaviate_url     = get_secret("WEAVIATE_URL")
    weaviate_api_key = get_secret("WEAVIATE_API_KEY")

    if not weaviate_url or not weaviate_api_key:
        raise ValueError(
            "WEAVIATE_URL or WEAVIATE_API_KEY missing from .env"
        )

    client = weaviate.connect_to_weaviate_cloud(
    cluster_url=weaviate_url,
    auth_credentials=wvc.init.Auth.api_key(weaviate_api_key),
    skip_init_checks=True
)

    if not client.is_ready():
        raise ConnectionError(
            "Weaviate Cloud is not ready. Check credentials."
        )

    return client


# ─────────────────────────────────────────────
# FUNCTION 3 — Retrieve top-k chunks (MAIN)
# ─────────────────────────────────────────────
def retrieve_chunks(query: str, top_k: int = TOP_K) -> list[dict]:
    """
    Master function that:
    1. Embeds the user query locally
    2. Searches Weaviate for similar chunks
    3. Returns top-k chunks with similarity scores
    """

    # Step 1 — Embed the query
    query_vector = embed_query(query)

    # Step 2 — Connect to Weaviate
    client = connect_weaviate()

    try:
        collection = client.collections.get(COLLECTION_NAME)

        # Step 3 — Perform vector similarity search
        results = collection.query.near_vector(
            near_vector=query_vector,
            limit=top_k,
            return_metadata=MetadataQuery(distance=True)
        )

        # Step 4 — Format results
        retrieved = []
        for obj in results.objects:
            # Convert cosine distance → similarity score
            # distance = 0.0 → identical (best)
            # distance = 1.0 → completely different
            # similarity = 1 - distance (higher = better)
            distance = obj.metadata.distance
            similarity = round(1 - distance, 4)

            retrieved.append({
                "text": obj.properties["text"],
                "url": obj.properties["url"],
                "chunk_index": obj.properties["chunk_index"],
                "char_count": obj.properties["char_count"],
                "similarity": similarity,
                "distance": round(distance, 4)
            })

        # Sort by similarity descending (most relevant first)
        retrieved.sort(key=lambda x: x["similarity"], reverse=True)

        return retrieved

    finally:
        client.close()


# # ─────────────────────────────────────────────
# # QUICK TEST — run this file directly to test
# ─────────────────────────────────────────────
# if __name__ == "__main__":
#     import sys
#     sys.path.append(os.path.dirname(
#         os.path.dirname(os.path.abspath(__file__))))

#     test_query = "What are the main applications of artificial intelligence?"
#     print(f"🔍 Query: {test_query}\n")

#     chunks = retrieve_chunks(test_query, top_k=5)

#     print(f"✅ Retrieved {len(chunks)} chunks\n")
#     print("=" * 60)

#     for i, chunk in enumerate(chunks):
#         print(f"\n📄 Chunk {i + 1}")
#         print(f"   Similarity  : {chunk['similarity']}")
#         print(f"   Distance    : {chunk['distance']}")
#         print(f"   Chunk index : {chunk['chunk_index']}")
#         print(f"   Char count  : {chunk['char_count']}")
#         print(f"   Text preview:")
#         print(f"   {chunk['text'][:300]}")
#         print("-" * 60)
