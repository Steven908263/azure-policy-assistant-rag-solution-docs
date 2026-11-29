# I-35 R04 — FIN-001 approved metadata contract (no Azure writes)

## Scope
This package adds three **new** files only:

- `i35-evidence/FIN-001-R04-approved-contract.json` — approved scope `Internal-Finance` and Finance-only group, plus explicit **NO-GO** mutation flags
- `i35_r04_fin001_metadata.py` — stand-alone fail-closed metadata validation and read-only conditional-update/rollback planning
- `tests/i35/test_fin001_r04_metadata.py` — 10 focused tests

It does **not** edit existing FIN-001 files, alter function registrations, touch Azure Blob/Search, or authorize migration. The displayed effective date is a **proposed target from the synthetic policy document**, subject to trusted source-baseline reconciliation before execution.

## Installation
1. Extract the package to a temporary folder outside your repository.
2. Confirm you are in `feature/I-35-fin001-strict-ingestion` **or create a new feature branch from a clean committed baseline**. PR #6 has already merged; prefer a **new** branch for R04. Your existing dirty working tree must be preserved.
3. Copy the three new files into matching repository-relative paths. **Do not overwrite existing files.**
4. Run project Python: `.\.venv\Scripts\python.exe -m pytest tests/i35/test_fin001_r04_metadata.py -q`.
5. Review and stage **only** these three files; commit and push on the new R04 branch; open PR to `main`.

## Approval vs operational authorization
The project owner approved FIN-001 Finance-only access and canonical `Internal-Finance` scope. This is **not** approval to mutate the source Blob or publish Search documents. `live_blob_mutation_authorized`, `search_publication_authorized`, and `technical_execution_authorized` remain false. The actual FIN-001 source ETag/byte baseline, existing approval evidence, metadata/update/rollback integration, and search health still require independent checks.

## Critical integration note
This module is **supplemental**; it does not automatically replace or integrate with existing `i35_r65_fin001_policy_scope.py`, `i35_r65_fin001_readonly_coordinator.py`, or existing migration guardrails. Review their signatures and integrate the contract through a separate targeted implementation task. Never bypass the existing admission/reconciliation/publication gates.
