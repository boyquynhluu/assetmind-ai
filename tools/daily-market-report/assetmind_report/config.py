"""Cấu hình tập trung, đọc từ biến môi trường (GitHub Secrets / .env)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Asset:
    symbol: str          # Mã Yahoo Finance
    name: str            # Tên hiển thị
    unit: str            # Đơn vị giá
    decimals: int = 2


# Danh mục mặc định. Thêm/bớt tài sản ở đây.
DEFAULT_ASSETS: tuple[Asset, ...] = (
    Asset("GC=F", "Vàng thế giới (XAU)", "USD/oz"),
    Asset("SI=F", "Bạc (XAG)", "USD/oz"),
    Asset("DX-Y.NYB", "Chỉ số USD (DXY)", "điểm"),
    Asset("^TNX", "Lợi suất TPCP Mỹ 10 năm", "%", 3),
    Asset("BTC-USD", "Bitcoin", "USD", 0),
)

GOLD_SYMBOL = "GC=F"
USDVND_SYMBOL = "VND=X"

# 1 lượng = 37.5 g ; 1 troy ounce = 31.1034768 g
LUONG_PER_OUNCE = 37.5 / 31.1034768


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    telegram_chat_ids: tuple[str, ...]
    anthropic_api_key: str | None
    ai_model: str
    history_range: str
    timezone: str
    assets: tuple[Asset, ...] = field(default=DEFAULT_ASSETS)

    @property
    def ai_enabled(self) -> bool:
        return bool(self.anthropic_api_key)


def load_settings(require_telegram: bool = True) -> Settings:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_ids = tuple(
        c.strip() for c in os.getenv("TELEGRAM_CHAT_ID", "").split(",") if c.strip()
    )
    if require_telegram and (not token or not chat_ids):
        raise SystemExit(
            "Thiếu TELEGRAM_BOT_TOKEN hoặc TELEGRAM_CHAT_ID. "
            "Đặt biến môi trường hoặc chạy với --dry-run."
        )
    return Settings(
        telegram_bot_token=token,
        telegram_chat_ids=chat_ids,
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", "").strip() or None,
        ai_model=os.getenv("AI_MODEL", "claude-opus-5-5"),
        history_range=os.getenv("HISTORY_RANGE", "1y"),
        timezone=os.getenv("REPORT_TIMEZONE", "Asia/Ho_Chi_Minh"),
    )
