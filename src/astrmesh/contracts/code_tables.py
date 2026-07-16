"""Load and validate the versioned AstrMesh code tables.

Symbolic domain values (area, category, severity, receipt, need, task action
and task state) map to small stable integer codes. Loading rejects duplicate
codes, duplicate symbols and out-of-range codes; lookups reject unknown values.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

MIN_CODE = 1
MAX_CODE = 255
REQUIRED_TABLES = (
    "area",
    "category",
    "severity",
    "receipt",
    "need",
    "task_action",
    "task_state",
)


class CodeTableError(ValueError):
    """Raised for malformed code tables or unknown symbol/code lookups."""


@dataclass(frozen=True)
class CodeTable:
    name: str
    by_symbol: dict[str, int] = field(default_factory=dict)
    by_code: dict[int, str] = field(default_factory=dict)

    def code_for(self, symbol: str) -> int:
        try:
            return self.by_symbol[symbol]
        except KeyError:
            raise CodeTableError(f"unknown {self.name} value: {symbol!r}") from None

    def symbol_for(self, code: int) -> str:
        try:
            return self.by_code[code]
        except KeyError:
            raise CodeTableError(f"unknown {self.name} code: {code}") from None


@dataclass(frozen=True)
class CodeTables:
    version: str
    tables: dict[str, CodeTable] = field(default_factory=dict)

    def table(self, name: str) -> CodeTable:
        try:
            return self.tables[name]
        except KeyError:
            raise CodeTableError(f"unknown code table: {name!r}") from None


def _build_table(name: str, rows: Any) -> CodeTable:
    if not isinstance(rows, list) or not rows:
        raise CodeTableError(f"code table {name} must be a non-empty array")
    by_symbol: dict[str, int] = {}
    by_code: dict[int, str] = {}
    for row in rows:
        if not isinstance(row, dict):
            raise CodeTableError(f"code table {name} entries must be objects")
        entry = cast(dict[str, Any], row)
        symbol = entry.get("symbol")
        code = entry.get("code")
        if not isinstance(symbol, str) or not symbol:
            raise CodeTableError(f"code table {name} has an invalid symbol")
        if not isinstance(code, int) or isinstance(code, bool):
            raise CodeTableError(f"code table {name} symbol {symbol} has a non-integer code")
        if code < MIN_CODE or code > MAX_CODE:
            raise CodeTableError(f"code table {name} code {code} is out of range")
        if symbol in by_symbol:
            raise CodeTableError(f"code table {name} has a duplicate symbol: {symbol}")
        if code in by_code:
            raise CodeTableError(f"code table {name} has a duplicate code: {code}")
        by_symbol[symbol] = code
        by_code[code] = symbol
    return CodeTable(name=name, by_symbol=by_symbol, by_code=by_code)


def load_code_tables(path: Path) -> CodeTables:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise CodeTableError(f"cannot read code tables: {error}") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise CodeTableError(f"invalid code tables JSON: {error}") from error
    if not isinstance(raw, dict):
        raise CodeTableError("code tables must be a JSON object")
    data = cast(dict[str, Any], raw)
    if data.get("schema_version") != "code-tables-v0":
        raise CodeTableError("code tables schema_version must be code-tables-v0")
    tables_raw = data.get("tables")
    if not isinstance(tables_raw, dict):
        raise CodeTableError("code tables 'tables' must be an object")
    typed_tables = cast(dict[str, Any], tables_raw)
    missing = [name for name in REQUIRED_TABLES if name not in typed_tables]
    if missing:
        raise CodeTableError(f"missing code tables: {', '.join(missing)}")
    unknown = sorted(set(typed_tables) - set(REQUIRED_TABLES))
    if unknown:
        raise CodeTableError(f"unknown code tables: {', '.join(unknown)}")
    tables = {name: _build_table(name, typed_tables[name]) for name in REQUIRED_TABLES}
    return CodeTables(version="code-tables-v0", tables=tables)
