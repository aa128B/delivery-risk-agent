# Specification: delivery-risk-agent

> **Guidelines**: Read all applicable guidelines before executing ANY tasks below:
> - [guidelines.md](../guidelines.md) — Universal execution rules
> - [guidelines-agent.md](../guidelines-agent.md) — Universal agent patterns
> - [guidelines-agent-python.md](../guidelines-agent-python.md) — Python implementation details
> - [guidelines-agent-skills.md](../guidelines-agent-skills.md) — Runtime skills patterns
> - [guidelines-agent-mcp.md](../guidelines-agent-mcp.md) — MCP integration patterns

---

## Basic Setup

- [x] Read `product-requirements-document.md` and `intent.md` at the solution root for full context.
- [x] Bootstrap agent code in `assets/delivery-risk-agent/` using the `sap-agent-bootstrap` skill (invoke from inside `assets/delivery-risk-agent/`, use copy commands — do NOT create files manually).
- [x] Install dependencies; validate the agent starts and responds at `/.well-known/agent.json`.

---

## Runtime Skills

The agent has complex multi-step risk evaluation logic with branching decision trees (No Risk / At Risk — Covered / Top Urgent) and a human-in-the-loop escalation gate. Create a runtime skill for this workflow.

- [ ] Create `assets/delivery-risk-agent/app/skills/delivery-risk-evaluation/SKILL.md` with:
  - YAML frontmatter: `name: delivery-risk-evaluation`, `description: Step-by-step delivery risk evaluation workflow for sales order lines — stock check, inbound shipment check, risk classification, and procurement escalation`
  - Body: step-by-step instructions as defined below

**SKILL.md content:**

```markdown
---
name: delivery-risk-evaluation
description: Step-by-step delivery risk evaluation workflow for sales order lines — stock check, inbound shipment check, risk classification, and procurement escalation with human-in-the-loop gate
allowed-tools: get_sales_order, check_product_availability, check_atp, get_inbound_deliveries, send_email
---

# Delivery Risk Evaluation Workflow

## When to Use This Skill
Load this skill when asked to evaluate the delivery risk of a sales order.

## Read-Only Guardrail (CRITICAL)
You MUST NEVER create, update, or delete any record in S/4HANA or any other system.
You have no write tools. If asked to modify any record, refuse and explain the guardrail.

## Instructions

### Step 1: Retrieve Sales Order
1. Call the Sales Order tool with the provided sales order ID.
2. Retrieve the header and all line items (material, quantity, plant, warehouse, requested delivery date).
3. If retrieval fails, classify the entire order as "Top Urgent" and report the error.
4. Log: `M1.achieved: Sales order {id} retrieved with {n} line items` or `M1.missed: {error}`

### Step 2: Check Stock Availability per Line
For each line item:
1. Call the Product Availability Info tool for the material and plant.
2. If available stock >= ordered quantity → classify line as **"No Risk"**.
3. If available stock < ordered quantity → proceed to Step 3 for this line.
4. Log: `M2.achieved: Stock evaluated for {n} lines` or `M2.missed: {error}`

### Step 3: Check Inbound Shipments (Insufficient-Stock Lines Only)
For each insufficient-stock line:
1. Call the Warehouse Inbound Delivery tool for the material and warehouse.
2. Filter inbound deliveries to find those arriving on or before the requested delivery date.
3. If inbound quantity arriving in time >= remaining required quantity → classify line as **"At Risk — Covered"**.
4. If no sufficient inbound shipment → classify line as **"Top Urgent"**.
5. Log: `M3.achieved: Inbound check complete for {n} lines` or `M3.missed: {error}`

### Step 4: Risk Classification and Sales Order Highlighting
1. Apply final classification to all lines.
2. If ANY line is "Top Urgent" → flag the sales order as **"URGENT — Unfulfillable Lines Detected"**.
3. Present a summary table to the user: Line | Material | Quantity | Delivery Date | Classification.
4. Log: `M4.achieved: Classification complete — {no_risk} No Risk, {at_risk} At Risk, {top_urgent} Top Urgent`

### Step 5: Human-in-the-Loop Escalation Gate
1. If any line is "Top Urgent":
   - Present the escalation email draft to the user.
   - Ask: "Please review the escalation email to the Procurement Team. Reply 'confirm' to send or 'cancel' to abort."
   - Wait for explicit human confirmation.
2. If confirmed → call the email tool to send the escalation.
3. If cancelled → log the cancellation and inform the user.
4. Log: `M5.achieved: Escalation sent for {n} lines` or `M5.missed: reason: {reason}`

## Risk Classification Reference

| Condition | Classification |
|-----------|---------------|
| Available stock >= required quantity | No Risk |
| Insufficient stock BUT inbound shipment covers it in time | At Risk — Covered |
| Insufficient stock AND no inbound coverage | Top Urgent |

## Escalation Email Template

Subject: [URGENT] Unfulfillable Sales Order Lines — Sales Order {SO_ID}

Dear Procurement Team,

The following sales order lines cannot be fulfilled from current stock and have no inbound shipment coverage:

{LINE_ITEMS_TABLE}

Sales Order: {SO_ID}
Evaluated on: {DATE}
Action Required: Please investigate sourcing options immediately.

This is an automated notification. No changes have been made to any SAP records.
```

---

## Project-Specific Tasks

### Sales Order Data Retrieval (R1)

- [ ] Implement the agent system prompt in `app/agent.py` to:
  - Accept a sales order ID as input
  - Load the `delivery-risk-evaluation` skill at the start of every evaluation request
  - Instruct the agent never to fabricate data and always use tools
  - Enforce read-only guardrail: "You MUST NOT create, update, or delete any SAP record. You have no write tools."
  - Set page size cap to 100 on all tool calls
  - Instruct the agent to relay tool errors verbatim

### Stock Availability Check (R2, R3)

- [ ] Ensure the agent system prompt includes clear instructions to:
  - Call the Product Availability Info MCP tool for each line item
  - Compare available quantity against ordered quantity
  - For insufficient-stock lines, proceed to inbound delivery check

### Inbound Shipment Check (R3)

- [ ] Ensure the agent system prompt includes instructions to:
  - Call the Warehouse Inbound Delivery MCP tool for insufficient-stock lines
  - Filter by delivery date vs. sales order requested delivery date
  - Classify accordingly

### Risk Classification (R4)

- [ ] Ensure the agent returns a structured risk summary table per line item
- [ ] Ensure the sales order is flagged as URGENT if any line is "Top Urgent"

### Procurement Escalation Email (R5)

- [ ] Implement an `send_email` tool in `app/` that:
  - Takes recipient, subject, and body as parameters
  - Is read-only from SAP's perspective (outbound email only)
  - Is only callable after explicit human confirmation in the conversation
- [ ] Add `send_email` to the agent's tool list

### Read-Only Guardrails (R6)

- [ ] Verify no write-capable MCP tools are exposed for any SAP API
- [ ] Add explicit guardrail instruction to the system prompt
- [ ] Add a unit test that confirms the agent refuses write requests

---

## MCP API Integration Details

MCP API: `sap.s4:apiResource:CE_SALESORDER_0001:v1`
MCP tool scope: read-only
Resources in scope: A_SalesOrder, A_SalesOrderItem

MCP API: `sap.s4:apiResource:CE_API_PRODUCT_AVAILY_INFO_0001:v1`
MCP tool scope: read-only
Resources in scope: all

MCP API: `sap.s4:apiResource:CE_APIAVAILTOPROMISECHECK_0001:v1`
MCP tool scope: read-only
Resources in scope: all

MCP API: `sap.s4:apiResource:WAREHOUSEINBOUNDDELIVERY_0001:v1`
MCP tool scope: read-only
Resources in scope: all

---

## Business Instrumentation

- [ ] Implement structured logging for all 5 milestones (M1–M5) with `[MILESTONE_ID].[achieved|missed]: [description]` pattern.
- [ ] Add OpenTelemetry custom spans for each milestone using decorator form on regular async methods; use context manager form in non-generator functions only. Never use context manager inside async generators.
- [ ] Extract all business logic from `stream()` into a plain async helper (e.g. `_run_evaluation()`) to avoid `GeneratorExit` context errors.
- [ ] Verify `bootstrap(app)` is called after `app = server.build()` in `main.py`.

---

## MCP Tool Integration

- [ ] Verify `api-discovery-results.md` or downloaded API specs exist at `specification/delivery-risk-agent/api-specs/`.
- [ ] Invoke the `mcp-translation-file` skill for each of the 4 API spec files:
  - `specification/delivery-risk-agent/api-specs/CE_SALESORDER_0001.edmx` → ORD ID: `sap.s4:apiResource:CE_SALESORDER_0001:v1`
  - `specification/delivery-risk-agent/api-specs/CE_API_PRODUCT_AVAILY_INFO_0001.edmx` → ORD ID: `sap.s4:apiResource:CE_API_PRODUCT_AVAILY_INFO_0001:v1`
  - `specification/delivery-risk-agent/api-specs/CE_APIAVAILTOPROMISECHECK_0001.edmx` → ORD ID: `sap.s4:apiResource:CE_APIAVAILTOPROMISECHECK_0001:v1`
  - `specification/delivery-risk-agent/api-specs/WAREHOUSEINBOUNDDELIVERY_0001.edmx` → ORD ID: `sap.s4:apiResource:WAREHOUSEINBOUNDDELIVERY_0001:v1`
- [ ] After translation files are generated, invoke `setup-solution` skill to create/register the 4 MCP server assets.
- [ ] Read the generated `asset.yaml` for each MCP server and copy the exact `ordId` value into the agent's `asset.yaml` `requires` section.
- [ ] Wire MCP tool loading in `agent.py` using `get_mcp_tools()` from the `mcp_tools` module. NEVER import directly from `sap_cloud_sdk.agentgateway`. NEVER create direct HTTP clients.
- [ ] Add all 4 MCP server dependencies to `asset.yaml` under `requires`.
- [ ] Generate `mcp-mock.json` using the `mcp-mock-config` skill (required before tests).

---

## Testing

- [ ] `conftest.py` sets `IBD_TESTING=true` only — the fixture handles all mock patching.
- [ ] Write unit tests in `assets/delivery-risk-agent/tests/`:
  - `test_sales_order_retrieval.py` — tests the sales order read tool
  - `test_product_availability.py` — tests the stock availability check
  - `test_atp_check.py` — tests the ATP check tool
  - `test_inbound_delivery.py` — tests the inbound delivery check
  - `test_send_email.py` — tests the email escalation tool
  - `test_read_only_guardrail.py` — confirms the agent refuses any write request
- [ ] Write one integration test in `assets/delivery-risk-agent/tests/test_integration.py` exercising the full flow: sales order received → stock evaluated → inbound checked → risk classified → escalation drafted.
- [ ] Mock all external systems (S/4HANA, MCP servers, AI Core/LLM). Tests must run offline.
- [ ] Run `pytest` from `assets/delivery-risk-agent/` (no args). Coverage must be ≥ 70%.
- [ ] Run `pytest` again from `assets/delivery-risk-agent/` to generate `test_report.json`.
- [ ] Verify `test_report.json` exists in `assets/delivery-risk-agent/`.
