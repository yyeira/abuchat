# -*- encoding:utf-8 -*-
"""FastAPI application."""
import logging
import os
import sys

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from config import HOT_FUND_CODES  # noqa: E402
from models.schemas import (  # noqa: E402
    FundBrief,
    FundReport,
    MarketOverview,
    SignalFeedResponse,
    SignalFeedItem,
)
from services.cache import get_cache, set_cache  # noqa: E402
from services.fund_data import get_fund_brief, search_funds  # noqa: E402
from services.report_builder import build_report, report_to_feed_item  # noqa: E402

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Fund Strategy API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/health")
def health():
    return {"status": "ok"}


@app.get("/api/v1/funds/search", response_model=list[FundBrief])
def api_search_funds(q: str = Query("", min_length=0), limit: int = Query(20, ge=1, le=50)):
    results = search_funds(q, limit=limit)
    items = []
    for r in results:
        items.append(FundBrief(**r))
    return items


@app.get("/api/v1/funds/{fund_code}", response_model=FundBrief)
def api_fund_detail(fund_code: str):
    try:
        brief = get_fund_brief(fund_code)
        return FundBrief(**brief)
    except Exception as exc:
        logger.exception("fund detail error")
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/v1/funds/{fund_code}/report", response_model=FundReport)
def api_fund_report(fund_code: str):
    cache_key = f"report:{fund_code}"
    cached = get_cache(cache_key)
    if cached:
        return FundReport(**cached)
    try:
        report = build_report(fund_code)
        set_cache(cache_key, report.model_dump())
        return report
    except Exception as exc:
        logger.exception("report error for %s", fund_code)
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/v1/signals/feed", response_model=SignalFeedResponse)
def api_signal_feed():
    cache_key = "signals:feed"
    cached = get_cache(cache_key, ttl=3600)
    if cached:
        return SignalFeedResponse(**cached)

    items = []
    counts = {"BUY": 0, "SELL": 0, "HOLD": 0, "WATCH": 0}
    for code in HOT_FUND_CODES:
        try:
            report = build_report(code)
            items.append(SignalFeedItem(**report_to_feed_item(report)))
            counts[report.decision] = counts.get(report.decision, 0) + 1
        except Exception as exc:
            logger.warning("feed skip %s: %s", code, exc)

    response = SignalFeedResponse(
        overview=MarketOverview(
            buy_count=counts.get("BUY", 0),
            sell_count=counts.get("SELL", 0),
            hold_count=counts.get("HOLD", 0),
            watch_count=counts.get("WATCH", 0),
        ),
        items=items,
    )
    set_cache(cache_key, response.model_dump())
    return response


if __name__ == "__main__":
    import uvicorn
    from config import API_HOST, API_PORT

    uvicorn.run("main:app", host=API_HOST, port=API_PORT, reload=os.environ.get("RELOAD") == "1")
