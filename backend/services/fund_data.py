# -*- encoding:utf-8 -*-
"""Fetch open-end fund NAV and metadata via AKShare."""
from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

import pandas as pd

from services.cache import get_cache, set_cache

logger = logging.getLogger(__name__)

_FUND_LIST_CACHE_KEY = "fund_list_all"


def _load_akshare():
    import akshare as ak
    return ak


def _normalize_code(code: str) -> str:
    return str(code).strip().zfill(6)[:6]


def get_all_funds() -> pd.DataFrame:
    cached = get_cache(_FUND_LIST_CACHE_KEY, ttl=86400 * 7)
    if cached:
        return pd.DataFrame(cached)

    ak = _load_akshare()
    try:
        df = ak.fund_name_em()
    except Exception as exc:
        logger.warning("fund_name_em failed: %s", exc)
        return pd.DataFrame(columns=["基金代码", "基金简称", "基金类型"])

    if df is None or df.empty:
        return pd.DataFrame(columns=["基金代码", "基金简称", "基金类型"])

    records = df.to_dict(orient="records")
    set_cache(_FUND_LIST_CACHE_KEY, records)
    return df


def search_funds(query: str, limit: int = 20) -> List[Dict[str, Any]]:
    q = query.strip()
    if not q:
        return []

    df = get_all_funds()
    if df.empty:
        return []

    mask = df["基金代码"].astype(str).str.contains(q, na=False) | df["基金简称"].astype(str).str.contains(
        q, na=False, case=False
    )
    matched = df[mask].head(limit)
    results = []
    for _, row in matched.iterrows():
        code = _normalize_code(row["基金代码"])
        results.append(
            {
                "fund_code": code,
                "fund_name": str(row.get("基金简称", "")),
                "fund_type": str(row.get("基金类型", "")),
            }
        )
    return results


def get_fund_meta(fund_code: str) -> Dict[str, Any]:
    code = _normalize_code(fund_code)
    df = get_all_funds()
    if not df.empty:
        hit = df[df["基金代码"].astype(str).str.zfill(6) == code]
        if not hit.empty:
            row = hit.iloc[0]
            return {
                "fund_code": code,
                "fund_name": str(row.get("基金简称", code)),
                "fund_type": str(row.get("基金类型", "")),
            }
    return {"fund_code": code, "fund_name": code, "fund_type": ""}


def fetch_nav_history(fund_code: str) -> pd.DataFrame:
    """Return NAV history with columns: date, nav, daily_return_pct."""
    code = _normalize_code(fund_code)
    cache_key = f"nav:{code}"
    cached = get_cache(cache_key)
    if cached:
        df = pd.DataFrame(cached)
        df["date"] = pd.to_datetime(df["date"])
        return df

    ak = _load_akshare()
    try:
        raw = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
    except Exception as exc:
        logger.error("fetch nav failed for %s: %s", code, exc)
        stale = get_cache(cache_key, ttl=86400 * 30)
        if stale:
            df = pd.DataFrame(stale)
            df["date"] = pd.to_datetime(df["date"])
            return df
        raise

    if raw is None or raw.empty:
        raise ValueError(f"no NAV data for fund {code}")

    df = raw.rename(columns={"净值日期": "date", "单位净值": "nav", "日增长率": "daily_return_pct"})
    df["date"] = pd.to_datetime(df["date"])
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    if "daily_return_pct" in df.columns:
        df["daily_return_pct"] = pd.to_numeric(
            df["daily_return_pct"].astype(str).str.replace("%", "", regex=False),
            errors="coerce",
        )
    else:
        df["daily_return_pct"] = df["nav"].pct_change() * 100

    df = df.dropna(subset=["nav"]).sort_values("date").reset_index(drop=True)
    records = df.assign(date=df["date"].dt.strftime("%Y-%m-%d")).to_dict(orient="records")
    set_cache(cache_key, records)
    return df


def get_fund_brief(fund_code: str) -> Dict[str, Any]:
    meta = get_fund_meta(fund_code)
    try:
        nav_df = fetch_nav_history(fund_code)
        latest = nav_df.iloc[-1]
        meta.update(
            {
                "latest_nav": float(latest["nav"]),
                "nav_date": latest["date"].strftime("%Y-%m-%d"),
                "daily_change_pct": float(latest["daily_return_pct"])
                if pd.notna(latest.get("daily_return_pct"))
                else None,
            }
        )
    except Exception as exc:
        logger.warning("get_fund_brief nav error %s: %s", fund_code, exc)
    return meta
