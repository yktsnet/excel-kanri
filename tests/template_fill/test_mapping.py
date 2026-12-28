from pathlib import Path

import pytest

from packages.template_fill import CellRef, MappingError, load_mapping


def write_yaml(tmp_path: Path, content: str) -> Path:
    path = tmp_path / "mapping.yaml"
    path.write_text(content, encoding="utf-8")
    return path


# Guarantee: load_mapping(path) resolves the template path in the YAML relative to the directory of the YAML file itself, and puts it in TemplateMapping.template as an absolute path.
# Guarantee: load_mapping turns a "cell address" value in fields into CellRef(sheet=None, cell).
# Guarantee: load_mapping turns a "sheet name!cell address" value in fields into CellRef(sheet, cell).
def test_load_mapping_resolves_template_relative_to_file(tmp_path: Path) -> None:
    path = write_yaml(
        tmp_path,
        """
template: templates/form.xlsx
fields:
  name: B3
  room: Sheet2!D5
""",
    )
    mapping = load_mapping(path)
    assert mapping.template == (tmp_path / "templates/form.xlsx").resolve()
    assert mapping.fields["name"] == CellRef(sheet=None, cell="B3")
    assert mapping.fields["room"] == CellRef(sheet="Sheet2", cell="D5")


# Guarantee: load_mapping raises MappingError if the YAML does not have the structure of a mapping.
# Guarantee: load_mapping raises MappingError if there is no template key.
# Guarantee: load_mapping raises MappingError if there is no fields key.
# Guarantee: load_mapping raises MappingError if fields is empty.
# Guarantee: load_mapping raises MappingError if the format of a cell address is invalid.
# Guarantee: load_mapping raises MappingError if a sheet name is an empty string.
# Guarantee: load_mapping raises MappingError if a value in fields is not a string.
@pytest.mark.parametrize(
    "content",
    [
        "just a string",
        "fields:\n  name: B3\n",  # template missing
        "template: t.xlsx\n",  # fields missing
        "template: t.xlsx\nfields: {}\n",  # fields empty
        "template: t.xlsx\nfields:\n  name: 3B\n",  # invalid cell address
        "template: t.xlsx\nfields:\n  name: '!B3'\n",  # empty sheet name
        "template: t.xlsx\nfields:\n  name: [B3]\n",  # value is not a string
    ],
)
def test_load_mapping_rejects_invalid(tmp_path: Path, content: str) -> None:
    path = write_yaml(tmp_path, content)
    with pytest.raises(MappingError):
        load_mapping(path)


# Guarantee: CellRef.parse accepts a sheet name that contains a space (for example "入居 申込!AB12").
def test_cell_ref_allows_sheet_name_with_space() -> None:
    ref = CellRef.parse("入居 申込!AB12", "field")
    assert ref == CellRef(sheet="入居 申込", cell="AB12")
