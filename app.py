# app.py

import streamlit as st
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from modules.scraper import scrape_url
from modules.chunker import chunk_text
from modules.embedder import store_chunks
from modules.retriever import retrieve_chunks
from modules.generator import generate_answer

# ─────────────────────────────────────────────
# PAGE CONFIGURATION
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="RAG Web Assistant",
    page_icon="🔍",
    layout="wide"
)

# ─────────────────────────────────────────────
# CUSTOM CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .answer-box {
        background-color: #f0f7ff;
        border-left: 4px solid #1f77b4;
        padding: 1.5rem;
        border-radius: 0.5rem;
        font-size: 1rem;
        line-height: 1.6;
        color: #1a1a1a;
    }
    .chunk-box {
        background-color: #f9f9f9;
        border: 1px solid #ddd;
        border-radius: 0.5rem;
        padding: 1rem;
        margin-bottom: 0.8rem;
    }
    .similarity-high   { color: #2e7d32; font-weight: bold; }
    .similarity-medium { color: #f57c00; font-weight: bold; }
    .similarity-low    { color: #c62828; font-weight: bold; }
    .status-bar {
        background-color: #e8f5e9;
        border-radius: 0.5rem;
        padding: 0.8rem 1.2rem;
        margin-bottom: 1rem;
        border-left: 4px solid #2e7d32;
    }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# SESSION STATE INITIALIZATION
# ─────────────────────────────────────────────
if "ingested"      not in st.session_state:
    st.session_state["ingested"]      = False
if "current_url"   not in st.session_state:
    st.session_state["current_url"]   = ""
if "chunk_count"   not in st.session_state:
    st.session_state["chunk_count"]   = 0
if "answer"        not in st.session_state:
    st.session_state["answer"]        = ""
if "retrieved"     not in st.session_state:
    st.session_state["retrieved"]     = []
if "last_question" not in st.session_state:
    st.session_state["last_question"] = ""


# ─────────────────────────────────────────────
# HELPER — Similarity color class
# ─────────────────────────────────────────────
def similarity_class(score: float) -> str:
    if score >= 0.75:
        return "similarity-high"
    elif score >= 0.55:
        return "similarity-medium"
    else:
        return "similarity-low"


# ─────────────────────────────────────────────
# HELPER — Similarity progress bar color
# ─────────────────────────────────────────────
def similarity_bar(score: float) -> str:
    percentage = int(score * 100)
    if score >= 0.75:
        color = "#2e7d32"
    elif score >= 0.55:
        color = "#f57c00"
    else:
        color = "#c62828"
    return f"""
    <div style="background:#eee;border-radius:4px;height:8px;margin:4px 0 8px 0;">
        <div style="width:{percentage}%;background:{color};
                    height:8px;border-radius:4px;"></div>
    </div>
    """


# ─────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────
st.markdown('<div class="main-header">🔍 RAG Web Assistant</div>',
            unsafe_allow_html=True)
st.markdown(
    '<div class="sub-header">'
    'Ingest any webpage and ask questions about its content'
    '</div>',
    unsafe_allow_html=True
)
st.divider()


# ─────────────────────────────────────────────
# SECTION 1 — URL INGESTION
# ─────────────────────────────────────────────
st.subheader("① Ingest a Webpage")

col1, col2 = st.columns([5, 1])
with col1:
    url_input = st.text_input(
        label="Enter URL",
        placeholder="https://en.wikipedia.org/wiki/Python_(programming_language)",
        label_visibility="collapsed"
    )
with col2:
    ingest_btn = st.button("🚀 Ingest", use_container_width=True)

# Handle ingestion
if ingest_btn:
    if not url_input.strip():
        st.error("⚠️ Please enter a valid URL.")
    else:
        try:
            # Progress tracking
            progress = st.progress(0, text="Starting ingestion...")

            # Step 1 — Scrape
            progress.progress(10, text="🌐 Scraping webpage...")
            text = scrape_url(url_input.strip())

            # Step 2 — Chunk
            progress.progress(35, text="✂️ Chunking content...")
            chunks = chunk_text(text, url_input.strip())

            # Step 3 — Embed + Store
            progress.progress(60, text=f"🧠 Embedding {len(chunks)} chunks...")
            total = store_chunks(chunks)

            # Done
            progress.progress(100, text="✅ Done!")

            # Update session state
            st.session_state["ingested"]      = True
            st.session_state["current_url"]   = url_input.strip()
            st.session_state["chunk_count"]   = total
            st.session_state["answer"]        = ""
            st.session_state["retrieved"]     = []
            st.session_state["last_question"] = ""

            st.success(
                f"✅ Successfully ingested **{total} chunks** "
                f"from [{url_input.strip()}]({url_input.strip()})"
            )

        except ValueError as e:
            st.error(f"❌ Content Error: {e}")
        except ConnectionError as e:
            st.error(f"❌ Connection Error: {e}")
        except Exception as e:
            st.error(f"❌ Unexpected Error: {e}")

# Show current ingested URL status
if st.session_state["ingested"]:
    st.markdown(
        f'<div class="status-bar">'
        f'📄 <b>Active page:</b> '
        f'<a href="{st.session_state["current_url"]}" target="_blank">'
        f'{st.session_state["current_url"]}</a> &nbsp;|&nbsp; '
        f'<b>{st.session_state["chunk_count"]} chunks</b> stored'
        f'</div>',
        unsafe_allow_html=True
    )

st.divider()


# ─────────────────────────────────────────────
# SECTION 2 — QUESTION ANSWERING
# ─────────────────────────────────────────────
st.subheader("② Ask a Question")

if not st.session_state["ingested"]:
    st.info("👆 Please ingest a webpage first before asking questions.")
else:
    col3, col4 = st.columns([5, 1])
    with col3:
        question_input = st.text_input(
            label="Ask a question",
            placeholder="What is this page about?",
            label_visibility="collapsed"
        )
    with col4:
        ask_btn = st.button("💬 Ask", use_container_width=True)

    # Handle question
    if ask_btn:
        if not question_input.strip():
            st.error("⚠️ Please enter a question.")
        else:
            try:
                with st.spinner("🔍 Retrieving relevant chunks..."):
                    retrieved = retrieve_chunks(
                        question_input.strip(), top_k=5
                    )

                with st.spinner("🤖 Generating answer..."):
                    answer = generate_answer(
                        question_input.strip(), retrieved
                    )

                # Store in session state
                st.session_state["answer"]        = answer
                st.session_state["retrieved"]     = retrieved
                st.session_state["last_question"] = question_input.strip()

            except Exception as e:
                st.error(f"❌ Error: {e}")

    # Display answer
    if st.session_state["answer"]:
        st.markdown("### 📝 Answer")
        st.markdown(
            f'<div class="answer-box">{st.session_state["answer"]}</div>',
            unsafe_allow_html=True
        )

        st.divider()

        # ─────────────────────────────────────────────
        # SECTION 3 — EXPLAINABILITY
        # ─────────────────────────────────────────────
        st.markdown("### 📚 Retrieved Chunks (Explainability)")
        st.caption(
            f'These are the {len(st.session_state["retrieved"])} most relevant '
            f'chunks used to generate the answer above, '
            f'ranked by similarity score.'
        )

        for i, chunk in enumerate(st.session_state["retrieved"]):
            score      = chunk["similarity"]
            css_class  = similarity_class(score)
            bar_html   = similarity_bar(score)

            with st.expander(
                f"Chunk {i + 1} — Similarity: {score} | "
                f"Index: {chunk['chunk_index']} | "
                f"Length: {chunk['char_count']} chars"
            ):
                # Similarity bar
                st.markdown(
                    f'<span class="{css_class}">Similarity Score: {score}</span>'
                    f'{bar_html}',
                    unsafe_allow_html=True
                )

                # Chunk metadata
                col_a, col_b, col_c = st.columns(3)
                with col_a:
                    st.metric("Similarity", score)
                with col_b:
                    st.metric("Distance", chunk["distance"])
                with col_c:
                    st.metric("Chunk Index", chunk["chunk_index"])

                # Chunk text
                st.markdown("**Content:**")
                st.markdown(
                    f'<div class="chunk-box">{chunk["text"]}</div>',
                    unsafe_allow_html=True
                )

                # Source link
                st.markdown(
                    f'**Source:** [{chunk["url"]}]({chunk["url"]})'
                )

st.divider()

# ─────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────
st.markdown(
    "<div style='text-align:center;color:#aaa;font-size:0.8rem;'>"
    "Built with Streamlit · Weaviate Cloud · "
    "sentence-transformers · LLaMA 3.3 70B via Groq"
    "</div>",
    unsafe_allow_html=True
)