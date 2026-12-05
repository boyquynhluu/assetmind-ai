"""Tổng hợp chỉ báo thành tín hiệu xu hướng có thể giải thích được."""
from __future__ import annotations

from dataclasses import dataclass, field

from ..config import Asset
from ..providers.yahoo import PriceSeries
from . import indicators as ind


@dataclass
class AssetAnalysis:
    asset: Asset
    price: float
    as_of: str
    chg_1d: float | None
    chg_7d: float | None
    chg_30d: float | None
    chg_ytd_like: float | None      # so với đầu chuỗi dữ liệu (~1 năm)
    sma20: float | None
    sma50: float | None
    sma200: float | None
    rsi14: float | None
    vol30: float | None
    mdd: float
    pos_52w: float | None
    score: int = 0
    trend: str = "Đi ngang"
    notes: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = {k: v for k, v in self.__dict__.items() if k != "asset"}
        d["symbol"] = self.asset.symbol
        d["name"] = self.asset.name
        d["unit"] = self.asset.unit
        return d


def analyze(asset: Asset, series: PriceSeries) -> AssetAnalysis:
    c = series.closes
    a = AssetAnalysis(
        asset=asset,
        price=series.last,
        as_of=series.last_date.strftime("%Y-%m-%d"),
        chg_1d=ind.pct_change(c, 1),
        chg_7d=ind.pct_change(c, 5),      # 5 phiên ≈ 1 tuần
        chg_30d=ind.pct_change(c, 21),    # 21 phiên ≈ 1 tháng
        chg_ytd_like=(c[-1] / c[0] - 1) * 100 if c[0] else None,
        sma20=ind.sma(c, 20),
        sma50=ind.sma(c, 50),
        sma200=ind.sma(c, 200),
        rsi14=ind.rsi(c, 14),
        vol30=ind.annualized_volatility(c, 30),
        mdd=ind.max_drawdown(c),
        pos_52w=ind.range_position(c, 252),
    )
    _score(a)
    return a


def _score(a: AssetAnalysis) -> None:
    """Chấm điểm -5..+5 dựa trên các quy tắc đơn giản, minh bạch."""
    s = 0
    p = a.price
    if a.sma20 is not None:
        s += 1 if p > a.sma20 else -1
    if a.sma50 is not None:
        s += 1 if p > a.sma50 else -1
    if a.sma20 is not None and a.sma50 is not None:
        if a.sma20 > a.sma50:
            s += 1
            a.notes.append("SMA20 nằm trên SMA50 (xu hướng ngắn hạn tích cực)")
        else:
            s -= 1
            a.notes.append("SMA20 nằm dưới SMA50 (xu hướng ngắn hạn yếu)")
    if a.sma200 is not None:
        s += 1 if p > a.sma200 else -1
    if a.chg_30d is not None:
        s += 1 if a.chg_30d > 0 else -1

    if a.rsi14 is not None:
        if a.rsi14 >= 70:
            a.notes.append(f"RSI {a.rsi14:.0f}: vùng quá mua, rủi ro điều chỉnh")
        elif a.rsi14 <= 30:
            a.notes.append(f"RSI {a.rsi14:.0f}: vùng quá bán, có thể hồi phục")

    if a.pos_52w is not None:
        if a.pos_52w >= 90:
            a.notes.append("Giá sát đỉnh 52 tuần")
        elif a.pos_52w <= 10:
            a.notes.append("Giá sát đáy 52 tuần")

    if a.vol30 is not None and a.vol30 >= 40:
        a.notes.append(f"Biến động cao ({a.vol30:.0f}%/năm)")

    a.score = s
    if s >= 3:
        a.trend = "Tăng mạnh"
    elif s >= 1:
        a.trend = "Tăng"
    elif s <= -3:
        a.trend = "Giảm mạnh"
    elif s <= -1:
        a.trend = "Giảm"
    else:
        a.trend = "Đi ngang"
