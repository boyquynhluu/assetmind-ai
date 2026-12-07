"""Cấu hình tập trung, đọc từ biến môi trường (GitHub Secrets / .env)."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Asset:
    symbol: str          # Mã Yahoo Finance
    name: str            # Tên hiển thị
    unit: str            # Đơn vị giá
    decimals: int = 2


# Kim loại quý (giá thế giới, quy đổi sang VND/lượng)
GOLD = Asset("GC=F", "Vàng", "USD/oz")
SILVER = Asset("SI=F", "Bạc", "USD/oz")
METALS: tuple[Asset, ...] = (GOLD, SILVER)

# Bất động sản: không có API giá nhà đất công khai, nên theo dõi qua nhóm cổ phiếu ngành.
REAL_ESTATE_STOCKS: tuple[Asset, ...] = (
    Asset("VHM.VN", "VHM", "đ", 0),   # Vinhomes
    Asset("VIC.VN", "VIC", "đ", 0),   # Vingroup
    Asset("VRE.VN", "VRE", "đ", 0),   # Vincom Retail
    Asset("NVL.VN", "NVL", "đ", 0),   # Novaland
    Asset("KDH.VN", "KDH", "đ", 0),   # Khang Điền
    Asset("NLG.VN", "NLG", "đ", 0),   # Nam Long
    Asset("DXG.VN", "DXG", "đ", 0),   # Đất Xanh
    Asset("PDR.VN", "PDR", "đ", 0),   # Phát Đạt
)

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

    @property
    def ai_enabled(self) -> bool:
        return bool(self.anthropic_api_key)


def load_dotenv(path: Path = Path(__file__).resolve().parent.parent / ".env") -> None:
    """Nạp file .env (nếu có). Không ghi đè biến đã có sẵn, nên GitHub Secrets luôn được ưu tiên."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def load_settings(require_telegram: bool = True) -> Settings:
    load_dotenv()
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
