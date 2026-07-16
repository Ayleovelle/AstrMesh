"""Actor registry: the single roster of who may generate vs approve evidence.

Owned by the auth package so authorization and evidence approval resolve the
same identities. Membership is policy in Python; the JSON schema constrains
shape only. Resolution normalizes identities so alias/Unicode spellings that
render identically map to one actor.
"""

import json
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, cast

from astrmesh.common.identity import normalize_identity

KNOWN_STATUSES = ("active", "revoked", "pending")
KNOWN_CAPABILITIES = ("generate", "approve")


class ActorRegistryError(ValueError):
    """Raised when the actor registry is malformed."""


@dataclass(frozen=True)
class Actor:
    actor_id: str
    display_name: str
    aliases: tuple[str, ...]
    status: str
    evidence_capabilities: tuple[str, ...]

    def is_active(self) -> bool:
        return self.status == "active"

    def can(self, capability: str) -> bool:
        return capability in self.evidence_capabilities


@dataclass(frozen=True)
class ActorRegistry:
    actors: tuple[Actor, ...]
    by_normalized: dict[str, Actor] = field(default_factory=dict)

    @classmethod
    def from_actors(cls, actors: Iterable[Actor]) -> "ActorRegistry":
        collected = tuple(actors)
        index: dict[str, Actor] = {}
        for actor in collected:
            for name in (actor.actor_id, *actor.aliases):
                key = normalize_identity(name)
                if not key:
                    raise ActorRegistryError(f"actor {actor.actor_id} has an empty identity token")
                existing = index.get(key)
                if existing is not None and existing.actor_id != actor.actor_id:
                    raise ActorRegistryError(f"duplicate normalized identity: {name!r}")
                index[key] = actor
        return cls(actors=collected, by_normalized=index)

    def resolve(self, name: str) -> Actor | None:
        if not isinstance(name, str):
            return None
        return self.by_normalized.get(normalize_identity(name))


def load_actor_registry(path: Path) -> ActorRegistry:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ActorRegistryError(f"cannot read actor registry: {error}") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ActorRegistryError(f"invalid actor registry JSON: {error}") from error
    if not isinstance(raw, dict):
        raise ActorRegistryError("actor registry must be a JSON object")
    data = cast(dict[str, Any], raw)
    if data.get("schema_version") != "actor-registry-v1":
        raise ActorRegistryError("actor registry schema_version must be actor-registry-v1")
    actors_raw = data.get("actors")
    if not isinstance(actors_raw, list):
        raise ActorRegistryError("actor registry 'actors' must be an array")

    seen_ids: set[str] = set()
    actors: list[Actor] = []
    for entry in actors_raw:
        if not isinstance(entry, dict):
            raise ActorRegistryError("actor entries must be objects")
        item = cast(dict[str, Any], entry)
        actor_id = item.get("actor_id")
        if not isinstance(actor_id, str) or not actor_id.strip():
            raise ActorRegistryError("actor_id must be a non-empty string")
        normalized_id = normalize_identity(actor_id)
        if normalized_id in seen_ids:
            raise ActorRegistryError(f"duplicate actor_id: {actor_id!r}")
        seen_ids.add(normalized_id)
        status = item.get("status")
        if status not in KNOWN_STATUSES:
            raise ActorRegistryError(f"actor {actor_id} has unknown status: {status!r}")
        caps_raw = item.get("evidence_capabilities", [])
        if not isinstance(caps_raw, list) or any(
            capability not in KNOWN_CAPABILITIES for capability in caps_raw
        ):
            raise ActorRegistryError(f"actor {actor_id} has an unknown evidence capability")
        aliases_raw = item.get("aliases", [])
        if not isinstance(aliases_raw, list) or any(
            not isinstance(alias, str) or not alias for alias in aliases_raw
        ):
            raise ActorRegistryError(f"actor {actor_id} has an invalid alias")
        actors.append(
            Actor(
                actor_id=actor_id,
                display_name=str(item.get("display_name", actor_id)),
                aliases=tuple(aliases_raw),
                status=str(status),
                evidence_capabilities=tuple(caps_raw),
            )
        )
    return ActorRegistry.from_actors(actors)
