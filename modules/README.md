# RAG Web Assistant

A Retrieval-Augmented Generation (RAG) app that ingests any public webpage and answers questions about it, grounded strictly in the page's content.

## What it does

1. Paste a URL → the page is scraped, cleaned, and split into chunks
2. Each chunk is embedded and stored in a vector database
3. Ask a question → the most relevant chunks are retrieved
4. An LLM answers using only those chunks — with the chunks and similarity scores shown for transparency

## Tech Stack

| Component | Technology |
|---|---|
| Scraping | trafilatura + BeautifulSoup4 |
| Chunking | LangChain RecursiveCharacterTextSplitter |
| Embeddings | sentence-transformers (`all-mpnet-base-v2`, local) |
| Vector DB | Weaviate Cloud |
| LLM | LLaMA 3.3 70B via Groq |
| UI | Streamlit |

## Project Structure

```
RagWebApp/
├── app.py                  # Streamlit UI
├── modules/
│   ├── scraper.py          # URL → clean text
│   ├── chunker.py          # text → chunks
│   ├── embedder.py         # chunks → vectors in Weaviate
│   ├── retriever.py        # question → top-k relevant chunks
│   └── generator.py        # chunks + question → answer
├── evaluation/
│   ├── test_sites.py
│   └── eval_report.md
├── requirements.txt
└── .env
```

## Setup

```bash
python -m venv rag
rag\Scripts\activate.bat      # Windows
pip install -r requirements.txt
```

Create a `.env` file:
```
WEAVIATE_URL=https://your-cluster.weaviate.cloud
WEAVIATE_API_KEY=your_weaviate_key
GROQ_API_KEY=your_groq_key
```

Run:
```bash
streamlit run app.py
```

## Why these choices

- **Local embeddings** — no API quota limits, runs entirely on-device
- **Groq for generation** — generous free tier, fast inference, strong answer quality
- **500-char chunks with 50-char overlap** — balances precision with context continuity
- **Fresh collection per ingestion** — keeps answers scoped to the current page only

## Limitations

- One active page at a time — ingesting a new URL replaces the previous knowledge base
- JavaScript-rendered pages may not scrape fully (static HTML only)
- Large pages take longer to embed since it runs locally on CPU
