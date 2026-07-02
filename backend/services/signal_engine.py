# -*- encoding:utf-8 -*-
"""Lightweight signal engine using abupy indicators and factor logic."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd

from services.abu_indicators import calc_ma_from_prices, import_abu_tline, import_buy_factors


@dataclass
class DimensionSignal:
    name: str
    direction: str  # BUY / SELL / NEUTRAL
    weight: float
    detail: str


@dataclass
class UmpDecision:
    blocked: bool
    reasons: List[str] = field(default_factory=list)
    downgrade: bool = False


@dataclass
class SignalResult:
    signals: List[DimensionSignal]
    indicators: dict
    ump: UmpDecision
    buy_score: float
    sell_score: float
    neutral_score: float


def _annualized_vol(close: pd.Series, window: int = 20) -> float:
    rets = close.pct_change().dropna().tail(window)
    if len(rets) < 5:
        return 0.0
    return float(rets.std() * np.sqrt(252) * 100)


def _drawdown_from_high(close: pd.Series, window: int = 60) -> float:
    segment = close.tail(window)
    if segment.empty:
        return 0.0
    peak = segment.max()
    latest = segment.iloc[-1]
    if peak <= 0:
        return 0.0
    return float((latest / peak - 1.0) * 100)


def _calc_indicators(kl_pd: pd.DataFrame) -> dict:
    close = kl_pd["close"]
    ma5 = calc_ma_from_prices(close.values, 5)
    ma20 = calc_ma_from_prices(close.values, 20)
    ma60 = calc_ma_from_prices(close.values, 60)
    atr_col = "atr14" if "atr14" in kl_pd.columns else None
    atr_val = float(kl_pd[atr_col].iloc[-1]) if atr_col else 0.0
    latest_close = float(close.iloc[-1])
    atr_pct = (atr_val / latest_close * 100) if latest_close else 0.0

    AbuTLine = import_abu_tline()
    from abupy.UtilBu.ABuRegUtil import calc_regress_deg  # noqa: WPS433

    long_kl = close.tail(min(80, len(close)))
    trend_deg = 0.0
    if len(long_kl) >= 20:
        trend_deg = float(calc_regress_deg(long_kl.values, show=False))

    return {
        "ma5": float(ma5[-1]) if not np.isnan(ma5[-1]) else None,
        "ma20": float(ma20[-1]) if not np.isnan(ma20[-1]) else None,
        "ma60": float(ma60[-1]) if not np.isnan(ma60[-1]) else None,
        "atr_pct": round(atr_pct, 2),
        "drawdown_60d": round(_drawdown_from_high(close, 60), 2),
        "trend_deg": round(trend_deg, 2),
        "latest_nav": latest_close,
        "volatility_20d": round(_annualized_vol(close, 20), 2),
    }


def _signal_trend(kl_pd: pd.DataFrame, weight: float = 0.30) -> DimensionSignal:
    AbuTLine = import_abu_tline()
    close = kl_pd["close"]
    xd = 20
    if len(close) < xd * 4 + 5:
        return DimensionSignal("趋势跟踪", "NEUTRAL", weight, "历史数据不足，无法判断趋势")

    long_kl = close.tail(xd * 4)
    tl_long = AbuTLine(long_kl.values, "long")
    short_kl = close.tail(xd)
    tl_short = AbuTLine(short_kl.values, "short")
    today_close = float(close.iloc[-1])
    short_min = float(short_kl.min())

    if tl_long.is_up_trend(up_deg_threshold=3, show=False) and today_close == short_min and tl_short.is_down_trend(
        down_deg_threshold=-3, show=False
    ):
        return DimensionSignal(
            "趋势跟踪",
            "BUY",
            weight,
            "长线趋势向上，净值回调至20日低位（AbuUpDownTrend）",
        )
    if tl_long.is_down_trend(down_deg_threshold=-3, show=False):
        return DimensionSignal("趋势跟踪", "SELL", weight, "长线趋势向下，建议降低仓位")
    return DimensionSignal("趋势跟踪", "NEUTRAL", weight, "趋势尚未形成明确方向")


def _signal_ma(kl_pd: pd.DataFrame, weight: float = 0.25) -> DimensionSignal:
    close = kl_pd["close"].values
    if len(close) < 25:
        return DimensionSignal("均线系统", "NEUTRAL", weight, "数据不足")

    ma5 = calc_ma_from_prices(close, 5)
    ma20 = calc_ma_from_prices(close, 20)
    prev_ma5, curr_ma5 = ma5[-2], ma5[-1]
    prev_ma20, curr_ma20 = ma20[-2], ma20[-1]

    if np.isnan(curr_ma5) or np.isnan(curr_ma20):
        return DimensionSignal("均线系统", "NEUTRAL", weight, "均线尚未收敛")

    if prev_ma5 <= prev_ma20 and curr_ma5 > curr_ma20:
        return DimensionSignal("均线系统", "BUY", weight, "MA5 上穿 MA20，短期动能转强")
    if prev_ma5 >= prev_ma20 and curr_ma5 < curr_ma20:
        return DimensionSignal("均线系统", "SELL", weight, "MA5 下穿 MA20，短期动能走弱")
    if curr_ma5 > curr_ma20:
        return DimensionSignal("均线系统", "BUY", weight * 0.6, "MA5 位于 MA20 上方，偏多")
    if curr_ma5 < curr_ma20:
        return DimensionSignal("均线系统", "SELL", weight * 0.6, "MA5 位于 MA20 下方，偏空")
    return DimensionSignal("均线系统", "NEUTRAL", weight, "均线交织，方向不明")


def _signal_break(kl_pd: pd.DataFrame, weight: float = 0.25) -> DimensionSignal:
    xd = 60
    close = kl_pd["close"]
    if len(close) < xd + 2:
        return DimensionSignal("突破因子", "NEUTRAL", weight, "数据不足")

    window = close.iloc[-xd:]
    today = float(close.iloc[-1])
    if today >= float(window.max()):
        return DimensionSignal("突破因子", "BUY", weight, f"净值创近{xd}日新高（AbuFactorBuyBreak）")
    if today <= float(window.min()):
        return DimensionSignal("突破因子", "SELL", weight, f"净值创近{xd}日新低，注意下行风险")
    return DimensionSignal("突破因子", "NEUTRAL", weight, "未出现突破信号")


def _signal_momentum(kl_pd: pd.DataFrame, weight: float = 0.20) -> DimensionSignal:
    close = kl_pd["close"]
    if len(close) < 21:
        return DimensionSignal("动量因子", "NEUTRAL", weight, "数据不足")

    ret5 = float(close.iloc[-1] / close.iloc[-6] - 1) if len(close) >= 6 else 0.0
    ret20 = float(close.iloc[-1] / close.iloc[-21] - 1)

    if ret5 > 0.02 and ret20 > 0:
        return DimensionSignal("动量因子", "BUY", weight, f"近5日涨幅 {ret5*100:.1f}%，中期动量向上")
    if ret5 < -0.02 and ret20 < 0:
        return DimensionSignal("动量因子", "SELL", weight, f"近5日跌幅 {abs(ret5)*100:.1f}%，中期动量向下")
    return DimensionSignal("动量因子", "NEUTRAL", weight, "动量处于中性区间")


def _evaluate_abu_factor(kl_pd: pd.DataFrame, factor_cls, factor_kwargs: dict) -> Optional[str]:
    try:
        AbuFactorBuyBreak, AbuUpDownTrend, AbuBenchmark, AbuCapital = import_buy_factors()
        benchmark = AbuBenchmark(benchmark_kl_pd=kl_pd)
        capital = AbuCapital(1_000_000, benchmark)
        factor = factor_cls(capital, kl_pd, kl_pd, benchmark, **factor_kwargs)
        idx = len(kl_pd) - 2
        if idx < 1:
            return None
        today = kl_pd.iloc[idx]
        factor.today_ind = int(today["key"])
        order = factor.fit_day(today)
        return "BUY" if order is not None else None
    except Exception:
        return None


def _apply_ump(indicators: dict, primary_direction: str) -> UmpDecision:
    reasons: List[str] = []
    blocked = False
    downgrade = False

    vol = indicators.get("volatility_20d", 0)
    trend_deg = indicators.get("trend_deg", 0)
    dd = indicators.get("drawdown_60d", 0)

    if vol > 35:
        blocked = primary_direction == "BUY"
        reasons.append(f"近20日年化波动 {vol:.1f}% 偏高，UMP 拦截激进买入")
    else:
        reasons.append("波动率处于正常区间")

    if abs(trend_deg) < 1.5:
        if primary_direction == "BUY":
            downgrade = True
            reasons.append(f"趋势拟合角度 {trend_deg:.1f}° 偏低，趋势不够明确")
        else:
            reasons.append("趋势角度偏弱，维持谨慎")

    if dd < -15:
        downgrade = True
        reasons.append(f"距60日高点回撤 {dd:.1f}%，UMP 建议降级为观望")

    if not blocked and not downgrade:
        reasons.insert(0, "UMP 风控放行，未触发拦截规则")

    return UmpDecision(blocked=blocked, reasons=reasons, downgrade=downgrade)


def _aggregate_scores(signals: List[DimensionSignal]) -> Tuple[float, float, float]:
    buy = sell = neutral = 0.0
    for s in signals:
        if s.direction == "BUY":
            buy += s.weight
        elif s.direction == "SELL":
            sell += s.weight
        else:
            neutral += s.weight
    total = buy + sell + neutral or 1.0
    return buy / total, sell / total, neutral / total


def compute_signals(kl_pd: pd.DataFrame, fund_type: str = "") -> SignalResult:
    indicators = _calc_indicators(kl_pd)

    type_key = fund_type or ""
    if "债券" in type_key:
        weights = (0.20, 0.35, 0.15, 0.30)
    elif "指数" in type_key or "ETF" in type_key:
        weights = (0.25, 0.20, 0.30, 0.25)
    else:
        weights = (0.30, 0.25, 0.25, 0.20)

    signals = [
        _signal_trend(kl_pd, weights[0]),
        _signal_ma(kl_pd, weights[1]),
        _signal_break(kl_pd, weights[2]),
        _signal_momentum(kl_pd, weights[3]),
    ]

    try:
        AbuFactorBuyBreak, AbuUpDownTrend, _, _ = import_buy_factors()
        break_hit = _evaluate_abu_factor(kl_pd, AbuFactorBuyBreak, {"xd": 60})
        trend_hit = _evaluate_abu_factor(kl_pd, AbuUpDownTrend, {"xd": 20})
        if break_hit == "BUY" and signals[2].direction != "BUY":
            signals[2] = DimensionSignal("突破因子", "BUY", weights[2], "AbuFactorBuyBreak 因子确认买入信号")
        if trend_hit == "BUY" and signals[0].direction != "BUY":
            signals[0] = DimensionSignal("趋势跟踪", "BUY", weights[0], "AbuUpDownTrend 因子确认买入信号")
    except Exception:
        pass

    buy_score, sell_score, neutral_score = _aggregate_scores(signals)
    if buy_score >= sell_score and buy_score >= neutral_score:
        primary = "BUY"
    elif sell_score >= buy_score and sell_score >= neutral_score:
        primary = "SELL"
    else:
        primary = "NEUTRAL"

    ump = _apply_ump(indicators, primary)
    return SignalResult(
        signals=signals,
        indicators=indicators,
        ump=ump,
        buy_score=buy_score,
        sell_score=sell_score,
        neutral_score=neutral_score,
    )
