# Catalog Search Lab

![FastAPI](https://img.shields.io/badge/FastAPI-Python-148674) ![pgvector](https://img.shields.io/badge/PostgreSQL-pgvector-396695) ![Verify](https://github.com/RafaelBottecchia200/catalog-search-lab/actions/workflows/ci.yml/badge.svg) ![License](https://img.shields.io/badge/license-MIT-4d5364)

Compare lexical, semantic and hybrid product retrieval against the same synthetic catalog and inspect their ranked results.

![Ranking workbench comparing three search modes for the same product query](docs/ranking-workbench.png)

## Why I built this

A shopper can paste a product code or describe a need in everyday language. I wanted to see which retrieval method handles each case and make the evidence easy to inspect. The workspace displays the top five results, shows relevance grades through labeled matches and exposes the source ranks that contributed to each hybrid result.

## Getting started

Use Docker with the Compose plugin on an x86-64 machine with AVX2. From the repository root:

```sh
docker compose up --build
```

Open <http://localhost:8080>. Compare the default train-noise query with **AUD-104** in the curated query selector. The first image build fetches two pinned model files and verifies their SHA-256 checksums. The service loads the model from disk and performs CPU inference locally. The Docker services use fictional products, and published ports bind to loopback.

## Architecture

```mermaid
flowchart LR
    UI["Ranking workbench"] --> API["FastAPI comparison"]
    API --> FTS["PostgreSQL full-text rank"]
    API --> Model["Local MiniLM encoder"]
    Model --> Vector["pgvector cosine rank"]
    FTS --> Fusion["Rank fusion"]
    Vector --> Fusion
```

| Decision | Trade-off |
| --- | --- |
| Lexical retrieval | A weighted GIN-indexed English text vector retrieves term matches. An exact SKU check handles product identifiers. Multi-term natural language queries can have zero matches because the plain terms combine with AND. |
| Semantic retrieval | MiniLM embeds the title, category and description. The system computes exact cosine ranking with pgvector. It excludes identifiers from the embeddings. Exact ranking is straightforward for this corpus and scales linearly with catalog size. |
| Hybrid retrieval | Reciprocal rank fusion combines the first 12 candidates per ranker using `1 / (10 + rank)`. An exact SKU takes precedence. Candidate scores have different units, so fusion combines positions. |
| Consistency and model lifecycle | PostgreSQL stores catalog rows and embeddings. Startup takes an advisory lock and refreshes changed corpus revisions within one transaction. Both retrieval queries share a repeatable-read snapshot. The encoder keeps a bounded in-process cache of query embeddings. |
| Observability | JSON search logs include elapsed time and query length. Prometheus exposes comparison latency and request outcomes. Product searches and labeled queries are evaluated via the same API. |

## Evaluation

The [evaluation report](docs/evaluation.md) documents the 12 judged queries, the cases where semantic retrieval underperforms lexical retrieval, and the scope of the results. [Raw rankings and scores](web/evaluation.json) can be regenerated from the running app:

```sh
python ops/evaluate.py --output evaluation-run.json
```

## API and metrics

- `GET /api/search?q=AUD-104&limit=5` returns each ranking, result scores and any available relevance labels. Search modes expose their own score units.
- `GET /api/cases` lists the curated queries. `GET /api/health` checks the database. FastAPI documents the API at `/docs`.
- `GET /metrics` exposes `catalog_search_requests_total` and `catalog_compare_seconds`. Open Prometheus at <http://localhost:9090>.

## Verification and local development

Use Python 3.12 in a virtual environment and a Docker daemon for the Testcontainers suite.

```sh
python -m pip install -r requirements-dev.txt
ruff check app ops tests
ruff format --check app ops tests
python ops/fetch_model.py
python -m pytest -q
```

Integration uses PostgreSQL with pgvector and the real local encoder. It exercises exact SKU matching, paraphrase retrieval, relevance scores, input validation, metrics and a second startup using the existing index. To use an existing pgvector server for the integration test, set `TEST_DATABASE_URL`. To run the API against an existing server, set `DATABASE_URL` and run `python -m uvicorn app.main:app --port 8080`. Set `MODEL_DIR` to use a different directory containing the verified model files.

GitHub Actions runs Ruff, unit tests, Testcontainers integration, image build and a Docker Compose smoke test.

## Screenshots and recordings

The screenshot above shows the default comparison. Replace `docs/ranking-workbench.png` to refresh it. To show the exact-SKU and paraphrase contrast, record switching between the two cases and embed `docs/query-comparison.gif` here.

## License

The application and synthetic catalog are available under the [MIT license](LICENSE). The separately downloaded model follows the [MiniLM model license](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2).
