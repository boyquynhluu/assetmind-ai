import pytest

from assetmind_report import telegram


class FakeResp:
    def __init__(self, status, body):
        self.status_code = status
        self._body = body
        self.headers = {"content-type": "application/json"}

    def json(self):
        return self._body


class FakeSession:
    def __init__(self, resp):
        self.resp = resp
        self.calls = []

    def post(self, url, json, timeout):
        self.calls.append((url, json))
        return self.resp

    def get(self, url, timeout):
        self.calls.append((url, None))
        return self.resp


def test_send_message_payload():
    s = FakeSession(FakeResp(200, {"ok": True}))
    telegram.send_message(s, "TOKEN", "-100123", "<b>hi</b>")
    url, body = s.calls[0]
    assert url == "https://api.telegram.org/botTOKEN/sendMessage"
    assert body == {"chat_id": "-100123", "text": "<b>hi</b>", "parse_mode": "HTML",
                    "disable_web_page_preview": True}


def test_send_message_splits_long_text():
    s = FakeSession(FakeResp(200, {"ok": True}))
    text = "\n\n".join("x" * 1000 for _ in range(10))
    telegram.send_message(s, "T", "1", text)
    assert len(s.calls) == 4  # 3 đoạn (3004 ký tự) mỗi tin
    assert all(len(b["text"]) <= telegram.MAX_LEN for _, b in s.calls)


def test_send_message_raises_on_api_error_without_leaking_token():
    s = FakeSession(FakeResp(400, {"ok": False, "description": "Bad Request: chat not found"}))
    with pytest.raises(RuntimeError) as e:
        telegram.send_message(s, "SECRET", "1", "x")
    assert "chat not found" in str(e.value)
    assert "SECRET" not in str(e.value)


def test_check_bot():
    s = FakeSession(FakeResp(200, {"ok": True, "result": {"username": "assetmind_bot"}}))
    assert telegram.check_bot(s, "T") == "assetmind_bot"
    s = FakeSession(FakeResp(401, {"ok": False, "description": "Unauthorized"}))
    with pytest.raises(RuntimeError):
        telegram.check_bot(s, "T")
