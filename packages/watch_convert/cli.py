"""CLI: watch a directory and run a command for each file once it settles.

Usage:
    python -m packages.watch_convert shared/ --exec 'echo converted: {src}'

`{src}` is replaced with the target file's path (in the same form as the argument given).
"""

import argparse
import logging
import shlex
import subprocess
import threading
from pathlib import Path

from .watcher import watching


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="watch_convert",
        description="Watch a directory and run a command for each file once its changes settle",
    )
    parser.add_argument("directory", type=Path, help="directory to watch")
    parser.add_argument(
        "--exec",
        dest="command",
        required=True,
        help="command to run; {src} is replaced with the target file path",
    )
    parser.add_argument(
        "--suffix",
        action="append",
        default=None,
        help="target extension (default: .xlsx; repeatable)",
    )
    parser.add_argument(
        "--debounce",
        type=float,
        default=1.0,
        help="seconds of quiet after the last event (default: 1.0)",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    suffixes = tuple(args.suffix) if args.suffix else (".xlsx",)

    def convert(path: Path) -> None:
        # watchdog (e.g. FSEvents on macOS) reports absolute paths, so make paths under cwd
        # relative again (keeps the host's home directory out of logs and exec)
        try:
            path = path.relative_to(Path.cwd())
        except ValueError:
            pass
        cmd = [part.replace("{src}", str(path)) for part in shlex.split(args.command)]
        logging.info("running: %s", shlex.join(cmd))
        subprocess.run(cmd, check=True)

    try:
        # No resolve(): watch the path as given and substitute {src} in the same form
        # (absolute paths would expose the host's home directory in logs and exec)
        with watching(
            args.directory,
            convert,
            suffixes=suffixes,
            debounce_seconds=args.debounce,
        ):
            logging.info("watching: %s (%s / Ctrl+C to quit)", args.directory, " ".join(suffixes))
            threading.Event().wait()
    except KeyboardInterrupt:
        return 0
    except ValueError as exc:
        print(f"error: {exc}")
        return 2
    return 0
