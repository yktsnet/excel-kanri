"""CLI: generate an xlsx from a mapping YAML and a data JSON.

Usage:
    python -m packages.template_fill mapping.yaml data.json -o out.xlsx
"""

import argparse
import json
import sys
from pathlib import Path

from .fill import FillError, fill_template
from .mapping import MappingError, load_mapping


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="template_fill",
        description="Fill a template Excel file with values according to a YAML mapping",
    )
    parser.add_argument("mapping", type=Path, help="path to the mapping YAML")
    parser.add_argument("data", type=Path, help="path to the input data JSON (- for stdin)")
    parser.add_argument("-o", "--output", type=Path, required=True, help="path of the output xlsx")
    args = parser.parse_args(argv)

    try:
        if str(args.data) == "-":
            data = json.load(sys.stdin)
        else:
            data = json.loads(args.data.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise FillError("The root of the data JSON must be an object")
        mapping = load_mapping(args.mapping)
        output = fill_template(mapping, data, args.output)
    except (MappingError, FillError, OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(output)
    return 0
