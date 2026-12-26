from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from packages.template_fill import (
    CellRef,
    FillError,
    TemplateMapping,
    fill_template,
)


@pytest.fixture
def template(tmp_path: Path) -> Path:
    workbook = Workbook()
    workbook.create_sheet("Detail")
    path = tmp_path / "template.xlsx"
    workbook.save(path)
    return path


def make_mapping(template: Path, fields: dict[str, CellRef]) -> TemplateMapping:
    return TemplateMapping(template=template, fields=fields)


# Guarantee: fill_template(mapping, data, output) writes the value of a cell reference that has no sheet (sheet=None) to the active sheet.
# Guarantee: fill_template writes the value of a cell reference that has a sheet name to that sheet.
# Guarantee: fill_template saves the written workbook to output.
# Guarantee: fill_template returns output.
# Guarantee: fill_template creates the parent directory of output, if it does not exist, before saving.
def test_fill_template_writes_values(template: Path, tmp_path: Path) -> None:
    mapping = make_mapping(
        template,
        {
            "name": CellRef(sheet=None, cell="B3"),
            "room": CellRef(sheet="Detail", cell="D5"),
        },
    )
    output = tmp_path / "out" / "filled.xlsx"
    result = fill_template(mapping, {"name": "山田 太郎", "room": 101}, output)

    assert result == output
    workbook = load_workbook(output)
    active = workbook.active
    assert active is not None
    assert active["B3"].value == "山田 太郎"
    assert workbook["Detail"]["D5"].value == 101


# Guarantee: fill_template raises FillError with a message containing "マッピングに存在しない" if data has a field that is not in mapping.
def test_fill_template_rejects_unknown_field(template: Path, tmp_path: Path) -> None:
    mapping = make_mapping(template, {"name": CellRef(sheet=None, cell="B3")})
    with pytest.raises(FillError, match="マッピングに存在しない"):
        fill_template(mapping, {"name": "x", "nmae": "y"}, tmp_path / "o.xlsx")


# Guarantee: fill_template raises FillError with a message containing "必須フィールド" if a required field of mapping is missing from data.
def test_fill_template_rejects_missing_field(template: Path, tmp_path: Path) -> None:
    mapping = make_mapping(
        template,
        {"name": CellRef(sheet=None, cell="B3"), "room": CellRef(sheet=None, cell="C1")},
    )
    with pytest.raises(FillError, match="必須フィールド"):
        fill_template(mapping, {"name": "x"}, tmp_path / "o.xlsx")


# Guarantee: fill_template raises FillError with a message containing "シート '{sheet name}'" if a sheet name referenced by mapping is not in the template.
def test_fill_template_rejects_unknown_sheet(template: Path, tmp_path: Path) -> None:
    mapping = make_mapping(template, {"name": CellRef(sheet="Nope", cell="B3")})
    with pytest.raises(FillError, match="シート 'Nope'"):
        fill_template(mapping, {"name": "x"}, tmp_path / "o.xlsx")


# Guarantee: fill_template raises FillError with a message containing "テンプレートが見つかりません" if the template file does not exist.
def test_fill_template_rejects_missing_template(tmp_path: Path) -> None:
    mapping = make_mapping(tmp_path / "none.xlsx", {"name": CellRef(sheet=None, cell="B3")})
    with pytest.raises(FillError, match="テンプレートが見つかりません"):
        fill_template(mapping, {"name": "x"}, tmp_path / "o.xlsx")
