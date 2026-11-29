"""R04: FIN-001 approved metadata contract and *read-only* remediation plan.

No Azure SDK, network connection, secret loading or write operations occur here.
This is a supplemental metadata contract; integrate it with the existing
I-35 read-only coordinator / scope validator only after reviewing their APIs.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

APPROVAL_FILENAME = "FIN-001-R04-approved-contract.json"
_UUID = re.compile(r"^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$")
_METADATA_KEYS = ("policy_scope", "policy_category", "policy_name", "effective_date", "allowed_groups")


class ContractError(ValueError):
    """Deny an invalid or unapproved FIN-001 metadata contract."""


def load_approval(path: str | Path | None = None) -> dict[str, Any]:
    if path is None:
        path = Path(__file__).resolve().parent / "i35-evidence" / APPROVAL_FILENAME
    approval = json.loads(Path(path).read_text(encoding="utf-8"))
    _require_valid_approval(approval)
    return approval


def _require_valid_approval(approval: Mapping[str, Any]) -> None:
    expected = approval.get("approved_metadata", {})
    if (
        approval.get("policy_id") != "FIN-001"
        or approval.get("document_path") != "finance/finance_policy_FIN-001.docx"
        or approval.get("deployment", {}).get("contract_approved") is not True
        or approval.get("deployment", {}).get("live_blob_mutation_authorized") is not False
        or approval.get("deployment", {}).get("search_publication_authorized") is not False
        or approval.get("deployment", {}).get("fin001_migration_status") != "NO-GO"
        or expected.get("policy_scope") != "Internal-Finance"
        or expected.get("policy_category") != "Finance"
        or expected.get("policy_name") != "Finance Policy"
        or expected.get("effective_date") != "2026-10-01T00:00:00Z"
        or expected.get("allowed_groups") != ["2d56a89a-0d21-4fb3-a3fe-2cf53df291ea"]
    ):
        raise ContractError("Unapproved or altered FIN-001 contract: fail closed")


def target_blob_metadata(approval: Mapping[str, Any]) -> dict[str, str]:
    """Return Blob-compatible strings; group list is canonical JSON text."""
    _require_valid_approval(approval)
    expected = approval["approved_metadata"]
    groups = expected["allowed_groups"]
    if not isinstance(groups, list) or len(groups) != 1 or not all(
        isinstance(group, str) and _UUID.fullmatch(group) for group in groups
    ):
        raise ContractError("Invalid approved groups")
    return {
        "policy_scope": expected["policy_scope"],
        "policy_category": expected["policy_category"],
        "policy_name": expected["policy_name"],
        "effective_date": expected["effective_date"],
        "allowed_groups": json.dumps(groups, separators=(",", ":"), ensure_ascii=True),
    }


def validate_published_metadata(metadata: Mapping[str, Any], approval: Mapping[str, Any]) -> None:
    """Fail closed on absent, malformed, or mismatched authoritative fields."""
    if not isinstance(metadata, Mapping):
        raise ContractError("Metadata must be an object")
    target = target_blob_metadata(approval)
    for key, expected in target.items():
        current = metadata.get(key)
        if not isinstance(current, str) or current != expected:
            raise ContractError(f"Missing, malformed, or unapproved {key}")
    try:
        groups = json.loads(metadata["allowed_groups"])
    except (TypeError, ValueError) as exc:
        raise ContractError("allowed_groups is not valid JSON") from exc
    if groups != approval["approved_metadata"]["allowed_groups"]:
        raise ContractError("Unauthorized allowed_groups")


def plan_metadata_remediation(
    existing: Mapping[str, Any], *, etag: str, approval: Mapping[str, Any]
) -> dict[str, Any]:
    """Produce an *unexecutable* plan. Never sets Blob metadata or writes Search.

    Consumer must separately re-read/pin source bytes + ETag against the
    existing trusted FIN-001 baseline, obtain technical change authorization,
    apply an If-Match conditional mutation, and capture the *new* ETag before
    any rollback. This function does none of those things.
    """
    if not isinstance(existing, Mapping) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in existing.items()
    ):
        raise ContractError("Existing Blob metadata must be string-to-string")
    if not isinstance(etag, str) or not etag.strip():
        raise ContractError("A pinned, non-empty source ETag is required")
    if any(not k for k in existing):
        raise ContractError("Empty metadata key")
    target = target_blob_metadata(approval)
    proposed = dict(existing)
    proposed.update(target)  # preserve unrelated metadata: Blob set_metadata replaces all values
    changes = {
        key: {"before": existing.get(key), "after": target[key]}
        for key in _METADATA_KEYS if existing.get(key) != target[key]
    }
    return {
        "policy_id": "FIN-001",
        "operation": "READ_ONLY_PLAN_NO_AZURE_WRITES",
        "approved_scope": "Internal-Finance",
        "if_match_etag_required": etag,
        "metadata_changes": changes,
        "proposed_complete_blob_metadata": proposed,
        "rollback_snapshot": {"original_complete_blob_metadata": dict(existing), "original_etag": etag},
        "rollback_requires_new_post_update_etag": True,
        "technical_execution_authorized": False,
        "index_publication_authorized": False,
        "status": "NO-GO",
    }
