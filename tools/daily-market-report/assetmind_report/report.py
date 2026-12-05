"""Dựng bản tin dạng Telegram HTML."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from html import escape

from .analysis.signals import AssetAnalysis

TREND_ICON = {
    "Tăng mạnh": "🟢🟢",
    "Tăng": "🟢",
    "Đi ngang": "⚪",
    "Giảm": "🔴",
    "Giảm mạnh": "🔴🔴",
}

DISCLAIMER = "⚠️ <i>Thông tin tham khảo, không phải khuyến nghị đầu tư.</i>"


@dataclass
class GoldVnd:
    usd_vnd: float
    per_luong: float          # VND / lượng
    per_luong_chg_1d: float | None


def fmt_num(v: float | None, decimals: int = 2) -> str:
    if v is None:
        return "—"
    s = f"{v:,.{decimals}f}"
    # Kiểu Việt Nam: 1.234.567,89
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def fmt_pct(v: float | None) -> str:
    if v is None:
        return "—"
    arrow = "▲" if v > 0 else ("▼" if v < 0 else "•")
    return f"{arrow}{fmt_num(abs(v), 2)}%"


def _asset_block(a: AssetAnalysis) -> str:
    d = a.asset.decimals
    lines = [
        f"{TREND_ICON.get(a.trend, '⚪')} <b>{escape(a.asset.name)}</b>: "
        f"<code>{fmt_num(a.price, d)}</code> {escape(a.asset.unit)}",
        f"   1N {fmt_pct(a.chg_1d)} | 1T {fmt_pct(a.chg_7d)} | 1Th {fmt_pct(a.chg_30d)}",
        f"   Xu hướng: <b>{a.trend}</b> ({a.score:+d}) · RSI {fmt_num(a.rsi14, 0)}"
        f" · Biến động {fmt_num(a.vol30, 0)}%",
    ]
    for n in a.notes[:2]:
        lines.append(f"   ↳ {escape(n)}")
    return "\n".join(lines)


def build_report(
    analyses: list[AssetAnalysis],
    gold_vnd: GoldVnd | None,
    ai_text: str | None,
    errors: list[str],
    now: datetime,
) -> str:
    parts: list[str] = [
        f"📊 <b>AssetMind AI — Bản tin thị trường</b>\n🗓 {now.strftime('%d/%m/%Y %H:%M')} (UTC{now.strftime('%z')[:3]})"
    ]

    if gold_vnd:
        parts.append(
            "🇻🇳 <b>Vàng TG quy đổi</b>: "
            f"<code>{fmt_num(gold_vnd.per_luong / 1e6, 2)}</code> triệu VND/lượng "
            f"({fmt_pct(gold_vnd.per_luong_chg_1d)})\n"
            f"   Tỷ giá USD/VND: {fmt_num(gold_vnd.usd_vnd, 0)}\n"
            "   <i>Chưa gồm thuế, phí, chênh lệch SJC.</i>"
        )

    if analyses:
        parts.append("\n\n".join(_asset_block(a) for a in analyses))

    if ai_text:
        parts.append(f"🤖 <b>Nhận định AI</b>\n{escape(ai_text)}")

    if errors:
        parts.append("⚙️ <i>Không lấy được: " + escape(", ".join(errors)) + "</i>")

    parts.append(DISCLAIMER)
    return "\n\n".join(parts)
