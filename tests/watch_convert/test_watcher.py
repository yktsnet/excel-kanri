import time
from pathlib import Path

import pytest

from packages.watch_convert import PendingQueue, is_target, watching


# Guarantee: is_target(path, extensions) returns True if the extension is included in extensions.
# Guarantee: is_target returns False if the extension is not included in extensions.
# Guarantee: is_target ignores the case of the file name's extension, while extensions must be given in lowercase.
# Guarantee: is_target returns False if the file name starts with "~$".
# Guarantee: is_target returns False if the file name starts with ".".
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("form.xlsx", True),
        ("FORM.XLSX", True),
        ("~$form.xlsx", False),  # Office lock file
        (".hidden.xlsx", False),
        ("note.txt", False),
    ],
)
def test_is_target(name: str, expected: bool) -> None:
    assert is_target(Path("/shared") / name, (".xlsx",)) is expected


# Guarantee: is_target(path, extensions) returns True if the extension is included in extensions.
# Guarantee: is_target returns False if the extension is not included in extensions.
# Guarantee: is_target ignores the case of the file name's extension, while extensions must be given in lowercase.
# Guarantee: is_target accepts multiple extensions in extensions.
@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("form.xlsx", True),
        ("report.csv", True),
        ("note.txt", False),
        ("FORM.CSV", True),
    ],
)
def test_is_target_multiple_suffixes(name: str, expected: bool) -> None:
    assert is_target(Path("/shared") / name, (".xlsx", ".csv")) is expected


class FakeClock:
    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self) -> float:
        return self.value


# Guarantee: pop_ready() does not return a path registered with PendingQueue.mark(path) until debounce_seconds has passed.
# Guarantee: If the same path is passed to mark() again during the debounce period, PendingQueue restarts the waiting time.
# Guarantee: PendingQueue.pop_ready() never returns a path again once it has returned it.
def test_pending_queue_debounces_until_quiet() -> None:
    clock = FakeClock()
    queue = PendingQueue(debounce_seconds=1.0, now=clock)
    path = Path("/shared/a.xlsx")

    queue.mark(path)
    clock.value = 0.5
    assert queue.pop_ready() == []  # not settled yet

    queue.mark(path)  # another event resets the timer
    clock.value = 1.2
    assert queue.pop_ready() == []

    clock.value = 2.5
    assert queue.pop_ready() == [path]
    assert queue.pop_ready() == []  # popped paths do not reappear


# Guarantee: watching(directory, convert, ...) calls convert for a target file when it is created in directory.
def test_watching_converts_new_file(tmp_path: Path) -> None:
    converted: list[Path] = []

    with watching(tmp_path, converted.append, debounce_seconds=0.2, poll_interval=0.05):
        (tmp_path / "a.xlsx").write_bytes(b"dummy")
        (tmp_path / "~$a.xlsx").write_bytes(b"lock")  # not a target
        deadline = time.monotonic() + 5.0
        while not converted and time.monotonic() < deadline:
            time.sleep(0.05)

    assert [p.name for p in converted] == ["a.xlsx"]


# Guarantee: watching calls convert for a file that already exists in directory when that file is saved again.
def test_watching_converts_resaved_existing_file(tmp_path: Path) -> None:
    target = tmp_path / "a.xlsx"
    target.write_bytes(b"before")
    converted: list[Path] = []

    with watching(tmp_path, converted.append, debounce_seconds=0.2, poll_interval=0.05):
        time.sleep(0.3)
        target.write_bytes(b"after")
        deadline = time.monotonic() + 5.0
        while not converted and time.monotonic() < deadline:
            time.sleep(0.05)

    assert [p.name for p in converted] == ["a.xlsx"]


# Guarantee: watching keeps watching even if convert raises an exception, and calls convert for other files.
def test_watching_survives_converter_error(tmp_path: Path) -> None:
    converted: list[Path] = []

    def flaky(path: Path) -> None:
        if path.name == "bad.xlsx":
            raise RuntimeError("boom")
        converted.append(path)

    with watching(tmp_path, flaky, debounce_seconds=0.2, poll_interval=0.05):
        (tmp_path / "bad.xlsx").write_bytes(b"dummy")
        time.sleep(0.5)
        (tmp_path / "good.xlsx").write_bytes(b"dummy")
        deadline = time.monotonic() + 5.0
        while not converted and time.monotonic() < deadline:
            time.sleep(0.05)

    assert [p.name for p in converted] == ["good.xlsx"]


# Guarantee: watching raises ValueError if the directory to watch does not exist.
def test_watching_rejects_non_directory(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        with watching(tmp_path / "missing", lambda p: None):
            pass


# Guarantee: watching picks up files that have finished debouncing every poll_interval (it calls convert at the next poll_interval, not immediately after the debounce ends).
def test_watching_respects_poll_interval(tmp_path: Path) -> None:
    converted: list[Path] = []

    with watching(tmp_path, converted.append, debounce_seconds=0.05, poll_interval=1.0):
        (tmp_path / "a.xlsx").write_bytes(b"dummy")
        time.sleep(0.3)  # debounce is over, but poll_interval (1.0s) is not
        assert converted == []

        deadline = time.monotonic() + 5.0
        while not converted and time.monotonic() < deadline:
            time.sleep(0.05)

    assert [p.name for p in converted] == ["a.xlsx"]
