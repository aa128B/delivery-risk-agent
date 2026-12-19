# Product Requirements Document (PRD)

**Title:** Sales Order Delivery Risk Agent  
**Date:** 2026-12-19  
**Solution Category:** AI Agent

---

## Product Purpose & Value Proposition

**Elevator Pitch:**  
Sales order lines go unnoticed as at-risk for 10+ days, causing poor customer service and missed escalations. This agent evaluates every line item of a sales order for stock availability, checks inbound shipments as a fallback, risk-rates each line, and automatically notifies the Procurement Team — all within one hour of order creation.

**Business Need:**  
Operations and procurement teams lack real-time visibility into whether open sales orders can be fulfilled. The manual process relies on ad-hoc checks and is frequently missed. By the time risk is identified, it is too late to act effectively.

**Expected Value:**  
- 100% of at-risk delivery lines identified within 1 hour of sales order creation (vs. 10+ days currently)
- Procurement escalation triggered automatically for unfulfillable lines — zero missed escalations
- Read-only guardrails ensure no unintended changes to SAP records

**Product Objectives:**
1. Automatically evaluate delivery risk for every sales order line within 1 hour of creation
2. Eliminate missed escalations for unfulfillable lines by notifying procurement automatically
3. Enforce strict read-only access to S/4HANA — no modifications to any SAP document

---

## Business Metrics

| Metric | Baseline | Target | Timeline | Process / Capability | Source |
|--------|----------|--------|----------|----------------------|--------|
| % of at-risk delivery lines identified proactively | <10% (most go unnoticed, avg. 10+ days delay) | 100% identified within 1 hour of sales order creation | — | Sales Order Delivery Risk Monitoring | user |
| Time-to-escalation for unfulfillable lines | 10+ days (often missed entirely) | < 1 hour from order creation | — | Procurement Escalation | user |

---

## Requirements

### Must-Have Requirements

**R1: Read Sales Order and Line Items**
- **User Story:** As a Sales Operations Analyst, I need the agent to retrieve a sales order and all its line items from S/4HANA so that the risk evaluation has accurate and complete data.
- **Acceptance Criteria:**
  - Given a valid sales order ID, when the agent is triggered, then it retrieves the sales order header and all line items including material, quantity, plant, and requested delivery date.
- **Priority Rank:** 1

**R2: Check Stock Availability per Line Item**
- **User Story:** As a Sales Operations Analyst, I need the agent to check available stock for each line item at the relevant plant/warehouse so that I can determine if the line can be fulfilled from existing stock.
- **Acceptance Criteria:**
  - Given each line item, when the agent calls the product availability API, then it determines whether sufficient stock exists to fulfil the requested quantity.
  - Lines with sufficient stock are classified as "No Risk".
- **Priority Rank:** 2

**R3: Check Inbound Shipments for Insufficient-Stock Lines**
- **User Story:** As a Sales Operations Analyst, I need the agent to check inbound warehouse deliveries for lines where stock is insufficient so that lines covered by an inbound shipment arriving before the delivery date are not falsely escalated.
- **Acceptance Criteria:**
  - Given a line item with insufficient stock, when the agent checks inbound deliveries, then it determines if an inbound shipment covering the required quantity arrives on or before the requested delivery date.
  - Lines covered by a timely inbound shipment are classified as "At Risk — Covered".
  - Lines not covered are classified as "Top Urgent".
- **Priority Rank:** 3

**R4: Risk Classification and Sales Order Highlighting**
- **User Story:** As a Sales Operations Analyst, I need each line item to be clearly risk-rated and the overall sales order highlighted if any line is unfulfillable so that I can prioritise actions at a glance.
- **Acceptance Criteria:**
  - Each line is labelled: "No Risk", "At Risk — Covered", or "Top Urgent".
  - If any line is classified "Top Urgent", the sales order itself is flagged as requiring urgent attention.
- **Priority Rank:** 4

**R5: Procurement Escalation Email for Top Urgent Lines**
- **User Story:** As a Procurement Manager, I need to receive an automatic email notification for all "Top Urgent" lines so that I can take sourcing action before the delivery date is missed.
- **Acceptance Criteria:**
  - Given one or more "Top Urgent" lines, when the agent completes its evaluation, then it drafts and sends an email to the Procurement Team containing: sales order ID, line item details, material, required quantity, delivery date, and risk classification.
  - Email is sent only after human review and approval (human-in-the-loop gate).
- **Priority Rank:** 5

**R6: Read-Only Guardrails**
- **User Story:** As a System Owner, I need the agent to be strictly read-only so that no SAP records are accidentally created, updated, or deleted during evaluation.
- **Acceptance Criteria:**
  - The agent exposes no write tools for sales orders, purchase orders, inventory, or any other SAP document.
  - Any attempt to invoke a write operation is blocked and logged.
- **Priority Rank:** 1

---

## Solution Architecture

**Architecture Overview:**  
A Python AI Agent (A2A protocol) deployed on SAP BTP. It connects to S/4HANA Cloud via four OData API connectors (wrapped as MCP tools) and an email tool. All API interactions are read-only. Human-in-the-loop is enforced at the escalation step.

**Key Components:**

- **AI Agent (Python, A2A):** Core reasoning and orchestration engine. Accepts a sales order ID, coordinates all tool calls, applies risk classification logic, and surfaces results for human review.
- **Sales Order MCP Tool:** Reads sales order header and line items from S/4HANA (`CE_SALESORDER_0001`).
- **Product Availability MCP Tool:** Checks available stock per material/plant (`CE_API_PRODUCT_AVAILY_INFO_0001`).
- **Advanced ATP MCP Tool:** Performs Available-to-Promise checks (`CE_APIAVAILTOPROMISECHECK_0001`).
- **Warehouse Inbound Delivery MCP Tool:** Reads inbound deliveries to warehouse by date (`WAREHOUSEINBOUNDDELIVERY_0001`).
- **Email Tool:** Sends escalation notifications to the Procurement Team (read-only from SAP perspective; email is a one-way output).

**Integration Points:**

- S/4HANA Cloud (OData APIs) — read-only, on-demand queries per agent invocation
- Email system (SMTP or equivalent) — outbound notifications only

---

### Agent Extensibility & Instrumentation

**Agent Extensibility:**
- The agent is designed with extension points so that additional risk checks (e.g. credit limit, transport availability) can be added as new MCP tools without modifying core logic.
- The risk classification logic is externalised so business rules can be updated independently.

**Business Step Instrumentation:**
- All five milestones (see Milestones section) must emit structured log statements.
- Log pattern: `[MILESTONE_ID].[achieved|missed]: [description]`
- Instrumentation enables production monitoring, debugging, and SLA tracking against the <1 hour target.

---

### Automation & Agent Behaviour

**Automation Level:** Autonomous agent with human-in-the-loop gate at escalation

**Actions the system performs without human approval:**
- Retrieve sales order and line items from S/4HANA
- Check stock availability per line item
- Check inbound shipments for at-risk lines
- Apply risk classification to each line
- Flag the sales order if any line is "Top Urgent"

**Actions that require human review or approval:**
- Sending the escalation email to the Procurement Team — a human must review and confirm before dispatch

**Model used:** SAP Generative AI Hub (LLM for reasoning and orchestration)

**Knowledge & data sources accessed:**
- S/4HANA Cloud: sales orders, stock availability, inbound deliveries (read-only)

**Tools or connectors invoked:**
- `get_sales_order` (Sales Order API): retrieves sales order header and line items — read-only
- `check_product_availability` (Product Availability Info API): checks stock per material/plant — read-only
- `check_atp` (Advanced ATP API): performs Available-to-Promise check — read-only
- `get_inbound_deliveries` (Warehouse Inbound Delivery API): retrieves inbound shipments by date — read-only
- `send_email` (Email tool): sends escalation notification to Procurement Team — outbound only, no SAP writes

**Guardrails & fail-safes:**
- The agent must NEVER create, update, or delete any record in S/4HANA or any other connected system.
- No write tools are exposed; the agent instruction set explicitly prohibits all write operations.
- If stock or delivery data cannot be retrieved, the line is classified conservatively as "Top Urgent" and flagged for human review.
- If the email tool fails, the escalation is queued and the human reviewer is notified via the agent response.
- Human approval is required before any external notification is sent.

---

## Milestones

### M1: Sales Order Received

- **Description:** Agent is triggered and successfully retrieves the target sales order and all its line items.
- **Achieved when:** Sales order header and all line items are retrieved from S/4HANA without errors.
- **Log on achievement:** `M1.achieved: Sales order {sales_order_id} retrieved with {line_count} line items`
- **Log on miss:** `M1.missed: Failed to retrieve sales order {sales_order_id} — {error_detail}`

### M2: Line Item Stock Evaluated

- **Description:** Available stock has been checked for every line item against the requested quantity.
- **Achieved when:** All line items have a stock availability result (sufficient / insufficient).
- **Log on achievement:** `M2.achieved: Stock evaluated for {line_count} lines on sales order {sales_order_id}`
- **Log on miss:** `M2.missed: Stock evaluation incomplete for sales order {sales_order_id} — {error_detail}`

### M3: Inbound Shipment Checked

- **Description:** For all insufficient-stock lines, inbound warehouse deliveries have been checked against the required delivery date.
- **Achieved when:** All "insufficient stock" lines have an inbound shipment check result.
- **Log on achievement:** `M3.achieved: Inbound shipment check complete for {insufficient_count} lines on sales order {sales_order_id}`
- **Log on miss:** `M3.missed: Inbound shipment check skipped or failed for sales order {sales_order_id} — {error_detail}`

### M4: Risk Classification Applied

- **Description:** Every line item has been classified as "No Risk", "At Risk — Covered", or "Top Urgent"; the sales order is highlighted if any line is "Top Urgent".
- **Achieved when:** All lines carry a risk label and the sales order risk flag is set.
- **Log on achievement:** `M4.achieved: Risk classification complete — {no_risk_count} No Risk, {at_risk_count} At Risk, {top_urgent_count} Top Urgent on sales order {sales_order_id}`
- **Log on miss:** `M4.missed: Risk classification incomplete for sales order {sales_order_id} — {error_detail}`

### M5: Procurement Escalation Sent

- **Description:** Escalation email dispatched to the Procurement Team for all "Top Urgent" lines following human approval.
- **Achieved when:** Email is sent and delivery confirmed for all "Top Urgent" lines.
- **Log on achievement:** `M5.achieved: Escalation email sent to Procurement Team for {top_urgent_count} Top Urgent lines on sales order {sales_order_id}`
- **Log on miss:** `M5.missed: Escalation email not sent for sales order {sales_order_id} — reason: {reason}`
