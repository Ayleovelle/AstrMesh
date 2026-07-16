"""Immutable evidence verification results."""

from dataclasses import dataclass


@dataclass(frozen=True)
class VerificationIssue:
    code: str
    artifact_id: str
    detail: str


@dataclass(frozen=True)
class VerificationResult:
    passed: bool
    issues: tuple[VerificationIssue, ...]
