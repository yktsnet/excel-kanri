"""Gotenberg client. Converts Office files to PDF via the LibreOffice route.

The `convert_to_pdf(src, dest)` signature is designed to be injected as the
converter of `packages.watch_convert` in a later Issue.
"""

from pathlib import Path

import httpx

from app.config import settings


class GotenbergError(RuntimeError):
    """Raised when a conversion request to Gotenberg fails."""


def convert_to_pdf(src: Path, dest: Path) -> None:
    """Convert src (xlsx etc.) to pdf via Gotenberg's LibreOffice route and save it to dest."""
    url = f"{settings.gotenberg_url.rstrip('/')}/forms/libreoffice/convert"

    with src.open("rb") as f:
        files = {"files": (src.name, f)}
        try:
            response = httpx.post(url, files=files, timeout=60.0)
        except httpx.HTTPError as exc:
            raise GotenbergError(f"Gotenberg への接続に失敗しました: {exc}") from exc

    if response.status_code != 200:
        raise GotenbergError(
            f"Gotenberg が変換に失敗しました (status={response.status_code}): {response.text}"
        )

    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(response.content)
