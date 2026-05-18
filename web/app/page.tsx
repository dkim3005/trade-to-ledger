"use client";

import { useEffect, useState } from "react";

// ── Types ─────────────────────────────────────────────────────────────────────

interface JournalLine {
  account_code: string;
  account_name: string;
  debit: number;
  credit: number;
}

interface JournalEntry {
  entry_id: string;
  date: string;
  txn_id: string;
  narrative: string;
  lines: JournalLine[];
}

interface TrialRow {
  account_code: string;
  account_name: string;
  account_type: string;
  debit: number;
  credit: number;
}

interface Ledger {
  as_of: string;
  opening_cash: number;
  journal: JournalEntry[];
  trial_balance: TrialRow[];
  pnl: {
    realized_gain: number;
    dividend_income: number;
    interest_income: number;
    total_revenue: number;
    commission_expense: number;
    fee_expense: number;
    total_expense: number;
    net_income: number;
  };
  summary: {
    transaction_count: number;
    journal_entries: number;
    total_debits: number;
    total_credits: number;
    balanced: boolean;
    trial_balance_debits: number;
    trial_balance_credits: number;
    ending_cash: number;
    net_income: number;
  };
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function money(n: number): string {
  return `$${n.toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

function moneyShort(n: number): string {
  if (Math.abs(n) >= 1_000_000) return `$${(n / 1e6).toFixed(2)}M`;
  if (Math.abs(n) >= 1_000) return `$${(n / 1e3).toFixed(1)}K`;
  return `$${n.toFixed(0)}`;
}

// ── Page ──────────────────────────────────────────────────────────────────────

export default function HomePage() {
  const [data, setData] = useState<Ledger | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<"journal" | "trial" | "pnl">("journal");

  useEffect(() => {
    fetch("/api/ledger")
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(setData)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"));
  }, []);

  return (
    <>
      <div className="page-header">
        <span className="eyebrow">Investment Operations · Accounting</span>
        <h1 className="page-title">Trade-to-Ledger</h1>
        <p className="page-sub">
          Posts a trade blotter to a double-entry general ledger — journal
          entries, trial balance, and income statement, books always balanced.
        </p>
      </div>

      {error && <div className="error-strip">Could not reach ledger API — {error}</div>}

      {!data && !error && (
        <div className="loading-row">
          <span className="spinner" /> Posting journal…
        </div>
      )}

      {data && (
        <>
          <div className={`balance-banner${data.summary.balanced ? "" : " off"}`}>
            {data.summary.balanced ? "✓" : "✗"} Books balanced —
            total debits {money(data.summary.total_debits)} = total credits{" "}
            {money(data.summary.total_credits)}
          </div>

          <div className="metrics">
            <div className="metric">
              <div className="metric-label">Trades Posted</div>
              <div className="metric-value">{data.summary.transaction_count}</div>
              <div className="metric-sub">
                {data.summary.journal_entries} journal entries
              </div>
            </div>
            <div className="metric">
              <div className="metric-label">Ending Cash</div>
              <div className="metric-value accent">
                {moneyShort(data.summary.ending_cash)}
              </div>
              <div className="metric-sub">
                from {moneyShort(data.opening_cash)} opening
              </div>
            </div>
            <div className="metric">
              <div className="metric-label">Net Income</div>
              <div
                className={`metric-value ${
                  data.summary.net_income >= 0 ? "green" : "red"
                }`}
              >
                {moneyShort(data.summary.net_income)}
              </div>
              <div className="metric-sub">period to date</div>
            </div>
            <div className="metric">
              <div className="metric-label">Realized Gain</div>
              <div
                className={`metric-value ${
                  data.pnl.realized_gain >= 0 ? "green" : "red"
                }`}
              >
                {moneyShort(data.pnl.realized_gain)}
              </div>
              <div className="metric-sub">on disposals</div>
            </div>
          </div>

          <div className="tabs">
            <button
              className={`tab-btn${tab === "journal" ? " active" : ""}`}
              onClick={() => setTab("journal")}
            >
              Journal
            </button>
            <button
              className={`tab-btn${tab === "trial" ? " active" : ""}`}
              onClick={() => setTab("trial")}
            >
              Trial Balance
            </button>
            <button
              className={`tab-btn${tab === "pnl" ? " active" : ""}`}
              onClick={() => setTab("pnl")}
            >
              Income Statement
            </button>
          </div>

          {tab === "journal" && (
            <div className="panel">
              <div className="panel-title">General Journal</div>
              {data.journal.map((je) => (
                <div className="je" key={je.entry_id}>
                  <div className="je-head">
                    <span className="je-id">{je.entry_id}</span>
                    <span className="je-narrative">{je.narrative}</span>
                    <span className="je-date">
                      {je.txn_id} · {je.date}
                    </span>
                  </div>
                  <table className="je-lines">
                    <tbody>
                      {je.lines.map((ln, i) => (
                        <tr key={i}>
                          <td className="je-acct-code">{ln.account_code}</td>
                          <td className={ln.credit > 0 ? "je-indent" : ""}>
                            {ln.account_name}
                          </td>
                          <td className="num dr">
                            {ln.debit > 0 ? money(ln.debit) : ""}
                          </td>
                          <td className="num cr">
                            {ln.credit > 0 ? money(ln.credit) : ""}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ))}
            </div>
          )}

          {tab === "trial" && (
            <div className="panel">
              <div className="panel-title">
                Trial Balance — as of {data.as_of}
              </div>
              <table>
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Account</th>
                    <th>Type</th>
                    <th className="num">Debit</th>
                    <th className="num">Credit</th>
                  </tr>
                </thead>
                <tbody>
                  {data.trial_balance.map((r) => (
                    <tr key={r.account_code}>
                      <td className="muted">{r.account_code}</td>
                      <td>{r.account_name}</td>
                      <td className="muted">{r.account_type}</td>
                      <td className="num dr">
                        {r.debit > 0 ? money(r.debit) : "—"}
                      </td>
                      <td className="num cr">
                        {r.credit > 0 ? money(r.credit) : "—"}
                      </td>
                    </tr>
                  ))}
                  <tr className="tb-total">
                    <td colSpan={3}>Total</td>
                    <td className="num">
                      {money(data.summary.trial_balance_debits)}
                    </td>
                    <td className="num">
                      {money(data.summary.trial_balance_credits)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          )}

          {tab === "pnl" && (
            <div className="panel">
              <div className="panel-title">
                Income Statement — period to {data.as_of}
              </div>
              <div className="pnl-section">Revenue</div>
              <div className="pnl-row">
                <span className="muted">Realized gain / loss</span>
                <span className={data.pnl.realized_gain >= 0 ? "pos" : "neg"}>
                  {money(data.pnl.realized_gain)}
                </span>
              </div>
              <div className="pnl-row">
                <span className="muted">Dividend income</span>
                <span>{money(data.pnl.dividend_income)}</span>
              </div>
              <div className="pnl-row">
                <span className="muted">Interest income</span>
                <span>{money(data.pnl.interest_income)}</span>
              </div>
              <div className="pnl-row">
                <span>Total revenue</span>
                <span>{money(data.pnl.total_revenue)}</span>
              </div>

              <div className="pnl-section">Expenses</div>
              <div className="pnl-row">
                <span className="muted">Commission expense</span>
                <span className="neg">({money(data.pnl.commission_expense)})</span>
              </div>
              <div className="pnl-row">
                <span className="muted">Management fee expense</span>
                <span className="neg">({money(data.pnl.fee_expense)})</span>
              </div>
              <div className="pnl-row">
                <span>Total expenses</span>
                <span className="neg">({money(data.pnl.total_expense)})</span>
              </div>

              <div className="pnl-total">
                <span>Net Income</span>
                <span className={data.pnl.net_income >= 0 ? "pos" : "neg"}>
                  {money(data.pnl.net_income)}
                </span>
              </div>
            </div>
          )}

          <div className="footer">
            <span>Trade-to-Ledger · double-entry as of {data.as_of}</span>
            <span>FastAPI · Next.js · djkimlab.com</span>
          </div>
        </>
      )}
    </>
  );
}
