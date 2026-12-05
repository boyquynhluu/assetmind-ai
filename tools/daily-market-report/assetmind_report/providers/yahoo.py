"""Lấy lịch sử giá đóng cửa ngày từ Yahoo Finance chart API (không cần API key)."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime, timezone

import requests

from ..http import DEFAULT_TIMEOUT

log = logging.getLogger(__name__)

CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"


@dataclass(frozen=True)
class PriceSeries:
    symbol: str
    dates: list[datetime]
    closes: list[float]
    currency: str | None = None

    @property
    def last(self) -> float:
        return self.closes[-1]

    @property
    def last_date(self) -> datetime:
        return self.dates[-1]


class ProviderError(RuntimeError):
    pass


def fetch_history(
    session: requests.Session, symbol: str, range_: str = "1y", interval: str = "1d"
) -> PriceSeries:
    resp = session.get(
        CHART_URL.format(symbol=symbol),
        params={"range": range_, "interval": interval},
        timeout=DEFAULT_TIMEOUT,
    )
    if resp.status_code != 200:
        raise ProviderError(f"Yahoo {symbol}: HTTP {resp.status_code}")
    return parse_chart(symbol, resp.json())


def parse_chart(symbol: str, payload: dict) -> PriceSeries:
    chart = payload.get("chart") or {}
    if chart.get("error"):
        raise ProviderError(f"Yahoo {symbol}: {chart['error']}")
    results = chart.get("result") or []
    if not results:
        raise ProviderError(f"Yahoo {symbol}: không có dữ liệu")
    r = results[0]
    timestamps = r.get("timestamp") or []
    closes_raw = (((r.get("indicators") or {}).get("quote") or [{}])[0]).get("close") or []

    dates: list[datetime] = []
    closes: list[float] = []
    for ts, c in zip(timestamps, closes_raw):
        if c is None:  # ngày nghỉ / dữ liệu thiếu
            continue
        dates.append(datetime.fromtimestamp(ts, tz=timezone.utc))
        closes.append(float(c))

    # Giá realtime trong phiên có thể mới hơn nến cuối
    meta = r.get("meta") or {}
    live = meta.get("regularMarketPrice")
    live_ts = meta.get("regularMarketTime")
    if live and live_ts and dates and live_ts > dates[-1].timestamp():
        if datetime.fromtimestamp(live_ts, tz=timezone.utc).date() == dates[-1].date():
            closes[-1] = float(live)
        else:
            dates.append(datetime.fromtimestamp(live_ts, tz=timezone.utc))
            closes.append(float(live))

    if len(closes) < 2:
        raise ProviderError(f"Yahoo {symbol}: dữ liệu quá ít ({len(closes)} điểm)")
    return PriceSeries(symbol=symbol, dates=dates, closes=closes, currency=meta.get("currency"))
