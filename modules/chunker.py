from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50

#Metadata for each chunks
def build_chunk_metadata(chunk: str, index: int, url: str) -> dict:
    """
    Attaches metadata to each chunk so we know
    where it came from and what position it holds.
    """
    return {
        "text": chunk,
        "url": url,
        "chunk_index": index,
        "char_count": len(chunk)
    }

#Main Function
def chunk_text(text: str, url: str) -> list[dict]:
     # Step 1 — Validate input
    if not text or len(text.strip()) < 50:
        raise ValueError("Text is too short to chunk meaningfully.")

    # Step 2 — Initialize the splitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
        is_separator_regex=False
    )

    # Step 3 — Split the text
    raw_chunks = splitter.split_text(text)

    #Step 4 — Filter out tiny/useless chunks
    valid_chunks = [
        chunk for chunk in raw_chunks
        if len(chunk.strip()) > 30
    ]

     #Step 5 — Attach metadata to each chunk
    chunks_with_metadata = [
        build_chunk_metadata(chunk, index, url)
        for index, chunk in enumerate(valid_chunks)
    ]

    if not chunks_with_metadata:
        raise ValueError("No valid chunks could be created from this text.")

    return chunks_with_metadata



#QUICK TEST — run this file directly to test

# if __name__ == "__main__":

#     # Import scraper to get real text for testing
#     import sys
#     import os
#     sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
#     from modules.scraper import scrape_url

#     test_url = "https://www.britannica.com/topic/list-of-serial-killers-2026519"
#     print(f"Scraping: {test_url}\n")

#     # Get clean text from scraper
#     text = scrape_url(test_url)
#     print(f"✅ Scraped {len(text)} characters\n")

#     # Chunk the text
#     chunks = chunk_text(text, test_url)

#     # Display results
#     print(f"✅ Total chunks created : {len(chunks)}")
#     print(f"✅ Avg chunk size       : {sum(c['char_count'] for c in chunks) // len(chunks)} chars")
#     print(f"✅ Smallest chunk       : {min(c['char_count'] for c in chunks)} chars")
#     print(f"✅ Largest chunk        : {max(c['char_count'] for c in chunks)} chars")

#     print("\n--- Sample Chunk 0 ---")
#     print(f"Index : {chunks[0]['chunk_index']}")
#     print(f"Chars : {chunks[0]['char_count']}")
#     print(f"Text  : {chunks[0]['text'][:300]}")

#     print("\n--- Sample Chunk 1 ---")
#     print(f"Index : {chunks[1]['chunk_index']}")
#     print(f"Chars : {chunks[1]['char_count']}")
#     print(f"Text  : {chunks[1]['text'][:300]}")

#     print("\n--- Overlap check ---")
#     print("End of chunk 0   :", chunks[0]['text'][-60:])
#     print("Start of chunk 1 :", chunks[1]['text'][:60])