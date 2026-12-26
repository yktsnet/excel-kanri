"""FTS5 full-text search API.

Only route A (generated) is searched. Rows are added to documents_fts only when
generation succeeds (once pdf_path is set), so only rows with
documents.pdf_path IS NOT NULL can match.
"""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.db import db_session
from app.deps import get_current_user
from app.models import User

router = APIRouter(prefix="/api", tags=["search"])


class SearchResult(BaseModel):
    doc_id: int
    doc_type: str
    snippet: str
    pdf_path: str


@router.get("/search", response_model=list[SearchResult])
def search_documents(q: str = "", current_user: User = Depends(get_current_user)) -> list[SearchResult]:
    query = q.strip()
    if not query:
        return []

    # Treat the whole query as one phrase to avoid MATCH syntax errors caused by
    # FTS5 special syntax ("-", "*", double quotes, etc.).
    escaped = query.replace('"', '""')
    match_expr = f'"{escaped}"'

    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT documents_fts.doc_id AS doc_id,
                   documents_fts.doc_type AS doc_type,
                   snippet(documents_fts, 1, '[', ']', '...', 8) AS snippet,
                   documents.pdf_path AS pdf_path
            FROM documents_fts
            JOIN documents ON documents.id = documents_fts.doc_id
            WHERE documents_fts MATCH ?
              AND documents.pdf_path IS NOT NULL
            ORDER BY rank
            """,
            (match_expr,),
        ).fetchall()

    return [
        SearchResult(
            doc_id=row["doc_id"],
            doc_type=row["doc_type"],
            snippet=row["snippet"],
            pdf_path=row["pdf_path"],
        )
        for row in rows
    ]
