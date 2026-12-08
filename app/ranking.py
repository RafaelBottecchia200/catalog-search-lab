"""Rank fusion and graded retrieval metrics."""

import math


def fuse(lexical: list[dict], semantic: list[dict], query: str, limit: int) -> list[dict]:
    if lexical and lexical[0]["sku"].casefold() == query.casefold():
        exact = lexical[0]["sku"]
    else:
        exact = ""
    products = {}
    for mode, rows in (("lexical", lexical), ("semantic", semantic)):
        for rank, row in enumerate(rows, 1):
            entry = products.setdefault(row["sku"], {**row, "score": 0.0, "sources": {}})
            entry["score"] += 1 / (10 + rank)
            entry["sources"][mode] = rank
    return sorted(
        products.values(), key=lambda row: (row["sku"] != exact, -row["score"], row["sku"])
    )[:limit]


def ndcg(ranked: list[str], labels: dict[str, int], k: int = 5) -> float:
    def dcg(grades):
        return sum((2**grade - 1) / math.log2(index + 2) for index, grade in enumerate(grades))

    ideal = dcg(sorted(labels.values(), reverse=True)[:k])
    return dcg([labels.get(sku, 0) for sku in ranked[:k]]) / ideal if ideal else 0.0
