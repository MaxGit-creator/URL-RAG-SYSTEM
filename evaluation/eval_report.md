# Evaluation Report

This document summarizes retrieval and answer quality testing performed on the RAG Web Assistant across three different website types, using the automated script `evaluation/test_sites.py`. Raw results are saved in `evaluation/eval_results.json`.

## Test Setup

- **Top-K retrieved chunks per question:** 5
- **Embedding model:** `all-mpnet-base-v2` (local, 768-dim)
- **LLM:** LLaMA 3.3 70B via Groq
- **Groundedness check:** an answer is flagged "not grounded" if it contains phrases like *"couldn't find that information"* — indicating the retriever failed to surface relevant content

## Results Summary

| Site | Type | Chunks Stored | Avg Top Similarity | Grounded Answers |
|---|---|---|---|---|
| Wikipedia — Python (programming language) | Encyclopedia | 220 | 0.77 | 3/3 |
| Python Official Docs — Introduction tutorial | Technical documentation | 40 | 0.58 | 2/3 |
| AP News — Jensen Huang interview | News article | 5 | 0.57 | 2/3 |

## Detailed Results

### 1. Wikipedia — Python (Encyclopedia)
220 chunks were generated from this long, well-structured article — the largest knowledge base of the three tests.

| Question | Top Similarity | Grounded | Notes |
|---|---|---|---|
| Who created the Python programming language? | 0.80 | ✅ | Correct: Guido van Rossum |
| When was Python first released? | 0.79 | ✅ | Correct: 1991 |
| What programming paradigms does Python support? | 0.73 | ✅ | Correctly listed multiple paradigms |

**Observation:** the largest chunk count produced the highest and most consistent similarity scores. More chunks give the retriever more candidates to match against, increasing the odds that a highly relevant chunk exists.

### 2. Python Official Docs (Technical Documentation)
40 chunks were generated from a single tutorial page.

| Question | Top Similarity | Grounded | Notes |
|---|---|---|---|
| How do you start the Python interpreter? | 0.48 | ❌ | Retrieval missed the relevant section — likely split across a chunk boundary |
| What is the result of 17 / 3 in Python? | 0.63 | ✅ | Correct: 5.666666666666667 |
| How do you write comments in Python? | 0.63 | ✅ | Correct, accurately quoted the `#` convention |

**Observation:** one question failed retrieval entirely. The page likely describes starting the interpreter in a short, isolated section that didn't score highly enough against the query phrasing — a known limitation of fixed-size chunking on terse technical text.

### 3. AP News Article (News)
Only 5 chunks were generated — by far the smallest knowledge base, since the article itself is short.

| Question | Top Similarity | Grounded | Notes |
|---|---|---|---|
| What did Jensen Huang say about AI and society? | 0.77 | ✅ | Correctly summarized his "new social norms" comments |
| Where was the interview conducted? | 0.37 | ❌ | Information genuinely sparse/implicit in the source text |
| What is Jensen Huang's role at Nvidia? | 0.56 | ✅ | Correct: CEO of Nvidia |

**Observation:** short articles produce few chunks, which limits retrieval diversity. The one failed question asked for a detail (interview location) that may not have been clearly stated in the scraped text at all, rather than a retrieval failure.

## Key Findings

1. **Chunk count correlates strongly with retrieval quality.** Wikipedia (220 chunks) scored highest and most consistently; the AP News article (5 chunks) scored lowest on average and had the weakest single result.
2. **The system correctly refuses to hallucinate.** In both failure cases, the LLM said it couldn't find the answer rather than inventing one — confirming the grounding instructions in the prompt are working as intended.
3. **Technical documentation is harder to retrieve from than narrative text.** Short, imperative instructions (e.g., "type python at the command line") don't always embed close to natural-language questions about them.
4. **An earlier test using a BBC homepage URL (rather than a single article) produced only 5 chunks and 0/3 grounded answers** — this was excluded from the final results above in favor of a real AP News article, but is documented here as a discovered limitation: **listing/homepage URLs do not scrape well**, since they consist mostly of headlines and links rather than article body text.

## Limitations Identified

- Fixed-size chunking (500 chars, 50 overlap) can split short, self-contained facts away from their surrounding context
- Pages with very little extractable text (short articles, listing pages) produce too few chunks for robust retrieval
- No re-ranking step after initial vector search — all 5 retrieved chunks are passed to the LLM regardless of how low their similarity score is, which can introduce noise on sparse pages

## Future Improvements

- Add a similarity score threshold (e.g., discard chunks below 0.4) before passing context to the LLM
- Experiment with smaller chunk sizes specifically for technical/instructional content
- Add a fallback warning in the UI when a page produces fewer than ~10 chunks, flagging it as a low-confidence knowledge base