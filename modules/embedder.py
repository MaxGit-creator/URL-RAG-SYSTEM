# modules/embedder.py

import os
import time
import weaviate
import weaviate.classes as wvc
from weaviate.classes.config import Property, DataType
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────
COLLECTION_NAME = "WebPage"
EMBEDDING_MODEL = "all-mpnet-base-v2"
EMBEDDING_DIM = 768
BATCH_SIZE = 10  # chunks per batch

# Load model once at module level
# _embedder_model = SentenceTransformer(EMBEDDING_MODEL)
_embedder_model = None


def get_model():
    global _embedder_model
    if _embedder_model is None:
        _embedder_model = SentenceTransformer(EMBEDDING_MODEL)
    return _embedder_model


# ─────────────────────────────────────────────
# FUNCTION 1 — Get embedding for a single text
# ─────────────────────────────────────────────
def get_embedding(text: str) -> list[float]:
    """
    Generates embedding locally using sentence-transformers.
    Model: all-mpnet-base-v2 → 768 dimensions.
    No API key. No quota. Runs fully on your machine.
    """
    model = get_model()
    embedding = model.encode(text, normalize_embeddings=True)
    return embedding.tolist()

# ─────────────────────────────────────────────
# FUNCTION 2 — Connect to Weaviate Cloud
# ─────────────────────────────────────────────
def connect_weaviate():
    """
    Connects to Weaviate Cloud using credentials
    from .env file. Returns the client object.
    """
    weaviate_url = os.getenv("WEAVIATE_URL")
    weaviate_api_key = os.getenv("WEAVIATE_API_KEY")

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
            "Weaviate Cloud is not ready. Check credentials.")

    print("✅ Connected to Weaviate Cloud")
    return client


# ─────────────────────────────────────────────
# FUNCTION 3 — Create fresh collection
# ─────────────────────────────────────────────
def create_collection(client) -> None:
    """
    Deletes existing WebPage collection if present
    and creates a fresh one with correct schema.
    """

    # Delete if already exists
    if client.collections.exists(COLLECTION_NAME):
        client.collections.delete(COLLECTION_NAME)
        print(f"🗑️  Deleted existing '{COLLECTION_NAME}' collection")

    # Create fresh collection
    client.collections.create(
        name=COLLECTION_NAME,
        properties=[
            Property(name="text",        data_type=DataType.TEXT),
            Property(name="url",         data_type=DataType.TEXT),
            Property(name="chunk_index", data_type=DataType.INT),
            Property(name="char_count",  data_type=DataType.INT),
        ]
    )
    print(f"✅ Created fresh '{COLLECTION_NAME}' collection")


# ─────────────────────────────────────────────
# FUNCTION 4 — Store all chunks (main function)
# ─────────────────────────────────────────────
def store_chunks(chunks: list[dict]) -> int:
    """
    Master function that:
    1. Connects to Weaviate Cloud
    2. Creates fresh collection
    3. Embeds each chunk with retry logic
    4. Stores text + metadata + vector
    5. Returns total stored count
    """

    client = connect_weaviate()

    try:
        # Step 1 — Create fresh collection
        create_collection(client)

        collection = client.collections.get(COLLECTION_NAME)
        total_stored = 0

        # Step 2 — Process chunks in batches
        for batch_start in range(0, len(chunks), BATCH_SIZE):
            batch = chunks[batch_start: batch_start + BATCH_SIZE]

            with collection.batch.dynamic() as batch_writer:
                for chunk in batch:

                    # Retry logic — up to 3 attempts per chunk
                    vector = None
                    for attempt in range(3):
                        try:
                            vector = get_embedding(chunk["text"])
                            break  # success — exit retry loop
                        except Exception as e:
                            error_msg = str(e)
                            if "503" in error_msg or "UNAVAILABLE" in error_msg:
                                wait_time = 10 * (attempt + 1)
                                print(f"⚠️  Embedding unavailable. "
                                      f"Retrying in {wait_time}s "
                                      f"(attempt {attempt + 1}/3)...")
                                time.sleep(wait_time)
                            elif "429" in error_msg or "RATE" in error_msg.upper():
                                print(f"⚠️  Rate limit hit. "
                                      f"Waiting 30s (attempt {attempt + 1}/3)...")
                                time.sleep(30)
                            else:
                                raise  # unknown error — don't retry

                    if vector is None:
                        print(f"❌ Skipping chunk {chunk['chunk_index']} "
                              f"after 3 failed attempts")
                        continue

                    batch_writer.add_object(
                        properties={
                            "text": chunk["text"],
                            "url": chunk["url"],
                            "chunk_index": chunk["chunk_index"],
                            "char_count": chunk["char_count"],
                        },
                        vector=vector
                    )
                    total_stored += 1

            print(f"📦 Stored batch {batch_start // BATCH_SIZE + 1} "
                  f"({min(batch_start + BATCH_SIZE, len(chunks))}"
                  f"/{len(chunks)} chunks)")

            # Small delay between batches
            if batch_start + BATCH_SIZE < len(chunks):
                time.sleep(0.5)

        print(f"\n✅ Total chunks stored in Weaviate: {total_stored}")
        return total_stored

    finally:
        client.close()
        print("🔒 Weaviate connection closed")


# # ─────────────────────────────────────────────
# # QUICK TEST — run this file directly to test
# # ─────────────────────────────────────────────
# if __name__ == "__main__":
#     import sys
#     sys.path.append(os.path.dirname(
#         os.path.dirname(os.path.abspath(__file__))))

#     from modules.scraper import scrape_url
#     from modules.chunker import chunk_text

#     test_url = "https://en.wikipedia.org/wiki/Artificial_intelligence"
#     print(f"Scraping: {test_url}\n")

#     # Step 1 — Scrape
#     text = scrape_url(test_url)
#     print(f"✅ Scraped {len(text)} characters\n")

#     # Step 2 — Chunk
#     chunks = chunk_text(text, test_url)
#     print(f"✅ Created {len(chunks)} chunks\n")

#     # Step 3 — Embed + Store
#     total = store_chunks(chunks)
#     print(f"\n🎉 Pipeline test complete — {total} chunks in Weaviate Cloud!")
