# Retrieval evaluation

This run compares three rankers on 36 fictional products and 12 hand-judged English queries. The labels in `data/evaluation.json` use grades 1 through 3. A product without a label contributes zero gain. nDCG@5 rewards placing higher-grade products earlier. The macro score averages the API’s per-query scores across the 12 cases.

| Ranker | Macro nDCG@5 |
| --- | ---: |
| Lexical | 0.570 |
| Semantic | 0.659 |
| Hybrid | 0.992 |

## Per-query scores

| Query | Type | Lexical | Semantic | Hybrid |
| --- | --- | ---: | ---: | ---: |
| AUD-104 | Exact SKU | 1.000 | 0.000 | 1.000 |
| KTC-005 | Exact SKU | 1.000 | 0.000 | 1.000 |
| OFF-095 | Exact SKU | 1.000 | 0.000 | 1.000 |
| KTC-033 | Exact SKU | 1.000 | 0.000 | 1.000 |
| block out train rumble during a commute | Paraphrase | 0.000 | 0.947 | 0.947 |
| coffee stays hot and does not spill in my bag | Paraphrase | 0.000 | 0.956 | 0.956 |
| a way to make my dog eat more slowly | Paraphrase | 0.000 | 1.000 | 1.000 |
| a light for hiking at night without using my hands | Paraphrase | 0.000 | 1.000 | 1.000 |
| filter pollen and airborne pet dander | Product features | 0.000 | 1.000 | 1.000 |
| water-resistant backpack 17-inch laptop | Product features | 0.917 | 1.000 | 1.000 |
| conical burr grinder for espresso | Product features | 0.917 | 1.000 | 1.000 |
| vertical mouse wireless | Product features | 1.000 | 1.000 | 1.000 |

## What the ranking shows

- All four exact SKU queries scored 1.000 with lexical retrieval and zero with semantic retrieval. For example, `AUD-104` returned the HEPA purifier first in the semantic column. SKU tokens are absent from the embedded documents.
- The train-noise paraphrase found the intended headphones in first place with semantic retrieval. The lexical ranker returned no results for that phrasing.
- The hybrid row scores are a case study. This is a curated, in-repository set that includes queries selected to show the strengths of the available retrieval rules. The results do not estimate performance on real traffic or on a held-out catalog.

Run on December 8, 2026 with PostgreSQL 17.12, the pgvector extension, Python 3.12 and ONNX Runtime 1.32.0. The exact model assets are identified by `ops/model.sha256`. The [raw results](../web/evaluation.json) include relevance labels and the ranked SKUs for every case.
