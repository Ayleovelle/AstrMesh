import hashlib
import json
from pathlib import Path

from astrmesh.g0.cli import main


def test_verify_pending_candidate_returns_blocked_exit(capsys) -> None:
    code = main(["verify", "--candidate", "profiles/g0-candidate.json"])
    output = capsys.readouterr().out
    assert code == 2
    assert "BLOCKED_HARDWARE" in output


def test_probe_without_devices_records_missing_input(tmp_path: Path) -> None:
    code = main(
        [
            "probe-hardware",
            "--candidate",
            "profiles/g0-candidate.json",
            "--output-dir",
            str(tmp_path),
        ]
    )
    assert code == 2
    inventory = (tmp_path / "hardware-inventory.json").read_text(encoding="utf-8")
    assert "BLOCKED_HARDWARE" in inventory


def test_show_reports_gate_state_without_mutating_evidence(capsys) -> None:
    artifact_dir = Path("artifacts/g0/g0-pending-local-v1")

    def snapshot() -> dict[str, str]:
        return {
            str(path): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(artifact_dir.rglob("*"))
            if path.is_file()
        }

    before = snapshot()
    code = main(["show", "--candidate", "profiles/g0-candidate.json"])
    output = capsys.readouterr().out
    after = snapshot()

    assert code == 0
    assert "G0_CANDIDATE" in output
    assert "BLOCKED_HARDWARE" in output
    assert before == after


def test_duplicate_key_manifest_exits_malformed(tmp_path: Path) -> None:
    profiles_dir = tmp_path / "profiles"
    profiles_dir.mkdir()
    artifact_dir = tmp_path / "artifacts" / "g0" / "g0-real"
    artifact_dir.mkdir(parents=True)
    (artifact_dir / "hardware-inventory.json").write_text(
        json.dumps(
            {
                "schema_version": "hardware-inventory-v0",
                "profile_id": "g0-real",
                "evidence_state": "BLOCKED_HARDWARE",
                "gateway_a": None,
                "terminal_b": None,
                "notes": "none",
            }
        ),
        encoding="utf-8",
    )
    manifest_json = json.dumps(
        {
            "schema_version": "g0-manifest-v1",
            "profile_id": "g0-real",
            "overall_status": "BLOCKED_HARDWARE",
            "generated_at": "2026-07-16T00:00:00Z",
            "source_sha256": "1" * 64,
            "sut_id": "sut",
            "tool_versions": {"astrmesh": "0.1.0.dev1"},
            "entries": [
                {
                    "artifact_id": "wire-vectors",
                    "status": "NOT_RUN",
                    "evidence_origin": "analytic",
                    "responsible_role": "owner",
                    "generator": "",
                    "approver": "",
                    "unresolved_critical_high": 0,
                    "sut_id": "sut",
                    "source_sha256": "1" * 64,
                    "environment": {"os": "windows", "minimum_host": "host"},
                }
            ],
        }
    )
    # Inject a duplicate top-level key: honestly malformed, not merely pending.
    manifest_json = manifest_json.replace(
        '"overall_status": "BLOCKED_HARDWARE"',
        '"overall_status": "BLOCKED_HARDWARE", "overall_status": "BLOCKED_HARDWARE"',
        1,
    )
    (artifact_dir / "g0-manifest.json").write_text(manifest_json, encoding="utf-8")
    candidate = profiles_dir / "g0-candidate.json"
    candidate.write_text(
        json.dumps(
            {
                "schema_version": "g0-candidate-v1",
                "profile_id": "g0-real",
                "gate_state": "G0_CANDIDATE",
                "artifact_dir": "artifacts/g0/g0-real",
                "manifest": "artifacts/g0/g0-real/g0-manifest.json",
            }
        ),
        encoding="utf-8",
    )

    assert main(["verify", "--candidate", str(candidate)]) == 1
