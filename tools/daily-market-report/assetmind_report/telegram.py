"""Gửi tin nhắn Telegram qua Bot API, tự chia nhỏ khi vượt giới hạn 4096 ký tự."""
from __future__ import annotations

import logging

import requests

from .http import DEFAULT_TIMEOUT

log = logging.getLogger(__name__)

API_URL = "https://api.telegram.org/bot{token}/sendMessage"
MAX_LEN = 4000  # chừa khoảng trống so với giới hạn 4096


def split_message(text: str, limit: int = MAX_LEN) -> list[str]:
    """Chia theo đoạn (\\n\\n) để không cắt ngang thẻ HTML."""
    chunks: list[str] = []
    buf = ""
    for para in text.split("\n\n"):
        candidate = f"{buf}\n\n{para}" if buf else para
        if len(candidate) <= limit:
            buf = candidate
            continue
        if buf:
            chunks.append(buf)
        # Đoạn đơn lẻ quá dài: cắt theo dòng
        while len(para) > limit:
            cut = para.rfind("\n", 0, limit)
            cut = cut if cut > 0 else limit
            chunks.append(para[:cut])
            para = para[cut:].lstrip("\n")
        buf = para
    if buf:
        chunks.append(buf)
    return chunks


def check_bot(session: requests.Session, token: str) -> str:
    """Gọi getMe để xác minh token; trả về username của bot."""
    resp = session.get(f"https://api.telegram.org/bot{token}/getMe", timeout=DEFAULT_TIMEOUT)
    data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
    if resp.status_code != 200 or not data.get("ok"):
        raise RuntimeError(f"Token Telegram không hợp lệ: HTTP {resp.status_code} {data.get('description', '')}")
    return data["result"].get("username", "?")


def send_message(session: requests.Session, token: str, chat_id: str, text: str) -> None:
    url = API_URL.format(token=token)
    for chunk in split_message(text):
        resp = session.post(
            url,
            json={
                "chat_id": chat_id,
                "text": chunk,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=DEFAULT_TIMEOUT,
        )
        data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
        if resp.status_code != 200 or not data.get("ok"):
            # Không log URL vì có chứa token
            raise RuntimeError(
                f"Telegram gửi thất bại tới chat {chat_id}: HTTP {resp.status_code} "
                f"{data.get('description', '')}"
            )
    log.info("Đã gửi bản tin tới chat %s", chat_id)
