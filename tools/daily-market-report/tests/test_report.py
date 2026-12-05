from datetime import datetime, timedelta, timezone

from assetmind_report.analysis.signals import analyze
from assetmind_report.config import Asset
from assetmind_report.providers.yahoo import PriceSeries, parse_chart
from assetmind_report.report import GoldVnd, build_report, fmt_num
from assetmind_report.telegram import split_message


def _series(closes):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return PriceSeries("GC=F", [start + timedelta(days=i) for i in range(len(closes))], closes)


def test_uptrend_scored_positive():
    a = analyze(Asset("GC=F", "Vàng", "USD/oz"), _series([100 + i for i in range(250)]))
    assert a.score == 5
    assert a.trend == "Tăng mạnh"


def test_downtrend_scored_negative():
    a = analyze(Asset("GC=F", "Vàng", "USD/oz"), _series([400 - i for i in range(250)]))
    assert a.score == -5
    assert a.trend == "Giảm mạnh"


def test_fmt_num_vietnamese_style():
    assert fmt_num(1234567.891, 2) == "1.234.567,89"
    assert fmt_num(None) == "—"


def test_build_report_escapes_html():
    a = analyze(Asset("X", "A<B>", "USD"), _series([100 + i for i in range(60)]))
    msg = build_report([a], GoldVnd(26000, 150e6, 1.2), "• giá <tăng> & ổn", [],
                       datetime(2026, 12, 5, 8, 0, tzinfo=timezone(timedelta(hours=7))))
    assert "A&lt;B&gt;" in msg
    assert "&lt;tăng&gt; &amp; ổn" in msg
    assert "150,00" in msg
    assert "UTC+07" in msg


def test_split_message_respects_limit():
    text = "\n\n".join("x" * 100 for _ in range(100))
    chunks = split_message(text, limit=1000)
    assert all(len(c) <= 1000 for c in chunks)
    assert "".join(c.replace("\n", "") for c in chunks) == text.replace("\n", "")


def test_parse_chart_skips_nulls_and_uses_live_price():
    payload = {"chart": {"result": [{
        "meta": {"regularMarketPrice": 105.0, "regularMarketTime": 1_000_000 + 3600, "currency": "USD"},
        "timestamp": [1_000_000 - 86400 * 2, 1_000_000 - 86400, 1_000_000],
        "indicators": {"quote": [{"close": [100.0, None, 102.0]}]},
    }], "error": None}}
    s = parse_chart("GC=F", payload)
    assert s.closes == [100.0, 105.0]
