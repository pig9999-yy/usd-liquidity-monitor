# US Dollar Liquidity Monitor

> Last Updated: `2026-12-31 03:19 UTC` | Data Source: FRED & FINRA
> Documentation: **[Metrics & Methodology Guide](./METRICS_GUIDE.md)** | Micro Depth Check: [CME Liquidity Tool](https://www.cmegroup.com/liquiditytool)

## 1. Core Alert Dashboard

| Metric | Latest Value | Status | Signal Interpretation |
| :--- | :---: | :---: | :--- |
| **SOFR - IORB Spread** | `6.0 bps` | 🔴 Alert | Turning positive signals cash scarcity / dealer balance sheet congestion |
| **SOFR - TGCR Spread** | `2.0 bps` | 🟢 Normal | >5 bps indicates funding tiering for non-bank institutions |
| **EFFR - IORB Spread** | `-1.0 bps` | 🟡 Watch | Approaching 0 bps signals bank reserve scarcity |
| **SOFR Tail Spread (99th-1st)** | `14.0 bps` | 🟢 Normal | Captures tail funding stress in the repo market |
| **Bank Reserve Balances** | `$2.95 T` | 🔴 Alert | Below $3.0T enters the reserve scarcity watch zone |
| **Fed Net Liquidity** | `$5857.1 B` | 📊 Level | Total Assets - TGA - ON RRP |
| **Standing Repo Facility (SRF)** | `$0.00 B` | 🟢 Normal | Normally $0; elevated usage indicates acute funding stress |
| **Central Bank Swaps (SWPT)** | `$0.35 B` | 🟢 Normal | Sudden spikes signal an offshore USD funding squeeze |
| **US High Yield OAS** | `3.51%` | 🟢 Normal | >5.0% reflects broad credit contraction & risk aversion |
| **S&P 500 VIX (Depth Proxy)** | `15.55` | 🟢 Normal | Strongly negatively correlated with ES futures book depth |

## 2. Broad Liquidity & Leverage (BofA-Style)

> M2 Obs: `2026-11-01` | FINRA Source: `cache` (Latest: `2026-11`)

| Metric | Latest Value | Momentum / Drawdown | Status | Obs Month |
| :--- | :---: | :---: | :---: | :---: |
| **US M2 Money Supply (`M2SL`)** | `$23.62 T` | YoY `+6.16%` / 6M Ann. `+5.67%` | 🟢 Expanding | 2026-11 |
| **FINRA Margin Debt** | `$1,360.7 B` | YoY `+12.06%` (vs 12M Pk: `-41.6 pp`) | 🟡 Decelerating | 2026-11 |
| **Margin Debt / US M2 Ratio** | `5.76%` | `(FINRA $M / 1000) / M2SL $B × 100` | 📊 Leverage | 2026-11 |

*Unit alignment note: FINRA reports debit balances in **USD Millions** (`$M`), while FRED `M2SL` is reported in **USD Billions** (`$B`). We divide FINRA debit balances by `1,000` to convert to `$B` before dividing by `M2SL`.*

![M2 Margin Chart](./m2_margin_chart.png)

## 3. 12-Month Liquidity Trends

![Liquidity Chart](./liquidity_chart.png)

## 4. Raw FRED Data Breakdown

| FRED Series ID | Indicator Name | Latest Value | Observation Date |
| :--- | :--- | :---: | :---: |
| `EFFR` | Effective Federal Funds Rate (EFFR) | `4.14` | 2026-12-29 |
| `SOFR` | Secured Overnight Financing Rate (SOFR) | `4.21` | 2026-12-29 |
| `TGCRRATE` | Tri-Party General Collateral Rate (TGCR) | `4.19` | 2026-12-29 |
| `IORB` | Interest on Reserve Balances (IORB) | `4.15` | 2026-12-31 |
| `SOFR99` | SOFR 99th Percentile Rate | `4.30` | 2026-12-29 |
| `SOFR1` | SOFR 1st Percentile Rate | `4.16` | 2026-12-29 |
| `WALCL` | Fed Total Assets ($ Millions) | `6,758,063.00` | 2026-12-23 |
| `WTREGEN` | Treasury General Account / TGA ($ Millions) | `900,374.00` | 2026-12-23 |
| `RRPONTSYD` | Overnight Reverse Repo / ON RRP ($ Billions) | `0.60` | 2026-12-30 |
| `WRESBAL` | Bank Reserve Balances ($ Millions) | `2,950,373.00` | 2026-12-23 |
| `RPONTSYD` | Standing Repo Facility / SRF ($ Billions) | `0.00` | 2026-12-30 |
| `SWPT` | Central Bank Liquidity Swaps ($ Millions) | `349.00` | 2026-12-23 |
| `CPFF` | 3M Commercial Paper - Fed Funds Spread (%) | `0.15` | 2026-12-23 |
| `BAMLH0A0HYM2` | US High Yield OAS (%) | `3.51` | 2026-12-29 |
| `DTWEXBGS` | Nominal Broad US Dollar Index | `125.37` | 2026-12-24 |
| `VIXCLS` | CBOE Volatility Index (VIX) | `15.55` | 2026-12-29 |
