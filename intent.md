# Sales Order Delivery Risk Agent

AI agent that evaluates delivery risk for S/4HANA sales orders by checking stock availability per line item, verifying inbound shipments, and escalating unfulfillable lines to procurement via email — fully read-only with human-in-the-loop guardrails.

## Business challenge

Sales and operations teams are unable to proactively identify at-risk sales order lines before the delivery date. Stock shortfalls often go unnoticed for 10+ days, leading to poor customer service and missed escalations. The agent must evaluate stock per line item, check inbound shipments as a fallback, risk-rate each line, and notify the Procurement Team automatically — without modifying any SAP records.

## Business Goals & Success Criteria

| Metric | Baseline | Target | Timeline | Process / Capability | Source |
|--------|----------|--------|----------|----------------------|--------|
| % of at-risk delivery lines identified proactively | <10% (most go unnoticed, avg. 10+ days delay) | 100% identified within 1 hour of sales order creation | — | Sales Order Delivery Risk Monitoring | user |
| Time-to-escalation for unfulfillable lines | 10+ days (often missed entirely) | < 1 hour from order creation | — | Procurement Escalation | user |

## Key Milestones

1. **Sales Order Received** — Agent is triggered with a sales order ID as input.
2. **Line Item Stock Evaluated** — Each line item is assessed for available stock vs. required quantity.
3. **Inbound Shipment Checked** — For insufficient-stock lines, agent checks inbound deliveries to the warehouse by delivery date.
4. **Risk Classification Applied** — Each line is marked "No Risk", flagged, or "Top Urgent"; sales order is highlighted if any line is unfulfillable.
5. **Procurement Escalation Sent** — Email notification dispatched to Procurement Team for all "Top Urgent" lines; human review gate enforced before any action.

## Business Architecture (RBA)

### End-to-End Process

Lead to Cash (E2E)

### Process Hierarchy

```
Lead to Cash (E2E)
└── Order to Fulfill
    └── Manage Customer Orders and Contracts (BPS-361)
        └── Manage customer orders
        └── Product availability check
        └── Fulfillment location determination
        └── Inbound warehouse receipt verification
        └── Procurement escalation (Source to Pay linkage)
```

### Summary

The challenge maps to Lead to Cash → Order to Fulfill, specifically the customer order management and product availability check sub-processes, with a Source to Pay linkage for procurement escalation when lines cannot be fulfilled.

## Fit Gap Analysis

| Requirement (business) | Standard asset(s) found | API ORD ID | MCP Server ORD ID | MCP Server Version | Gap? | Notes / assumptions |
|---|---|---|---|---|---|---|
| Read sales order and line items from S/4HANA | SAP S/4HANA Cloud (Sales Order Management) | `sap.s4:apiResource:CE_SALESORDER_0001:v1` | — | — | No | Available, no MCP server — custom MCP translation file needed |
| Check product/stock availability per line | SAP S/4HANA Cloud (Product Availability Check) | `sap.s4:apiResource:CE_API_PRODUCT_AVAILY_INFO_0001:v1` | — | — | No | Available, no MCP server — custom MCP translation file needed |
| Advanced ATP / Available-to-Promise check | SAP S/4HANA Cloud (Advanced ATP) | `sap.s4:apiResource:CE_APIAVAILTOPROMISECHECK_0001:v1` | — | — | No | Available, no MCP server — custom MCP translation file needed |
| Check inbound warehouse deliveries by date | SAP S/4HANA Cloud (Warehouse Inbound Delivery) | `sap.s4:apiResource:WAREHOUSEINBOUNDDELIVERY_0001:v1` | — | — | No | Available, no MCP server — custom MCP translation file needed |
| Send email to Procurement Team | Custom email action via agent tool | — | — | — | Yes | No standard SAP API; agent will use email tool (SMTP/SendGrid or similar) |
| Read-only guardrails / human-in-the-loop | Agent design constraint | — | — | — | No | Enforced by agent instructions — no write operations permitted |

### Key findings

- Four S/4HANA OData APIs are available in the customer landscape: Sales Order, Product Availability Info, Advanced ATP Check, and Warehouse Inbound Delivery — all require custom MCP translation files (no pre-built MCP servers found).
- Several APIs were marked unavailable (on-premise variants, Availability Calculation REST) and must NOT be used.
- The email escalation capability is a gap — no standard SAP API covers it; an email tool will be built into the agent.
- The agent must enforce read-only guardrails by design; no write tools will be exposed.
- Human-in-the-loop is a core guardrail: the agent surfaces risk classifications and escalation drafts for human review before any external notification is sent.

## Recommendations

### Delivery Risk Evaluation AI Agent

#### Executive Summary

Pro-code Python AI agent reads S/4HANA sales order data, evaluates stock and inbound shipments per line, risk-rates each line, and escalates unfulfillable lines to procurement via email — fully read-only.

#### Recommended Solution

A Python-based AI Agent (A2A protocol) that:
1. Accepts a sales order ID as input.
2. Calls the S/4HANA Sales Order API to retrieve line items and delivery dates.
3. Calls the Product Availability Info / Advanced ATP API to check stock per line.
4. For lines with insufficient stock, calls the Warehouse Inbound Delivery API to check incoming shipments against the required delivery date.
5. Classifies each line: **No Risk** (stock sufficient), **At Risk** (inbound shipment covers it), or **Top Urgent** (cannot be fulfilled).
6. Highlights the sales order if any line is Top Urgent.
7. Sends an email to the Procurement Team for all Top Urgent lines — with a human-in-the-loop gate to confirm before dispatch.

All API interactions are read-only. No records are created, updated, or deleted on any SAP document.

#### Recommended solution category

AI Agent

#### Intent fit
95%
