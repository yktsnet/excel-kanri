"""Seed data for DEMO_MODE.

- Users: one viewer and one editor.
- Documents (route A): actually generated from examples/mansion/seed/documents.json
  through the route A pipeline (DB record -> xlsx fill -> Gotenberg conversion ->
  FTS5 indexing), so the demo does not start with an empty list and empty search results.
- Documents (route B): xlsx/pdf are written straight into shared_dir from
  examples/mansion/seed/shared_documents.json. Route B keeps no DB records (the file
  system is the source of truth), so nothing is registered in the DB.

If PDF conversion fails (e.g. Gotenberg is not running), processing continues up to
the xlsx and DB record and app startup is not stopped (there is a short retry that
waits for Gotenberg).
"""

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

from app.config import settings
from app.db import db_session
from app.gotenberg import GotenbergError, convert_to_pdf
from app.indexer import index_document
from app.security import hash_password
from packages.template_fill import FillError, MappingError, fill_template, load_mapping

logger = logging.getLogger(__name__)

DEMO_USERS = [
    {"email": "viewer@example.com", "password": "demo-viewer", "role": "viewer"},
    {"email": "editor@example.com", "password": "demo-editor", "role": "editor"},
]

SEED_DOCUMENTS_PATH = Path("examples/mansion/seed/documents.json")
SEED_SHARED_DOCUMENTS_PATH = Path("examples/mansion/seed/shared_documents.json")
SEED_CREATED_BY = "seed@example.com"

_GOTENBERG_WAIT_TIMEOUT_SECONDS = 15.0
_GOTENBERG_WAIT_INTERVAL_SECONDS = 1.0


def seed_demo_data() -> None:
    with db_session() as conn:
        for user in DEMO_USERS:
            conn.execute(
                """
                INSERT OR IGNORE INTO users (email, hashed_password, role)
                VALUES (?, ?, ?)
                """,
                (user["email"], hash_password(user["password"]), user["role"]),
            )
    seed_demo_documents()
    seed_demo_shared_files()


def seed_demo_documents() -> None:
    """Load seed documents. No-op if the documents table has rows (no duplicates on restart)."""
    with db_session() as conn:
        row = conn.execute("SELECT COUNT(*) AS n FROM documents").fetchone()
    if row["n"] > 0:
        return

    if not SEED_DOCUMENTS_PATH.is_file():
        logger.warning("Seed document data not found: %s", SEED_DOCUMENTS_PATH)
        return

    entries = json.loads(SEED_DOCUMENTS_PATH.read_text(encoding="utf-8"))
    if not entries:
        return

    # Right after docker-compose starts, Gotenberg may not accept requests yet, so
    # wait briefly once before seeding (continue even if the wait times out).
    _wait_for_gotenberg()

    for entry in entries:
        _seed_one_document(entry["doc_type"], entry["fields"])


def seed_demo_shared_files() -> None:
    """Write route B (shared folder) samples straight into shared_dir.

    No-op if shared_dir already holds any file (no duplicates on restart).
    Route B keeps no DB records, so nothing is added to the documents table.
    """
    shared_dir = Path(settings.shared_dir)
    shared_dir.mkdir(parents=True, exist_ok=True)
    if any(shared_dir.iterdir()):
        return

    if not SEED_SHARED_DOCUMENTS_PATH.is_file():
        logger.warning("Shared folder seed data not found: %s", SEED_SHARED_DOCUMENTS_PATH)
        return

    entries = json.loads(SEED_SHARED_DOCUMENTS_PATH.read_text(encoding="utf-8"))
    if not entries:
        return

    _wait_for_gotenberg()

    for entry in entries:
        _seed_one_shared_file(entry["doc_type"], entry["filename"], entry["fields"])


def _seed_one_shared_file(doc_type: str, filename: str, fields: dict[str, str]) -> None:
    mapping_path = Path(settings.mapping_dir) / f"{doc_type}.yaml"
    try:
        mapping = load_mapping(mapping_path)
    except MappingError as exc:
        logger.warning("Failed to load the mapping for shared folder seed '%s': %s", filename, exc)
        return

    shared_dir = Path(settings.shared_dir)
    xlsx_path = shared_dir / f"{filename}.xlsx"
    try:
        fill_template(mapping, fields, xlsx_path)
    except FillError as exc:
        logger.warning("Failed to generate the xlsx for shared folder seed '%s': %s", filename, exc)
        return

    pdf_path = shared_dir / f"{filename}.pdf"
    try:
        convert_to_pdf(xlsx_path, pdf_path)
    except GotenbergError as exc:
        logger.warning(
            "PDF conversion failed for shared folder seed '%s' (xlsx saved): %s",
            filename,
            exc,
        )


def _wait_for_gotenberg(
    timeout_seconds: float = _GOTENBERG_WAIT_TIMEOUT_SECONDS,
    interval_seconds: float = _GOTENBERG_WAIT_INTERVAL_SECONDS,
) -> None:
    url = f"{settings.gotenberg_url.rstrip('/')}/health"
    deadline = time.monotonic() + timeout_seconds
    while time.monotonic() < deadline:
        try:
            response = httpx.get(url, timeout=2.0)
            if response.status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(interval_seconds)
    logger.warning("Timed out waiting for Gotenberg to start: %s", url)


def _seed_one_document(doc_type: str, fields: dict[str, str]) -> None:
    mapping_path = Path(settings.mapping_dir) / f"{doc_type}.yaml"
    try:
        mapping = load_mapping(mapping_path)
    except MappingError as exc:
        logger.warning("Failed to load the mapping for seed document '%s': %s", doc_type, exc)
        return

    created_at = datetime.now(timezone.utc).isoformat()
    with db_session() as conn:
        cursor = conn.execute(
            """
            INSERT INTO documents (doc_type, fields_json, xlsx_path, pdf_path, created_by, created_at)
            VALUES (?, ?, NULL, NULL, ?, ?)
            """,
            (doc_type, json.dumps(fields, ensure_ascii=False), SEED_CREATED_BY, created_at),
        )
        doc_id = cursor.lastrowid
    assert doc_id is not None

    generated_dir = Path(settings.generated_dir)
    xlsx_path = generated_dir / f"{doc_type}-{doc_id}.xlsx"
    try:
        fill_template(mapping, fields, xlsx_path)
    except FillError as exc:
        logger.warning("Failed to generate the xlsx for seed document '%s': %s", doc_type, exc)
        return

    pdf_path = generated_dir / f"{doc_type}-{doc_id}.pdf"
    pdf_saved = False
    try:
        convert_to_pdf(xlsx_path, pdf_path)
        pdf_saved = True
    except GotenbergError as exc:
        logger.warning(
            "PDF conversion failed for seed document '%s' (xlsx saved, startup continues): %s",
            doc_type,
            exc,
        )

    with db_session() as conn:
        conn.execute(
            "UPDATE documents SET xlsx_path = ?, pdf_path = ? WHERE id = ?",
            (str(xlsx_path), str(pdf_path) if pdf_saved else None, doc_id),
        )
        if pdf_saved:
            index_document(conn, doc_id, doc_type, json.dumps(fields, ensure_ascii=False))
