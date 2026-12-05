import math

import pytest

from assetmind_report.analysis import indicators as ind


def test_pct_change():
    assert ind.pct_change([100, 110], 1) == pytest.approx(10.0)
    assert ind.pct_change([100], 1) is None


def test_sma():
    assert ind.sma([1, 2, 3, 4], 2) == 3.5
    assert ind.sma([1], 2) is None


def test_rsi_extremes():
    up = [float(i) for i in range(1, 40)]
    down = list(reversed(up))
    assert ind.rsi(up) == 100.0
    assert ind.rsi(down) == pytest.approx(0.0)
    assert ind.rsi([1.0] * 20) == 50.0


def test_rsi_known_value():
    # Dữ liệu kinh điển của Wilder/StockCharts: RSI(14) đầu tiên ≈ 70.46
    closes = [44.34, 44.09, 44.15, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84,
              46.08, 45.89, 46.03, 45.61, 46.28, 46.28]
    assert ind.rsi(closes, 14) == pytest.approx(70.46, abs=0.1)


def test_volatility_constant_series_is_zero():
    assert ind.annualized_volatility([100.0] * 40) == 0.0


def test_volatility_positive():
    closes = [100 * math.exp(0.01 * ((-1) ** i)) for i in range(40)]
    assert ind.annualized_volatility(closes) > 0


def test_max_drawdown():
    assert ind.max_drawdown([100, 120, 90, 130]) == pytest.approx(-25.0)
    assert ind.max_drawdown([1, 2, 3]) == 0.0


def test_range_position():
    assert ind.range_position([10, 20, 15], 3) == pytest.approx(50.0)
    assert ind.range_position([5, 5], 2) is None
