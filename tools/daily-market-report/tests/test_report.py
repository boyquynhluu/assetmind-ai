from datetime import datetime, timedelta, timezone

from assetmind_report.analysis.signals import analyze
from assetmind_report.config import Asset
from assetmind_report.providers.yahoo import PriceSeries, parse_chart
from assetmind_report.report import MetalView, RealEstateView, build_report, fmt_num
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


def test_build_report_sections_and_escaping():
    gold = analyze(Asset("GC=F", "Vàng", "USD/oz"), _series([100 + i for i in range(60)]))
    stock_up = analyze(Asset("VHM.VN", "VHM", "đ", 0), _series([100 + i for i in range(60)]))
    stock_dn = analyze(Asset("NVL.VN", "A<B", "đ", 0), _series([200 - i for i in range(60)]))
    msg = build_report(
        [MetalView(gold, "🥇", 150e6, 1.2e6)],
        RealEstateView([stock_dn, stock_up]),
        26000,
        "• giá <tăng> & ổn",
        [],
        datetime(2026, 12, 7, 7, 30, tzinfo=timezone(timedelta(hours=7))),
    )
    assert "Thứ Hai, 07/12/2026" in msg
    assert "150,00 triệu đ/lượng" in msg and "▲1.200.000 đ" in msg
    assert "BẤT ĐỘNG SẢN" in msg and "1 mã tăng · 1 mã giảm" in msg
    assert "Mạnh nhất: <b>VHM</b>" in msg
    assert "A&lt;B" in msg and "&lt;tăng&gt; &amp; ổn" in msg
    assert "26.000 đ/USD" in msg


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
