# US Dollar Liquidity Monitor

> Last Updated: `2026-12-26 02:43 UTC` | Data Source: FRED & FINRA
> Documentation: **[Metrics & Methodology Guide](./METRICS_GUIDE.md)** | Micro Depth Check: [CME Liquidity Tool](https://www.cmegroup.com/liquiditytool)

## 1. Core Alert Dashboard

| Metric | Latest Value | Status | Signal Interpretation |
| :--- | :---: | :---: | :--- |
| **SOFR - IORB Spread** | `4.0 bps` | 🟡 Watch | Turning positive signals cash scarcity / dealer balance sheet congestion |
| **SOFR - TGCR Spread** | `2.0 bps` | 🟢 Normal | >5 bps indicates funding tiering for non-bank institutions |
| **EFFR - IORB Spread** | `-1.0 bps` | 🟡 Watch | Approaching 0 bps signals bank reserve scarcity |
| **SOFR Tail Spread (99th-1st)** | `15.0 bps` | 🟢 Normal | Captures tail funding stress in the repo market |
| **Bank Reserve Balances** | `$3.00 T` | 🔴 Alert | Below $3.0T enters the reserve scarcity watch zone |
| **Fed Net Liquidity** | `$5899.2 B` | 📊 Level | Total Assets - TGA - ON RRP |
| **Standing Repo Facility (SRF)** | `$0.00 B` | 🟢 Normal | Normally $0; elevated usage indicates acute funding stress |
| **Central Bank Swaps (SWPT)** | `$0.11 B` | 🟢 Normal | Sudden spikes signal an offshore USD funding squeeze |
| **US High Yield OAS** | `3.55%` | 🟢 Normal | >5.0% reflects broad credit contraction & risk aversion |
| **S&P 500 VIX (Depth Proxy)** | `15.68` | 🟢 Normal | Strongly negatively correlated with ES futures book depth |

## 2. Broad Liquidity & Leverage (BofA-Style)

> M2 Obs: `2026-11-01` | FINRA Source: `cache` (Latest: `2026-11`)

| Metric | Latest Value | Momentum / Drawdown | Status | Obs Month |
| :--- | :---: | :---: | :---: | :---: |
| **US M2 Money Supply (`M2SL`)** | `$23.62 T` | YoY `+6.16%` / 6M Ann. `+5.67%` | 🟢 Expanding | 2026-11 |
| **FINRA Margin Debt** | `$1,360.7 B` | YoY `+12.06%` (vs 12M Pk: `-41.6 pp`) | 🟡 Decelerating | 2026-11 |
| **Margin Debt / US M2 Ratio** | `5.76%` | `(FINRA $M / 1000) / M2SL $B × 100` | 📊 Leverage | 2026-11 |

*Unit alignment note: FINRA reports debit balances in **USD Millions** (`$M`), while FRED `M2SL` is reported in **USD Billions** (`$B`). We divide FINRA debit balances by `1,000` to convert to `$B` before dividing by `M2SL`.*

[./m2_margin_chart.png]

## 3. 12-Month Liquidity Trends

[./liquidity_chart.png]

## 4. Raw FRED Data Breakdown

| FRED Series ID | Indicator Name | Latest Value | Observation Date |
| :--- | :--- | :---: | :---: |
| `EFFR` | Effective Federal Funds Rate (EFFR) | `4.14` | 2026-12-23 |
| `SOFR` | Secured Overnight Financing Rate (SOFR) | `4.19` | 2026-12-23 |
| `TGCRRATE` | Tri-Party General Collateral Rate (TGCR) | `4.17` | 2026-12-23 |
| `IORB` | Interest on Reserve Balances (IORB) | `4.15` | 2026-12-28 |
| `SOFR99` | SOFR 99th Percentile Rate | `4.27` | 2026-12-23 |
| `SOFR1` | SOFR 1st Percentile Rate | `4.12` | 2026-12-23 |
| `WALCL` | Fed Total Assets ($ Millions) | `6,749,679.00` | 2026-12-16 |
| `WTREGEN` | Treasury General Account / TGA ($ Millions) | `849,676.00` | 2026-12-16 |
| `RRPONTSYD` | Overnight Reverse Repo / ON RRP ($ Billions) | `0.85` | 2026-12-24 |
| `WRESBAL` | Bank Reserve Balances ($ Millions) | `2,995,713.00` | 2026-12-16 |
| `RPONTSYD` | Standing Repo Facility / SRF ($ Billions) | `0.00` | 2026-12-24 |
| `SWPT` | Central Bank Liquidity Swaps ($ Millions) | `114.00` | 2026-12-16 |
| `CPFF` | 3M Commercial Paper - Fed Funds Spread (%) | `0.25` | 2026-12-22 |
| `BAMLH0A0HYM2` | US High Yield OAS (%) | `3.55` | 2026-12-23 |
| `DTWEXBGS` | Nominal Broad US Dollar Index | `125.88` | 2026-12-18 |
| `VIXCLS` | CBOE Volatility Index (VIX) | `15.68` | 2026-12-23 |
