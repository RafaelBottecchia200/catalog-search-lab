"""PostgreSQL full-text and exact pgvector ranking."""

import hashlib
import json
from pathlib import Path

from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

from app.model import Encoder, vector_literal
from app.ranking import fuse

ROOT = Path(__file__).resolve().parents[1]
FIELDS = "sku, title, category, cents, description"


class Catalog:
    def __init__(self, pool: ConnectionPool, encoder: Encoder):
        self.pool = pool
        self.encoder = encoder

    def seed(self):
        corpus = (ROOT / "data/products.json").read_bytes()
        model = (ROOT / "ops/model.sha256").read_bytes()
        revision = hashlib.sha256(corpus + model + b"document-format-v1").hexdigest()
        with self.pool.connection() as connection, connection.transaction():
            connection.execute("SELECT pg_advisory_xact_lock(418922)")
            connection.execute("CREATE EXTENSION IF NOT EXISTS vector")
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS catalog_revision (
                    singleton BOOLEAN PRIMARY KEY CHECK(singleton), revision TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS products (
                    sku TEXT PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL,
                    cents INTEGER NOT NULL, description TEXT NOT NULL, embedding VECTOR(384) NOT NULL,
                    document TSVECTOR GENERATED ALWAYS AS (
                        setweight(to_tsvector('english', title), 'A') ||
                        setweight(to_tsvector('english', category || ' ' || description), 'B')
                    ) STORED
                );
                CREATE INDEX IF NOT EXISTS products_document ON products USING GIN(document);
            """,
                prepare=False,
            )
            row = connection.execute("SELECT revision FROM catalog_revision").fetchone()
            if row and row[0] == revision:
                return
            products = json.loads(corpus)
            vectors = self.encoder.encode(
                [
                    f"{title}. {category}. {description}"
                    for _, title, category, _, description in products
                ]
            )
            connection.execute("DELETE FROM products")
            with connection.cursor() as cursor:
                cursor.executemany(
                    "INSERT INTO products(sku,title,category,cents,description,embedding) VALUES (%s,%s,%s,%s,%s,%s::vector)",
                    [
                        (*product, vector_literal(vector))
                        for product, vector in zip(products, vectors, strict=True)
                    ],
                )
            connection.execute(
                """
                INSERT INTO catalog_revision VALUES (true, %s)
                ON CONFLICT(singleton) DO UPDATE SET revision=excluded.revision
            """,
                (revision,),
            )

    def compare(self, query: str, limit: int = 5) -> dict[str, list[dict]]:
        vector = self.encoder.query(query)
        candidates = max(12, limit)
        with (
            self.pool.connection() as connection,
            connection.cursor(row_factory=dict_row) as cursor,
        ):
            cursor.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            cursor.execute(
                f"""
                WITH parsed AS (SELECT websearch_to_tsquery('english', %s) AS q)
                SELECT {FIELDS}, ts_rank_cd(document, parsed.q)::float AS score
                FROM products CROSS JOIN parsed
                WHERE upper(sku) = upper(%s) OR document @@ parsed.q
                ORDER BY (upper(sku) = upper(%s)) DESC, score DESC, sku LIMIT %s
            """,
                (query, query, query, candidates),
            )
            lexical = cursor.fetchall()
            cursor.execute(
                f"""
                SELECT {FIELDS}, 1 - (embedding <=> %s::vector) AS score FROM products
                ORDER BY score DESC, sku LIMIT %s
            """,
                (vector, candidates),
            )
            semantic = cursor.fetchall()
        return {
            "lexical": lexical[:limit],
            "semantic": semantic[:limit],
            "hybrid": fuse(lexical, semantic, query, limit),
        }
