[fintrack-readme.md](https://github.com/user-attachments/files/36589615/fintrack-readme.md)
# FinTrack — Finance & Loan Management Web Application

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white) ![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688?logo=fastapi&logoColor=white) ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-red) ![PostgreSQL](https://img.shields.io/badge/Database-PostgreSQL%20%7C%20MySQL%20%7C%20SQLite-336791?logo=postgresql&logoColor=white) ![Scikit-Learn](https://img.shields.io/badge/ML-Scikit--Learn-F7931E?logo=scikit-learn&logoColor=white) ![Razorpay](https://img.shields.io/badge/Payments-Razorpay%20\(Test%20Mode\)-0C2451)

**FinTrack** is a full-stack Finance & Loan Management web application built with a **FastAPI** backend, **SQLAlchemy ORM**, and a clean **HTML/CSS/JavaScript** frontend. It enables users to manage active loans, calculate EMIs and prepayment savings, handle secure idempotent payments (with Razorpay Test Mode support), upload bulk CSV loan records, assess loan risk via Machine Learning, and export detailed Excel/PDF reports.

---

## ✨ Key Features

* **Customer Authentication & Dashboard:** Secure Customer ID and password-based login with personalized dashboards displaying active loans, repayment schedules, and balances.
* **EMI & Prepayment Savings Engine:** Dynamic calculation of monthly EMIs, principal vs. interest breakdowns, and simulation of interest saved through early prepayments.
* **Idempotent Payment Handling:** Prevents duplicate EMI transactions using database-backed **idempotency keys** alongside **Razorpay API (Test Mode)** order creation and HMAC SHA-256 signature verification.
* **Bulk CSV Data Upload:** Upload and process multiple loan/EMI records at once with automated validation and formatting cleanup (e.g., comma-formatted currency values).
* **ML-Based Risk Scoring:** Integrated **Random Forest** model (`scikit-learn`) to evaluate borrower risk profiles and provide risk classifications.
* **Automated Reporting & Exports:** Generate and download comprehensive loan summaries and repayment histories in **Excel (`.xlsx`)**, **CSV**, and **PDF** (`ReportLab`) formats.
* **Interactive Data Visualizations:** Clean charts and visual breakdowns powered by **Pandas** and **Matplotlib**.

---

## 🛠️ Tech Stack

* **Backend:** Python, FastAPI, Pydantic, Uvicorn
* **Database & ORM:** PostgreSQL / MySQL / SQLite, SQLAlchemy
* **Frontend:** HTML5, CSS3, Vanilla JavaScript (Fetch API)
* **Payments:** Razorpay API (Test Mode), Idempotency Key Middleware/Logic
* **Data & ML:** Pandas, NumPy, Matplotlib, Scikit-learn (Random Forest)
* **Reporting:** ReportLab (PDF), OpenPyXL (Excel)

---

## 📂 Project Structure

```text
FinTrack/
├── backend/
│   ├── main.py              # FastAPI entry point & API routes
│   ├── database.py          # SQLAlchemy database connection & session setup
│   ├── models.py            # ORM database models (Users, Loans, Payments)
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── services/
│   │   ├── emi_engine.py    # EMI & prepayment savings calculations
│   │   ├── payment.py       # Idempotency & Razorpay Test Mode logic
│   │   ├── risk_model.py    # Random Forest risk scoring pipeline
│   │   └── reports.py       # CSV, Excel, and PDF export generators
├── frontend/
│   ├── index.html           # Main dashboard & login UI
│   ├── style.css            # Styling
│   └── app.js               # API calls & dynamic UI updates
├── requirements.txt         # Python dependencies
├── .env.example             # Environment variables template
└── README.md
```

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/[username]/fintrack-loan-management.git
cd fintrack-loan-management
```

### 2. Create & Activate a Virtual Environment

```bash
python -m venv venv
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the root directory based on `.env.example`:

```env
DATABASE_URL=sqlite:///./fintrack.db
# Or for PostgreSQL:
# DATABASE_URL=postgresql://user:password@localhost:5432/fintrack

RAZORPAY_KEY_ID=rzp_test_your_key_id
RAZORPAY_KEY_SECRET=your_test_key_secret
```

### 5. Run the Backend Server

```bash
uvicorn backend.main:app --reload
```

Once running, open your browser and visit:

* **Interactive API Docs (Swagger UI):** `http://127.0.0.1:8000/docs`
* **Alternative Docs (ReDoc):** `http://127.0.0.1:8000/redoc`

### 6. Launch the Frontend

Open `frontend/index.html` directly in your browser or serve it using VS Code **Live Server**.

---

## 🔌 Core API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/auth/login` | Authenticate user via Customer ID & password |
| `GET` | `/loans/{customer_id}` | Fetch active loans and repayment summary |
| `POST` | `/loans/calculate-emi` | Calculate EMI & prepayment savings simulation |
| `POST` | `/payments/create-order` | Create a Razorpay Test Mode order |
| `POST` | `/payments/verify` | Verify payment signature & record idempotent EMI payment |
| `POST` | `/loans/upload-csv` | Bulk upload loan/EMI records from CSV |
| `GET` | `/reports/export/{format}` | Export loan report (`csv`, `excel`, or `pdf`) |
| `POST` | `/risk/predict` | Run Random Forest borrower risk scoring |

---

## 🔮 Future Enhancements

* JWT-based refresh token authentication and role-based access control (Admin vs. Customer).
* Asynchronous background tasks (Celery / FastAPI `BackgroundTasks`) for automated EMI due reminders via email.
* Docker & `docker-compose.yml` setup for one-command deployment with PostgreSQL and Redis.

---

## 👨‍💻 Author

**Gajanan**\
Python Backend Developer | B.Tech CS (Data Science) '26

* GitHub: `https://github.com/[username]`
* LinkedIn: `https://linkedin.com/in/[username]`
