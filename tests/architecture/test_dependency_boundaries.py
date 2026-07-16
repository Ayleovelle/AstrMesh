import ast
from importlib.util import resolve_name
from pathlib import Path

ROOT = Path(__file__).parents[2]
SOURCE_ROOT = ROOT / "src"
UNRESOLVED_DYNAMIC_IMPORT = "<unresolved-dynamic-import>"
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


def source_package(source: Path, source_root: Path) -> str:
    relative = source.relative_to(source_root).with_suffix("")
    parts = list(relative.parts)
    if parts[-1] == "__init__":
        parts.pop()
        return ".".join(parts)
    return ".".join(parts[:-1])


def imported_from(node: ast.ImportFrom, package: str) -> set[str]:
    if node.level:
        relative_name = "." * node.level + (node.module or "")
        try:
            base = resolve_name(relative_name, package)
        except ImportError:
            return {UNRESOLVED_DYNAMIC_IMPORT}
    else:
        base = node.module or ""

    imported = {base} if base else set()
    imported.update(
        f"{base}.{alias.name}" if base else alias.name for alias in node.names if alias.name != "*"
    )
    return imported


def dynamic_import_aliases(tree: ast.AST) -> tuple[set[str], set[str]]:
    module_aliases: set[str] = set()
    function_aliases = {"__import__"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            module_aliases.update(
                alias.asname or alias.name for alias in node.names if alias.name == "importlib"
            )
        elif isinstance(node, ast.ImportFrom) and node.module == "importlib":
            function_aliases.update(
                alias.asname or alias.name for alias in node.names if alias.name == "import_module"
            )
    return module_aliases, function_aliases


def dynamic_import_target(
    node: ast.Call,
    module_aliases: set[str],
    function_aliases: set[str],
) -> str | None:
    is_dynamic_import = (isinstance(node.func, ast.Name) and node.func.id in function_aliases) or (
        isinstance(node.func, ast.Attribute)
        and node.func.attr == "import_module"
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id in module_aliases
    )
    if not is_dynamic_import:
        return None
    if not node.args:
        return UNRESOLVED_DYNAMIC_IMPORT
    target = node.args[0]
    if isinstance(target, ast.Constant) and isinstance(target.value, str):
        return target.value
    return UNRESOLVED_DYNAMIC_IMPORT


def imports_under(path: Path, *, source_root: Path = SOURCE_ROOT) -> set[str]:
    imported: set[str] = set()
    for source in path.rglob("*.py"):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        package = source_package(source, source_root)
        module_aliases, function_aliases = dynamic_import_aliases(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imported.update(imported_from(node, package))
            elif isinstance(node, ast.Call):
                target = dynamic_import_target(node, module_aliases, function_aliases)
                if target is not None:
                    imported.add(target)
    return imported


def is_forbidden_import(name: str, forbidden: str) -> bool:
    return name == forbidden or name.startswith(forbidden + ".")


def assert_no_forbidden_imports(
    imported: set[str],
    forbidden: tuple[str, ...],
) -> None:
    assert UNRESOLVED_DYNAMIC_IMPORT not in imported
    assert not any(is_forbidden_import(name, root) for name in imported for root in forbidden)


def scan_snippet(tmp_path: Path, source_text: str) -> set[str]:
    source_root = tmp_path / "src"
    package = source_root / "astrmesh" / "sidecar"
    package.mkdir(parents=True)
    (package / "sample.py").write_text(source_text, encoding="utf-8")
    return imports_under(package, source_root=source_root)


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

    assert_no_forbidden_imports(imported, ("astrmesh.eventgrid",))


def test_production_does_not_import_g0_or_spike_oracles() -> None:
    imported = imports_under(ROOT / "src")
    forbidden = ("tools.g0", "spikes")

    assert_no_forbidden_imports(imported, forbidden)


def test_auth_and_notifications_do_not_import_transport_internals() -> None:
    imported = imports_under(ROOT / "src" / "astrmesh" / "auth")
    imported |= imports_under(ROOT / "src" / "astrmesh" / "notifications")

    assert_no_forbidden_imports(
        imported,
        ("astrmesh.sidecar", "astrmesh.transport", "astrmesh.meshcap"),
    )


def test_relative_and_from_imports_are_resolved_to_absolute_modules(
    tmp_path: Path,
) -> None:
    imported = scan_snippet(
        tmp_path,
        "\n".join(
            (
                "from ..eventgrid import EventHead",
                "from .. import transport",
                "from astrmesh import sidecar",
                "from tools import g0",
            )
        ),
    )

    assert {
        "astrmesh.eventgrid",
        "astrmesh.transport",
        "astrmesh.sidecar",
        "tools.g0",
    } <= imported


def test_forbidden_match_uses_module_component_boundaries() -> None:
    assert is_forbidden_import("astrmesh.eventgrid", "astrmesh.eventgrid")
    assert is_forbidden_import("astrmesh.eventgrid.models", "astrmesh.eventgrid")
    assert not is_forbidden_import("astrmesh.eventgrid_compat", "astrmesh.eventgrid")
    assert not is_forbidden_import("astrmesh.transportation", "astrmesh.transport")


def test_constant_dynamic_imports_are_scanned(tmp_path: Path) -> None:
    imported = scan_snippet(
        tmp_path,
        "\n".join(
            (
                "import importlib",
                'importlib.import_module("astrmesh.eventgrid")',
                '__import__("astrmesh.sidecar")',
            )
        ),
    )

    assert "astrmesh.eventgrid" in imported
    assert "astrmesh.sidecar" in imported


def test_unresolved_dynamic_import_is_reported(tmp_path: Path) -> None:
    imported = scan_snippet(
        tmp_path,
        "\n".join(
            (
                "import importlib",
                'target = "astrmesh.eventgrid"',
                "importlib.import_module(target)",
            )
        ),
    )

    assert UNRESOLVED_DYNAMIC_IMPORT in imported
