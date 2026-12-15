# US Dollar Liquidity Monitor

> Last Updated: `2026-12-15 16:30 UTC` | Data Source: FRED (Federal Reserve Economic Data)
> Documentation: **[Metrics & Methodology Guide](./METRICS_GUIDE.md)** | Micro Depth Check: [CME Liquidity Tool](https://www.cmegroup.com/liquiditytool)

## 1. Core Alert Dashboard

| Metric | Latest Value | Status | Signal Interpretation |
| :--- | :---: | :---: | :--- |
| **SOFR - IORB Spread** | `-1.0 bps` | 🟢 Normal | Turning positive signals cash scarcity / dealer balance sheet congestion |
| **SOFR - TGCR Spread** | `2.0 bps` | 🟢 Normal | >5 bps indicates funding tiering for non-bank institutions |
| **EFFR - IORB Spread** | `-1.0 bps` | 🟡 Watch | Approaching 0 bps signals bank reserve scarcity |
| **SOFR Tail Spread (99th-1st)** | `13.0 bps` | 🟢 Normal | Captures tail funding stress in the repo market |
| **Bank Reserve Balances** | `$2.99 T` | 🔴 Alert | Below $3.0T enters the reserve scarcity watch zone |
| **Fed Net Liquidity** | `$5875.3 B` | 📊 Level | Total Assets - TGA - ON RRP |
| **Standing Repo Facility (SRF)** | `$0.00 B` | 🟢 Normal | Normally $0; elevated usage indicates acute funding stress |
| **Central Bank Swaps (SWPT)** | `$0.12 B` | 🟢 Normal | Sudden spikes signal an offshore USD funding squeeze |
| **US High Yield OAS** | `3.80%` | 🟢 Normal | >5.0% reflects broad credit contraction & risk aversion |
| **S&P 500 VIX (Depth Proxy)** | `24.61` | 🟡 Watch | Strongly negatively correlated with ES futures book depth |

## 2. 12-Month Liquidity Trends

![Liquidity Chart](./liquidity_chart.png)

## 3. Raw FRED Data Breakdown

| FRED Series ID | Indicator Name | Latest Value | Observation Date |
| :--- | :--- | :---: | :---: |
| `EFFR` | Effective Federal Funds Rate (EFFR) | `4.14` | 2026-12-14 |
| `SOFR` | Secured Overnight Financing Rate (SOFR) | `4.14` | 2026-12-14 |
| `TGCRRATE` | Tri-Party General Collateral Rate (TGCR) | `4.12` | 2026-12-14 |
| `IORB` | Interest on Reserve Balances (IORB) | `4.15` | 2026-12-15 |
| `SOFR99` | SOFR 99th Percentile Rate | `4.22` | 2026-12-14 |
| `SOFR1` | SOFR 1st Percentile Rate | `4.09` | 2026-12-14 |
| `WALCL` | Fed Total Assets ($ Millions) | `6,743,107.00` | 2026-12-09 |
| `WTREGEN` | Treasury General Account / TGA ($ Millions) | `867,519.00` | 2026-12-09 |
| `RRPONTSYD` | Overnight Reverse Repo / ON RRP ($ Billions) | `0.33` | 2026-12-14 |
| `WRESBAL` | Bank Reserve Balances ($ Millions) | `2,992,295.00` | 2026-12-09 |
| `RPONTSYD` | Standing Repo Facility / SRF ($ Billions) | `0.00` | 2026-12-14 |
| `SWPT` | Central Bank Liquidity Swaps ($ Millions) | `121.00` | 2026-12-09 |
| `CPFF` | 3M Commercial Paper - Fed Funds Spread (%) | `0.24` | 2026-12-11 |
| `BAMLH0A0HYM2` | US High Yield OAS (%) | `3.80` | 2026-12-11 |
| `DTWEXBGS` | Nominal Broad US Dollar Index | `125.16` | 2026-12-11 |
| `VIXCLS` | CBOE Volatility Index (VIX) | `24.61` | 2026-12-14 |
