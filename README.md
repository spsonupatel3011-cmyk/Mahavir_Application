# Mahavir Innovative Exports — Business Manager

Complete business management system for **Mahavir Innovative Exports Pvt Ltd**,
built with **Python (Django) + SQLite + Bootstrap 5 + Chart.js**.

Includes a public company website (home page) and a login-protected internal
business manager with GST-style tax invoicing, purchases, production, labour,
expenses, and a dashboard with charts.

## What's included

- **Public Home Page** (`/`) — company website styled after your poster
  (navy & gold theme), with services, about, and contact sections. No login
  required — this is what customers/visitors see.
- **Staff Login** (`/app/login/`) — the internal business manager, only for you
  and your staff.
- **Tax Invoice generator** — matches the official GST tax invoice format:
  - Auto invoice numbering (`MI/YYYY/MM/###`)
  - Separate **Consignee (Ship To)** and **Buyer (Bill To)** sections
  - HSN/SAC code per line item
  - Amount automatically spelled out in words ("INR Eleven Thousand ... Only")
  - Company bank details, declaration & signatory block
  - One-click **Print → Save as PDF** (no extra PDF library needed)
  - Add unlimited item rows on the invoice form with **+ Add Item**
- **Customer management** with outstanding/pending tracking
- **Garlic Purchase** entry (Kg + Rate + auto Total)
- **Other Raw Material / Packing** Purchase entry
- **Production** entry with automatic **Waste Kg & Waste %**
- **Labour** management + Salary Payments + remaining balance per month
- **Monthly Expenses** across 10 categories
- **Dashboard** with live stat cards **and interactive charts**:
  - Sales vs Expenses vs Net Profit — 6-month trend line chart
  - Expense breakdown — doughnut chart for the selected month
- **Monthly Report** page (printable), any past month on demand
- **Company + Bank Details** settings — including logo upload — used on every
  printed invoice and the home page
- Django Admin panel for direct data management

## Setup

```bash
# 1. Create & activate a virtual environment (recommended)
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. (Already applied in this package, but if you reset the DB, run:)
python manage.py migrate

# 4. Create your own login (optional — a default one is already included)
python manage.py createsuperuser

# 5. Run the server
python manage.py runserver
```

Open **http://127.0.0.1:8000/** in your browser — that's the public
company website. Staff sign in at **http://127.0.0.1:8000/app/login/**
(there's also a "Staff Login" button on the website itself).

## Default Login (change this immediately)

- URL: `http://127.0.0.1:8000/app/login/`
- Username: `admin`
- Password: `admin123`

Also works for the Django Admin at `/admin/`.

## Company details already filled in

The package ships pre-seeded with your real business details (from your GST
invoice sample) under **Settings → Company & Bank**:

- Mahavir Innovative Exports Private Limited
- GST No: 24AAVCM0383N1ZU
- HDFC Bank account & IFSC
- A sample customer, **PEP Foods**, is included so you can immediately try
  **+ New Invoice** and see a bill generated in the exact same format as your
  sample PDF.

You can edit any of this any time under **Settings → Company & Bank** —
including uploading your actual logo image, which will then appear on every
printed invoice and on the home page.

## How billing works (for a new customer)

1. Go to **Customers → + Add Customer**, fill in their name, address, phone
   and GST number.
2. Go to **Invoices → + New Invoice**, pick the customer, add each item
   (description, HSN code, Kg, Rate/Kg) using **+ Add Item** for more rows.
3. Save — the invoice number, totals, and status are calculated automatically.
4. Click **Print / PDF** on the invoice to get the exact tax-invoice layout
   (Consignee/Buyer, HSN, amount in words, bank details, signatory) — use your
   browser's **Print → Save as PDF** to generate the PDF file to send.

## Project Structure

```
mahavir_business/
├── manage.py
├── db.sqlite3                 # SQLite database (already migrated + seeded)
├── requirements.txt
├── mahavir_business/          # Project settings & URLs
├── core/                      # Main app: models, views, forms, admin, urls, utils
│   └── migrations/
├── templates/core/            # All HTML templates (Bootstrap 5 + custom theme)
│   ├── home.html              # Public company website
│   ├── invoice_print.html     # Official-style tax invoice
│   └── dashboard.html         # Dashboard with Chart.js charts
└── static/
    ├── css/style.css          # Navy & gold "Mahavir" design theme
    └── img/hero-poster.jpg    # Your poster image, used on the home page
```

## Notes Before Going Live

1. **Change the default admin password** immediately (`/app/settings/` login,
   or `/admin/`).
2. Update `SECRET_KEY` in `mahavir_business/settings.py`, set `DEBUG = False`,
   and set `ALLOWED_HOSTS` to your real domain before deploying.
3. Review the invoice layout and GST fields against your actual GST filing
   requirements — this ships with a simple single GST % field per invoice.
4. The waste calculation is `Garlic Purchased (Kg) − Finished Garlic (Kg)` per
   production entry; adjust `Production.waste_kg` in `core/models.py` if your
   process defines waste differently.
5. For multi-user / production use, move off SQLite to PostgreSQL and put this
   behind a proper WSGI server (gunicorn/uwsgi) + nginx, and host it on a
   real domain so the public home page is reachable by customers.
6. Upload your real logo under **Settings → Company & Bank** — it will appear
   on the sidebar, the printed invoice, and can be added to the home page.

## How Printing / PDF Works

Every invoice has a **Print / PDF** button that opens a clean, print-ready
tax-invoice layout matching your official format. Use your browser's
**Print → Save as PDF** to generate a PDF — no extra server-side PDF library
required.
