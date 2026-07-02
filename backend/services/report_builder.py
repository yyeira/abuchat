# -*- encoding:utf-8 -*-
"""Assemble fund strategy decision report JSON."""
from __future__ import annotations

from typing import Any, Dict

from config import DISCLAIMER
from models.schemas import FundReport, Indicators, SignalItem, UmpResult
from services.fund_data import fetch_nav_history, get_fund_meta
from services.nav_adapter import nav_to_kl_pd
from services.signal_engine import SignalResult, compute_signals


def _resolve_decision(result: SignalResult) -> tuple[str, float, str]:
    """Map scores + UMP to final decision, confidence, summary."""
    buy = result.buy_score
    sell = result.sell_score
    neutral = result.neutral_score

    if result.ump.blocked and buy >= sell:
        decision = "WATCH"
        confidence = max(neutral, buy * 0.5)
        summary = "多维度信号偏多，但 UMP 风控拦截买入，建议观望等待更好时机。"
    elif result.ump.downgrade:
        decision = "WATCH"
        confidence = max(neutral, 0.5)
        summary = "信号存在分歧或风险偏高，UMP 建议谨慎观望。"
    elif buy > sell + 0.12:
        decision = "BUY"
        confidence = buy
        summary = _build_summary(result, "买入")
    elif sell > buy + 0.12:
        decision = "SELL"
        confidence = sell
        summary = _build_summary(result, "卖出")
    elif abs(buy - sell) <= 0.12:
        decision = "HOLD"
        confidence = max(neutral, 1 - abs(buy - sell))
        summary = _build_summary(result, "持有")
    elif buy > sell:
        decision = "HOLD"
        confidence = buy
        summary = "偏多信号略占上风，建议持有现有仓位。"
    else:
        decision = "HOLD"
        confidence = neutral
        summary = "信号偏中性，建议持有并持续跟踪。"

    confidence = round(min(max(confidence, 0.35), 0.95), 2)
    return decision, confidence, summary


def _build_summary(result: SignalResult, action: str) -> str:
    parts = []
    for sig in result.signals:
        if sig.direction == "BUY" and action == "买入":
            parts.append(sig.name)
        elif sig.direction == "SELL" and action == "卖出":
            parts.append(sig.name)
    ind = result.indicators
    trend = ind.get("trend_deg", 0)
    dd = ind.get("drawdown_60d", 0)

    if action == "买入":
        drivers = "、".join(parts[:2]) if parts else "综合因子"
        return f"{drivers}发出偏多信号，趋势角度 {trend:.1f}°，建议考虑分批买入。"
    if action == "卖出":
        drivers = "、".join(parts[:2]) if parts else "综合因子"
        return f"{drivers}提示风险，60日回撤 {dd:.1f}%，建议考虑减仓。"
    return f"多空信号接近，趋势角度 {trend:.1f}°，建议持有观望。"


def build_report(fund_code: str) -> FundReport:
    meta = get_fund_meta(fund_code)
    nav_df = fetch_nav_history(fund_code)
    kl_pd = nav_to_kl_pd(nav_df, symbol=fund_code)
    result = compute_signals(kl_pd, fund_type=meta.get("fund_type", ""))
    decision, confidence, summary = _resolve_decision(result)
    updated_at = nav_df.iloc[-1]["date"].strftime("%Y-%m-%d")

    return FundReport(
        fund_code=meta["fund_code"],
        fund_name=meta["fund_name"],
        fund_type=meta.get("fund_type", ""),
        decision=decision,
        confidence=confidence,
        updated_at=updated_at,
        summary=summary,
        signals=[
            SignalItem(name=s.name, direction=s.direction, weight=round(s.weight, 2), detail=s.detail)
            for s in result.signals
        ],
        ump=UmpResult(blocked=result.ump.blocked, reasons=result.ump.reasons),
        indicators=Indicators(**{k: v for k, v in result.indicators.items() if k in Indicators.model_fields}),
        disclaimer=DISCLAIMER,
    )


def report_to_feed_item(report: FundReport) -> Dict[str, Any]:
    return {
        "fund_code": report.fund_code,
        "fund_name": report.fund_name,
        "decision": report.decision,
        "confidence": report.confidence,
        "summary": report.summary,
        "updated_at": report.updated_at,
    }
