import hashlib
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
