"""Tỷ giá USD/VND: ưu tiên Yahoo, fallback open.er-api.com."""
from __future__ import annotations

import logging

import requests

from ..config import USDVND_SYMBOL
from ..http import DEFAULT_TIMEOUT
from .yahoo import ProviderError, fetch_history

log = logging.getLogger(__name__)

ER_API_URL = "https://open.er-api.com/v6/latest/USD"


def fetch_usd_vnd(session: requests.Session) -> float:
    try:
        return fetch_history(session, USDVND_SYMBOL, "5d").last
    except (ProviderError, requests.RequestException, ValueError) as e:
        log.warning("Yahoo USD/VND lỗi (%s), chuyển sang open.er-api", e)

    resp = session.get(ER_API_URL, timeout=DEFAULT_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    rate = (data.get("rates") or {}).get("VND")
    if not rate:
        raise ProviderError("open.er-api: không có tỷ giá VND")
    return float(rate)
