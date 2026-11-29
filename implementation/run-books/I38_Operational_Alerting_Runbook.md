# I-38 Operational Alerting — DEV Configuration Record

**Project:** Azure Policy Assistant RAG  
**Environment:** Development (DEV)  
**Record date:** 2026-11-29  
**Status:** Operational alert rules created and enabled; notification action-group test successful. Configuration documented; infrastructure-as-code management deferred to a later hardening PR.

## 1. Purpose and scope

I-38 adds operational diagnostics and alerting for the Azure Policy Assistant orchestration API. This record describes the two I-38 Azure Monitor log-search alerts and their notification action group. Alert payloads must not include policy content, user prompts, tokens, or request bodies.

| Component | Configuration |
|---|---|
| Azure subscription | Azure subscription 1 |
| Resource group | `policy-assist-orchestration-func-app-dev_group` |
| Application Insights scope | `policy-assist-orchestration-func-app-dev` (Application Insights resource) |
| Orchestrator Function App | `policy-assist-orchestration-func-app-dev` |
| Azure Monitor signal | Custom log search / aggregated logs |
| Severity | 2 — Warning |
| Approved DEV threshold | At least 2 qualifying failures in 15 minutes |
| Evaluation frequency | 5 minutes (configured during alert setup; recheck in rule details if needed) |
| Notification action group | `ag-policy-assistant-operations-dev` |
| Monitoring location / rule region | West US 3 (as shown during setup) |

The user explicitly approved the initially provisional DEV thresholds on 2026-11-29. Approval applies to DEV configuration; revisit thresholds when representative traffic baselines become available.

## 2. Alert A — Repeated Azure AI Search failures

| Property | Value |
|---|---|
| Rule name | `I38-Search-Unavailable-Repeated-DEV` |
| Target | Application Insights `policy-assist-orchestration-func-app-dev` |
| Signal | Log search |
| Operational event | `I38_OPERATIONAL_EVENT` |
| Service | `search` |
| Code | `SEARCH_UNAVAILABLE` |
| Outcome | `failure` |
| Measure | `FailedRequests` (distinct request IDs) |
| Operator / threshold | `>= 2` |
| Window | 15 minutes |
| Evaluation frequency | 5 minutes (setup target; verify persisted configuration if auditing) |
| Enabled status | **Enabled**, observed in Azure Monitor alert-rule listing |
| Severity | 2 — Warning |

### KQL

```kusto
traces
| where timestamp > ago(15m)
| where message contains "I38_OPERATIONAL_EVENT"
| extend EventJson = extract(
    @"I38_OPERATIONAL_EVENT\s+(\{[^}]+\})", 1, message)
| extend Event = parse_json(EventJson)
| where tostring(Event.code) == "SEARCH_UNAVAILABLE"
| where tostring(Event.outcome) == "failure"
| summarize FailedRequests = dcount(tostring(Event.request_id))
```

**Reason for distinct count:** The backend can emit an I-38 event both as a standalone trace and inside a request-completion trace; distinct request IDs avoid double-counting the same failed request.

**Evidence:** Rule appeared in the Azure Monitor alert-rule list with condition `FailedRequests >= 2`, signal `Log search`, target resource type `Application Insights`, severity 2, and Enabled status.

## 3. Alert B — Function API HTTP 5xx spike

| Property | Value |
|---|---|
| Actual Azure rule name | `policy-assistant-operations-dev` |
| Functional identifier | I-38 HTTP 5xx alert (name retained as created) |
| Target | Application Insights `policy-assist-orchestration-func-app-dev` |
| Signal | Log search |
| Service | `orchestrator` / `policy_chat` |
| Failure category | HTTP 5xx (`HTTP_5XX` is an alert description category, not an I-38 emitted event code) |
| Measure | Numeric column `FailedRequests` |
| Operator / threshold | `>= 2` |
| Window / aggregation granularity | 15 minutes |
| Numeric aggregation | Maximum |
| Evaluation frequency | 5 minutes (configured during setup; recheck in rule details if needed) |
| Enabled status | **Enabled**, observed in Azure Monitor alert-rule listing |
| Severity | 2 — Warning |

### KQL

```kusto
requests
| where timestamp > ago(15m)
| where name == "policy_chat"
| where toint(resultCode) >= 500
| summarize FailedRequests = sum(itemCount)
```

**Why `sum(itemCount)`:** Application Insights request telemetry may be sampled; `itemCount` represents the sampling weight. The alert measures the numeric result, **not** the count of output rows (the summarize statement returns a row even for zero failures).

**Evidence:** The Azure Monitor rule overview for `policy-assistant-operations-dev` displayed the exact HTTP 5xx KQL above and condition `FailedRequests >= 2`. Its Actions tab showed only `ag-policy-assistant-operations-dev`. The prior alert-rule list showed the rule as Enabled.

**Naming clarification:** The intended name was `I38-Function-HTTP-5xx-Spike-DEV`, but that name was *not* present in the observed Azure Monitor list. The verified actual rule is `policy-assistant-operations-dev`; do not assume the intended-name rule exists.

## 4. Notification action group

| Property | Value |
|---|---|
| Action group | `ag-policy-assistant-operations-dev` |
| Resource group | `policy-assist-orchestration-func-app-dev_group` |
| Location | East US (Action Group metadata; different from the monitored resource's region) |
| Notification channels | 1 email; 1 SMS message |
| Email verification | Verified in Azure Portal |
| Action-group test | Azure Portal reported **“Test completed successfully”** |
| Email test | **Success** |
| SMS test | **Success** |

The Azure Portal reported both notification-channel test actions as successful. Actual inbox/handset receipt was not separately demonstrated in the supplied screenshots. Do not put recipient addresses or phone numbers into alert descriptions or infrastructure-as-code source files; store them via approved configuration/secret management as appropriate.

## 5. Baseline, threshold approval, and evaluation

At the time of configuration, the observed seven-day baseline included **0** `SEARCH_UNAVAILABLE` events and **1** HTTP 5xx request (in one 15-minute bucket). Because this baseline was sparse, thresholds of `>= 2` events/requests in 15 minutes were proposed for DEV rather than derived from strong statistical evidence. The user explicitly **approved those provisional thresholds for DEV on 2026-11-29**, allowing both alerts to remain enabled.

Operational follow-up: review alert volume, false positives, and representative traffic after sufficient runtime data has accumulated; adjust thresholds through a documented change.

## 6. Security and investigation procedure

1. Open Azure Portal → Monitor → Alerts → Alert rules and select the fired I-38 rule.
2. Review firing time, resource, severity, condition, and request/correlation IDs available in telemetry.
3. Investigate through the Application Insights Logs blade for `policy-assist-orchestration-func-app-dev` ([Azure Portal](https://portal.azure.com/)).
4. For Search failures, filter I-38 traces on `SEARCH_UNAVAILABLE` and deduplicate by request ID. For HTTP failures, examine `requests` for `policy_chat` where `resultCode >= 500`.
5. Correlate with other safe diagnostic traces by correlation ID. Do not copy user policy content, raw requests, tokens, or payloads into alerts, runbooks, or incident tickets.
6. Document remediation and any threshold changes in change control.

**Description contract:** Each alert should include the Application Insights resource, service, event code or HTTP failure category, and a link to Application Insights Logs. The rule description fields were proposed during creation, but their final persisted contents were not independently displayed for both rules in the supplied screenshots. Treat description-content audit as an administrative follow-up.

## 7. Existing monitoring rules — leave unchanged

The Azure Monitor list also contained pre-existing rules including `Policy Assistant Dev - HTTP 5xx Responses`, `Policy Assistant Dev - Dependency Failures`, `Policy Assistant Dev - Exception Spikes`, `Policy Assistant Dev - Function Failures`, and `Policy Assistant Dev - Slow Requests`. These are separate from the two identified I-38 rules; do not delete or alter them as part of this documentation task. Review possible duplicate HTTP 5xx notifications later because both the older HTTP 5xx rule and the new I-38 rule can monitor overlapping errors.

## 8. Evidence and delivery milestones

- I-38 telemetry (`I38_OPERATIONAL_EVENT`) confirmed in Application Insights, including an `AUTH_DENIED` event with a valid request/correlation ID.
- React client correlation-ID error display delivered and tested previously.
- I-38 test suite: **17 focused tests** validated locally (16 event-logger tests and one real `policy_chat` handler integration test).
- Backend PR **#22** merged into `main`, merge commit `58d7c9c`; GitHub Actions deployment run **#52** displayed successful status.
- Both I-38 alert rules were visible as Enabled in Azure Monitor; the HTTP 5xx rule's KQL and action-group attachment were subsequently shown.
- Action Group test reported Email **Success**, SMS **Success**.

## 9. Closure and deferred hardening

**I-38 operational alerting implementation:** Functionally complete for DEV based on the observed portal evidence and approved thresholds. This record satisfies the documentation portion of the Step 9 runbook; no additional live Azure tests are required to generate the record.

**Deferred hardening backlog:**

- Capture the currently deployed Azure Monitor alert definitions and Action Group as IaC/configuration in a separate hardening PR (Bicep, ARM, Terraform, or another approved IaC mechanism). Import or reconcile existing resources rather than accidentally creating duplicates; use deployment-safe parameterization for contact details.
- Audit both persisted alert descriptions and persisted evaluation settings, particularly the Search alert's 15-minute period/5-minute frequency.
- Confirm each rule's action-group association from its own Actions tab, including the Search alert, which was not separately displayed with an Actions tab screenshot.
- Review overlap with the pre-existing `Policy Assistant Dev - HTTP 5xx Responses` alert and de-duplicate routing if noise develops.
- Reassess thresholds with a more representative operating baseline.

**Related boundary:** FIN-001 live data migration remains **NO-GO** and is outside the I-38 alerting changes.
