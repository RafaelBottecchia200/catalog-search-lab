import os
from contextlib import nullcontext

from fastapi.testclient import TestClient
from testcontainers.postgres import PostgresContainer

from app.main import app


def test_real_pgvector_rankings_evaluation_and_metrics(monkeypatch):
    database = os.environ.get("TEST_DATABASE_URL")
    service = (
        nullcontext() if database else PostgresContainer("pgvector/pgvector:pg17", driver=None)
    )
    with service as container:
        monkeypatch.setenv("DATABASE_URL", database or container.get_connection_url())
        with TestClient(app) as client:
            assert client.get("/api/health").json() == {"status": "ok"}
            exact = client.get("/api/search", params={"q": "aud-104"}).json()
            assert exact["results"]["lexical"][0]["sku"] == "AUD-104"
            assert exact["results"]["hybrid"][0]["sku"] == "AUD-104"
            assert exact["ndcg_at_5"]["lexical"] == 1
            paraphrase = client.get(
                "/api/search", params={"q": "a way to make my dog eat more slowly"}
            ).json()
            assert any(item["sku"] == "PET-231" for item in paraphrase["results"]["semantic"][:5])
            assert len(paraphrase["results"]["semantic"]) == 5
            assert client.get("/api/search", params={"q": " "}).status_code == 422
            assert "catalog_compare_seconds_count" in client.get("/metrics").text
            assert len(client.get("/api/cases").json()) == 12
        # A new application lifespan must be able to reuse the persisted index.
        with TestClient(app) as client:
            assert client.get("/api/search", params={"q": "AUD-104"}).status_code == 200
