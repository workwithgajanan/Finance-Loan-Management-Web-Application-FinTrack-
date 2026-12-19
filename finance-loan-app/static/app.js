let currentLoans = [];
let chartInstance = null;

async function loginUser() {
    const email = document.getElementById("loginEmail").value;
    const password = document.getElementById("loginPassword").value;

    const res = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password })
    });
    const data = await res.json();

    if (res.ok) {
        localStorage.setItem("token", data.access_token);
        const badge = document.getElementById("loggedInUserBadge");
        badge.innerText = `👤 ${data.user.full_name}`;
        badge.className = "badge bg-success p-2";
        document.getElementById("searchUserId").value = data.user.user_id;

        bootstrap.Modal.getInstance(document.getElementById("loginModal")).hide();
        fetchLoans();
    } else {
        alert("Login Failed: " + (data.detail || "Check credentials"));
    }
}

async function fetchLoans() {
    const userId = document.getElementById("searchUserId").value;
    const res = await fetch(`/users/${userId}/active-loans`);
    const data = await res.json();
    currentLoans = data.loans || [];

    const tbody = document.getElementById("loansTableBody");
    tbody.innerHTML = "";
    let totalLoan = 0, totalRem = 0;

    if (currentLoans.length === 0) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted">No active loans found.</td></tr>`;
    } else {
        currentLoans.forEach(l => {
            totalLoan += parseFloat(l.loan_amount);
            totalRem += parseFloat(l.remaining_balance);
            tbody.innerHTML += `
                <tr>
                    <td>#${l.loan_id}</td>
                    <td>₹ ${parseFloat(l.loan_amount).toFixed(2)}</td>
                    <td class="text-danger fw-bold">₹ ${parseFloat(l.remaining_balance).toFixed(2)}</td>
                    <td>${l.interest_rate}%</td>
                    <td>${l.tenure_months} mo</td>
                    <td><span class="badge bg-success">${l.status}</span></td>
                </tr>`;
        });
    }

    const totalPaid = totalLoan - totalRem;
    document.getElementById("totalLoan").innerText = `₹ ${totalLoan.toFixed(2)}`;
    document.getElementById("totalPaid").innerText = `₹ ${totalPaid.toFixed(2)}`;
    document.getElementById("totalRemaining").innerText = `₹ ${totalRem.toFixed(2)}`;
    renderChart(totalPaid, totalRem);
}

function renderChart(paid, remaining) {
    const ctx = document.getElementById("loanChart").getContext("2d");
    if (chartInstance) chartInstance.destroy();
    chartInstance = new Chart(ctx, {
        type: "doughnut",
        data: {
            labels: ["Paid Amount", "Remaining Balance"],
            datasets: [{ data: [paid || 0.01, remaining || 0.01], backgroundColor: ["#059669", "#e11d48"] }]
        }
    });
}

async function payEMI() {
    const payload = {
        loan_id: parseInt(document.getElementById("payLoanId").value),
        amount_paid: parseFloat(document.getElementById("payAmount").value),
        idempotency_key: crypto.randomUUID()
    };
    const res = await fetch("/loans/pay-emi", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    const msg = document.getElementById("emiMessage");
    if (res.ok) {
        msg.innerHTML = `<div class="alert alert-success">✅ ${data.message} | Remaining: ₹${data.remaining_balance}</div>`;
        fetchLoans();
    } else {
        msg.innerHTML = `<div class="alert alert-danger">❌ ${data.detail}</div>`;
    }
}

async function createUser() {
    const payload = {
        full_name: document.getElementById("uName").value,
        email: document.getElementById("uEmail").value,
        monthly_income: parseFloat(document.getElementById("uIncome").value),
        credit_score: parseInt(document.getElementById("uScore").value)
    };
    const res = await fetch("/users/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    alert(res.ok ? `Customer Created! User ID: ${data.user.user_id}` : `Error: ${data.detail}`);
}

async function applyLoan() {
    const payload = {
        user_id: parseInt(document.getElementById("lUserId").value),
        loan_amount: parseFloat(document.getElementById("lAmount").value),
        interest_rate: parseFloat(document.getElementById("lRate").value),
        tenure_months: parseInt(document.getElementById("lTenure").value)
    };
    const res = await fetch("/loans/", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });
    const data = await res.json();
    alert(res.ok ? "🎉 Loan Approved!" : `Rejected: ${data.detail}`);
    if (res.ok) fetchLoans();
}

function downloadCSV() {
    if (!currentLoans.length) return alert("No loans to export!");
    const headers = ["loan_id,user_id,loan_amount,remaining_balance,interest_rate,tenure_months,status"];
    const rows = currentLoans.map(l => `${l.loan_id},${l.user_id},${l.loan_amount},${l.remaining_balance},${l.interest_rate},${l.tenure_months},${l.status}`);
    const blob = new Blob([headers.concat(rows).join("\n")], { type: "text/csv" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "active_loans.csv";
    a.click();
}

function downloadExcel() {
    const userId = document.getElementById("searchUserId").value;
    window.open(`/users/${userId}/export-excel`, "_blank");
}

function downloadPDF() {
    const userId = document.getElementById("searchUserId").value;
    window.open(`/users/${userId}/export-pdf`, "_blank");
}

async function calculateEMI() {
    const P = parseFloat(document.getElementById("simAmount").value) || 0;
    const rate = parseFloat(document.getElementById("simRate").value) || 0;
    const n = parseInt(document.getElementById("simTenure").value) || 0;
    const extra = parseFloat(document.getElementById("simExtra")?.value) || 0;

    if (P <= 0 || n <= 0) {
        document.getElementById("simResult").innerHTML = `<span style="color: red;">कृपया योग्य रक्कम आणि महिने (Tenure) टाका.</span>`;
        return;
    }

    try {
        const res = await fetch("/simulate-emi", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                loan_amount: P,
                annual_interest_rate: rate,
                tenure_months: n,
                extra_monthly_payment: extra
            })
        });

        const data = await res.json();

        let resultHTML = `
            <strong>Monthly EMI:</strong> ₹${data.monthly_emi.toFixed(2)} |
            <strong>Total Interest:</strong> ₹${data.original_total_interest.toFixed(2)} |
            <strong>Total Payment:</strong> ₹${data.original_total_payable.toFixed(2)}
        `;

        if (data.with_prepayment && data.with_prepayment.extra_monthly_payment > 0) {
            const prepay = data.with_prepayment;
            resultHTML += `
                <br><span style="color: #059669; font-weight: 600;">
                    Prepayment Savings: ${prepay.months_saved} months saved | ₹${prepay.interest_saved.toFixed(2)} interest saved (New Tenure: ${prepay.new_tenure_months} mo)
                </span>
            `;
        }

        document.getElementById("simResult").innerHTML = resultHTML;
    } catch (err) {
        document.getElementById("simResult").innerHTML = `<span style="color: red;">Error: सर्व्हरशी संपर्क होऊ शकला नाही.</span>`;
        console.error(err);
    }
}


function predictRisk() {
    const score = parseInt(document.getElementById("riskScore").value);
    let label = "LOW RISK", cls = "badge-risk-low";
    if (score < 600) { label = "HIGH RISK"; cls = "badge-risk-high"; }
    else if (score < 720) { label = "MEDIUM RISK"; cls = "badge-risk-medium"; }
    document.getElementById("riskResult").innerHTML = `<span class="badge ${cls} p-2 fs-6">${label} (Score: ${score})</span>`;
}

async function uploadBulkCSV() {
    const file = document.getElementById("bulkCsvFile").files[0];
    if (!file) return alert("Please select a CSV file first!");
    const formData = new FormData();
    formData.append("file", file);
    const res = await fetch("/admin/bulk-upload", { method: "POST", body: formData });
    const data = await res.json();
    document.getElementById("uploadResult").innerHTML = res.ok
        ? `<div class="alert alert-success">${data.message}</div>`
        : `<div class="alert alert-danger">${data.detail || "API endpoint not added yet (Step 4)."}</div>`;
}
async function handleLogin() {
    const customer_id = document.getElementById("authCustomerId").value.trim();
    const password = document.getElementById("authPassword").value.trim();
    const msgEl = document.getElementById("authMessage");

    const res = await fetch("/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ customer_id, password })
    });
    const data = await res.json();

    if (!res.ok) {
        msgEl.style.color = "red";
        msgEl.innerText = data.detail || "Login failed.";
        return;
    }

    // Show dashboard and auto-fill Customer ID on successful login
    document.getElementById("loginScreen").style.display = "none";
    document.getElementById("mainDashboard").style.display = "block";
    
    const searchInput = document.getElementById("searchUserId");
    if (searchInput) {
        searchInput.value = customer_id;
    }
}

async function handleRegister() {
    const customer_id = document.getElementById("authCustomerId").value.trim();
    const password = document.getElementById("authPassword").value.trim();
    const msgEl = document.getElementById("authMessage");

    const res = await fetch("/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ customer_id, password })
    });
    const data = await res.json();

    if (!res.ok) {
        msgEl.style.color = "red";
        msgEl.innerText = data.detail || "Registration failed.";
        return;
    }

    msgEl.style.color = "green";
    msgEl.innerText = data.message;
}

function handleLogout() {
    document.getElementById("mainDashboard").style.display = "none";
    document.getElementById("loginScreen").style.display = "block";
    document.getElementById("authPassword").value = "";
    document.getElementById("authMessage").innerText = "";
}
