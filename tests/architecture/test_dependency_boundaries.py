import ast
from pathlib import Path

ROOT = Path(__file__).parents[2]
REQUIRED = {
    "auth",
    "common",
    "contracts",
    "eventgrid",
    "evidence",
    "g0",
    "lab",
    "meshcap",
    "notifications",
    "runtime",
    "sidecar",
    "storage",
    "terminal",
    "transport",
}


def imports_under(path: Path) -> set[str]:
    imported: set[str] = set()
    for source in path.rglob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module)
    return imported


def test_required_packages_exist() -> None:
    package_root = ROOT / "src" / "astrmesh"
    actual = {
        path.name
        for path in package_root.iterdir()
        if path.is_dir() and (path / "__init__.py").is_file()
    }

    assert REQUIRED <= actual


def test_sidecar_does_not_import_eventgrid() -> None:
    imported = imports_under(ROOT / "src" / "astrmesh" / "sidecar")

    assert not any(name.startswith("astrmesh.eventgrid") for name in imported)


def test_production_does_not_import_g0_or_spike_oracles() -> None:
    imported = imports_under(ROOT / "src")
    forbidden = ("tools.g0", "spikes")

    assert not any(
        name == root or name.startswith(root + ".") for name in imported for root in forbidden
    )


def test_auth_and_notifications_do_not_import_transport_internals() -> None:
    imported = imports_under(ROOT / "src" / "astrmesh" / "auth")
    imported |= imports_under(ROOT / "src" / "astrmesh" / "notifications")

    assert not any(
        name.startswith(("astrmesh.sidecar", "astrmesh.transport", "astrmesh.meshcap"))
        for name in imported
    )
