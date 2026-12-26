"""Route B: watching shared/.

A thin layer that injects app.gotenberg.convert_to_pdf into packages.watch_convert.watching.
The output is a .pdf with the same name in the same directory as the source (overwritten).
"""

import threading
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.gotenberg import convert_to_pdf
from packages.watch_convert import watching


def _convert(path: Path) -> None:
    dest = path.with_suffix(".pdf")
    convert_to_pdf(path, dest)


@contextmanager
def watch_shared(directory: Path) -> Iterator[threading.Event]:
    """Watch directory (shared/) and convert a saved Excel file to a same-named .pdf."""
    with watching(directory, _convert) as stop:
        yield stop
