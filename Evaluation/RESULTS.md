# Evaluation Results

The system was evaluated on a **50-question** set spanning supplement benefits, safety,
drug/supplement interactions, dosing, condition-specific queries, and off-topic robustness.
Each retrieval configuration was scored (out of 10) on Retrieval Accuracy, Response Accuracy,
and Interpretability.

> Note: the raw per-question retrieval outputs are **not published** here because they contain
> verbatim text from a proprietary source. Only the aggregate scores are reported. The
> evaluation question sets are in `evaluationquestions.txt` and `kgtestqs.txt`.

## Retrieval method comparison (no knowledge graph)

| Method | Retrieval Accuracy | Response Accuracy | Interpretability |
|--------|:---:|:---:|:---:|
| Vector (FAISS) | 9.0 | 9.2 | 8.7 |
| BM25 | 6.8 | 6.5 | 6.8 |
| **Hybrid** | **9.7** | **9.5** | 8.3 |

## Retrieval method comparison (with knowledge graph)

| Method | Retrieval Accuracy | Response Accuracy | Interpretability |
|--------|:---:|:---:|:---:|
| Vector (FAISS) | 9.2 | 9.1 | 8.6 |
| BM25 | 7.3 | 6.4 | 6.1 |
| Hybrid | 9.6 | 8.6 | 7.4 |

## Findings

- **Hybrid retrieval (dense + sparse) outperforms either method alone** — it combines
  semantic matching with exact-term precision.
- **Adding knowledge-graph context reduced answer quality** — the LLM struggled to filter
  the extra structured facts, so the **recommended configuration is hybrid retrieval without
  KG injection**.
- BM25 alone was unreliable for paraphrased queries; vector search alone occasionally
  retrieved tangential content.
