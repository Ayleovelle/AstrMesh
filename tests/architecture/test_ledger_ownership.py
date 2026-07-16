import re
from pathlib import Path

ROOT = Path(__file__).parents[2]
SIDECAR_TABLE = re.compile(r"\bsc_[a-z]")
EVENTGRID_TABLE = re.compile(r"\beg_[a-z]")


def _sources(*paths: Path) -> list[Path]:
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files.extend(sorted(path.glob("*.py")))
        elif path.is_file():
            files.append(path)
    return files


def test_eventgrid_files_own_no_sidecar_tables() -> None:
    for path in _sources(
        ROOT / "migrations" / "runtime" / "001_eventgrid.sql",
        ROOT / "src" / "astrmesh" / "eventgrid",
    ):
        assert not SIDECAR_TABLE.search(path.read_text(encoding="utf-8")), path


def test_sidecar_files_own_no_eventgrid_tables() -> None:
    for path in _sources(
        ROOT / "migrations" / "runtime" / "002_sidecar.sql",
        ROOT / "src" / "astrmesh" / "sidecar",
    ):
        assert not EVENTGRID_TABLE.search(path.read_text(encoding="utf-8")), path
