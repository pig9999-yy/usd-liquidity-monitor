from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime
import io
import os
import re
import time
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    )
}

FINRA_MARGIN_XLSX_URL = "https://www.finra.org/sites/default/files/2021-03/margin-statistics.xlsx"
FINRA_MARGIN_PAGE_URL = "https://www.finra.org/rules-guidance/key-topics/margin-accounts/margin-statistics"
FINRA_CACHE_PATH = os.path.join("data", "finra_margin_cache.csv")
FRED_CACHE_DIR = os.path.join("data", "fred_cache")
FRED_TIMEOUT = 10
FRED_RETRIES = 2

# 1. Define existing 16 FRED series to fetch (unchanged)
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


def _save_fred_cache(series_id: str, s: pd.Series, cache_dir: str = FRED_CACHE_DIR) -> None:
    """Persist a successfully fetched FRED series to local CSV cache."""
    if s is None or s.empty:
        return
    try:
        os.makedirs(cache_dir, exist_ok=True)
        cache_path = os.path.join(cache_dir, f"{series_id}.csv")
        out = pd.DataFrame({"date": s.index, "value": s.values})
        out.to_csv(cache_path, index=False)
    except Exception as exc:
        print(f"[WARN] Failed to save FRED cache for {series_id}: {exc}")


def _load_fred_cache(series_id: str, cache_dir: str = FRED_CACHE_DIR) -> pd.Series:
    """Load a cached FRED series from local CSV if live fetch fails."""
    cache_path = os.path.join(cache_dir, f"{series_id}.csv")
    if not os.path.exists(cache_path):
        return pd.Series(dtype=float)
    try:
        df = pd.read_csv(cache_path)
        if df.empty or len(df.columns) < 2:
            return pd.Series(dtype=float)
        date_col, val_col = df.columns[0], df.columns[1]
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
        df = df.dropna(subset=[date_col, val_col]).sort_values(date_col)
        s = df.set_index(date_col)[val_col]
        if not s.empty:
            print(f"[WARN] Using cached FRED data for {series_id} ({len(s)} rows).")
        return s
    except Exception as exc:
        print(f"[WARN] Failed to load FRED cache for {series_id}: {exc}")
        return pd.Series(dtype=float)


def fetch_fred_series(
    series_id: str,
    start_date: str,
    retries: int = FRED_RETRIES,
    timeout: int = FRED_TIMEOUT,
    cache_dir: str = FRED_CACHE_DIR,
) -> pd.Series:
    """Fetch FRED series: JSON API first (FRED_API_KEY), CSV fallback, then local cache."""
    api_key = os.environ.get("FRED_API_KEY", "").strip()
    last_exc = None

    # 1. Primary: Official FRED JSON API when FRED_API_KEY is configured
    if api_key:
        api_url = "https://api.stlouisfed.org/fred/series/observations"
        params = {
            "series_id": series_id,
            "api_key": api_key,
            "file_type": "json",
            "observation_start": start_date,
        }
        for attempt in range(1, retries + 1):
            try:
                resp = requests.get(api_url, params=params, headers=HEADERS, timeout=timeout)
                resp.raise_for_status()
                obs = resp.json().get("observations", [])
                rows = [
                    (o.get("date"), o.get("value"))
                    for o in obs
                    if o.get("value") not in (None, "", ".")
                ]
                if not rows:
                    raise ValueError(f"Empty JSON observations returned for {series_id}")
                df = pd.DataFrame(rows, columns=["date", "value"])
                df["date"] = pd.to_datetime(df["date"], errors="coerce")
                df["value"] = pd.to_numeric(df["value"], errors="coerce")
                df = df.dropna(subset=["date", "value"]).sort_values("date")
                s = df.set_index("date")["value"]
                _save_fred_cache(series_id, s, cache_dir=cache_dir)
                return s
            except Exception as exc:
                last_exc = exc
                print(f"[WARN] FRED API {series_id} attempt {attempt}/{retries} failed: {exc}")
                if attempt < retries:
                    time.sleep(attempt)

    # 2. Secondary fallback: Public FRED CSV endpoint
    csv_url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start_date}"
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(csv_url, headers=HEADERS, timeout=timeout)
            resp.raise_for_status()
            df = pd.read_csv(io.StringIO(resp.text))
            if df.empty or len(df.columns) < 2:
                raise ValueError(f"Empty or malformed CSV returned for {series_id}")
            date_col, val_col = df.columns[0], df.columns[1]
            df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
            df[val_col] = pd.to_numeric(df[val_col], errors="coerce")
            df = df.dropna(subset=[date_col, val_col]).sort_values(date_col)
            s = df.set_index(date_col)[val_col]
            _save_fred_cache(series_id, s, cache_dir=cache_dir)
            return s
        except Exception as exc:
            last_exc = exc
            print(f"[WARN] FRED CSV {series_id} attempt {attempt}/{retries} failed: {exc}")
            if attempt < retries:
                time.sleep(attempt)

    # 3. Tertiary fallback: Local CSV cache (prevents aborting the whole workflow)
    cached = _load_fred_cache(series_id, cache_dir=cache_dir)
    if not cached.empty:
        return cached
    raise RuntimeError(f"FRED {series_id} failed (no cache available): {last_exc}")


def parse_finra_margin_excel(content: bytes) -> pd.DataFrame:
    """Parse FINRA margin-statistics.xlsx into normalized monthly DataFrame.

    Returns columns: ['date', 'debit_balances_musd'] (values in $ Millions).
    """
    raw = pd.read_excel(io.BytesIO(content), engine="openpyxl")
    if raw.empty or len(raw.columns) < 2:
        raise ValueError("FINRA Excel file is empty or missing expected columns")

    col_map = {str(c).strip().lower().replace("\n", " "): c for c in raw.columns}
    date_col = next((orig for k, orig in col_map.items() if "year" in k and "month" in k), raw.columns[0])
    debit_col = next(
        (orig for k, orig in col_map.items() if "debit" in k and "margin" in k),
        next((orig for k, orig in col_map.items() if "debit" in k), raw.columns[1]),
    )

    out = pd.DataFrame({
        "date": pd.to_datetime(raw[date_col].astype(str).str.strip(), errors="coerce"),
        "debit_balances_musd": pd.to_numeric(
            raw[debit_col].astype(str).str.replace(",", "", regex=False).str.replace("$", "", regex=False).str.strip(),
            errors="coerce",
        ),
    })
    out = out.dropna(subset=["date", "debit_balances_musd"]).sort_values("date")
    # Normalize monthly date to first of month for clean alignment with FRED M2SL
    out["date"] = out["date"].dt.to_period("M").dt.to_timestamp()
    out = out.drop_duplicates(subset=["date"], keep="last").reset_index(drop=True)
    if out.empty:
        raise ValueError("Parsed FINRA DataFrame has 0 valid rows")
    return out


def _discover_finra_xlsx_url() -> str | None:
    """Fallback: scan official FINRA margin statistics webpage for an .xlsx link."""
    try:
        resp = requests.get(FINRA_MARGIN_PAGE_URL, headers=HEADERS, timeout=25)
        resp.raise_for_status()
        matches = re.findall(r'https?://[^\s"\'<>]+margin[^\s"\'<>]*\.xlsx|/[A-Za-z0-9_./-]+margin[A-Za-z0-9_./-]*\.xlsx', resp.text, flags=re.IGNORECASE)
        if matches:
            link = matches[0]
            return link if link.startswith("http") else f"https://www.finra.org{link}"
    except Exception as exc:
        print(f"[WARN] Could not discover FINRA xlsx URL from webpage: {exc}")
    return None


def fetch_finra_margin_debt(
    cache_path: str = FINRA_CACHE_PATH,
    primary_url: str = FINRA_MARGIN_XLSX_URL,
    retries: int = 2,
) -> tuple[pd.DataFrame, str]:
    """Defensively fetch FINRA Margin Debt ($M) with retries, page-link fallback, and CSV cache.

    Never raises: returns (DataFrame, source_label) where source_label in
    {'live', 'cache', 'unavailable'}.
    """
    urls_to_try = [primary_url]
    for idx in range(2):
        if idx == 1:
            discovered = _discover_finra_xlsx_url()
            if discovered and discovered not in urls_to_try:
                urls_to_try.append(discovered)
            else:
                break
        for url in list(urls_to_try):
            for attempt in range(1, retries + 1):
                try:
                    resp = requests.get(url, headers=HEADERS, timeout=30)
                    resp.raise_for_status()
                    df = parse_finra_margin_excel(resp.content)
                    cache_dir = os.path.dirname(cache_path)
                    if cache_dir:
                        os.makedirs(cache_dir, exist_ok=True)
                    df.to_csv(cache_path, index=False)
                    return df, "live"
                except Exception as exc:
                    print(f"[WARN] FINRA fetch ({url}) attempt {attempt}/{retries} failed: {exc}")
                    if attempt < retries:
                        time.sleep(2 * attempt)

    # Graceful fallback to local CSV cache
    if os.path.exists(cache_path):
        try:
            cached = pd.read_csv(cache_path)
            cached["date"] = pd.to_datetime(cached["date"], errors="coerce")
            cached["debit_balances_musd"] = pd.to_numeric(cached["debit_balances_musd"], errors="coerce")
            cached = cached.dropna(subset=["date", "debit_balances_musd"]).sort_values("date").reset_index(drop=True)
            if not cached.empty:
                print(f"[WARN] Using cached FINRA Margin Debt data ({len(cached)} rows) from {cache_path}.")
                return cached, "cache"
        except Exception as exc:
            print(f"[WARN] Failed to load FINRA cache {cache_path}: {exc}")

    print("[WARN] FINRA Margin Debt unavailable and no cache found; continuing with N/A.")
    return pd.DataFrame(columns=["date", "debit_balances_musd"]), "unavailable"


def classify_m2_trend(yoy_pct: float, ann_6m_pct: float) -> str:
    """Classify US M2 growth slope / rollover status."""
    if pd.isna(yoy_pct) and pd.isna(ann_6m_pct):
        return "⚪ N/A"
    if (pd.notna(yoy_pct) and yoy_pct < 0) or (pd.notna(ann_6m_pct) and ann_6m_pct < 0):
        return "🔴 Contracting"
    if pd.notna(yoy_pct) and pd.notna(ann_6m_pct) and ann_6m_pct < yoy_pct - 1.0:
        return "🟡 Slowing / Rollover"
    return "🟢 Expanding"


def classify_margin_rollover(yoy_pct: float, yoy_dd_12m: float) -> str:
    """Classify FINRA Margin Debt YoY growth & second-derivative rollover."""
    if pd.isna(yoy_pct):
        return "⚪ N/A"
    if yoy_pct < 0:
        return "🔴 Deleveraging (YoY < 0)"
    if yoy_pct >= 15.0 and pd.notna(yoy_dd_12m) and yoy_dd_12m <= -5.0:
        return "🟠 Rollover from Highs"
    if yoy_pct >= 20.0:
        return "🟡 Stretched (YoY >= 20%)"
    if pd.notna(yoy_dd_12m) and yoy_dd_12m <= -5.0:
        return "🟡 Decelerating"
    return "🟢 Normal Expansion"


def compute_broad_liquidity_metrics(
    m2_series: pd.Series,
    finra_df: pd.DataFrame,
) -> pd.DataFrame:
    """Compute monthly US M2 slope, FINRA Margin Debt YoY rollover, and Margin/M2 ratio.

    Unit alignment:
      - FRED M2SL is reported in $ Billions ($B).
      - FINRA debit balances are reported in $ Millions ($M).
      - Converted to $ Billions for ratio:
          margin_debt_b = debit_balances_musd / 1000.0
          margin_to_m2_pct = (margin_debt_b / m2sl_b) * 100.0
    """
    m2_df = pd.DataFrame(columns=["date", "m2sl_b"])
    if m2_series is not None and not m2_series.empty:
        s = pd.to_numeric(m2_series, errors="coerce").dropna()
        idx = pd.to_datetime(s.index, errors="coerce").to_period("M").to_timestamp()
        m2_df = pd.DataFrame({"date": idx, "m2sl_b": s.values})
        m2_df = m2_df.sort_values("date").drop_duplicates(subset=["date"], keep="last").reset_index(drop=True)

    f_df = pd.DataFrame(columns=["date", "debit_balances_musd"])
    if finra_df is not None and not finra_df.empty:
        f_df = finra_df[["date", "debit_balances_musd"]].copy()
        f_df["date"] = pd.to_datetime(f_df["date"], errors="coerce").dt.to_period("M").dt.to_timestamp()
        f_df["debit_balances_musd"] = pd.to_numeric(f_df["debit_balances_musd"], errors="coerce")
        f_df = f_df.dropna(subset=["date", "debit_balances_musd"]).sort_values("date").drop_duplicates(subset=["date"], keep="last")

    if m2_df.empty and f_df.empty:
        return pd.DataFrame()

    merged = pd.merge(m2_df, f_df, on="date", how="outer").sort_values("date").reset_index(drop=True)

    # US M2 metrics ($B and $T)
    merged["m2_t"] = merged["m2sl_b"] / 1000.0
    merged["m2_yoy_pct"] = (merged["m2sl_b"] / merged["m2sl_b"].shift(12) - 1.0) * 100.0
    merged["m2_6m_ann_pct"] = ((merged["m2sl_b"] / merged["m2sl_b"].shift(6)) ** 2 - 1.0) * 100.0

    # FINRA Margin Debt metrics ($B and $T, aligned cleanly with M2SL)
    merged["margin_debt_b"] = merged["debit_balances_musd"] / 1000.0
    merged["margin_debt_t"] = merged["debit_balances_musd"] / 1e6
    merged["margin_yoy_pct"] = (merged["margin_debt_b"] / merged["margin_debt_b"].shift(12) - 1.0) * 100.0
    merged["margin_yoy_peak_12m"] = merged["margin_yoy_pct"].rolling(12, min_periods=1).max()
    merged["margin_yoy_dd_pp"] = merged["margin_yoy_pct"] - merged["margin_yoy_peak_12m"]

    # Ratio: Margin Debt ($B) / US M2 ($B) * 100 (%)
    merged["margin_to_m2_pct"] = np.where(
        merged["margin_debt_b"].notna() & merged["m2sl_b"].notna() & (merged["m2sl_b"] > 0),
        (merged["margin_debt_b"] / merged["m2sl_b"]) * 100.0,
        np.nan,
    )

    return merged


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


def fmt_val(val: float, template: str, fallback: str = "N/A") -> str:
    """Safely format a scalar float, returning fallback on NaN."""
    return fallback if pd.isna(val) else template.format(val)


def generate_charts(df: pd.DataFrame, output_path: str = "liquidity_chart.png"):
    """Generate 2x2 core liquidity trend charts (with guards for missing series)."""
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(2, 2, figsize=(14, 9), dpi=150)
    fig.suptitle("US Dollar Liquidity Monitor (Last 12 Months)", fontsize=15, fontweight="bold")

    # Chart 1: Onshore Funding Spreads (bps)
    ax = axes[0, 0]
    if "SOFR_IORB" in df and df["SOFR_IORB"].notna().any():
        ax.plot(df.index, df["SOFR_IORB"], label="SOFR - IORB (bps)", color="#d62728", linewidth=1.5)
    if "SOFR_TGCR" in df and df["SOFR_TGCR"].notna().any():
        ax.plot(df.index, df["SOFR_TGCR"], label="SOFR - TGCR (bps)", color="#1f77b4", linewidth=1.5)
    ax.axhline(0, color="black", linestyle="--", linewidth=0.8)
    ax.set_title("Onshore Funding Spreads (bps)")
    if ax.get_legend_handles_labels()[0]:
        ax.legend(loc="upper left", fontsize=9)

    # Chart 2: Fed Net Liquidity & Bank Reserves ($ Trillions)
    ax = axes[0, 1]
    if "NET_LIQ" in df and df["NET_LIQ"].notna().any():
        ax.plot(df.index, df["NET_LIQ"] / 1000, label="Fed Net Liquidity ($T)", color="#2ca02c", linewidth=1.8)
    if "WRESBAL" in df and df["WRESBAL"].notna().any():
        ax.plot(df.index, df["WRESBAL"] / 1e6, label="Bank Reserves ($T)", color="#ff7f0e", linewidth=1.5)
    ax.axhline(3.0, color="red", linestyle="--", linewidth=0.8, label="Reserves $3.0T Watchline")
    ax.set_title("Liquidity Water Level ($ Trillions)")
    if ax.get_legend_handles_labels()[0]:
        ax.legend(loc="lower left", fontsize=9)

    # Chart 3: Credit Risk (HY OAS) & Market Depth Proxy (VIX)
    ax = axes[1, 0]
    if "BAMLH0A0HYM2" in df and df["BAMLH0A0HYM2"].notna().any():
        ax.plot(df.index, df["BAMLH0A0HYM2"], label="HY OAS (%)", color="#9467bd", linewidth=1.5)
        ax.legend(loc="upper left", fontsize=9)
    ax.set_ylabel("HY OAS (%)", color="#9467bd")
    ax2 = ax.twinx()
    if "VIXCLS" in df and df["VIXCLS"].notna().any():
        ax2.plot(df.index, df["VIXCLS"], label="VIX", color="#7f7f7f", alpha=0.6, linewidth=1.2)
    ax2.set_ylabel("VIX", color="#7f7f7f")
    ax.set_title("Credit Risk (HY OAS) & Market Depth Proxy (VIX)")

    # Chart 4: Emergency Facilities (SRF & Offshore Swaps)
    ax = axes[1, 1]
    if "RPONTSYD" in df and df["RPONTSYD"].notna().any():
        ax.fill_between(df.index, df["RPONTSYD"].fillna(0), label="SRF Usage ($B)", color="#e377c2", alpha=0.5)
    if "SWPT" in df and df["SWPT"].notna().any():
        ax.plot(df.index, df["SWPT"] / 1000, label="Central Bank Swaps ($B)", color="#17becf", linewidth=1.8)
    ax.set_title("Emergency Facilities: SRF & Offshore Swaps ($B)")
    if ax.get_legend_handles_labels()[0]:
        ax.legend(loc="upper left", fontsize=9)

    for row in axes:
        for a in row:
            a.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
            a.tick_params(axis="x", rotation=25)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_path)
    plt.close()


def generate_m2_margin_chart(bl_df: pd.DataFrame, output_path: str = "m2_margin_chart.png"):
    """Generate companion 3-panel BofA-style Broad Liquidity & Leverage chart."""
    plt.style.use("seaborn-v0_8-whitegrid")
    fig, axes = plt.subplots(3, 1, figsize=(12, 10), dpi=150, sharex=True)
    fig.suptitle("Broad Liquidity Slope & Leverage Second Derivative (M2 & FINRA Margin Debt)", fontsize=14, fontweight="bold")

    plot_df = bl_df.tail(36) if not bl_df.empty else bl_df

    # Panel 1: US M2 Money Supply YoY % & 6M Annualized %
    ax1 = axes[0]
    if not plot_df.empty and plot_df["m2_yoy_pct"].notna().any():
        ax1.plot(plot_df["date"], plot_df["m2_yoy_pct"], color="#1f77b4", lw=1.8, label="M2 YoY %")
    if not plot_df.empty and plot_df["m2_6m_ann_pct"].notna().any():
        ax1.plot(plot_df["date"], plot_df["m2_6m_ann_pct"], color="#17becf", lw=1.5, ls="--", label="M2 6M Ann. %")
    ax1.axhline(0, color="black", lw=0.8, ls="--")
    ax1.set_ylabel("M2 Growth (%)")
    ax1.set_title("US M2 Money Supply (M2SL) Growth Slope")
    if ax1.get_legend_handles_labels()[0]:
        ax1.legend(loc="upper left", fontsize=9)

    # Panel 2: FINRA Margin Debt YoY % (second-derivative rollover focus)
    ax2 = axes[1]
    if not plot_df.empty and plot_df["margin_yoy_pct"].notna().any():
        ax2.plot(plot_df["date"], plot_df["margin_yoy_pct"], color="#d62728", lw=1.8, label="Margin Debt YoY %")
        ax2.fill_between(
            plot_df["date"],
            0,
            plot_df["margin_yoy_pct"],
            where=plot_df["margin_yoy_pct"] < 0,
            color="#d62728",
            alpha=0.15,
            interpolate=True,
        )
        ax2.axhline(20, color="#ff7f0e", lw=1.0, ls=":", label="Stretched (+20% YoY)")
    ax2.axhline(0, color="black", lw=0.8, ls="--")
    ax2.set_ylabel("Margin Debt YoY (%)")
    ax2.set_title("FINRA Margin Debt YoY % (Leverage Second Derivative)")
    if ax2.get_legend_handles_labels()[0]:
        ax2.legend(loc="upper left", fontsize=9)

    # Panel 3: Margin Debt / US M2 Ratio (%)
    ax3 = axes[2]
    if not plot_df.empty and plot_df["margin_to_m2_pct"].notna().any():
        ax3.plot(plot_df["date"], plot_df["margin_to_m2_pct"], color="#9467bd", lw=1.8, label="Margin Debt / US M2 (%)")
        ax3.legend(loc="upper left", fontsize=9)
    ax3.set_ylabel("Ratio (%)")
    ax3.set_title("Leverage Intensity: FINRA Margin Debt ($B) / US M2 ($B)")
    ax3.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax3.tick_params(axis="x", rotation=25)

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(output_path)
    plt.close()


def _latest_row_for(df: pd.DataFrame, col: str):
    if df.empty or col not in df.columns:
        return None
    valid = df.dropna(subset=[col])
    return valid.iloc[-1] if not valid.empty else None


def build_readme(
    df: pd.DataFrame,
    raw_data: dict,
    latest_dates: dict,
    bl_df: pd.DataFrame,
    finra_source: str,
    m2_obs_date: str,
) -> str:
    """Build README.md with existing sections plus Broad Liquidity & Leverage."""
    latest = df.iloc[-1]
    reserves_t = latest["WRESBAL"] / 1e6 if "WRESBAL" in latest and pd.notna(latest["WRESBAL"]) else np.nan
    swpt_b = latest["SWPT"] / 1000.0 if "SWPT" in latest and pd.notna(latest["SWPT"]) else np.nan
    update_time = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    signals = [
        ("SOFR - IORB Spread", fmt_val(latest.get("SOFR_IORB", np.nan), "{:.1f} bps"), get_status_light(latest.get("SOFR_IORB", np.nan), 0, 5), "Turning positive signals cash scarcity / dealer balance sheet congestion"),
        ("SOFR - TGCR Spread", fmt_val(latest.get("SOFR_TGCR", np.nan), "{:.1f} bps"), get_status_light(latest.get("SOFR_TGCR", np.nan), 5, 10), ">5 bps indicates funding tiering for non-bank institutions"),
        ("EFFR - IORB Spread", fmt_val(latest.get("EFFR_IORB", np.nan), "{:.1f} bps"), get_status_light(latest.get("EFFR_IORB", np.nan), -5, 0), "Approaching 0 bps signals bank reserve scarcity"),
        ("SOFR Tail Spread (99th-1st)", fmt_val(latest.get("SOFR_TAIL", np.nan), "{:.1f} bps"), get_status_light(latest.get("SOFR_TAIL", np.nan), 15, 25), "Captures tail funding stress in the repo market"),
        ("Bank Reserve Balances", fmt_val(reserves_t, "${:.2f} T"), get_status_light(reserves_t, 3.2, 3.0, reverse=True), "Below $3.0T enters the reserve scarcity watch zone"),
        ("Fed Net Liquidity", fmt_val(latest.get("NET_LIQ", np.nan), "${:.1f} B"), "📊 Level", "Total Assets - TGA - ON RRP"),
        ("Standing Repo Facility (SRF)", fmt_val(latest.get("RPONTSYD", np.nan), "${:.2f} B"), get_status_light(latest.get("RPONTSYD", np.nan), 5, 20), "Normally $0; elevated usage indicates acute funding stress"),
        ("Central Bank Swaps (SWPT)", fmt_val(swpt_b, "${:.2f} B"), get_status_light(swpt_b, 1, 10), "Sudden spikes signal an offshore USD funding squeeze"),
        ("US High Yield OAS", fmt_val(latest.get("BAMLH0A0HYM2", np.nan), "{:.2f}%"), get_status_light(latest.get("BAMLH0A0HYM2", np.nan), 4.0, 5.0), ">5.0% reflects broad credit contraction & risk aversion"),
        ("S&P 500 VIX (Depth Proxy)", fmt_val(latest.get("VIXCLS", np.nan), "{:.2f}"), get_status_light(latest.get("VIXCLS", np.nan), 20, 30), "Strongly negatively correlated with ES futures book depth"),
    ]

    # Broad Liquidity & Leverage latest values
    m2_row = _latest_row_for(bl_df, "m2sl_b")
    mg_row = _latest_row_for(bl_df, "margin_debt_b")
    ratio_row = _latest_row_for(bl_df, "margin_to_m2_pct")

    m2_t = m2_row["m2_t"] if m2_row is not None else np.nan
    m2_yoy = m2_row["m2_yoy_pct"] if m2_row is not None else np.nan
    m2_6m = m2_row["m2_6m_ann_pct"] if m2_row is not None else np.nan
    m2_dt = m2_row["date"].strftime("%Y-%m") if m2_row is not None else "N/A"
    m2_status = classify_m2_trend(m2_yoy, m2_6m)

    mg_b = mg_row["margin_debt_b"] if mg_row is not None else np.nan
    mg_yoy = mg_row["margin_yoy_pct"] if mg_row is not None else np.nan
    mg_dd = mg_row["margin_yoy_dd_pp"] if mg_row is not None else np.nan
    mg_dt = mg_row["date"].strftime("%Y-%m") if mg_row is not None else "N/A"
    mg_status = classify_margin_rollover(mg_yoy, mg_dd)

    ratio_val = ratio_row["margin_to_m2_pct"] if ratio_row is not None else np.nan
    ratio_dt = ratio_row["date"].strftime("%Y-%m") if ratio_row is not None else "N/A"

    lines = [
        "# US Dollar Liquidity Monitor",
        "",
        f"> Last Updated: `{update_time}` | Data Source: FRED & FINRA",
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
        "## 2. Broad Liquidity & Leverage (BofA-Style)",
        "",
        f"> M2 Obs: `{m2_obs_date}` | FINRA Source: `{finra_source}` (Latest: `{mg_dt}`)",
        "",
        "| Metric | Latest Value | Momentum / Drawdown | Status | Obs Month |",
        "| :--- | :---: | :---: | :---: | :---: |",
        f"| **US M2 Money Supply (`M2SL`)** | `{fmt_val(m2_t, '${:.2f} T')}` | YoY `{fmt_val(m2_yoy, '{:+.2f}%')}` / 6M Ann. `{fmt_val(m2_6m, '{:+.2f}%')}` | {m2_status} | {m2_dt} |",
        f"| **FINRA Margin Debt** | `{fmt_val(mg_b, '${:,.1f} B')}` | YoY `{fmt_val(mg_yoy, '{:+.2f}%')}` (vs 12M Pk: `{fmt_val(mg_dd, '{:+.1f} pp')}`) | {mg_status} | {mg_dt} |",
        f"| **Margin Debt / US M2 Ratio** | `{fmt_val(ratio_val, '{:.2f}%')}` | `(FINRA $M / 1000) / M2SL $B × 100` | 📊 Leverage | {ratio_dt} |",
        "",
        "*Unit alignment note: FINRA reports debit balances in **USD Millions** (`$M`), while FRED `M2SL` is reported in **USD Billions** (`$B`). We divide FINRA debit balances by `1,000` to convert to `$B` before dividing by `M2SL`.*",
        "",
        "!" + "[M2 Margin Chart]" + "(./m2_margin_chart.png)",
        "",
        "## 3. 12-Month Liquidity Trends",
        "",
        "!" + "[Liquidity Chart]" + "(./liquidity_chart.png)",
        "",
        "## 4. Raw FRED Data Breakdown",
        "",
        "| FRED Series ID | Indicator Name | Latest Value | Observation Date |",
        "| :--- | :--- | :---: | :---: |",
    ])
    for sid, desc in FRED_SERIES.items():
        val = raw_data[sid].iloc[-1] if sid in raw_data and not raw_data[sid].empty else float("nan")
        val_str = f"{val:,.2f}" if pd.notna(val) else "N/A"
        lines.append(f"| `{sid}` | {desc} | `{val_str}` | {latest_dates.get(sid, 'N/A')} |")

    return "\n".join(lines) + "\n"


def main():
    today = datetime.date.today()
    start_date = (today - datetime.timedelta(days=365)).strftime("%Y-%m-%d")
    monthly_start = (today - datetime.timedelta(days=1095)).strftime("%Y-%m-%d")
    raw_data = {}
    latest_dates = {}

    def _fetch_one(sid: str):
        return sid, fetch_fred_series(sid, start_date)

    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(_fetch_one, sid): sid for sid in FRED_SERIES}
        for future in as_completed(futures):
            sid = futures[future]
            try:
                _, s = future.result()
                raw_data[sid] = s
                latest_dates[sid] = s.index[-1].strftime("%Y-%m-%d") if not s.empty else "N/A"
            except Exception as e:
                print(f"[Error] Failed to fetch {sid}: {e}")
                raw_data[sid] = pd.Series(dtype=float)
                latest_dates[sid] = "Error"

    # Merge and forward-fill to align daily and weekly series
    df = pd.DataFrame(raw_data).sort_index().ffill()
    if df.empty:
        raise RuntimeError("No FRED series data could be retrieved; aborting README overwrite.")

    # Calculate core derived metrics safely
    for req_col in ["SOFR", "IORB", "TGCRRATE", "EFFR", "SOFR99", "SOFR1", "WALCL", "WTREGEN", "RRPONTSYD"]:
        if req_col not in df.columns:
            df[req_col] = np.nan

    df["SOFR_IORB"] = (df["SOFR"] - df["IORB"]) * 100       # bps
    df["SOFR_TGCR"] = (df["SOFR"] - df["TGCRRATE"]) * 100   # bps
    df["EFFR_IORB"] = (df["EFFR"] - df["IORB"]) * 100       # bps
    df["SOFR_TAIL"] = (df["SOFR99"] - df["SOFR1"]) * 100    # bps
    df["NET_LIQ"] = (df["WALCL"] - df["WTREGEN"]) / 1000.0 - df["RRPONTSYD"]  # $ Billions

    # Fetch Broad Liquidity & Leverage (US M2SL + FINRA Margin Debt)
    try:
        m2_series = fetch_fred_series("M2SL", monthly_start)
        m2_obs_date = m2_series.index[-1].strftime("%Y-%m-%d") if not m2_series.empty else "N/A"
    except Exception as e:
        print(f"[WARN] Failed to fetch M2SL: {e}")
        m2_series = pd.Series(dtype=float)
        m2_obs_date = "N/A"

    finra_df, finra_source = fetch_finra_margin_debt()
    bl_df = compute_broad_liquidity_metrics(m2_series, finra_df)

    generate_charts(df)
    generate_m2_margin_chart(bl_df)

    readme_text = build_readme(df, raw_data, latest_dates, bl_df, finra_source, m2_obs_date)
    with open("README.md", "w", encoding="utf-8") as f:
        f.write(readme_text)

    print("Successfully updated liquidity_chart.png, m2_margin_chart.png, and README.md")


if __name__ == "__main__":
    main()
