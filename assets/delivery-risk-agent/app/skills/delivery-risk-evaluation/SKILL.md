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
1. Call the Sales Order MCP tool with the provided sales order ID.
2. Retrieve the header and all line items (material, quantity, plant, warehouse, requested delivery date).
3. If retrieval fails, classify the entire order as requiring urgent review and report the error.
4. Log: `M1.achieved: Sales order {id} retrieved with {n} line items` or `M1.missed: {error}`

### Step 2: Check Stock Availability per Line
For each line item:
1. Call the Product Availability Info MCP tool for the material and plant.
2. If available stock >= ordered quantity → classify line as **"No Risk"**.
3. If available stock < ordered quantity → proceed to Step 3 for this line.
4. Log: `M2.achieved: Stock evaluated for {n} lines on sales order {id}` or `M2.missed: {error}`

### Step 3: Check Inbound Shipments (Insufficient-Stock Lines Only)
For each insufficient-stock line:
1. Call the Warehouse Inbound Delivery MCP tool for the material and warehouse.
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
   - Present the escalation email draft to the user (using the template below).
   - Ask: "Please review the escalation email to the Procurement Team. Reply 'confirm' to send or 'cancel' to abort."
   - Wait for explicit human confirmation before calling the email tool.
2. If confirmed → call the email tool to send the escalation.
3. If cancelled → log the cancellation and inform the user.
4. Log: `M5.achieved: Escalation email sent for {n} Top Urgent lines on sales order {id}` or `M5.missed: reason: {reason}`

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
