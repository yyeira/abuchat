# -*- encoding:utf-8 -*-
"""Lightweight abu-compatible indicators (avoid heavy abupy import chain)."""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

from config import ABU_MASTER_DIR

if ABU_MASTER_DIR not in sys.path:
    sys.path.insert(0, ABU_MASTER_DIR)


def calc_atr(kline_df: pd.DataFrame) -> None:
    """Compute atr14/atr21 in-place (simplified from abupy ABuSymbolPd.calc_atr)."""
    high = kline_df["high"].values
    low = kline_df["low"].values
    close = kline_df["close"].values
    pre_close = kline_df["pre_close"].values

    tr_hl = np.abs(high - low)
    tr_hc = np.abs(high - pre_close)
    tr_cl = np.abs(pre_close - low)
    tr = np.maximum(np.maximum(tr_hl, tr_hc), tr_cl)

    kline_df["atr14"] = pd.Series(tr).ewm(span=14, min_periods=1, adjust=False).mean().values
    kline_df["atr21"] = pd.Series(tr).ewm(span=21, min_periods=1, adjust=False).mean().values


def calc_ma_from_prices(prices, time_period: int = 10):
    arr = np.asarray(prices, dtype=float)
    return pd.Series(arr).rolling(window=time_period, min_periods=time_period).mean().values


def import_abu_tline():
    """Lazy import AbuTLine to reduce startup failures."""
    from abupy.TLineBu.ABuTLine import AbuTLine
    return AbuTLine


def import_buy_factors():
    from abupy.FactorBuyBu.ABuFactorBuyBreak import AbuFactorBuyBreak
    from abupy.FactorBuyBu.ABuFactorBuyTrend import AbuUpDownTrend
    from abupy.TradeBu.ABuBenchmark import AbuBenchmark
    from abupy.TradeBu.ABuCapital import AbuCapital
    return AbuFactorBuyBreak, AbuUpDownTrend, AbuBenchmark, AbuCapital
