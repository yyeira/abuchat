# -*- encoding:utf-8 -*-
"""Convert fund NAV series to abu-compatible K-line DataFrame."""
from __future__ import annotations

import pandas as pd

from config import NAV_HISTORY_DAYS
from services.abu_indicators import calc_atr

# date_week helper without full abupy env
_WEEKDAY_MAP = {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 0}


def _week_of_date(date_int: int) -> int:
    s = str(date_int)
    dt = pd.Timestamp(f"{s[:4]}-{s[4:6]}-{s[6:8]}")
    return _WEEKDAY_MAP[dt.weekday()]


def nav_to_kl_pd(nav_df: pd.DataFrame, symbol: str, max_days: int = NAV_HISTORY_DAYS) -> pd.DataFrame:
    """Build abu kl_pd from NAV-only data."""
    df = nav_df.tail(max_days).copy()
    if df.empty:
        raise ValueError("empty nav dataframe")

    df = df.sort_values("date")
    df.index = pd.DatetimeIndex(df["date"])
    df["close"] = df["nav"].astype(float)
    df["open"] = df["close"]
    df["high"] = df["close"]
    df["low"] = df["close"]
    df["volume"] = 0.0
    df["pre_close"] = df["close"].shift(1)
    df.loc[df.index[0], "pre_close"] = df["close"].iloc[0]
    df["p_change"] = (df["close"] / df["pre_close"] - 1.0) * 100.0
    df["date"] = [int(ts.date().strftime("%Y%m%d")) for ts in df.index]
    df["date_week"] = df["date"].apply(_week_of_date)
    df["key"] = list(range(len(df)))
    df.name = symbol
    calc_atr(df)
    return df
