import json
from pathlib import Path

import pytest

from astrmesh.contracts.code_tables import CodeTableError, load_code_tables

ROOT = Path(__file__).parents[3]
REAL_TABLES = ROOT / "contracts" / "codes" / "code-tables-v0.json"


def valid_tables() -> dict[str, list[dict[str, object]]]:
    return {
        "area": [{"code": 1, "symbol": "B_ZONE"}],
        "category": [{"code": 1, "symbol": "RESOURCE_LOW"}],
        "severity": [
            {"code": 1, "symbol": "INFO"},
            {"code": 2, "symbol": "ADVISORY"},
            {"code": 3, "symbol": "IMPORTANT"},
        ],
        "receipt": [
            {"code": 1, "symbol": "SEEN"},
            {"code": 2, "symbol": "SAFE"},
            {"code": 3, "symbol": "NEED"},
        ],
        "need": [{"code": 1, "symbol": "WATER"}],
        "task_action": [{"code": 1, "symbol": "REPLENISH_WATER"}],
        "task_state": [
            {"code": 1, "symbol": "OPEN"},
            {"code": 2, "symbol": "CLAIMED"},
            {"code": 3, "symbol": "IN_PROGRESS"},
            {"code": 4, "symbol": "COMPLETED"},
            {"code": 5, "symbol": "CANCELLED"},
        ],
    }


def write_tables(tmp_path: Path, tables: dict[str, list[dict[str, object]]]) -> Path:
    path = tmp_path / "code-tables-v0.json"
    path.write_text(
        json.dumps({"schema_version": "code-tables-v0", "tables": tables}),
        encoding="utf-8",
    )
    return path


def test_duplicate_numeric_code_is_rejected(tmp_path: Path) -> None:
    tables = valid_tables()
    tables["severity"][1]["code"] = 1

    with pytest.raises(CodeTableError, match="duplicate code"):
        load_code_tables(write_tables(tmp_path, tables))


def test_duplicate_symbolic_value_is_rejected(tmp_path: Path) -> None:
    tables = valid_tables()
    tables["severity"][1]["symbol"] = "INFO"

    with pytest.raises(CodeTableError, match="duplicate symbol"):
        load_code_tables(write_tables(tmp_path, tables))


@pytest.mark.parametrize("code", (0, -1, 256))
def test_out_of_range_code_is_rejected(tmp_path: Path, code: int) -> None:
    tables = valid_tables()
    tables["need"][0]["code"] = code

    with pytest.raises(CodeTableError, match="out of range"):
        load_code_tables(write_tables(tmp_path, tables))


def test_unknown_symbol_lookup_is_rejected() -> None:
    tables = load_code_tables(REAL_TABLES)

    with pytest.raises(CodeTableError, match="unknown severity value"):
        tables.table("severity").code_for("NOT_A_SEVERITY")


def test_unknown_code_lookup_is_rejected() -> None:
    tables = load_code_tables(REAL_TABLES)

    with pytest.raises(CodeTableError, match="unknown task_state code"):
        tables.table("task_state").symbol_for(99)


def test_real_code_tables_round_trip() -> None:
    tables = load_code_tables(REAL_TABLES)

    assert tables.table("area").code_for("B_ZONE") == 1
    assert tables.table("task_state").symbol_for(4) == "COMPLETED"
    assert tables.table("receipt").code_for("NEED") == 3
