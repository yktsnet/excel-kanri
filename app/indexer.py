"""Register route A (generated) documents in the FTS5 full-text search index.

Turns documents.fields_json (JSON of the input fields sent from the Web UI)
into "space-joined values" text and INSERTs it into documents_fts.
"""

import json
import sqlite3


def index_document(conn: sqlite3.Connection, doc_id: int, doc_type: str, fields_json: str) -> None:
    fields: dict[str, str] = json.loads(fields_json)
    content = " ".join(str(value) for value in fields.values())
    conn.execute(
        "INSERT INTO documents_fts (doc_type, content, doc_id) VALUES (?, ?, ?)",
        (doc_type, content, doc_id),
    )
