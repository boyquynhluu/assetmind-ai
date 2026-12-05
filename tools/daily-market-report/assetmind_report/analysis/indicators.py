"""Chỉ báo kỹ thuật thuần Python (không phụ thuộc pandas/numpy)."""
from __future__ import annotations

import math
from statistics import pstdev


def pct_change(closes: list[float], periods: int) -> float | None:
    """% thay đổi so với `periods` phiên trước."""
    if len(closes) <= periods or closes[-1 - periods] == 0:
        return None
    return (closes[-1] / closes[-1 - periods] - 1) * 100


def sma(closes: list[float], window: int) -> float | None:
    if len(closes) < window:
        return None
    return sum(closes[-window:]) / window


def rsi(closes: list[float], period: int = 14) -> float | None:
    """RSI theo phương pháp làm mượt Wilder."""
    if len(closes) <= period:
        return None
    deltas = [closes[i] - closes[i - 1] for i in range(1, len(closes))]
    gains = [max(d, 0.0) for d in deltas]
    losses = [max(-d, 0.0) for d in deltas]

    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for g, l in zip(gains[period:], losses[period:]):
        avg_gain = (avg_gain * (period - 1) + g) / period
        avg_loss = (avg_loss * (period - 1) + l) / period

    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100 - 100 / (1 + rs)


def annualized_volatility(closes: list[float], window: int = 30, trading_days: int = 252) -> float | None:
    """Độ biến động năm hoá (%) từ log-return của `window` phiên gần nhất."""
    if len(closes) <= window:
        return None
    seg = closes[-(window + 1):]
    rets = [math.log(seg[i] / seg[i - 1]) for i in range(1, len(seg)) if seg[i - 1] > 0]
    if len(rets) < 2:
        return None
    return pstdev(rets) * math.sqrt(trading_days) * 100


def max_drawdown(closes: list[float]) -> float:
    """Mức sụt giảm lớn nhất từ đỉnh (%), giá trị âm hoặc 0."""
    peak = closes[0]
    mdd = 0.0
    for c in closes:
        peak = max(peak, c)
        if peak > 0:
            mdd = min(mdd, (c / peak - 1) * 100)
    return mdd


def range_position(closes: list[float], window: int) -> float | None:
    """Vị trí giá hiện tại trong biên [min, max] của `window` phiên: 0% = đáy, 100% = đỉnh."""
    if len(closes) < window:
        window = len(closes)
    seg = closes[-window:]
    lo, hi = min(seg), max(seg)
    if hi == lo:
        return None
    return (closes[-1] - lo) / (hi - lo) * 100
