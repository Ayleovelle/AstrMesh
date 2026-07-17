"""Loopback Runtime server.

Serves the EventGrid Runtime API on the loopback interface only. A local
adapter (e.g. an AstrBot plugin) talks to it over 127.0.0.1; it never binds a
routable address by default, and it performs no radio delivery.
"""

import argparse
from collections.abc import Iterable, Sequence
from pathlib import Path

from astrmesh.auth.models import ActorAuthorization, Grant
from astrmesh.eventgrid.commands import PUBLISH_EVENT
from astrmesh.runtime.api import build_app
from astrmesh.storage.database import open_runtime_database

DEFAULT_ENVIRONMENT = "PRODUCTION"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8787
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def default_local_publisher(
    areas: Iterable[str],
    *,
    environment: str = DEFAULT_ENVIRONMENT,
    actor_id: str = "runtime-local",
) -> ActorAuthorization:
    """A single local publisher explicitly granted PUBLISH_EVENT for the given
    areas — default-deny stays intact; nothing is published without a grant."""
    grants = tuple(
        Grant(area=area, action=PUBLISH_EVENT, environment=environment) for area in areas
    )
    return ActorAuthorization(
        actor_id=actor_id,
        roles=("RUNTIME_LOCAL",),
        grants=grants,
        projection_revision=1,
    )


def serve(
    *,
    db_path: Path,
    areas: Iterable[str],
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    environment: str = DEFAULT_ENVIRONMENT,
) -> None:
    if host not in _LOOPBACK_HOSTS:
        raise ValueError(f"Runtime API binds loopback only; refusing non-loopback host {host!r}")
    import uvicorn

    connection = open_runtime_database(db_path, check_same_thread=False)
    app = build_app(
        connection,
        publisher=default_local_publisher(areas, environment=environment),
    )
    uvicorn.run(app, host=host, port=port)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="astrmesh-runtime")
    subparsers = parser.add_subparsers(dest="command", required=True)
    serve_parser = subparsers.add_parser("serve", help="serve the loopback Runtime API")
    serve_parser.add_argument("--db", required=True, type=Path)
    serve_parser.add_argument("--host", default=DEFAULT_HOST)
    serve_parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    serve_parser.add_argument("--area", action="append", dest="areas")
    serve_parser.add_argument("--environment", default=DEFAULT_ENVIRONMENT)
    args = parser.parse_args(argv)

    if args.command == "serve":
        serve(
            db_path=args.db,
            areas=args.areas or ["B_ZONE"],
            host=args.host,
            port=args.port,
            environment=args.environment,
        )
        return 0
    return 1


def entrypoint() -> None:
    raise SystemExit(main())
