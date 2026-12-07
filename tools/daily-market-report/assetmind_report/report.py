"""Dựng bản tin dạng Telegram HTML, tối ưu cho đọc trên điện thoại."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from html import escape

from .analysis.signals import AssetAnalysis

WEEKDAYS = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật")
DIVIDER = "━━━━━━━━━━━━━━━━"

TREND_ICON = {
    "Tăng mạnh": "🟢",
    "Tăng": "🟢",
    "Đi ngang": "🟡",
    "Giảm": "🔴",
    "Giảm mạnh": "🔴",
}


@dataclass
class MetalView:
    analysis: AssetAnalysis
    icon: str
    vnd_per_luong: float | None = None       # đ/lượng
    vnd_chg_1d: float | None = None          # đ/lượng so với phiên trước


@dataclass
class RealEstateView:
    stocks: list[AssetAnalysis]

    def _avg(self, attr: str) -> float | None:
        vals = [getattr(s, attr) for s in self.stocks if getattr(s, attr) is not None]
        return sum(vals) / len(vals) if vals else None

    @property
    def chg_1d(self) -> float | None:
        return self._avg("chg_1d")

    @property
    def chg_7d(self) -> float | None:
        return self._avg("chg_7d")

    @property
    def chg_30d(self) -> float | None:
        return self._avg("chg_30d")

    def to_dict(self) -> dict:
        return {
            "basket_chg_1d": self.chg_1d,
            "basket_chg_7d": self.chg_7d,
            "basket_chg_30d": self.chg_30d,
            "stocks": [s.to_dict() for s in self.stocks],
        }


# ---------- định dạng số ----------

def fmt_num(v: float | None, decimals: int = 2) -> str:
    """Kiểu Việt Nam: 1.234.567,89"""
    if v is None:
        return "—"
    s = f"{v:,.{decimals}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_pct(v: float | None, decimals: int = 2) -> str:
    if v is None:
        return "—"
    arrow = "▲" if v > 0 else ("▼" if v < 0 else "•")
    return f"{arrow}{fmt_num(abs(v), decimals)}%"


def fmt_million(v: float | None) -> str:
    return "—" if v is None else f"{fmt_num(v / 1e6, 2)} triệu"


def rsi_label(rsi: float | None) -> str:
    if rsi is None:
        return "—"
    if rsi >= 70:
        return f"{rsi:.0f} (quá mua)"
    if rsi <= 30:
        return f"{rsi:.0f} (quá bán)"
    return f"{rsi:.0f} (trung tính)"


# ---------- các khối ----------

def _change_table(a: AssetAnalysis) -> str:
    rows = [("Hôm nay", a.chg_1d), ("1 tuần", a.chg_7d), ("1 tháng", a.chg_30d), ("1 năm", a.chg_ytd_like)]
    return "<pre>" + "\n".join(f"{label:<9}{fmt_pct(v):>9}" for label, v in rows) + "</pre>"


def _metal_block(m: MetalView) -> str:
    a = m.analysis
    lines = [f"{m.icon} <b>{escape(a.asset.name.upper())}</b>"]
    if m.vnd_per_luong is not None:
        chg = ""
        if m.vnd_chg_1d is not None:
            arrow = "▲" if m.vnd_chg_1d > 0 else ("▼" if m.vnd_chg_1d < 0 else "•")
            chg = f" {arrow}{fmt_num(round(abs(m.vnd_chg_1d), -3), 0)} đ"
        lines.append(f"💰 <b>{fmt_million(m.vnd_per_luong)} đ/lượng</b>{chg}")
    lines.append(f"🌍 {fmt_num(a.price, a.asset.decimals)} {escape(a.asset.unit)}")
    lines.append(_change_table(a))
    lines.append(f"{TREND_ICON.get(a.trend, '🟡')} Xu hướng: <b>{a.trend}</b>")
    lines.append(f"• RSI: {rsi_label(a.rsi14)}")
    for n in a.notes:
        if not n.startswith("RSI"):
            lines.append(f"• {escape(n)}")
    return "\n".join(lines)


def _real_estate_block(re: RealEstateView) -> str:
    stocks = sorted(re.stocks, key=lambda s: s.chg_1d if s.chg_1d is not None else 0, reverse=True)
    header = f"{'Mã':<4}{'Giá':>8}{'Ngày':>8}{'Tháng':>8}"
    rows = [
        f"{escape(s.asset.name):<4}{fmt_num(s.price, 0):>8}{fmt_pct(s.chg_1d, 1):>8}{fmt_pct(s.chg_30d, 1):>8}"
        for s in stocks
    ]
    up = sum(1 for s in stocks if (s.chg_1d or 0) > 0)
    down = sum(1 for s in stocks if (s.chg_1d or 0) < 0)

    avg = re.chg_1d
    mood = "🟢" if (avg or 0) > 0.3 else ("🔴" if (avg or 0) < -0.3 else "🟡")
    lines = [
        "🏠 <b>BẤT ĐỘNG SẢN</b> <i>(qua cổ phiếu ngành)</i>",
        f"{mood} Cả nhóm: <b>{fmt_pct(re.chg_1d)}</b> hôm nay",
        f"     1 tuần {fmt_pct(re.chg_7d)} · 1 tháng {fmt_pct(re.chg_30d)}",
        f"     {up} mã tăng · {down} mã giảm",
        "<pre>" + header + "\n" + "\n".join(rows) + "</pre>",
    ]
    if stocks and stocks[0].chg_1d is not None:
        lines.append(f"⬆️ Mạnh nhất: <b>{escape(stocks[0].asset.name)}</b> {fmt_pct(stocks[0].chg_1d)}")
        lines.append(f"⬇️ Yếu nhất: <b>{escape(stocks[-1].asset.name)}</b> {fmt_pct(stocks[-1].chg_1d)}")
    return "\n".join(lines)


def build_report(
    metals: list[MetalView],
    real_estate: RealEstateView | None,
    usd_vnd: float | None,
    ai_text: str | None,
    errors: list[str],
    now: datetime,
) -> str:
    parts: list[str] = [
        "📊 <b>BẢN TIN THỊ TRƯỜNG</b>\n"
        f"🗓 {WEEKDAYS[now.weekday()]}, {now:%d/%m/%Y} · {now:%H:%M}"
    ]
    parts += [_metal_block(m) for m in metals]
    if real_estate and real_estate.stocks:
        parts.append(_real_estate_block(real_estate))
    if ai_text:
        parts.append(f"🤖 <b>NHẬN ĐỊNH AI</b>\n{escape(ai_text)}")

    footer = []
    if usd_vnd:
        footer.append(f"💱 Tỷ giá: {fmt_num(usd_vnd, 0)} đ/USD")
        footer.append("<i>Giá quy đổi từ giá thế giới, chưa gồm thuế, phí và chênh lệch SJC.</i>")
    if errors:
        footer.append("⚙️ <i>Không lấy được: " + escape(", ".join(errors)) + "</i>")
    footer.append("⚠️ <i>Chỉ để tham khảo, không phải khuyến nghị đầu tư.</i>")
    parts.append("\n".join(footer))

    return f"\n{DIVIDER}\n".join(parts)
