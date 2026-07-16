"""Honest G0 status CLI.

Exit codes never claim more than the evidence supports:
  verify: 0 only for an independently verified G0_PASS, 1 for malformed/FAIL,
          2 for a valid DRAFT/NOT_RUN/BLOCKED_HARDWARE candidate.
  probe-hardware: 2 when no real device is configured (BLOCKED_HARDWARE).
  show: 0, read-only status without mutating evidence.
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from astrmesh.g0.hardware_probe import probe_hardware
from astrmesh.g0.profiles import CandidateProfile, CandidateProfileError, load_candidate

_MALFORMED_CODES = frozenset({"INVALID_MANIFEST", "DUPLICATE_JSON_KEY"})


def _read_manifest(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _print_status(candidate: CandidateProfile, manifest: dict[str, Any]) -> None:
    print(f"gate_state: {candidate.gate_state}")
    print(f"overall_status: {manifest.get('overall_status')}")
    print(f"manifest_verified: {candidate.verification.passed}")
    print("artifacts:")
    for entry in manifest.get("entries", []):
        print(f"  {entry.get('artifact_id')}: {entry.get('status')}")
    if candidate.verification.issues:
        print("issues:")
        for issue in candidate.verification.issues:
            print(f"  {issue.code} {issue.artifact_id}: {issue.detail}")


def _verify(candidate_path: str) -> int:
    try:
        candidate = load_candidate(Path(candidate_path))
    except CandidateProfileError as error:
        print(f"INVALID_CANDIDATE: {error}")
        return 1
    manifest = _read_manifest(candidate.manifest_path)
    overall = manifest.get("overall_status")
    _print_status(candidate, manifest)
    malformed = any(issue.code in _MALFORMED_CODES for issue in candidate.verification.issues)
    if overall == "PASS":
        if candidate.verification.passed and candidate.gate_state == "G0_PASS":
            return 0
        return 1
    if overall == "FAIL" or malformed:
        return 1
    return 2


def _show(candidate_path: str) -> int:
    try:
        candidate = load_candidate(Path(candidate_path))
    except CandidateProfileError as error:
        print(f"INVALID_CANDIDATE: {error}")
        return 1
    _print_status(candidate, _read_manifest(candidate.manifest_path))
    return 0


def _probe(candidate_path: str, output_dir: str) -> int:
    try:
        candidate = load_candidate(Path(candidate_path))
    except CandidateProfileError as error:
        print(f"INVALID_CANDIDATE: {error}")
        return 1
    inventory = probe_hardware(candidate.profile_id, configured_targets=None)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "hardware-inventory.json").write_text(
        json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"evidence_state: {inventory['evidence_state']}")
    return 0 if inventory["evidence_state"] != "BLOCKED_HARDWARE" else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="astrmesh-g0")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("verify", "show"):
        command = subparsers.add_parser(name)
        command.add_argument("--candidate", required=True)
    probe = subparsers.add_parser("probe-hardware")
    probe.add_argument("--candidate", required=True)
    probe.add_argument("--output-dir", required=True)

    args = parser.parse_args(argv)
    if args.command == "verify":
        return _verify(args.candidate)
    if args.command == "show":
        return _show(args.candidate)
    return _probe(args.candidate, args.output_dir)


def entrypoint() -> None:
    raise SystemExit(main(sys.argv[1:]))
