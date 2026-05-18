# Trade-to-Ledger

The bridge from the front-office trade record to the back-office books and
records. Takes a trade blotter and posts it to a double-entry general ledger —
the books always balance.

## What it does

- **Journal posting** — every blotter transaction becomes a balanced
  double-entry journal entry (buys, sells, dividends, interest, fees).
- **Average-cost book** — tracks position cost basis and computes realized
  gain / loss on disposals.
- **Trial balance** — rolls all entries up by account; total debits equal
  total credits.
- **Income statement** — realized gains, dividend and interest income,
  commission and management-fee expense, net income.

## Accounting model

Standard chart of accounts (cash, investments at cost, contributed capital,
realized gain/loss, dividend income, interest income, commission expense,
management fee expense). Debit-normal and credit-normal balances are handled
correctly, and posting integrity is checked on every run.

## Stack

- Backend: FastAPI (port 17001)
- Frontend: Next.js 15 (port 17000)

## Run

```bash
python3 api.py
cd web && npm install && npm run build && npm start
```

Open http://localhost:17000

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Service health |
| GET | `/api/ledger` | Journal, trial balance, income statement |
| GET | `/api/chart-of-accounts` | Chart of accounts |
