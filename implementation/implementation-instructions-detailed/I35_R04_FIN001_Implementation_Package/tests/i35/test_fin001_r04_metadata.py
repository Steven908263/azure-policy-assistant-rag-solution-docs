"""Small focused R04 contract tests: no Azure calls."""
import json

import pytest

from i35_r04_fin001_metadata import (
    ContractError,
    load_approval,
    plan_metadata_remediation,
    target_blob_metadata,
    validate_published_metadata,
)


@pytest.fixture
def contract():
    return load_approval()


def test_approved_scope_and_finance_only_group(contract):
    result = target_blob_metadata(contract)
    assert result["policy_scope"] == "Internal-Finance"
    assert json.loads(result["allowed_groups"]) == ["2d56a89a-0d21-4fb3-a3fe-2cf53df291ea"]


def test_valid_metadata_passes(contract):
    validate_published_metadata(target_blob_metadata(contract), contract)


@pytest.mark.parametrize("field,bad_value", [
    ("policy_scope", None),
    ("policy_scope", "Finance"),
    ("allowed_groups", "2d56a89a-0d21-4fb3-a3fe-2cf53df291ea"),
    ("allowed_groups", '["7bb39d1a-541d-4f59-bc9a-04dbef6c0d6d"]'),
    ("effective_date", "2026-04-21T00:00:00Z"),
])
def test_invalid_metadata_denied(contract, field, bad_value):
    data = target_blob_metadata(contract)
    if bad_value is None:
        del data[field]
    else:
        data[field] = bad_value
    with pytest.raises(ContractError):
        validate_published_metadata(data, contract)


def test_readonly_plan_preserves_other_metadata_and_requires_etag(contract):
    original = {"policy_category": "Finance", "custom_owner_note": "keep"}
    plan = plan_metadata_remediation(original, etag='"source-etag"', approval=contract)
    assert plan["proposed_complete_blob_metadata"]["custom_owner_note"] == "keep"
    assert plan["rollback_snapshot"]["original_complete_blob_metadata"] == original
    assert plan["if_match_etag_required"] == '"source-etag"'
    assert plan["technical_execution_authorized"] is False
    assert plan["status"] == "NO-GO"
    assert original == {"policy_category": "Finance", "custom_owner_note": "keep"}


def test_refuse_unpinned_plan(contract):
    with pytest.raises(ContractError):
        plan_metadata_remediation({}, etag="", approval=contract)


def test_refuse_tampered_contract(contract):
    contract["approved_metadata"]["allowed_groups"] = ["7bb39d1a-541d-4f59-bc9a-04dbef6c0d6d"]
    # Generated metadata cannot grant non-Finance access without a new contract.
    # The loader rejects altered persisted approval data; this tests target guard.
    with pytest.raises(ContractError):
        target_blob_metadata(contract)
