# 🏥 Balaji Medicos – WhatsApp AI Ordering System
## Architecture Document

---

# 1. Objective

Build a low-cost, compliance-aware WhatsApp ordering system for Balaji Medicos.

Design principles:
- Deterministic state machine (no AI chat)
- AI used ONLY for prescription image extraction
- Human-in-the-loop pharmacist approval
- Low operational cost
- Scalable backend architecture

---

# 2. High-Level Architecture

User (WhatsApp)
        ↓
WhatsApp Cloud API (Webhook)
        ↓
FastAPI Backend
        ↓
State Machine Controller
        ↓
PostgreSQL Database
        ↓
Admin Panel (Pharmacist Approval)

AI Layer (Used Only for Prescription Parsing)
        ↓
OCR → LLM Structured Extraction

---

# 3. Core Components

## 3.1 WhatsApp Layer
- Receives user messages
- Handles:
  - Text input
  - Image upload (prescription)
- Forwards payload to backend webhook

---

## 3.2 Backend (FastAPI)

Responsibilities:
- Maintain order state machine
- Perform medicine matching
- Check inventory
- Handle prescription compliance
- Send WhatsApp replies
- Trigger AI pipeline only when required

---

## 3.3 State Machine

Each order progresses through predefined states:

INIT
MEDICINE_CAPTURED
CHECK_INVENTORY
WAITING_FOR_PRESCRIPTION
WAITING_FOR_APPROVAL
APPROVED
COLLECT_ADDRESS
COLLECT_PAYMENT
CONFIRMED
OUT_FOR_DELIVERY
DELIVERED

No free-form AI conversation allowed.
All transitions are deterministic.

---

# 4. Medicine Matching System (No AI)

To handle spelling errors:

## Step 1: Normalize Input
- Lowercase
- Remove extra spaces
- Strip special characters

## Step 2: Alias Lookup
Table: medicine_aliases

| alias | medicine_id |

If alias found → map directly.

## Step 3: Fuzzy Matching
Use RapidFuzz or PostgreSQL trigram similarity.

If:
- Similarity > 90% → auto select
- 70–90% → show top 3 suggestions
- < 70% → ask clarification

---

# 5. Inventory System

Table: medicines

Fields:
- id (UUID)
- name
- stock_quantity
- prescription_required (boolean)
- price

Logic:
- If stock_quantity <= 0 → out of stock
- If prescription_required = true → trigger compliance flow

---

# 6. Prescription Handling

## Case 1: User Typed Medicine
If prescription required:
- Ask for prescription image
- Store order with:
    prescription_status = "pending"

## Case 2: User Uploaded Prescription Only

Trigger AI pipeline:

Image
  ↓
OCR (Google Vision or equivalent)
  ↓
LLM parses structured output:
{
  "medicine_name": "...",
  "quantity": "..."
}

LLM output must be strict JSON.

Then:
- Match extracted medicine via matching engine
- Continue order flow

AI is used ONLY in this step.

---

# 7. Human-in-the-Loop Approval

Admin dashboard displays:

- Order ID
- User phone
- Medicine
- Prescription image
- Approve / Reject buttons

If Approve:
    prescription_status = "approved"

If Reject:
    prescription_status = "rejected"

System automatically notifies user via WhatsApp.

No automatic approval allowed.

---

# 8. Database Schema

## medicines
- id (UUID)
- name (TEXT)
- stock_quantity (INT)
- prescription_required (BOOLEAN)
- price (DECIMAL)

## medicine_aliases
- id (UUID)
- alias (TEXT)
- medicine_id (UUID FK)

## orders
- id (UUID)
- user_phone (TEXT)
- medicine_id (UUID FK)
- quantity (INT)
- prescription_url (TEXT)
- prescription_status (TEXT)
- address (TEXT)
- payment_mode (TEXT)
- order_status (TEXT)
- created_at (TIMESTAMP)

---

# 9. AI Cost Optimization Strategy

AI is NOT used for:
- Chat flow
- Spelling correction
- Order confirmation
- Address collection
- Payment handling

AI is used ONLY for:
- Prescription image → structured medicine extraction

Expected AI usage:
~1 call per prescription upload

---

# 10. Security & Compliance

- Store prescription securely
- Maintain approval logs
- Restrict admin panel access
- Do not auto-approve prescription medicines
- Maintain audit trail for regulatory compliance

---

# 11. Future Enhancements

- Expiry validation (prescription date check)
- Schedule H1 tracking
- Delivery partner integration
- Payment gateway integration
- Multi-store scaling
- Analytics dashboard

---

# 12. Design Philosophy

This system prioritizes:

- Determinism over AI
- Human verification over automation
- Low cost over unnecessary intelligence
- Compliance over speed

AI is a tool, not the core system.