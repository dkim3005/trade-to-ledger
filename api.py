"""
Trade-to-Ledger — trade capture to double-entry accounting.
FastAPI on port 17001.

Takes a trade blotter and posts it to a general ledger: every transaction
becomes a balanced double-entry journal entry, rolled up into a trial balance
and an income statement. Bridges the front-office trade record and the
back-office books and records.
"""

from __future__ import annotations

from datetime import date

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Trade-to-Ledger", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Chart of accounts ─────────────────────────────────────────────────────────

COA = {
    "1000": ("Cash", "Asset"),
    "1100": ("Investments at Cost", "Asset"),
    "3000": ("Contributed Capital", "Equity"),
    "4000": ("Realized Gain / Loss", "Income"),
    "4100": ("Dividend Income", "Income"),
    "4200": ("Interest Income", "Income"),
    "5000": ("Commission Expense", "Expense"),
    "5100": ("Management Fee Expense", "Expense"),
}

OPENING_CASH = 50_000_000.00

# ── Trade blotter ─────────────────────────────────────────────────────────────

BLOTTER = [
    {"id": "TXN-001", "date": "2026-05-04", "type": "BUY", "security": "RY",
     "name": "Royal Bank of Canada", "qty": 120000, "price": 131.20, "commission": 786.00},
    {"id": "TXN-002", "date": "2026-05-04", "type": "BUY", "security": "AAPL",
     "name": "Apple Inc", "qty": 40000, "price": 182.50, "commission": 730.00},
    {"id": "TXN-003", "date": "2026-05-06", "type": "BUY", "security": "ENB",
     "name": "Enbridge Inc", "qty": 200000, "price": 48.10, "commission": 962.00},
    {"id": "TXN-004", "date": "2026-05-07", "type": "DIVIDEND", "security": "RY",
     "name": "Royal Bank of Canada", "amount": 171000.00},
    {"id": "TXN-005", "date": "2026-05-08", "type": "BUY", "security": "MSFT",
     "name": "Microsoft Corp", "qty": 15000, "price": 405.00, "commission": 607.50},
    {"id": "TXN-006", "date": "2026-05-11", "type": "SELL", "security": "RY",
     "name": "Royal Bank of Canada", "qty": 50000, "price": 134.10, "commission": 670.50},
    {"id": "TXN-007", "date": "2026-05-12", "type": "INTEREST", "security": "CASH",
     "name": "Cash interest", "amount": 42000.00},
    {"id": "TXN-008", "date": "2026-05-13", "type": "SELL", "security": "AAPL",
     "name": "Apple Inc", "qty": 18000, "price": 179.30, "commission": 322.74},
    {"id": "TXN-009", "date": "2026-05-14", "type": "BUY", "security": "TD",
     "name": "Toronto-Dominion Bank", "qty": 90000, "price": 77.40, "commission": 696.60},
    {"id": "TXN-010", "date": "2026-05-15", "type": "DIVIDEND", "security": "ENB",
     "name": "Enbridge Inc", "amount": 183000.00},
    {"id": "TXN-011", "date": "2026-05-15", "type": "SELL", "security": "ENB",
     "name": "Enbridge Inc", "qty": 80000, "price": 49.30, "commission": 394.40},
    {"id": "TXN-012", "date": "2026-05-18", "type": "FEE", "security": "-",
     "name": "Management fee accrual", "amount": 86500.00},
]


def _line(code: str, debit: float = 0.0, credit: float = 0.0) -> dict:
    return {
        "account_code": code,
        "account_name": COA[code][0],
        "debit": round(debit, 2),
        "credit": round(credit, 2),
    }


def build_ledger() -> dict:
    """Post the blotter to a double-entry ledger and roll it up."""
    journal: list[dict] = []
    # average-cost position book: security -> {"qty", "cost"}
    book: dict[str, dict] = {}
    jid = 1

    def post(txn, narrative, lines):
        nonlocal jid
        journal.append({
            "entry_id": f"JE-{jid:03d}",
            "date": txn["date"],
            "txn_id": txn["id"],
            "narrative": narrative,
            "lines": lines,
        })
        jid += 1

    for txn in BLOTTER:
        t = txn["type"]

        if t == "BUY":
            cost = txn["qty"] * txn["price"]
            comm = txn["commission"]
            pos = book.setdefault(txn["security"], {"qty": 0, "cost": 0.0})
            pos["qty"] += txn["qty"]
            pos["cost"] += cost
            post(txn,
                 f"Buy {txn['qty']:,} {txn['security']} @ {txn['price']:.2f}",
                 [_line("1100", debit=cost),
                  _line("5000", debit=comm),
                  _line("1000", credit=cost + comm)])

        elif t == "SELL":
            pos = book.setdefault(txn["security"], {"qty": 0, "cost": 0.0})
            avg = pos["cost"] / pos["qty"] if pos["qty"] else 0.0
            cost_relieved = avg * txn["qty"]
            proceeds = txn["qty"] * txn["price"]
            comm = txn["commission"]
            net_cash = proceeds - comm
            gain = proceeds - cost_relieved
            pos["qty"] -= txn["qty"]
            pos["cost"] -= cost_relieved

            lines = [_line("1000", debit=net_cash),
                     _line("5000", debit=comm),
                     _line("1100", credit=cost_relieved)]
            if gain >= 0:
                lines.append(_line("4000", credit=gain))
            else:
                lines.append(_line("4000", debit=-gain))
            post(txn,
                 f"Sell {txn['qty']:,} {txn['security']} @ {txn['price']:.2f} "
                 f"(realized {gain:+,.2f})",
                 lines)

        elif t == "DIVIDEND":
            post(txn, f"Dividend received — {txn['name']}",
                 [_line("1000", debit=txn["amount"]),
                  _line("4100", credit=txn["amount"])])

        elif t == "INTEREST":
            post(txn, "Interest income on cash balance",
                 [_line("1000", debit=txn["amount"]),
                  _line("4200", credit=txn["amount"])])

        elif t == "FEE":
            post(txn, "Management fee accrual",
                 [_line("5100", debit=txn["amount"]),
                  _line("1000", credit=txn["amount"])])

    # opening balance entry (cash funded by contributed capital)
    opening = {
        "entry_id": "JE-000",
        "date": "2026-05-01",
        "txn_id": "OPENING",
        "narrative": "Opening balance — capital contribution",
        "lines": [_line("1000", debit=OPENING_CASH),
                  _line("3000", credit=OPENING_CASH)],
    }
    journal.insert(0, opening)

    # ── general ledger roll-up ────────────────────────────────────────────────
    ledger: dict[str, dict] = {c: {"debit": 0.0, "credit": 0.0} for c in COA}
    for entry in journal:
        for ln in entry["lines"]:
            ledger[ln["account_code"]]["debit"] += ln["debit"]
            ledger[ln["account_code"]]["credit"] += ln["credit"]

    trial_balance = []
    total_dr = total_cr = 0.0
    for code, (name, atype) in COA.items():
        dr, cr = ledger[code]["debit"], ledger[code]["credit"]
        # debit-normal accounts: Asset, Expense
        if atype in ("Asset", "Expense"):
            bal = dr - cr
            tb_dr, tb_cr = (bal, 0.0) if bal >= 0 else (0.0, -bal)
        else:
            bal = cr - dr
            tb_cr, tb_dr = (bal, 0.0) if bal >= 0 else (0.0, -bal)
        total_dr += tb_dr
        total_cr += tb_cr
        trial_balance.append({
            "account_code": code,
            "account_name": name,
            "account_type": atype,
            "debit": round(tb_dr, 2),
            "credit": round(tb_cr, 2),
        })

    # ── income statement ──────────────────────────────────────────────────────
    def net(code):
        return ledger[code]["credit"] - ledger[code]["debit"]

    realized = net("4000")
    dividends = net("4100")
    interest = net("4200")
    commission = -net("5000")   # expense: debit-normal
    fees = -net("5100")
    revenue = realized + dividends + interest
    expense = commission + fees
    net_income = revenue - expense

    pnl = {
        "realized_gain": round(realized, 2),
        "dividend_income": round(dividends, 2),
        "interest_income": round(interest, 2),
        "total_revenue": round(revenue, 2),
        "commission_expense": round(commission, 2),
        "fee_expense": round(fees, 2),
        "total_expense": round(expense, 2),
        "net_income": round(net_income, 2),
    }

    # ── posting integrity ─────────────────────────────────────────────────────
    je_dr = sum(ln["debit"] for e in journal for ln in e["lines"])
    je_cr = sum(ln["credit"] for e in journal for ln in e["lines"])

    return {
        "as_of": str(date.today()),
        "opening_cash": OPENING_CASH,
        "blotter": BLOTTER,
        "journal": journal,
        "trial_balance": trial_balance,
        "pnl": pnl,
        "summary": {
            "transaction_count": len(BLOTTER),
            "journal_entries": len(journal),
            "total_debits": round(je_dr, 2),
            "total_credits": round(je_cr, 2),
            "balanced": abs(je_dr - je_cr) < 0.01,
            "trial_balance_debits": round(total_dr, 2),
            "trial_balance_credits": round(total_cr, 2),
            "ending_cash": round(ledger["1000"]["debit"] - ledger["1000"]["credit"], 2),
            "net_income": pnl["net_income"],
        },
    }


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "trade-to-ledger"}


@app.get("/api/ledger")
def get_ledger():
    return build_ledger()


@app.get("/api/chart-of-accounts")
def get_coa():
    return [{"code": c, "name": n, "type": t} for c, (n, t) in COA.items()]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=17001, reload=False)
