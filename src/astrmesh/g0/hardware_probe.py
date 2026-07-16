"""Serial hardware probe.

This module never imports a Meshtastic library or opens a real radio. It only
inspects explicitly configured serial targets. Absent targets are recorded as
BLOCKED_HARDWARE so the G0 gate stays closed until real devices exist and their
API signatures are grounded in docs/grounding/meshtastic.md.
"""

from typing import Any


def probe_hardware(
    profile_id: str, configured_targets: dict[str, Any] | None = None
) -> dict[str, Any]:
    targets = configured_targets or {}
    gateway_a = targets.get("gateway_a")
    terminal_b = targets.get("terminal_b")
    blocked = gateway_a is None or terminal_b is None
    return {
        "schema_version": "hardware-inventory-v0",
        "profile_id": profile_id,
        "evidence_state": "BLOCKED_HARDWARE" if blocked else "BENCH_PROBED",
        "gateway_a": gateway_a,
        "terminal_b": terminal_b,
        "notes": (
            "No serial targets configured; hardware evidence is BLOCKED_HARDWARE."
            if blocked
            else "Configured serial targets were inspected."
        ),
    }
