from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from pydantic import BaseModel
from decimal import Decimal
import models
from database import engine, get_db
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import io
import pandas as pd
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from fastapi import UploadFile, File
from decimal import Decimal, ROUND_HALF_UP
from pydantic import BaseModel
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from pydantic import BaseModel


# डेटाबेस टेबल्स आपोआप तयार करणे
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Finance & Loan Management API")
app.mount("/static", StaticFiles(directory="static"), name="static")
@app.get("/")
def serve_frontend():
    return FileResponse("static/index.html")

# --- Pydantic Schemas (Input Validation) ---
class UserCreate(BaseModel):
    full_name: str
    email: str
    monthly_income: Decimal
    credit_score: int

class LoanCreate(BaseModel):
    user_id: int
    loan_amount: Decimal
    interest_rate: Decimal
    tenure_months: int

class EMIPayment(BaseModel):
    loan_id: int
    amount_paid: Decimal
    idempotency_key: str

# --- API Endpoints ---

@app.post("/users/")
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = models.User(**user.dict())
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return {"message": "User created successfully", "user": db_user}

@app.post("/loans/")
def create_loan(loan: LoanCreate, db: Session = Depends(get_db)):
    # Eligibility Check: Credit score >= 650 असणे आवश्यक
    user = db.query(models.User).filter(models.User.user_id == loan.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user.credit_score < 650:
        raise HTTPException(status_code=400, detail="Loan rejected: Low credit score")

    new_loan = models.Loan(
        user_id=loan.user_id,
        loan_amount=loan.loan_amount,
        remaining_balance=loan.loan_amount,
        interest_rate=loan.interest_rate,
        tenure_months=loan.tenure_months,
        status="ACTIVE"
    )
    db.add(new_loan)
    db.commit()
    db.refresh(new_loan)
    return {"message": "Loan approved", "loan": new_loan}

# १. हनुमान दादांचा पॉईंट: Fetch User Active Loans
@app.get("/users/{user_id}/active-loans")
def get_active_loans(user_id: int, db: Session = Depends(get_db)):
    loans = db.query(models.Loan).filter(
        models.Loan.user_id == user_id,
        models.Loan.status == "ACTIVE"
    ).all()
    return {"user_id": user_id, "active_loans_count": len(loans), "loans": loans}

# २. हनुमान दादांचा पॉईंट: Business Logic (EMI Payment + Balance Update)
@app.post("/loans/pay-emi")
def pay_emi(payment: EMIPayment, db: Session = Depends(get_db)):
    # Idempotency Check (डबल पेमेंट रोखण्यासाठी)
    existing_txn = db.query(models.Transaction).filter(
        models.Transaction.idempotency_key == payment.idempotency_key
    ).first()
    if existing_txn:
        return {"message": "Duplicate payment ignored", "txn_id": existing_txn.txn_id}

    loan = db.query(models.Loan).filter(models.Loan.loan_id == payment.loan_id).first()
    if not loan or loan.status != "ACTIVE":
        raise HTTPException(status_code=404, detail="Active loan not found")

    # PostgreSQL असल्यास खालील Stored Procedure कॉल वापरता येतो:
    # db.execute(text("CALL process_emi_payment(:lid, :amt, :ikey)"), {...})

    # ACID Transaction मध्ये व्यवहार आणि शिल्लक अपडेट करणे
    new_txn = models.Transaction(
        loan_id=payment.loan_id,
        amount_paid=payment.amount_paid,
        idempotency_key=payment.idempotency_key
    )
    db.add(new_txn)

    loan.remaining_balance = max(Decimal("0.00"), loan.remaining_balance - payment.amount_paid)
    if loan.remaining_balance == 0:
        loan.status = "CLOSED"

    db.commit()
    return {
        "message": "EMI paid successfully",
        "remaining_balance": loan.remaining_balance,
        "loan_status": loan.status
    }
@app.get("/users/{user_id}/export-excel")
def export_loans_excel(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    loans = db.query(models.Loan).filter(models.Loan.user_id == user_id).all()
    if not loans:
        raise HTTPException(status_code=404, detail="No loans found for this user")

    data = [
        {
            "Loan ID": l.loan_id,
            "User ID": l.user_id,
            "Loan Amount (INR)": float(l.loan_amount),
            "Remaining Balance (INR)": float(l.remaining_balance),
            "Interest Rate (%)": float(l.interest_rate),
            "Tenure (Months)": l.tenure_months,
            "Status": l.status,
        }
        for l in loans
    ]

    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Loans")
    output.seek(0)

    filename = f"loans_user_{user_id}.xlsx"
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@app.get("/users/{user_id}/export-pdf")
def export_loans_pdf(user_id: int, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    loans = db.query(models.Loan).filter(models.Loan.user_id == user_id).all()
    if not loans:
        raise HTTPException(status_code=404, detail="No loans found for this user")

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    # Title & Customer Info
    elements.append(Paragraph("FinTrack - Loan Account Statement", styles["Title"]))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"<b>Customer Name:</b> {user.full_name}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Email:</b> {user.email}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Customer ID:</b> {user.user_id}", styles["Normal"]))
    elements.append(Spacer(1, 16))

    # Table Data
    table_data = [["Loan ID", "Loan Amount (INR)", "Remaining (INR)", "Rate (%)", "Tenure (Mo)", "Status"]]
    for l in loans:
        table_data.append([
            str(l.loan_id),
            f"{float(l.loan_amount):.2f}",
            f"{float(l.remaining_balance):.2f}",
            f"{float(l.interest_rate):.2f}%",
            str(l.tenure_months),
            l.status,
        ])

    table = Table(table_data, colWidths=[55, 105, 105, 65, 70, 70])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f8fafc")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(table)

    doc.build(elements)
    buffer.seek(0)

    filename = f"loans_user_{user_id}.pdf"
    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

@app.post("/admin/bulk-upload")
async def bulk_upload_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are allowed")

    contents = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid CSV file: {str(e)}")

    required_cols = {"loan_id", "amount_paid", "idempotency_key"}
    if not required_cols.issubset(df.columns):
        raise HTTPException(
            status_code=400,
            detail=f"CSV must contain columns: {', '.join(required_cols)}"
        )

    processed = 0
    skipped = 0

    for _, row in df.iterrows():
        loan_id = int(row["loan_id"])
        amount_paid = float(str(row["amount_paid"]).replace(",", "").strip())


        loan = db.query(models.Loan).filter(models.Loan.loan_id == loan_id).first()
        if not loan or loan.status == "CLOSED" or amount_paid <= 0:
            skipped += 1
            continue

        new_balance = max(0.0, float(loan.remaining_balance) - amount_paid)
        loan.remaining_balance = new_balance
        if new_balance == 0:
            loan.status = "CLOSED"
        processed += 1

    db.commit()
    return {
        "message": f"Bulk upload complete! Processed: {processed}, Skipped: {skipped}"
    }

class EMISimulationRequest(BaseModel):
    loan_amount: float
    annual_interest_rate: float
    tenure_months: int
    extra_monthly_payment: float = 0.0


@app.post("/simulate-emi")
def simulate_emi(req: EMISimulationRequest):
    if req.loan_amount <= 0 or req.annual_interest_rate < 0 or req.tenure_months <= 0:
        raise HTTPException(status_code=400, detail="Invalid input values")

    P = Decimal(str(req.loan_amount))
    monthly_rate = Decimal(str(req.annual_interest_rate)) / Decimal("12") / Decimal("100")
    n = req.tenure_months
    extra = Decimal(str(max(0.0, req.extra_monthly_payment)))

    # 1. Standard EMI Calculation
    if monthly_rate == 0:
        emi = P / Decimal(n)
    else:
        one_plus_r_n = (Decimal("1") + monthly_rate) ** n
        emi = P * monthly_rate * one_plus_r_n / (one_plus_r_n - Decimal("1"))

    emi = emi.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_payable_original = (emi * n).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    total_interest_original = (total_payable_original - P).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    # 2. Prepayment Simulation (extra monthly payment)
    balance = P
    months_with_prepay = 0
    total_interest_with_prepay = Decimal("0.00")

    while balance > Decimal("0.00") and months_with_prepay < n * 2:
        interest = (balance * monthly_rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total_interest_with_prepay += interest
        payment = emi + extra
        if balance + interest <= payment:
            balance = Decimal("0.00")
        else:
            balance = balance + interest - payment
        months_with_prepay += 1

    months_saved = max(0, n - months_with_prepay)
    interest_saved = max(Decimal("0.00"), total_interest_original - total_interest_with_prepay).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    return {
        "monthly_emi": float(emi),
        "original_tenure_months": n,
        "original_total_interest": float(total_interest_original),
        "original_total_payable": float(total_payable_original),
        "with_prepayment": {
            "extra_monthly_payment": float(extra),
            "new_tenure_months": months_with_prepay,
            "new_total_interest": float(total_interest_with_prepay),
            "months_saved": months_saved,
            "interest_saved": float(interest_saved),
        },
    }

# Simple in-memory trained ML model for loan default risk prediction
# Features: [monthly_income, loan_amount, credit_score, tenure_months]
X_train = np.array([
    [15000, 500000, 550, 60],
    [20000, 400000, 580, 48],
    [25000, 800000, 520, 72],
    [30000, 600000, 600, 60],
    [18000, 300000, 540, 36],
    [50000, 200000, 750, 36],
    [60000, 300000, 780, 48],
    [80000, 500000, 810, 60],
    [45000, 150000, 720, 24],
    [100000, 400000, 820, 36],
    [40000, 700000, 640, 60],
    [55000, 900000, 630, 72],
    [35000, 100000, 710, 24],
    [70000, 250000, 760, 36],
    [22000, 450000, 590, 48],
    [90000, 600000, 790, 60],
])
# 0 = Low Risk (Safe), 1 = High Risk (Likely Default)
y_train = np.array([1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 1, 1, 0, 0, 1, 0])

risk_model = RandomForestClassifier(n_estimators=50, random_state=42)
risk_model.fit(X_train, y_train)


class RiskPredictionRequest(BaseModel):
    monthly_income: float
    loan_amount: float
    credit_score: int
    tenure_months: int




# --- Simple Login & Register Data Model ---
class AuthRequest(BaseModel):
    customer_id: str
    password: str

# Temporary in-memory user store (can be moved to SQLite later)
# Default demo account: Customer ID = 1, Password = 1234
users_db = {
    "1": "1234"
}

@app.post("/auth/register")
def register_user(data: AuthRequest):
    cid = data.customer_id.strip()
    pwd = data.password.strip()
    if not cid or not pwd:
        raise HTTPException(status_code=400, detail="Please enter both Customer ID and Password.")
    if cid in users_db:
        raise HTTPException(status_code=400, detail="Customer ID already exists! Please login.")
    users_db[cid] = pwd
    return {"status": "ok", "message": "Account created successfully! Please login.", "customer_id": cid}

@app.post("/auth/login")
def login_user(data: AuthRequest):
    cid = data.customer_id.strip()
    pwd = data.password.strip()
    if cid not in users_db or users_db[cid] != pwd:
        raise HTTPException(status_code=401, detail="Invalid Customer ID or Password!")
    return {"status": "ok", "message": "Login successful!", "customer_id": cid}
