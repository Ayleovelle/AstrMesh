"""G0 evidence manifest verification."""

import json
import re
from datetime import datetime, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any, cast

from astrmesh.auth.registry import Actor, ActorRegistry, load_actor_registry

from .approval import approval_message, approval_statement, verify_ed25519
from .hashes import sha256_file
from .models import VerificationIssue, VerificationResult

_ACTOR_REGISTRY_PATH = (
    Path(__file__).resolve().parents[3] / "contracts" / "actors" / "actor-registry-v1.json"
)


@lru_cache(maxsize=1)
def _default_registry() -> ActorRegistry:
    return load_actor_registry(_ACTOR_REGISTRY_PATH)


MANIFEST_STATES = (
    "DRAFT",
    "NOT_RUN",
    "BLOCKED_HARDWARE",
    "FAIL",
    "PASS",
)
EVIDENCE_ORIGINS = ("analytic", "simulation", "bench_hardware")
SCHEMA_VERSIONS = ("g0-manifest-v1", "g0-manifest-v2")
G0_ARTIFACT_REGISTRY = {
    "payload-budget": True,
    "resource-budget": False,
    "wire-vectors": False,
    "threat-model": False,
    "code-tables": False,
    "runtime-profile": False,
    "hardware-inventory": True,
    "ack-semantics": True,
    "terminal-spike": True,
    "product-profile": False,
}
MANIFEST_FIELDS = frozenset(
    {
        "schema_version",
        "profile_id",
        "overall_status",
        "generated_at",
        "source_sha256",
        "sut_id",
        "tool_versions",
        "entries",
    }
)
ENTRY_FIELDS = frozenset(
    {
        "artifact_id",
        "status",
        "evidence_origin",
        "responsible_role",
        "generator",
        "approver",
        "unresolved_critical_high",
        "started_at",
        "finished_at",
        "command",
        "exit_code",
        "sut_id",
        "source_sha256",
        "environment",
        "files",
    }
)
ENVIRONMENT_FIELDS = frozenset({"os", "minimum_host"})
FILE_FIELDS = frozenset({"path", "sha256"})
SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
UTC_TIMESTAMP_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")


class DuplicateJsonKeyError(ValueError):
    pass


def reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            raise DuplicateJsonKeyError(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def issue(code: str, artifact_id: str, detail: str) -> VerificationIssue:
    return VerificationIssue(code=code, artifact_id=artifact_id, detail=detail)


def is_non_empty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_sha256(value: object) -> bool:
    return isinstance(value, str) and SHA256_PATTERN.fullmatch(value) is not None


def parse_utc_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or UTC_TIMESTAMP_PATTERN.fullmatch(value) is None:
        return None
    try:
        timestamp = datetime.fromisoformat(value)
    except ValueError:
        return None
    if timestamp.tzinfo is None or timestamp.utcoffset() != timedelta(0):
        return None
    return timestamp


def unknown_fields(
    value: dict[str, Any],
    allowed: frozenset[str],
    artifact_id: str,
    scope: str,
) -> list[VerificationIssue]:
    unknown = sorted(set(value) - allowed)
    if not unknown:
        return []
    return [
        issue(
            "UNKNOWN_FIELD",
            artifact_id,
            f"{scope} contains unknown fields: {', '.join(unknown)}",
        )
    ]


def validate_manifest_shape(data: dict[str, Any]) -> list[VerificationIssue]:
    issues = unknown_fields(data, MANIFEST_FIELDS, "", "manifest")
    invalid_fields: list[str] = []
    if data.get("schema_version") not in SCHEMA_VERSIONS:
        invalid_fields.append("schema_version")
    if not is_non_empty_string(data.get("profile_id")):
        invalid_fields.append("profile_id")
    if data.get("overall_status") not in MANIFEST_STATES:
        invalid_fields.append("overall_status")
    if parse_utc_timestamp(data.get("generated_at")) is None:
        invalid_fields.append("generated_at")
    if not is_sha256(data.get("source_sha256")):
        invalid_fields.append("source_sha256")
    if not is_non_empty_string(data.get("sut_id")):
        invalid_fields.append("sut_id")
    tool_versions = data.get("tool_versions")
    if (
        not isinstance(tool_versions, dict)
        or not tool_versions
        or not all(
            is_non_empty_string(name) and is_non_empty_string(version)
            for name, version in tool_versions.items()
        )
    ):
        invalid_fields.append("tool_versions")
    entries = data.get("entries")
    if not isinstance(entries, list) or not entries:
        invalid_fields.append("entries")
    if invalid_fields:
        issues.append(
            issue(
                "INVALID_MANIFEST",
                "",
                f"invalid manifest fields: {', '.join(invalid_fields)}",
            )
        )
    return issues


def validate_environment(
    value: object,
    artifact_id: str,
) -> list[VerificationIssue]:
    if not isinstance(value, dict):
        return [issue("INVALID_ENTRY", artifact_id, "environment must be an object")]
    environment = cast(dict[str, Any], value)
    issues = unknown_fields(
        environment,
        ENVIRONMENT_FIELDS,
        artifact_id,
        "environment",
    )
    if not all(is_non_empty_string(environment.get(field)) for field in ENVIRONMENT_FIELDS):
        issues.append(
            issue(
                "INVALID_ENTRY",
                artifact_id,
                "environment requires non-empty os and minimum_host",
            )
        )
    return issues


def validate_evidence_file_shape(
    value: object,
    artifact_id: str,
) -> list[VerificationIssue]:
    if not isinstance(value, dict):
        return [issue("INVALID_FILE", artifact_id, "evidence file must be an object")]
    evidence_file = cast(dict[str, Any], value)
    issues = unknown_fields(evidence_file, FILE_FIELDS, artifact_id, "evidence file")
    if not is_non_empty_string(evidence_file.get("path")) or not is_sha256(
        evidence_file.get("sha256")
    ):
        issues.append(
            issue(
                "INVALID_FILE",
                artifact_id,
                "evidence file requires a relative path and lowercase SHA-256",
            )
        )
    return issues


def validate_entry_shape(
    entry: dict[str, Any], allowed_fields: frozenset[str] = ENTRY_FIELDS
) -> list[VerificationIssue]:
    artifact_value = entry.get("artifact_id")
    artifact_id = artifact_value if isinstance(artifact_value, str) else ""
    issues = unknown_fields(entry, allowed_fields, artifact_id, "entry")
    invalid_fields: list[str] = []
    if not is_non_empty_string(artifact_value):
        invalid_fields.append("artifact_id")
    status = entry.get("status")
    if status not in MANIFEST_STATES:
        invalid_fields.append("status")
    if entry.get("evidence_origin") not in EVIDENCE_ORIGINS:
        invalid_fields.append("evidence_origin")
    if not is_non_empty_string(entry.get("responsible_role")):
        invalid_fields.append("responsible_role")
    if not isinstance(entry.get("generator"), str):
        invalid_fields.append("generator")
    if not isinstance(entry.get("approver"), str):
        invalid_fields.append("approver")
    if status == "PASS":
        for field in ("responsible_role", "generator", "approver"):
            value = entry.get(field)
            if isinstance(value, str) and value != value.strip():
                invalid_fields.append(field)
    open_risks = entry.get("unresolved_critical_high")
    if not isinstance(open_risks, int) or isinstance(open_risks, bool) or open_risks < 0:
        invalid_fields.append("unresolved_critical_high")
    if not is_non_empty_string(entry.get("sut_id")):
        invalid_fields.append("sut_id")
    if not is_sha256(entry.get("source_sha256")):
        invalid_fields.append("source_sha256")
    issues.extend(validate_environment(entry.get("environment"), artifact_id))

    # Run-only evidence facts are required for PASS (a completed, verified run)
    # and optional for pending states (DRAFT/NOT_RUN/BLOCKED_HARDWARE), so a
    # not-yet-run artifact is never forced to invent a command, exit code or
    # timestamps. When a pending entry does provide one, it is still validated.
    requires_run_evidence = status == "PASS"
    for field in ("started_at", "finished_at"):
        value = entry.get(field)
        if value is None and not requires_run_evidence:
            continue
        if parse_utc_timestamp(value) is None:
            invalid_fields.append(field)
    command = entry.get("command")
    if (command is not None or requires_run_evidence) and not is_non_empty_string(command):
        invalid_fields.append("command")
    exit_code = entry.get("exit_code")
    if (exit_code is not None or requires_run_evidence) and (
        not isinstance(exit_code, int) or isinstance(exit_code, bool)
    ):
        invalid_fields.append("exit_code")
    files = entry.get("files")
    if files is None and not requires_run_evidence:
        pass
    elif not isinstance(files, list):
        invalid_fields.append("files")
    else:
        if requires_run_evidence and not files:
            invalid_fields.append("files")
        for evidence_file in files:
            issues.extend(validate_evidence_file_shape(evidence_file, artifact_id))
    if invalid_fields:
        issues.append(
            issue(
                "INVALID_ENTRY",
                artifact_id,
                f"invalid entry fields: {', '.join(invalid_fields)}",
            )
        )
    return issues


def resolve_evidence_path(root: Path, relative_path: str) -> Path | None:
    relative = Path(relative_path)
    if relative.is_absolute():
        return None
    resolved_root = root.resolve()
    resolved_path = (resolved_root / relative).resolve()
    try:
        resolved_path.relative_to(resolved_root)
    except ValueError:
        return None
    return resolved_path


def verify_evidence_files(
    manifest_dir: Path,
    entry: dict[str, Any],
    artifact_id: str,
) -> list[VerificationIssue]:
    files = entry.get("files")
    if not isinstance(files, list):
        return []
    issues: list[VerificationIssue] = []
    for value in files:
        if not isinstance(value, dict):
            continue
        evidence_file = cast(dict[str, Any], value)
        relative_path = evidence_file.get("path")
        expected_hash = evidence_file.get("sha256")
        if not is_non_empty_string(relative_path) or not is_sha256(expected_hash):
            continue
        assert isinstance(relative_path, str)
        assert isinstance(expected_hash, str)
        artifact_path = resolve_evidence_path(manifest_dir, relative_path)
        if artifact_path is None:
            issues.append(issue("PATH_ESCAPE", artifact_id, relative_path))
        elif not artifact_path.is_file():
            issues.append(issue("MISSING_FILE", artifact_id, relative_path))
        else:
            try:
                actual_hash = sha256_file(artifact_path)
            except OSError as error:
                issues.append(
                    issue(
                        "FILE_READ_ERROR",
                        artifact_id,
                        f"{relative_path}: {error}",
                    )
                )
            else:
                if actual_hash != expected_hash:
                    issues.append(issue("HASH_MISMATCH", artifact_id, relative_path))
    return issues


def verify_entry_approval(
    entry: dict[str, Any],
    artifact_id: str,
    data: dict[str, Any],
    generator_actor: Actor | None,
    approver_actor: Actor | None,
) -> list[VerificationIssue]:
    approval = entry.get("approval")
    if not isinstance(approval, dict):
        return [issue("MISSING_APPROVAL", artifact_id, "PASS entry requires an approval object")]
    approval_data = cast(dict[str, Any], approval)
    approver_key_id = approval_data.get("approver_key_id")
    approved_at = approval_data.get("approved_at")
    signature = approval_data.get("signature")
    if (
        not is_non_empty_string(approver_key_id)
        or parse_utc_timestamp(approved_at) is None
        or not is_non_empty_string(signature)
    ):
        return [issue("MISSING_APPROVAL", artifact_id, "approval object is incomplete")]
    if approver_actor is None:
        return []
    assert isinstance(approver_key_id, str)
    assert isinstance(signature, str)
    assert isinstance(approved_at, str)
    key = approver_actor.active_key(approver_key_id)
    if key is None:
        return [
            issue(
                "APPROVAL_KEY_MISMATCH",
                artifact_id,
                "approver_key_id is not an active key of the resolved approver",
            )
        ]
    files = entry.get("files")
    statement = approval_statement(
        profile_id=str(data.get("profile_id")),
        sut_id=str(data.get("sut_id")),
        source_sha256=str(data.get("source_sha256")),
        artifact_id=artifact_id,
        evidence_origin=str(entry.get("evidence_origin")),
        unresolved_critical_high=entry.get("unresolved_critical_high"),
        files=files if isinstance(files, list) else [],
        generator_actor_id=generator_actor.actor_id if generator_actor is not None else "",
        approver_actor_id=approver_actor.actor_id,
        approved_at=approved_at,
    )
    if not verify_ed25519(key.public_key, signature, approval_message(statement)):
        return [
            issue("APPROVAL_SIGNATURE_INVALID", artifact_id, "approval signature does not verify")
        ]
    return []


def invalid_manifest(detail: str) -> VerificationResult:
    return VerificationResult(
        passed=False,
        issues=(issue("INVALID_MANIFEST", "", detail),),
    )


def verify_g0_manifest(path: Path, registry: ActorRegistry | None = None) -> VerificationResult:
    active_registry = registry if registry is not None else _default_registry()
    try:
        raw_data: Any = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_json_keys,
        )
    except DuplicateJsonKeyError as error:
        return VerificationResult(
            passed=False,
            issues=(issue("DUPLICATE_JSON_KEY", "", str(error)),),
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        return invalid_manifest(str(error))
    if not isinstance(raw_data, dict):
        return invalid_manifest("manifest must be an object")
    data = cast(dict[str, Any], raw_data)
    schema_version = data.get("schema_version")
    allowed_entry_fields = (
        ENTRY_FIELDS | frozenset({"approval"})
        if schema_version == "g0-manifest-v2"
        else ENTRY_FIELDS
    )
    entries_value = data.get("entries")
    if not isinstance(entries_value, list):
        return invalid_manifest("manifest entries must be an array")

    issues = validate_manifest_shape(data)
    generated_at = parse_utc_timestamp(data.get("generated_at"))
    all_pass = bool(entries_value)
    seen_artifacts: set[str] = set()
    for value in entries_value:
        if not isinstance(value, dict):
            issues.append(issue("INVALID_ENTRY", "", "entry must be an object"))
            all_pass = False
            continue
        entry = cast(dict[str, Any], value)
        artifact_value = entry.get("artifact_id")
        artifact_id = artifact_value if isinstance(artifact_value, str) else ""
        issues.extend(validate_entry_shape(entry, allowed_entry_fields))
        if artifact_id in seen_artifacts:
            issues.append(
                issue(
                    "DUPLICATE_ARTIFACT",
                    artifact_id,
                    "artifact_id must be unique within a manifest",
                )
            )
        seen_artifacts.add(artifact_id)

        status = entry.get("status")
        all_pass = all_pass and status == "PASS"
        started_at = parse_utc_timestamp(entry.get("started_at"))
        finished_at = parse_utc_timestamp(entry.get("finished_at"))
        if started_at is not None and finished_at is not None:
            if started_at > finished_at:
                issues.append(
                    issue(
                        "INVALID_TIME_ORDER",
                        artifact_id,
                        "started_at must not be after finished_at",
                    )
                )
            if generated_at is not None and finished_at > generated_at:
                issues.append(
                    issue(
                        "INVALID_TIME_ORDER",
                        artifact_id,
                        "finished_at must not be after manifest generated_at",
                    )
                )
        if entry.get("source_sha256") != data.get("source_sha256"):
            issues.append(
                issue(
                    "SOURCE_MISMATCH",
                    artifact_id,
                    "artifact source_sha256 must match the manifest source",
                )
            )
        if entry.get("sut_id") != data.get("sut_id"):
            issues.append(
                issue(
                    "SUT_MISMATCH",
                    artifact_id,
                    "artifact sut_id must match the manifest SUT",
                )
            )
        if status == "PASS":
            generator = entry.get("generator")
            approver = entry.get("approver")
            accountable_fields = (
                ("responsible_role", "MISSING_RESPONSIBLE_ROLE"),
                ("generator", "MISSING_GENERATOR"),
                ("approver", "MISSING_APPROVER"),
            )
            for field, issue_code in accountable_fields:
                if not is_non_empty_string(entry.get(field)):
                    issues.append(
                        issue(
                            issue_code,
                            artifact_id,
                            f"PASS requires a non-empty {field}",
                        )
                    )
            generator_actor = None
            approver_actor = None
            if is_non_empty_string(generator) and is_non_empty_string(approver):
                assert isinstance(generator, str)
                assert isinstance(approver, str)
                generator_actor = active_registry.resolve(generator)
                approver_actor = active_registry.resolve(approver)
                if generator_actor is None or not generator_actor.is_active():
                    issues.append(
                        issue(
                            "UNKNOWN_GENERATOR",
                            artifact_id,
                            "generator must resolve to an active registered actor",
                        )
                    )
                elif not generator_actor.can("generate"):
                    issues.append(
                        issue(
                            "GENERATOR_NOT_AUTHORIZED",
                            artifact_id,
                            "generator lacks the generate capability",
                        )
                    )
                if approver_actor is None or not approver_actor.is_active():
                    issues.append(
                        issue(
                            "UNKNOWN_APPROVER",
                            artifact_id,
                            "approver must resolve to an active registered actor",
                        )
                    )
                elif not approver_actor.can("approve"):
                    issues.append(
                        issue(
                            "APPROVER_NOT_AUTHORIZED",
                            artifact_id,
                            "approver lacks the approve capability",
                        )
                    )
                if (
                    generator_actor is not None
                    and approver_actor is not None
                    and generator_actor.actor_id == approver_actor.actor_id
                ):
                    issues.append(
                        issue(
                            "SELF_APPROVAL",
                            artifact_id,
                            "evidence generator cannot approve the same artifact",
                        )
                    )
            if schema_version == "g0-manifest-v2":
                issues.extend(
                    verify_entry_approval(entry, artifact_id, data, generator_actor, approver_actor)
                )
            if entry.get("unresolved_critical_high") != 0:
                issues.append(
                    issue(
                        "OPEN_HIGH_RISK",
                        artifact_id,
                        "PASS requires zero unresolved Critical or High findings",
                    )
                )
            exit_code = entry.get("exit_code")
            if isinstance(exit_code, int) and not isinstance(exit_code, bool) and exit_code != 0:
                issues.append(
                    issue(
                        "NONZERO_PASS_EXIT",
                        artifact_id,
                        "PASS requires a zero command exit code",
                    )
                )
            if (
                G0_ARTIFACT_REGISTRY.get(artifact_id) is True
                and entry.get("evidence_origin") != "bench_hardware"
            ):
                issues.append(
                    issue(
                        "INVALID_EVIDENCE_ORIGIN",
                        artifact_id,
                        "hardware PASS requires bench_hardware evidence",
                    )
                )
        issues.extend(verify_evidence_files(path.parent, entry, artifact_id))

    requested_pass = data.get("overall_status") == "PASS"
    if requested_pass:
        if schema_version != "g0-manifest-v2":
            issues.append(
                issue(
                    "UNSIGNED_APPROVAL_PROTOCOL",
                    "",
                    "overall PASS requires the signed approval protocol (g0-manifest-v2)",
                )
            )
        required_artifacts = set(G0_ARTIFACT_REGISTRY)
        for artifact_id in sorted(required_artifacts - seen_artifacts):
            issues.append(
                issue(
                    "MISSING_REQUIRED_ARTIFACT",
                    artifact_id,
                    "overall PASS requires this G0 artifact",
                )
            )
        for artifact_id in sorted(seen_artifacts - required_artifacts):
            issues.append(
                issue(
                    "UNKNOWN_ARTIFACT",
                    artifact_id,
                    "artifact is not part of the G0 manifest v1 registry",
                )
            )
    if requested_pass and not all_pass:
        issues.append(
            issue(
                "FALSE_OVERALL_PASS",
                "",
                "overall PASS requires every artifact entry to be PASS",
            )
        )
    return VerificationResult(
        passed=requested_pass and all_pass and not issues,
        issues=tuple(issues),
    )
