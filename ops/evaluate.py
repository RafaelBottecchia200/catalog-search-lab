"""Measure the published relevance cases against the running API."""

import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
MODES = ("lexical", "semantic", "hybrid")


def evaluate(base):
    rows = []
    for case in json.loads((ROOT / "data/evaluation.json").read_text()):
        params = urlencode({"q": case["query"], "limit": 5})
        with urlopen(f"{base}/api/search?{params}", timeout=20) as response:
            result = json.load(response)
        rows.append(
            {
                **case,
                "ndcg_at_5": result["ndcg_at_5"],
                "ranked_skus": {
                    mode: [item["sku"] for item in result["results"][mode]] for mode in MODES
                },
            }
        )
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8080")
    parser.add_argument("--output", type=Path, default=Path("evaluation-run.json"))
    options = parser.parse_args()
    ranking = evaluate(options.url.rstrip("/"))
    mean = {
        mode: round(sum(row["ndcg_at_5"][mode] for row in ranking) / len(ranking), 3)
        for mode in MODES
    }
    options.output.write_text(
        json.dumps({"macro_ndcg_at_5": mean, "cases": ranking}, indent=2) + "\n"
    )
    print(json.dumps(mean))
