# Demo Presentation — Slide Outline

> Editable companion to `Demo_Presentation.html` and `Demo_Presentation.pdf`.

## 1. ZeroTrust AI: Securing the Agentic Enterprise

Inline policy enforcement, explainable decisions, and tamper-evident evidence for simulated enterprise agent workflows.

## 2. The problem

Agents can chain tool calls and encounter adversarial instructions inside ordinary content. A post-hoc alert cannot undo an already executed action.

## 3. The design response

Inspect every request before execution. Bind the decision to identity, tool, resource, request risk, and policy. Enforce, explain, review, and record.

## 4. Architecture

Walk through the React dashboard, FastAPI API, inline broker, identity/policy/threat checks, decision routes, mock tools, and local audit storage. Distinguish local simulator from Sentinel bridge.

## 5. Decision model

Explain the four outcomes: allow, allow with monitoring, step-up validation, and block. Show how invalid identity, policy denial, critical signals, and explicit approval rules affect routing.

## 6. Demonstration

Run one benign public knowledge-base query, a denied permission violation, a prompt-injection example, a high-value transfer requiring step-up, and an external exfiltration attempt. Use only fixture data and mock tools.

## 7. Analyst workflow

Show the overview, event detail, approval queue, policy view, and audit/evaluation page. Verify that each broker request receives an event ID, decision, reason, and persisted event.

## 8. Evaluation evidence

State the recorded official replay Bronze result and its date; separately state the 12/12 local evaluation and focused 12-test rerun. Keep replay, local simulator, and load benchmark metrics distinct.

## 9. Limitations and next steps

Call out mock-only enterprise tools, replay-only official result, live Gemma and Docker not verified, high-concurrency latency, local audit trust boundary, and full-suite rerun required after recent changes.

## 10. Questions

Invite questions about policy trade-offs, false blocks, audit trust anchors, hidden-task generalization, and how the prototype could evolve with managed identity and enterprise integrations.
