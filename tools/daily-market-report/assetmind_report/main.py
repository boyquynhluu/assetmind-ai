"""Điểm vào: thu thập dữ liệu → phân tích → (AI) → gửi Telegram."""
from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

from .analysis.signals import AssetAnalysis, analyze
from .config import GOLD, LUONG_PER_OUNCE, METALS, REAL_ESTATE_STOCKS, Asset, load_settings
from .http import build_session
from .providers.fx import fetch_usd_vnd
from .providers.yahoo import ProviderError, fetch_history
from .report import MetalView, RealEstateView, build_report
from .telegram import check_bot, send_message

log = logging.getLogger("assetmind_report")


def parse_args(argv: list[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="AssetMind AI — bản tin thị trường hàng ngày")
    p.add_argument("--dry-run", action="store_true", help="In bản tin ra màn hình, không gửi Telegram")
    p.add_argument("--no-ai", action="store_true", help="Bỏ qua nhận định AI")
    p.add_argument("--output", type=Path, help="Ghi kết quả phân tích ra file JSON")
    p.add_argument("--test-telegram", action="store_true",
                   help="Chỉ kiểm tra token và gửi 1 tin thử tới từng chat, không phân tích")
    return p.parse_args(argv)


def run(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # tiếng Việt trên console Windows
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    settings = load_settings(require_telegram=not args.dry_run)
    session = build_session()
    now = datetime.now(ZoneInfo(settings.timezone))

    if args.test_telegram:
        return _test_telegram(session, settings, now)

    errors: list[str] = []

    def fetch_and_analyze(asset: Asset) -> AssetAnalysis | None:
        """Một tài sản lỗi không làm hỏng cả bản tin."""
        try:
            return analyze(asset, fetch_history(session, asset.symbol, settings.history_range))
        except (ProviderError, requests.RequestException, ValueError) as e:
            log.error("Lỗi lấy dữ liệu %s: %s", asset.symbol, e)
            errors.append(asset.name)
            return None

    # 1. Vàng, bạc
    metal_analyses = [a for a in map(fetch_and_analyze, METALS) if a]

    # 2. Bất động sản (nhóm cổ phiếu ngành)
    re_stocks = [a for a in map(fetch_and_analyze, REAL_ESTATE_STOCKS) if a]
    real_estate = RealEstateView(re_stocks) if re_stocks else None

    if not metal_analyses and not re_stocks:
        log.error("Không lấy được dữ liệu nào — dừng.")
        return 1

    # 3. Quy đổi kim loại sang VND/lượng
    usd_vnd: float | None = None
    try:
        usd_vnd = fetch_usd_vnd(session)
    except (ProviderError, requests.RequestException, ValueError) as e:
        log.error("Lỗi lấy tỷ giá USD/VND: %s", e)
        errors.append("Tỷ giá USD/VND")

    metals = [_metal_view(a, usd_vnd) for a in metal_analyses]

    payload = {
        "generated_at": now.isoformat(),
        "usd_vnd": usd_vnd,
        "metals": [{**m.analysis.to_dict(), "vnd_per_luong": m.vnd_per_luong,
                    "vnd_chg_1d": m.vnd_chg_1d} for m in metals],
        "real_estate_stocks": real_estate.to_dict() if real_estate else None,
    }

    # 4. Nhận định AI (tuỳ chọn)
    ai_text: str | None = None
    if settings.ai_enabled and not args.no_ai:
        from .ai_commentary import generate_commentary  # import lười: không cần SDK nếu tắt AI

        ai_text = generate_commentary(settings.ai_model, payload)
    payload["ai_commentary"] = ai_text

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
        log.info("Đã ghi %s", args.output)

    # 5. Dựng & gửi bản tin
    message = build_report(metals, real_estate, usd_vnd, ai_text, errors, now)
    if args.dry_run:
        print(message)
        return 0

    failed = 0
    for chat_id in settings.telegram_chat_ids:
        try:
            send_message(session, settings.telegram_bot_token, chat_id, message)
        except (RuntimeError, requests.RequestException) as e:
            log.error("%s", e)
            failed += 1
    return 1 if failed else 0


def _metal_view(a: AssetAnalysis, usd_vnd: float | None) -> MetalView:
    icon = "🥇" if a.asset.symbol == GOLD.symbol else "🥈"
    if not usd_vnd:
        return MetalView(a, icon)
    per_luong = a.price * LUONG_PER_OUNCE * usd_vnd
    chg = None
    if a.chg_1d is not None:  # xấp xỉ: bỏ qua biến động tỷ giá trong ngày
        chg = per_luong - per_luong / (1 + a.chg_1d / 100)
    return MetalView(a, icon, per_luong, chg)


def _test_telegram(session: requests.Session, settings, now: datetime) -> int:
    try:
        username = check_bot(session, settings.telegram_bot_token)
        log.info("Token hợp lệ: bot @%s", username)
    except (RuntimeError, requests.RequestException) as e:
        log.error("%s", e)
        return 1
    failed = 0
    for chat_id in settings.telegram_chat_ids:
        try:
            send_message(session, settings.telegram_bot_token, chat_id,
                         f"✅ <b>AssetMind AI</b>: kết nối Telegram OK ({now:%d/%m/%Y %H:%M})")
        except (RuntimeError, requests.RequestException) as e:
            log.error("%s", e)
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(run())
