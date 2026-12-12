import datetime
import io
import pandas as pd
import requests
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# 1. Define FRED series to fetch
FRED_SERIES = {
    "EFFR": "Effective Federal Funds Rate (EFFR)",
    "SOFR": "Secured Overnight Financing Rate (SOFR)",
    "TGCRRATE": "Tri-Party General Collateral Rate (TGCR)",
    "IORB": "Interest on Reserve Balances (IORB)",
    "SOFR99": "SOFR 99th Percentile Rate",
    "SOFR1": "SOFR 1st Percentile Rate",
    "WALCL": "Fed Total Assets ($ Millions)",
    "WTREGEN": "Treasury General Account / TGA ($ Millions)",
    "RRPONTSYD": "Overnight Reverse Repo / ON RRP ($ Billions)",
    "WRESBAL": "Bank Reserve Balances ($ Millions)",
    "RPONTSYD": "Standing Repo Facility / SRF ($ Billions)",
    "SWPT": "Central Bank Liquidity Swaps ($ Millions)",
    "CPFF": "3M Commercial Paper - Fed Funds Spread (%)",
    "BAMLH0A0HYM2": "US High Yield OAS (%)",
    "DTWEXBGS": "Nominal Broad US Dollar Index",
    "VIXCLS": "CBOE Volatility Index (VIX)",
}


def fetch_fred_series(series_id: str, start_date: str) -> pd.Series:
    """Fetch public CSV data directly from FRED without an API key."""
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start_date}"
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    df = pd.read_csv(io.StringIO(resp.text))
    date_col, val_col = df.columns[0], df.columns[1]
    df[date_col] = pd.to_datetime(df[date_col])
    df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
    return df.set_index(date_col)[val_col].dropna()


def get_status_light(val: float, warn_th: float, danger_th: float, reverse: bool = False) -> str:
    """Generate Red/Yellow/Green status indicator. reverse=True means lower is worse."""
    if pd.isna(val):
        return "⚪ N/A"
    if not reverse:
        if val >= danger_th:
            return "🔴 Alert"
        elif val >= warn_th:
            return "🟡 Watch"
        return "🟢 Normal"
    else:
        if val <= danger_th:
            return "🔴 Alert"
        elif val <= warn_th:
            return "🟡 Watch"
        return "🟢 Normal"


def generate_charts(df: pd.DataFrame, output_path: str = "liquidity_chart.png"):
    """Generate 2x2 core liquidity trend charts."""
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(2, 2, figsize=(14, 9), dpi=150)
    fig.suptitle("US Dollar Liquidity Monitor (Last 12 Months)", fontsize=15, fontweight="bold")

    # Chart 1: Onshore Funding Spreads (bps)
    ax = axes[0, 0]
    ax.plot(df.index, df["SOFR_IORB"], label="SOFR - IORB (bps)", color="#d62728", linewidth=1.5)
    ax.plot(df.index, df["SOFR_TGCR"], label="SOFR - TGCR (bps)", color="#1f77b4", linewidth=1.5)
    ax.axhline(0, color="black", linestyle="--", linewidth=0.8)
    ax.set_title("Onshore Funding Spreads (bps)")
    ax.legend(loc="upper left", fontsize=9)

    # Chart 2: Fed Net Liquidity & Bank Reserves ($ Trillions)
    ax = axes[0, 1]
    ax.plot(df.index, df["NET_LIQ"] / 1000, label="Fed Net Liquidity ($T)", color="#2ca02c", linewidth=1.8)
    ax.plot(df.index, df["WRESBAL"] / 1e6, label="Bank Reserves ($T)", color="#ff7f0e", linewidth=1.5)
    ax.axhline(3.0, color="red", linestyle="--", linewidth=0.8, label="Reserves $3.0T Watchline")
    ax.set_title("Liquidity Water Level ($ Trillions)")
    ax.legend(loc="lower left", fontsize=9)

    # Chart 3: Credit Risk (HY OAS) & Market Depth Proxy (VIX)
    ax = axes[1, 0]
    ax.plot(df.index, df["BAMLH0A0HYM2"], label="HY OAS (%)", color="#9467bd", linewidth=1.5)
    ax.set_ylabel("HY OAS (%)", color="#9467bd")
    ax2 = ax.twinx()
    ax2.plot(df.index, df["VIXCLS"], label="VIX", color="#7f7f7f", alpha=0.6, linewidth=1.2)
    ax2.set_ylabel("VIX", color="#7f7f7f")
    ax.set_title("Credit Risk (HY OAS) & Market Depth Proxy (VIX)")
    ax.legend(loc="upper left", fontsize=9)

    # Chart 4: Emergency Facilities (SRF & Offshore Swaps)
    ax = axes[1, 1]
    ax.fill_between(df.index, df["RPONTSYD"], label="SRF Usage ($B)", color="#e377c2", alpha=0.5)
    ax.plot(df.index, df["SWPT"] / 1000, label="Central Bank Swaps ($B)", color="#17becf", linewidth=1.8)
    ax.set_title("Emergency Facilities: SRF & Offshore Swaps ($B)")
    ax.legend(loc="upper left", fontsize=9)

    for row in axes:
        for a in row:
            a.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
            a.tick_params(axis="x", rotation=25)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_path)
    plt.close()


def main():
    start_date = (datetime.date.today() - datetime.timedelta(days=365)).strftime("%Y-%m-%d")
    raw_data = {}
    latest_dates = {}

    for sid in FRED_SERIES:
        try:
            s = fetch_fred_series(sid, start_date)
            raw_data[sid] = s
            latest_dates[sid] = s.index[-1].strftime("%Y-%m-%d") if not s.empty else "N/A"
        except Exception as e:
            print(f"[Error] Failed to fetch {sid}: {e}")
            raw_data[sid] = pd.Series(dtype=float)
            latest_dates[sid] = "Error"

    # Merge and forward-fill to align daily and weekly series
    df = pd.DataFrame(raw_data).sort_index().ffill()

    # Calculate core derived metrics
    df["SOFR_IORB"] = (df["SOFR"] - df["IORB"]) * 100       # bps
    df["SOFR_TGCR"] = (df["SOFR"] - df["TGCRRATE"]) * 100   # bps
    df["EFFR_IORB"] = (df["EFFR"] - df["IORB"]) * 100       # bps
    df["SOFR_TAIL"] = (df["SOFR99"] - df["SOFR1"]) * 100    # bps
    df["NET_LIQ"] = (df["WALCL"] - df["WTREGEN"]) / 1000.0 - df["RRPONTSYD"]  # $ Billions

    generate_charts(df)

    latest = df.iloc[-1]
    reserves_t = latest["WRESBAL"] / 1e6  # $ Trillions
    swpt_b = latest["SWPT"] / 1000.0      # $ Billions
    update_time = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    signals = [
        ("SOFR - IORB Spread", f"{latest['SOFR_IORB']:.1f} bps", get_status_light(latest["SOFR_IORB"], 0, 5), "Turning positive signals cash scarcity / dealer balance sheet congestion"),
        ("SOFR - TGCR Spread", f"{latest['SOFR_TGCR']:.1f} bps", get_status_light(latest["SOFR_TGCR"], 5, 10), ">5 bps indicates funding tiering for non-bank institutions"),
        ("EFFR - IORB Spread", f"{latest['EFFR_IORB']:.1f} bps", get_status_light(latest["EFFR_IORB"], -5, 0), "Approaching 0 bps signals bank reserve scarcity"),
        ("SOFR Tail Spread (99th-1st)", f"{latest['SOFR_TAIL']:.1f} bps", get_status_light(latest["SOFR_TAIL"], 15, 25), "Captures tail funding stress in the repo market"),
        ("Bank Reserve Balances", f"${reserves_t:.2f} T", get_status_light(reserves_t, 3.2, 3.0, reverse=True), "Below $3.0T enters the reserve scarcity watch zone"),
        ("Fed Net Liquidity", f"${latest['NET_LIQ']:.1f} B", "📊 Level", "Total Assets - TGA - ON RRP"),
        ("Standing Repo Facility (SRF)", f"${latest['RPONTSYD']:.2f} B", get_status_light(latest["RPONTSYD"], 5, 20), "Normally $0; elevated usage indicates acute funding stress"),
        ("Central Bank Swaps (SWPT)", f"${swpt_b:.2f} B", get_status_light(swpt_b, 1, 10), "Sudden spikes signal an offshore USD funding squeeze"),
        ("US High Yield OAS", f"{latest['BAMLH0A0HYM2']:.2f}%", get_status_light(latest["BAMLH0A0HYM2"], 4.0, 5.0), ">5.0% reflects broad credit contraction & risk aversion"),
        ("S&P 500 VIX (Depth Proxy)", f"{latest['VIXCLS']:.2f}", get_status_light(latest["VIXCLS"], 20, 30), "Strongly negatively correlated with ES futures book depth"),
    ]

    lines = [
        "# US Dollar Liquidity Monitor",
        "",
        f"> Last Updated: `{update_time}` | Data Source: FRED (Federal Reserve Economic Data)",
        "> Documentation: **[Metrics & Methodology Guide](./METRICS_GUIDE.md)** | Micro Depth Check: [CME Liquidity Tool](https://www.cmegroup.com/liquiditytool)",
        "",
        "## 1. Core Alert Dashboard",
        "",
        "| Metric | Latest Value | Status | Signal Interpretation |",
        "| :--- | :---: | :---: | :--- |",
    ]
    for name, val, status, note in signals:
        lines.append(f"| **{name}** | `{val}` | {status} | {note} |")

    lines.extend([
        "",
        "## 2. 12-Month Liquidity Trends",
        "",
        "![Liquidity Chart](./liquidity_chart.png)",
        "",
        "## 3. Raw FRED Data Breakdown",
        "",
        "| FRED Series ID | Indicator Name | Latest Value | Observation Date |",
        "| :--- | :--- | :---: | :---: |",
    ])
    for sid, desc in FRED_SERIES.items():
        val = raw_data[sid].iloc[-1] if not raw_data[sid].empty else float("nan")
        val_str = f"{val:,.2f}" if pd.notna(val) else "N/A"
        lines.append(f"| `{sid}` | {desc} | `{val_str}` | {latest_dates[sid]} |")

    with open("README.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("Successfully updated liquidity_chart.png and README.md (English version)")


if __name__ == "__main__":
    main()