import json
from pathlib import Path

import pytest

from astrmesh.auth.registry import ActorRegistryError, load_actor_registry

ROOT = Path(__file__).parents[3]
COMMITTED_REGISTRY = ROOT / "contracts" / "actors" / "actor-registry-v1.json"


def actor(**overrides: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "actor_id": "actor-a",
        "display_name": "Actor A",
        "aliases": [],
        "status": "active",
        "evidence_capabilities": ["generate", "approve"],
    }
    entry.update(overrides)
    return entry


def write_registry(tmp_path: Path, actors: list[dict[str, object]]) -> Path:
    path = tmp_path / "actor-registry-v1.json"
    path.write_text(
        json.dumps({"schema_version": "actor-registry-v1", "actors": actors}),
        encoding="utf-8",
    )
    return path


def test_resolves_actor_id_and_alias_case_insensitively(tmp_path: Path) -> None:
    registry = load_actor_registry(
        write_registry(tmp_path, [actor(actor_id="hw", aliases=["hardware-integrator"])])
    )

    resolved = registry.resolve("Hardware-Integrator")
    assert resolved is not None
    assert resolved.actor_id == "hw"
    assert registry.resolve("HW") is not None
    assert registry.resolve("nobody") is None


def test_duplicate_actor_id_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ActorRegistryError, match="duplicate"):
        load_actor_registry(write_registry(tmp_path, [actor(actor_id="a"), actor(actor_id="a")]))


def test_duplicate_normalized_alias_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ActorRegistryError, match="duplicate"):
        load_actor_registry(
            write_registry(
                tmp_path,
                [
                    actor(actor_id="a", aliases=["shared"]),
                    actor(actor_id="b", aliases=["SHARED"]),
                ],
            )
        )


def test_unknown_capability_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ActorRegistryError, match="capability"):
        load_actor_registry(write_registry(tmp_path, [actor(evidence_capabilities=["superuser"])]))


def test_unknown_status_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ActorRegistryError, match="status"):
        load_actor_registry(write_registry(tmp_path, [actor(status="godmode")]))


def test_committed_registry_is_empty_and_fail_closed() -> None:
    registry = load_actor_registry(COMMITTED_REGISTRY)

    assert registry.actors == ()
    assert registry.resolve("hardware-integrator") is None
