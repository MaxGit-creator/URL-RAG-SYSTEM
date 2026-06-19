# evaluation/test_sites.py

"""
Automated evaluation script.
Tests the full RAG pipeline on 3 different websites
and reports retrieval + answer quality metrics.
"""

import sys
import os
import json
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.scraper import scrape_url
from modules.chunker import chunk_text
from modules.embedder import store_chunks
from modules.retriever import retrieve_chunks
from modules.generator import generate_answer


# ─────────────────────────────────────────────
# TEST CONFIGURATION — 3 sites, 3 questions each
# ─────────────────────────────────────────────
TEST_SITES = [
    {
        "name": "Wikipedia - Python (Encyclopedia)",
        "url": "https://en.wikipedia.org/wiki/Python_(programming_language)",
        "questions": [
            "Who created the Python programming language?",
            "When was Python first released?",
            "What programming paradigms does Python support?",
        ]
    },
    {
        "name": "Python Official Docs (Technical Documentation)",
        "url": "https://docs.python.org/3/tutorial/introduction.html",
        "questions": [
            "How do you start the Python interpreter?",
            "What is the result of 17 / 3 in Python according to the docs?",
            "How do you write comments in Python?",
        ]
    },
    {
        "name": "AP News Article (News)",
        "url": "https://www.standard-journal.com/ap/national/ap-news-summary-at-8-29-p-m-edt/article_060e7929-b855-5b79-8287-5fe9dc321648.html",
        "questions": [
            "What did Jensen Huang say about AI and society?",
            "Where was the interview conducted?",
            "What is Jensen Huang's role at Nvidia?",
        ]
    },
]


# ─────────────────────────────────────────────
# FUNCTION — Run one site through the full pipeline
# ─────────────────────────────────────────────
def test_site(site: dict) -> dict:
    """
    Runs scrape -> chunk -> embed -> store on one site,
    then asks all test questions and records metrics.
    """
    print("\n" + "=" * 70)
    print(f"🌐 Testing: {site['name']}")
    print(f"🔗 URL: {site['url']}")
    print("=" * 70)

    result = {
        "site_name": site["name"],
        "url": site["url"],
        "ingestion_success": False,
        "chunk_count": 0,
        "questions": []
    }

    # Step 1 — Ingest the page
    try:
        text = scrape_url(site["url"])
        chunks = chunk_text(text, site["url"])
        total_stored = store_chunks(chunks)

        result["ingestion_success"] = True
        result["chunk_count"] = total_stored

        print(f"✅ Ingested successfully — {total_stored} chunks stored\n")

    except Exception as e:
        print(f"❌ Ingestion failed: {e}")
        result["ingestion_error"] = str(e)
        return result

    # Step 2 — Ask each test question
    for question in site["questions"]:
        print(f"❓ Q: {question}")

        q_result = {
            "question": question,
            "retrieved_chunks": [],
            "answer": "",
            "avg_similarity": 0.0,
            "top_similarity": 0.0,
            "grounded": None
        }

        try:
            # Retrieve
            retrieved = retrieve_chunks(question, top_k=5)
            similarities = [c["similarity"] for c in retrieved]

            q_result["retrieved_chunks"] = [
                {
                    "similarity": c["similarity"],
                    "preview": c["text"][:150]
                }
                for c in retrieved
            ]
            q_result["avg_similarity"] = round(
                sum(similarities) / len(similarities), 4
            ) if similarities else 0.0
            q_result["top_similarity"] = round(max(similarities), 4) if similarities else 0.0

            # Generate answer
            answer = generate_answer(question, retrieved)
            q_result["answer"] = answer

            # Simple groundedness heuristic
            not_found_phrases = [
                "couldn't find", "could not find", "not found in",
                "no information", "not mentioned"
            ]
            q_result["grounded"] = not any(
                phrase in answer.lower() for phrase in not_found_phrases
            )

            print(f"   Top similarity  : {q_result['top_similarity']}")
            print(f"   Avg similarity  : {q_result['avg_similarity']}")
            print(f"   Answer          : {answer[:150]}...")
            print(f"   Grounded        : {'✅ Yes' if q_result['grounded'] else '⚠️  No answer found'}")
            print()

        except Exception as e:
            print(f"   ❌ Error: {e}\n")
            q_result["error"] = str(e)

        result["questions"].append(q_result)
        time.sleep(1)  # small delay between questions

    return result


# ─────────────────────────────────────────────
# FUNCTION — Run all tests and print summary
# ─────────────────────────────────────────────
def run_all_tests() -> list[dict]:
    """
    Runs test_site() for every site in TEST_SITES,
    prints a final summary, and returns all results.
    """
    all_results = []

    for site in TEST_SITES:
        result = test_site(site)
        all_results.append(result)

    # ─── Final Summary ───
    print("\n" + "=" * 70)
    print("📊 FINAL EVALUATION SUMMARY")
    print("=" * 70)

    for result in all_results:
        print(f"\n🌐 {result['site_name']}")
        print(f"   Chunks stored : {result['chunk_count']}")

        if not result["ingestion_success"]:
            print(f"   ❌ Ingestion failed")
            continue

        valid_questions = [q for q in result["questions"] if "error" not in q]
        if valid_questions:
            avg_top_sim = sum(q["top_similarity"] for q in valid_questions) / len(valid_questions)
            grounded_count = sum(1 for q in valid_questions if q["grounded"])

            print(f"   Avg top similarity : {round(avg_top_sim, 4)}")
            print(f"   Grounded answers   : {grounded_count}/{len(valid_questions)}")

    # Save results to JSON for the report
    output_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "eval_results.json"
    )
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(all_results, f, indent=2, ensure_ascii=False)

    print(f"\n💾 Full results saved to: {output_path}")

    return all_results


# ─────────────────────────────────────────────
# RUN
# ─────────────────────────────────────────────
if __name__ == "__main__":
    run_all_tests()