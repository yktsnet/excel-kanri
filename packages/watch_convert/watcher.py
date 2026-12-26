"""Directory watching + debouncing + running an (injected) converter.

Saving an Excel file fires several file events in a short time, so only files that
have been quiet for debounce seconds since the last event are passed to conversion.
This module knows nothing about the conversion itself (Gotenberg calls etc.).
"""

import logging
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

logger = logging.getLogger(__name__)

Converter = Callable[[Path], None]


def is_target(path: Path, suffixes: tuple[str, ...]) -> bool:
    """Whether path is a conversion target. Office lock files (~$*) and hidden files are excluded."""
    name = path.name
    if name.startswith("~$") or name.startswith("."):
        return False
    return path.suffix.lower() in suffixes


class PendingQueue:
    """Queue that records events and pops paths with no events for debounce seconds."""

    def __init__(
        self,
        debounce_seconds: float,
        now: Callable[[], float] = time.monotonic,
    ) -> None:
        self._debounce = debounce_seconds
        self._now = now
        self._pending: dict[Path, float] = {}
        self._lock = threading.Lock()

    def mark(self, path: Path) -> None:
        with self._lock:
            self._pending[path] = self._now()

    def pop_ready(self) -> list[Path]:
        with self._lock:
            cutoff = self._now() - self._debounce
            ready = [p for p, t in self._pending.items() if t <= cutoff]
            for p in ready:
                del self._pending[p]
            return ready


class _Handler(FileSystemEventHandler):
    def __init__(self, queue: PendingQueue, suffixes: tuple[str, ...]) -> None:
        self._queue = queue
        self._suffixes = suffixes

    def _mark(self, raw_path: str | bytes) -> None:
        path = Path(raw_path if isinstance(raw_path, str) else raw_path.decode())
        if is_target(path, self._suffixes):
            self._queue.mark(path)

    def on_created(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._mark(event.src_path)

    def on_modified(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._mark(event.src_path)

    def on_moved(self, event: FileSystemEvent) -> None:
        if not event.is_directory:
            self._mark(event.dest_path)


@contextmanager
def watching(
    directory: Path,
    convert: Converter,
    suffixes: tuple[str, ...] = (".xlsx",),
    debounce_seconds: float = 1.0,
    poll_interval: float = 0.2,
) -> Iterator[threading.Event]:
    """Watch directory and start a worker that passes settled files to convert.

    Watching stops on leaving the with block; setting the yielded Event also stops the worker.
    Exceptions from convert are logged and watching continues.
    """
    if not directory.is_dir():
        raise ValueError(f"Watch target is not a directory: {directory}")

    queue = PendingQueue(debounce_seconds)
    stop = threading.Event()

    observer = Observer()
    observer.schedule(_Handler(queue, suffixes), str(directory), recursive=True)
    observer.start()

    def drain() -> None:
        while not stop.is_set():
            for path in queue.pop_ready():
                try:
                    convert(path)
                except Exception:
                    logger.exception("conversion failed: %s", path)
            stop.wait(poll_interval)

    worker = threading.Thread(target=drain, daemon=True)
    worker.start()

    try:
        yield stop
    finally:
        stop.set()
        observer.stop()
        observer.join()
        worker.join()
