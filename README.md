# AstrMesh

AstrMesh is an independent Yanvo technology reserve for offline event collaboration and a
deterministic weak-network laboratory. It is a standalone Python project, not a plugin and not an
official disaster-relief system.

The project is currently at the **G0 evidence gate**. Work at this gate establishes reproducible
engineering evidence before product behavior is added.

G0 or P0 completion must never be claimed unless the required manifest is independently verified,
every referenced evidence file exists, and every recorded SHA-256 matches.

## Development

Install the locked environment and Git hooks:

```console
uv sync
uv run pre-commit install
```

Run the four required verification checks:

```console
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
```
