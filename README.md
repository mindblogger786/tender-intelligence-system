# Web-Based Tender Intelligence and Management System (TIMS)

A centralized, role-based web application built with **Python (Flask)**, **SQLite / SQLAlchemy**, **Bootstrap 5**, **Chart.js**, and **Pandas** to organize, search, filter, track, analyze, and report on procurement tenders from a single dashboard.

Developed as an **MCA (3rd Semester) Mini Project** — Academic Session **2026–27**.

---

## Project Overview

Teams and analysts tracking public and private tenders often collect notices across scattered portals (such as CPPP, state e-procurement sites, and municipal boards) and maintain them manually in spreadsheets. **TIMS** provides a structured, authenticated internal workspace that replaces repetitive spreadsheet tracking with:

- Unified tender storage with duplicate-safe reference numbers
- Fast global search and multi-attribute filtering
- Lifecycle status tracking from `New` to `Closed`
- Personal shortlisting through bookmarks
- Interactive dashboard charts and executive valuation reports
- Bulk CSV import (admin) and filter-aware CSV export
- Optional AI-assisted tender analysis with a resilient offline heuristic fallback engine

> **Scope Note:** TIMS is an internal tender information management and decision-support application. It does not perform live portal scraping, online bid submission, digital signing, or financial transactions.

---

## Key Features

| Module | Capabilities |
| :--- | :--- |
| **Authentication & RBAC** | Secure login/logout via Flask-Login with salted Werkzeug password hashing, active-account verification, and two roles (`admin`, `user`). |
| **Analytics Dashboard** | KPI cards (Total, Active, Closed, Bookmarked), 3 Chart.js visualizations (status doughnut, department bar, category bar), upcoming 30-day deadlines, and recent tenders. |
| **Tender Management (CRUD)** | Add, view, edit, and delete tenders with ownership checks (standard users can delete their own tenders; admins can delete any). |
| **Search & Advanced Filters** | Case-insensitive keyword search across 8 fields plus simultaneous filters for department, category, status, location, and closing-date range, with 10-item pagination. |
| **Status Lifecycle Tracking** | Track tenders across `New`, `Under Review`, `Shortlisted`, `Applied`, `Rejected`, and `Closed`. |
| **Personal Bookmarks** | Per-user shortlist protected by a compound unique constraint `(user_id, tender_id)`. |
| **AI Tender Intelligence** | Structured 5-part assessment and relevance score (`50–99`) via Google Gemini API when `GEMINI_API_KEY` is configured, with automatic local heuristic fallback (`75–95`) so the app never fails offline or without a key. Results are cached in SQLite. |
| **Executive Reports** | Total pipeline valuation, average opportunity size, AI coverage percentage, department/category/status breakdowns, top 5 high-value tenders, print view, and dataset export. |
| **CSV Import & Export** | Admin-only bulk CSV upload using Pandas (required-column validation, safe date/number parsing, duplicate skipping) and filter-aware streaming CSV export for all authenticated users. |
| **Admin User Management** | View directory, create users, toggle active/deactivated status, and delete accounts — with self-deactivation and self-deletion guards. |
| **Error Handling** | Custom `404` and `500` pages with automatic SQLAlchemy transaction rollback on errors. |

---

## Tech Stack

- **Backend:** Python 3.14, Flask 3.1.3, Gunicorn (production WSGI)
- **Database & ORM:** SQLite, Flask-SQLAlchemy 3.1.1 / SQLAlchemy 2.0.52
- **Authentication & Security:** Flask-Login 0.6.3, Werkzeug 3.1.8 (salted password hashing)
- **Data Processing:** Pandas 3.0.5, Python `csv` module
- **AI Integration (Optional):** Google Gemini API (`google-generativeai`) + built-in heuristic fallback
- **Configuration:** `python-dotenv`
- **Frontend:** HTML5, CSS3, JavaScript (ES6), Jinja2, Bootstrap 5.3, Bootstrap Icons 1.11.1, Chart.js 4.4.0

---

## Architecture & Database Schema

The project follows a layered **MVC-style** structure:
- **Presentation Layer:** Jinja2 templates (`templates/`), custom styles (`static/css/style.css`), UI helpers (`static/js/main.js`), Bootstrap 5, Chart.js
- **Application Layer:** Route controllers (`app.py`) and AI analysis service (`services/ai_service.py`)
- **Data Access Layer:** SQLAlchemy ORM models (`models.py`)
- **Storage Layer:** SQLite database (`instance/tenders.db`)

### Core Tables

| Table | Purpose | Key Constraints |
| :--- | :--- | :--- |
| `users` | Accounts, roles (`admin` / `user`), hashed passwords, active flag | `username` UNIQUE, `email` UNIQUE |
| `tenders` | Full tender specifications, valuation, dates, lifecycle status, keywords | `reference_number` UNIQUE, FK `created_by → users.id` |
| `bookmarks` | User-specific saved tender shortlists | Compound UNIQUE `(user_id, tender_id)`, cascade delete |
| `ai_analyses` | Stored AI/heuristic reports and relevance scores | FKs `tender_id → tenders.id`, `user_id → users.id`, cascade delete |

---

## Project Structure

```text
tender_system/
├── app.py                  # Flask application, routes, filters, CSV & error handlers
├── config.py               # Environment-driven configuration (.env support)
├── models.py               # SQLAlchemy models (User, Tender, Bookmark, AIAnalysis)
├── init_db.py              # Minimal DB table + admin initializer
├── seed_data.py            # Idempotent seeder (2 demo users + 25 CSV tenders + sample AI/bookmark)
├── sample_tenders.csv      # 25 realistic sample procurement tender records
├── requirements.txt        # Python dependencies (including gunicorn)
├── .python-version         # Python runtime pin for cloud deployment
├── .gitignore              # Excludes venv/, instance/, .env, __pycache__/, *.db
├── services/
│   ├── __init__.py
│   └── ai_service.py       # Gemini API integration + resilient heuristic fallback
├── static/
│   ├── css/style.css
│   └── js/main.js
└── templates/              # 12 Jinja2 templates (auth, dashboard, CRUD, reports, admin, errors)
```

---

## Demo Credentials

Created automatically by running `python seed_data.py`:

| Role | Username | Password | Access Level |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin` | `admin123` | Full access (including Bulk CSV Import, User Management, delete any tender) |
| **Standard User** | `analyst1` | `user123` | Tender CRUD (delete own only), search/filter, status, bookmarks, AI analysis, reports, CSV export |

> **Security Note:** Change default credentials and set a strong `SECRET_KEY` before using this application outside academic demonstration.

---

## Local Setup & Execution

### Prerequisites
- Python `3.10+` (tested on `3.14.4`)
- Git (optional)

### Steps

```bash
# 1. Clone the repository
git clone https://github.com/mindblogger786/tender-intelligence-system.git
cd tender-intelligence-system

# 2. Create and activate a virtual environment
python -m venv venv
# Windows (PowerShell):
venv\Scripts\activate
# Linux / macOS:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create a .env file in the project root (optional GEMINI_API_KEY)
# SECRET_KEY=replace-with-a-strong-random-string
# GEMINI_API_KEY=

# 5. Initialize database and seed sample data
python seed_data.py

# 6. Start the development server
python app.py
```

Open `http://127.0.0.1:5000` in your browser and sign in with the demo credentials above.

---

## Cloud Deployment (Render)

1. Push this repository to GitHub (make sure `.env`, `venv/`, and `instance/` remain excluded via `.gitignore`).
2. On [Render](https://render.com), create a **New Web Service** connected to the GitHub repository.
3. Configure the service:
   - **Runtime:** Python 3 (uses `.python-version` → `3.14.10`)
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python seed_data.py && gunicorn app:app`
4. Add environment variables:
   - `SECRET_KEY` → strong random string
   - `PYTHON_VERSION` → `3.14.10` *(optional; already pinned via `.python-version`)*
   - `GEMINI_API_KEY` → *(optional)*
5. Deploy. On startup, `seed_data.py` safely ensures tables, demo accounts, and 25 sample tenders exist without creating duplicates.

> **Free-Tier Note:** Render's free tier uses ephemeral storage and spins down after 15 minutes of inactivity. Database changes made during a demo may reset on restart/redeploy, and `seed_data.py` restores the default sample dataset automatically.

---

## Application Routes Summary

| Route | Methods | Access | Purpose |
| :--- | :--- | :--- | :--- |
| `/` | `GET` | Public | Redirects to Dashboard or Login |
| `/login`, `/logout` | `GET, POST` / `GET` | Public / Auth | Session authentication |
| `/dashboard` | `GET` | Auth | KPI cards, Chart.js analytics, deadlines |
| `/tenders` | `GET` | Auth | Paginated list, global search, multi-filters |
| `/tender/add` | `GET, POST` | Auth | Create tender record |
| `/tender/<id>` | `GET` | Auth | Tender detail view & cached AI report |
| `/tender/<id>/edit` | `GET, POST` | Auth | Edit tender attributes |
| `/tender/<id>/delete` | `POST` | Admin / Owner | Delete tender & cascading records |
| `/tender/<id>/status` | `POST` | Auth | Update lifecycle status |
| `/tender/<id>/bookmark` | `POST` | Auth | Toggle personal bookmark |
| `/bookmarks` | `GET` | Auth | Personal shortlisted tenders |
| `/tender/<id>/analyze` | `POST` | Auth | Generate AI / heuristic intelligence report |
| `/reports` | `GET` | Auth | Valuation KPIs, breakdowns & high-value list |
| `/export-csv` | `GET` | Auth | Filter-aware CSV stream download |
| `/import-csv` | `GET, POST` | Admin | Bulk CSV upload with validation |
| `/users`, `/users/add` | `GET, POST` | Admin | User directory & account creation |
| `/users/<id>/toggle-status` | `POST` | Admin | Activate / deactivate user account |
| `/users/<id>/delete` | `POST` | Admin | Delete user account (self-protected) |

---

## Testing Summary

The application was verified via both live browser walkthroughs and an isolated 16-case Python `unittest` suite (`Flask.test_client()`) covering authentication, invalid logins, unauthenticated redirects, CRUD, duplicate handling, combined search/filtering, bookmarking, offline AI fallback, CSV validation/import, filter-aware export, RBAC enforcement, admin self-protection, reports, custom `404` responses, and deactivated-user blocking (**16/16 passed in 8.86 seconds**).

---

## Future Scope

- Email and in-app reminders for upcoming closing dates
- PDF notice parsing and automated field extraction
- Migration from SQLite to PostgreSQL for persistent multi-user production hosting
- Migration of the optional Gemini integration from `google-generativeai` to the unified `google-genai` SDK
- CSRF protection (`Flask-WTF`) and audit logging for status/user changes

---

## Academic Details

- **Student:** Piyush Kumar Verma (Roll No. `2509960140037`)
- **Course:** Master of Computer Applications (MCA), 3rd Semester (`2025–2027` Batch)
- **Institution:** Techno Institute of Management Sciences, Lucknow (affiliated to AKTU, Lucknow)
- **Project Guide:** Er. Ashish Nigam, Associate Professor, Dept. of Computer Applications
- **Internship Organization:** Diya Industrial Technologies Pvt. Ltd., Lucknow (`08-06-2026` to `19-07-2026`)
- **GitHub:** [@mindblogger786](https://github.com/mindblogger786)
