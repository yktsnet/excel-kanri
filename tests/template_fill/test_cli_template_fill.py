import io
import json
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from packages.template_fill import cli as cli_module


@pytest.fixture
def mapping_file(tmp_path: Path) -> Path:
    workbook = Workbook()
    workbook.save(tmp_path / "template.xlsx")
    path = tmp_path / "mapping.yaml"
    path.write_text("template: template.xlsx\nfields:\n  name: B3\n", encoding="utf-8")
    return path


# Guarantee: main(argv) of packages.template_fill reads the mapping YAML and the data JSON, and outputs a file whose cells are written by fill_template.
# Guarantee: template_fill main prints the path of the output file to standard output.
# Guarantee: template_fill main returns 0 on success.
def test_main_writes_output_and_prints_path(
    tmp_path: Path, mapping_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data.json"
    data.write_text(json.dumps({"name": "山田 太郎"}), encoding="utf-8")
    output = tmp_path / "out.xlsx"

    exit_code = cli_module.main([str(mapping_file), str(data), "-o", str(output)])

    assert exit_code == 0
    assert capsys.readouterr().out.strip() == str(output)
    assert load_workbook(output).active["B3"].value == "山田 太郎"


# Guarantee: template_fill main reads JSON from standard input when - is passed as data.
def test_main_reads_data_from_stdin(
    tmp_path: Path,
    mapping_file: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps({"name": "x"})))
    output = tmp_path / "out.xlsx"

    exit_code = cli_module.main([str(mapping_file), "-", "-o", str(output)])

    assert exit_code == 0
    assert output.exists()


# Guarantee: template_fill main prints a message to standard error if the root of the data JSON is not an object.
# Guarantee: template_fill main returns 2 if the root of the data JSON is not an object.
def test_main_rejects_non_object_data(
    tmp_path: Path, mapping_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data.json"
    data.write_text("[1, 2, 3]", encoding="utf-8")

    exit_code = cli_module.main([str(mapping_file), str(data), "-o", str(tmp_path / "o.xlsx")])

    assert exit_code == 2
    assert "must be an object" in capsys.readouterr().err


# Guarantee: template_fill main prints a FillError to standard error as "error: {message}".
# Guarantee: template_fill main returns 2 when a FillError occurs.
def test_main_reports_fill_error_and_returns_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mapping = tmp_path / "mapping.yaml"
    mapping.write_text("template: missing.xlsx\nfields:\n  name: B3\n", encoding="utf-8")
    data = tmp_path / "data.json"
    data.write_text("{}", encoding="utf-8")

    exit_code = cli_module.main([str(mapping), str(data), "-o", str(tmp_path / "o.xlsx")])

    assert exit_code == 2
    assert capsys.readouterr().err.startswith("error:")


def _run_and_capture_error(argv: list[str], capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    exit_code = cli_module.main(argv)
    return exit_code, capsys.readouterr().err


# Guarantee: template_fill main prints a MappingError to standard error as "error: {message}".
# Guarantee: template_fill main returns 2 when a MappingError occurs.
def test_main_reports_mapping_error_and_returns_2(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    mapping = tmp_path / "mapping.yaml"
    mapping.write_text("fields:\n  name: B3\n", encoding="utf-8")
    data = tmp_path / "data.json"
    data.write_text("{}", encoding="utf-8")

    exit_code, err = _run_and_capture_error(
        [str(mapping), str(data), "-o", str(tmp_path / "o.xlsx")], capsys
    )

    assert exit_code == 2
    assert err.startswith("error: 'template' キー")


# Guarantee: template_fill main prints an OSError to standard error as "error: {message}".
# Guarantee: template_fill main returns 2 when an OSError occurs.
def test_main_reports_os_error_and_returns_2(
    tmp_path: Path, mapping_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "missing.json"
    try:
        missing.read_text(encoding="utf-8")
    except OSError as exc:
        expected = f"error: {exc}"

    exit_code, err = _run_and_capture_error(
        [str(mapping_file), str(missing), "-o", str(tmp_path / "o.xlsx")], capsys
    )

    assert exit_code == 2
    assert err.strip() == expected


# Guarantee: template_fill main prints a json.JSONDecodeError to standard error as "error: {message}".
# Guarantee: template_fill main returns 2 when a json.JSONDecodeError occurs.
def test_main_reports_json_decode_error_and_returns_2(
    tmp_path: Path, mapping_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "data.json"
    data.write_text("{not json", encoding="utf-8")
    try:
        json.loads("{not json")
    except json.JSONDecodeError as exc:
        expected = f"error: {exc}"

    exit_code, err = _run_and_capture_error(
        [str(mapping_file), str(data), "-o", str(tmp_path / "o.xlsx")], capsys
    )

    assert exit_code == 2
    assert err.strip() == expected
