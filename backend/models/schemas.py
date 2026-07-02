# -*- encoding:utf-8 -*-
"""Pydantic schemas for API responses."""
from typing import List, Optional

from pydantic import BaseModel, Field


class FundBrief(BaseModel):
    fund_code: str
    fund_name: str
    fund_type: str = ""
    latest_nav: Optional[float] = None
    nav_date: Optional[str] = None
    daily_change_pct: Optional[float] = None
    decision: Optional[str] = None
    confidence: Optional[float] = None


class SignalItem(BaseModel):
    name: str
    direction: str  # BUY / SELL / NEUTRAL
    weight: float
    detail: str


class UmpResult(BaseModel):
    blocked: bool
    reasons: List[str] = Field(default_factory=list)


class Indicators(BaseModel):
    ma5: Optional[float] = None
    ma20: Optional[float] = None
    ma60: Optional[float] = None
    atr_pct: Optional[float] = None
    drawdown_60d: Optional[float] = None
    trend_deg: Optional[float] = None
    latest_nav: Optional[float] = None


class FundReport(BaseModel):
    fund_code: str
    fund_name: str
    fund_type: str = ""
    decision: str  # BUY / SELL / HOLD / WATCH
    confidence: float
    updated_at: str
    summary: str
    signals: List[SignalItem]
    ump: UmpResult
    indicators: Indicators
    disclaimer: str


class SignalFeedItem(BaseModel):
    fund_code: str
    fund_name: str
    decision: str
    confidence: float
    summary: str
    updated_at: str


class MarketOverview(BaseModel):
    buy_count: int
    sell_count: int
    hold_count: int
    watch_count: int


class SignalFeedResponse(BaseModel):
    overview: MarketOverview
    items: List[SignalFeedItem]
