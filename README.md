# 🏥 Balaji Medicos – WhatsApp AI Ordering System

A WhatsApp-based medicine ordering system for Balaji Medicos. Built with **FastAPI + PostgreSQL**, it uses a deterministic state machine for order flow, fuzzy matching for medicine lookup, and AI *only* for prescription image parsing.

---

## Architecture Highlights

- **No free-form AI chat** – all conversation is deterministic state machine driven
- **AI used only** for prescription image → structured medicine extraction (OCR + LLM)
- **Human-in-the-loop** – pharmacist must manually approve all prescription orders
- **Low cost** – ~1 AI call per prescription upload

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI (Python 3.12) |
| Database | PostgreSQL 15 + SQLAlchemy (async) |
| Migrations | Alembic |
| Fuzzy Matching | RapidFuzz |
| OCR | Google Cloud Vision |
| LLM | OpenAI GPT-4o |
| WhatsApp | WhatsApp Cloud API |
| Admin Panel | Vanilla HTML/JS/CSS |
| Container | Docker + Docker Compose |

---

## Project Structure

```
bhatneria-care/
├── app/
│   ├── main.py                  # FastAPI app entry point
│   ├── core/
│   │   ├── config.py            # Settings (pydantic-settings)
│   │   ├── database.py          # Async SQLAlchemy engine
│   │   └── state_machine.py     # Order state transitions
│   ├── models/
│   │   ├── medicine.py
│   │   ├── medicine_alias.py
│   │   └── order.py
│   ├── schemas/
│   │   ├── webhook.py
│   │   ├── order.py
│   │   └── medicine.py
│   ├── routers/
│   │   ├── webhook.py           # WhatsApp webhook handler
│   │   └── admin.py             # Pharmacist approval API
│   └── services/
│       ├── whatsapp.py          # Send WhatsApp messages
│       ├── medicine_matching.py # Alias + fuzzy matching
│       ├── prescription_ai.py   # OCR + LLM extraction
│       └── order_flow.py        # State machine orchestrator
├── admin_panel/
│   ├── index.html               # Pharmacist dashboard
│   ├── style.css
│   └── app.js
├── alembic/
│   ├── env.py
│   └── versions/
├── uploads/                     # Prescription image storage
├── ARCHITECTURE.md
├── requirements.txt
├── .env.example
├── docker-compose.yml
└── Dockerfile
```

---

## Quick Start

### 1. Clone & Configure

```bash
cp .env.example .env
# Edit .env with your tokens and credentials
```

### 2. Run with Docker Compose

```bash
docker-compose up --build
```

- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- Admin Panel: http://localhost:8000/admin_panel/index.html

### 3. Run Migrations

```bash
docker-compose exec api alembic upgrade head
```

### 4. Run Locally (without Docker)

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload
```

---

## Order State Machine

```
INIT
  → MEDICINE_CAPTURED
  → CHECK_INVENTORY
  → WAITING_FOR_PRESCRIPTION  (if prescription required)
  → WAITING_FOR_APPROVAL      (pharmacist reviews)
  → APPROVED
  → COLLECT_ADDRESS
  → COLLECT_PAYMENT
  → CONFIRMED
  → OUT_FOR_DELIVERY
  → DELIVERED
```

---

## Environment Variables

| Variable | Description |
|---|---|
| `DATABASE_URL` | PostgreSQL connection string |
| `WHATSAPP_TOKEN` | WhatsApp Cloud API access token |
| `WHATSAPP_PHONE_NUMBER_ID` | WhatsApp sender phone number ID |
| `WHATSAPP_VERIFY_TOKEN` | Custom webhook verification token |
| `OPENAI_API_KEY` | OpenAI API key |
| `OPENAI_MODEL` | Model to use (default: `gpt-4o`) |
| `GOOGLE_APPLICATION_CREDENTIALS` | Path to Google Cloud credentials JSON |
| `ADMIN_SECRET_KEY` | Secret key for admin panel auth |

---

## Security & Compliance

- Prescription images stored securely under `uploads/`
- No auto-approval of prescription medicines
- Full audit trail via order state history
- Admin panel access restricted by secret key
