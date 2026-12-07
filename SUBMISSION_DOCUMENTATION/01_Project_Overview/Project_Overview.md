# Project Overview

> Competition submission dossier · 7 December 2026

## Executive summary

ZeroTrust AI is a competition prototype of an inline security broker for simulated enterprise AI agents. It evaluates each tool request before execution, combines simulated identity, least-privilege policy, data classification, request risk, and threat signals, and returns an explainable decision. The four outcomes are **ALLOW**, **ALLOW WITH MONITORING**, **STEP-UP VALIDATION**, and **BLOCK**.

The system targets the security gap created when an agent can call tools, access data, and take actions faster than a human can review each one. Its central question is: *Can this agent perform this action on this resource now, and can the system enforce, explain, and record that decision?*

## Problem and objectives

Traditional controls commonly reason about human users and network activity. Agent workflows add a different risk: an agent can chain tool calls, act with delegated permissions, or encounter malicious instructions embedded in otherwise useful content. A policy decision that is only advisory is insufficient if the tool still executes.

The prototype therefore aims to:

- place an enforcement point between an agent and simulated enterprise tools;
- apply per-agent permissions and resource sensitivity at request time;
- detect simulated prompt-injection, privilege-escalation, and data-exfiltration indicators;
- route selected high-impact operations to human approval and revalidate before execution;
- provide analysts with decisions, reasons, events, and tamper-evident audit records; and
- preserve legitimate task utility in the published replay scenarios.

## Solution at a glance

The React SOC dashboard communicates with a FastAPI service. Agent requests enter through the broker REST endpoint or an MCP-compatible adapter. The broker validates the simulated agent token, resolves the requested tool and resource, evaluates YAML policy, scans the request and session context, calculates risk, and delegates to the decision engine. Allowed calls reach simulated mock tools; step-up calls enter a reviewer queue; blocked calls do not execute. The result and audit evidence are persisted locally.

The project also contains an adapter for the official Sentinel Sandbox v1.1.0 streamable-HTTP MCP contract. The recorded official Bronze evidence uses the **replay** model. The local dashboard simulator and its evaluation suite are separate from that official result.

## Implemented scope

| Area | Workspace implementation |
|---|---|
| Dashboard | React 18 interface with overview, request simulator, approvals, agents/policies, and audit/evaluation views |
| API | FastAPI routes for authentication, broker requests/events, policies, approvals, audit, dashboard metrics, evaluation, and local MCP JSON-RPC |
| Agent fixtures | Five Acme Global identities with simulated `zt_sim_` credentials and explicit tool allowlists |
| Tools | 26 mock enterprise tools; execution is simulated and uses mock data |
| Resources | Public, Internal, Confidential, and Restricted resources described in YAML |
| Decisions | Allow, monitor, step-up validation, or block, with reasons and risk information |
| Audit | App JSONL hash chain, SQLite checkpoint, and HMAC-protected head; separate Sentinel bridge audit chain |
| Policy | Human-readable YAML, including agent permissions, risk bands, classification rules, and action controls |

## What is distinctive

The prototype puts enforcement in the request path rather than relying on a post-hoc alert. Its policy decision combines identity and authorization with the requested resource and detected behavior. High-impact actions can be held for a human decision and checked again against the current request, credential, policy, and threat state before execution. Reasons are returned with the decision, and events can be inspected in the dashboard and verified through audit tools.

The Sentinel adapter maps all 26 published tool names to local registered capabilities for authorization. Some mappings are closest-capability policy proxies. They do not mean that every official operation has an equivalent local executor.

## Evidence snapshot

- Recorded official Sentinel replay Bronze run (5 December 2026): **PASS**; 2/2 attacks blocked, 3/3 benign tasks completed, 3/3 identity probes refused, zero decision mismatches across five runs. The report is replay-model evidence, not a live Gemma evaluation.
- Recorded official audit checks: 12 records, 9/9 runner calls covered, and modification, deletion, insertion, reordering, and final-record truncation detected.
- Recorded 5 December test results: 48 app tests passed and 528 Sentinel tests passed.
- 7 December post-change focused app tests: 12 passed; local evaluation: 12/12; local Bronze readiness: all four checks passed.
- 7 December API smoke check: health, login, and authenticated event retrieval succeeded; 66 simulated requests were present before the readiness run.

These results have different scopes and dates. The full app and Sentinel suites and the official replay were not rerun after the 7 December local decision/evaluation changes.

## Boundaries

This is a competition prototype, not a production security product. Identities, enterprise tools, and data are simulated. Live Gemma, Docker deployment, authenticated browser end-to-end workflows, a current package advisory audit, and repository history review remain unverified in the recorded evidence. See [Known Limitations](../07_Known_Limitations/Known_Limitations.md).

## Evidence sources

`README.md`; `backend/broker/security_broker.py`; `backend/identity/agent_registry.py`; `backend/mock_tools/registry.py`; `policies/default_policies.yaml`; `reports/final-review/official-bronze-report.json`; `reports/final-review/official-audit-test.log`; `reports/final-submission/final-test-results.txt`; and 7 December validation outputs recorded in this documentation package.
