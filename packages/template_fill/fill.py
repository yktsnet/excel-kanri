"""Filling values into a template Excel file."""

from collections.abc import Mapping
from pathlib import Path

from openpyxl import load_workbook

from .mapping import TemplateMapping


class FillError(ValueError):
    """Raised when input data and mapping disagree, or the template is defective."""


def fill_template(
    mapping: TemplateMapping,
    data: Mapping[str, object],
    output_path: Path,
) -> Path:
    """Fill data into the template per the mapping and save the xlsx to output_path.

    Every field in the mapping is required. Unknown keys in data are also errors, to catch typos.
    """
    unknown = sorted(set(data) - set(mapping.fields))
    if unknown:
        raise FillError(f"マッピングに存在しないフィールドです: {', '.join(unknown)}")
    missing = sorted(set(mapping.fields) - set(data))
    if missing:
        raise FillError(f"必須フィールドが入力にありません: {', '.join(missing)}")

    if not mapping.template.is_file():
        raise FillError(f"テンプレートが見つかりません: {mapping.template}")

    workbook = load_workbook(mapping.template)
    for name, ref in mapping.fields.items():
        if ref.sheet is None:
            sheet = workbook.active
            if sheet is None:
                raise FillError(f"アクティブシートがありません: {mapping.template}")
        elif ref.sheet in workbook.sheetnames:
            sheet = workbook[ref.sheet]
        else:
            raise FillError(
                f"フィールド '{name}': シート '{ref.sheet}' がテンプレートにありません"
            )
        sheet[ref.cell] = data[name]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(output_path)
    return output_path
