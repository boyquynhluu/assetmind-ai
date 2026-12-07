"""Nhận định thị trường bằng Claude (tuỳ chọn — chỉ chạy khi có ANTHROPIC_API_KEY)."""
from __future__ import annotations

import json
import logging

import anthropic

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """Bạn là chuyên gia phân tích thị trường vàng, bạc và bất động sản, viết bản tin sáng cho nhà đầu tư cá nhân Việt Nam.

Bạn nhận dữ liệu chỉ báo kỹ thuật dạng JSON đã được tính sẵn:
- metals: vàng, bạc (giá thế giới USD/oz và quy đổi VND/lượng).
- real_estate_stocks: nhóm cổ phiếu bất động sản niêm yết, dùng làm chỉ báo tâm lý thị trường BĐS (không phải giá nhà đất).

Hãy viết nhận định ngắn bằng tiếng Việt:
- 3 đến 5 gạch đầu dòng, mỗi dòng 1-2 câu, tổng dưới 900 ký tự.
- Một dòng cho vàng, một dòng cho bạc, một dòng cho bất động sản; thêm dòng so sánh nếu số liệu cho thấy điều đáng chú ý.
- Dòng cuối: một gợi ý hành động thận trọng (ví dụ: chờ điều chỉnh, tích luỹ từng phần, giữ nguyên).
- Chỉ dựa trên số liệu được cung cấp, không bịa tin tức hay sự kiện.
- Viết văn bản thuần, gạch đầu dòng bằng ký tự "•", không dùng markdown hay HTML."""

# Các model hỗ trợ server-side refusal fallback dạng "default"
_FALLBACK_MODELS = ("claude-opus-5", "claude-fable-5", "claude-sonnet-5-5")


def generate_commentary(model: str, payload: dict) -> str | None:
    client = anthropic.Anthropic(timeout=120.0, max_retries=2)
    kwargs: dict = dict(
        model=model,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        output_config={"effort": "medium"},
        messages=[{
            "role": "user",
            "content": "Dữ liệu thị trường hôm nay:\n"
            + json.dumps(payload, ensure_ascii=False, indent=1, default=str),
        }],
    )
    try:
        if model.startswith(_FALLBACK_MODELS):
            resp = client.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs
            )
        else:
            resp = client.messages.create(**kwargs)
    except anthropic.AuthenticationError:
        log.error("ANTHROPIC_API_KEY không hợp lệ — bỏ qua nhận định AI")
        return None
    except anthropic.RateLimitError:
        log.error("Claude API bị giới hạn tốc độ — bỏ qua nhận định AI")
        return None
    except anthropic.APIStatusError as e:
        log.error("Claude API lỗi HTTP %s: %s", e.status_code, e.message)
        return None
    except anthropic.APIConnectionError as e:
        log.error("Không kết nối được Claude API: %s", e)
        return None

    if resp.stop_reason == "refusal":
        log.warning("Claude từ chối yêu cầu: %s", resp.stop_details)
        return None

    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    log.info("Nhận định AI: %d ký tự (model=%s, request_id=%s)", len(text), resp.model, resp._request_id)
    return text or None
