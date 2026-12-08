"""Catalog comparison API, static workspace and Prometheus telemetry."""

import json
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from psycopg_pool import ConnectionPool

from app.model import Encoder
from app.ranking import ndcg
from app.search import ROOT, Catalog

logger = logging.getLogger("uvicorn.error")
search_seconds = Histogram("catalog_compare_seconds", "Time to compare all three rankers")
searches = Counter("catalog_search_requests_total", "Search comparisons by outcome", ["outcome"])
cases = json.loads((ROOT / "data/evaluation.json").read_text())
judgments = {case["query"].casefold(): case for case in cases}


@asynccontextmanager
async def lifespan(app: FastAPI):
    database = os.getenv("DATABASE_URL", "postgresql://catalog:catalog@127.0.0.1:5432/catalog")
    directory = Path(os.getenv("MODEL_DIR", str(ROOT / "model")))
    with ConnectionPool(
        database, min_size=1, max_size=8, timeout=3, kwargs={"options": "-c statement_timeout=3000"}
    ) as pool:
        pool.wait(10)
        catalog = Catalog(pool, Encoder(directory))
        catalog.seed()
        app.state.catalog = catalog
        yield


app = FastAPI(title="Catalog Search Lab", lifespan=lifespan)


@app.get("/api/search")
def search(
    q: Annotated[str, Query(min_length=1, max_length=160)],
    limit: Annotated[int, Query(ge=1, le=10)] = 5,
):
    query = " ".join(q.split())
    if not query:
        raise HTTPException(422, "Enter a search query")
    start = time.perf_counter()
    try:
        with search_seconds.time():
            ranks = app.state.catalog.compare(query, limit)
    except Exception:
        searches.labels("error").inc()
        raise
    searches.labels("ok").inc()
    elapsed = round((time.perf_counter() - start) * 1000, 2)
    case = judgments.get(query.casefold())
    logger.info(
        json.dumps({"event": "catalog_search", "elapsed_ms": elapsed, "query_length": len(query)})
    )
    return {
        "query": query,
        "elapsed_ms": elapsed,
        "results": ranks,
        "relevance": case["relevance"] if case else None,
        "ndcg_at_5": {
            mode: round(ndcg([row["sku"] for row in rows], case["relevance"]), 3)
            for mode, rows in ranks.items()
        }
        if case and limit >= 5
        else None,
    }


@app.get("/api/cases")
def evaluation_cases():
    return [{"query": case["query"], "kind": case["kind"]} for case in cases]


@app.get("/api/health")
def health():
    with app.state.catalog.pool.connection() as connection:
        connection.execute("SELECT 1")
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


app.mount("/", StaticFiles(directory=ROOT / "web", html=True), name="lab")
