# test_import.py
print("step 1 - starting")

import streamlit as st
print("step 2 - streamlit ok")

from modules.scraper import scrape_url
print("step 3 - scraper ok")

from modules.chunker import chunk_text
print("step 4 - chunker ok")

from modules.embedder import store_chunks
print("step 5 - embedder ok")

from modules.retriever import retrieve_chunks
print("step 6 - retriever ok")

from modules.generator import generate_answer
print("step 7 - generator ok")

print("✅ All imports successful!")