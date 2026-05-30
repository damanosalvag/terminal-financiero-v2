import pytest

from worker.core.financial_math import (
    calculate_breakeven,
    calculate_cagr,
    calculate_dca,
    calculate_real_return,
    calculate_roi,
)


class TestDCA:
    def test_two_lots_known_values(self):
        # 10 shares @ $100 + 5 shares @ $150
        # total_cost = 1000 + 750 = 1750
        # total_shares = 15
        # DCA = 1750 / 15 = 116.6666...
        dca = calculate_dca([(10.0, 100.0), (5.0, 150.0)])
        assert dca == pytest.approx(1750.0 / 15.0, rel=1e-12)
        assert dca == pytest.approx(116.66666666666667, rel=1e-12)

    def test_single_lot(self):
        dca = calculate_dca([(20.0, 250.0)])
        assert dca == 250.0

    def test_three_lots(self):
        # 100@$50 + 50@$75 + 25@$100
        # cost = 5000 + 3750 + 2500 = 11250
        # shares = 175
        # DCA = 11250 / 175 = 64.285714285...
        dca = calculate_dca([(100.0, 50.0), (50.0, 75.0), (25.0, 100.0)])
        assert dca == pytest.approx(11250.0 / 175.0, rel=1e-12)

    def test_fractional_shares(self):
        # 0.5 @ $1000 + 1.5 @ $1200
        # cost = 500 + 1800 = 2300
        # shares = 2.0
        # DCA = 1150.0
        dca = calculate_dca([(0.5, 1000.0), (1.5, 1200.0)])
        assert dca == pytest.approx(1150.0, rel=1e-12)

    def test_no_premature_rounding(self):
        # Three lots that produce a repeating decimal
        # 3 @ $33.33 + 7 @ $66.67
        # cost = 99.99 + 466.69 = 566.68
        # shares = 10
        # DCA = 56.668 exactly
        dca = calculate_dca([(3.0, 33.33), (7.0, 66.67)])
        expected_cost = 3.0 * 33.33 + 7.0 * 66.67
        expected_dca = expected_cost / 10.0
        assert dca == pytest.approx(expected_dca, rel=1e-12)

    def test_empty_raises(self):
        with pytest.raises(ValueError, match="no transactions"):
            calculate_dca([])

    def test_zero_shares_raises(self):
        with pytest.raises(ValueError, match="zero"):
            calculate_dca([(0.0, 100.0)])


class TestBreakeven:
    def test_with_commissions(self):
        # cost=1750, commission=25, shares=15
        # breakeven = 1775 / 15 = 118.3333...
        be = calculate_breakeven(1750.0, 25.0, 15.0)
        assert be == pytest.approx(1775.0 / 15.0, rel=1e-12)

    def test_zero_commissions(self):
        be = calculate_breakeven(10000.0, 0.0, 100.0)
        assert be == 100.0

    def test_precision_preserved(self):
        # cost=5000, commission=50.5, shares=50
        # breakeven = 5050.5 / 50 = 101.01
        be = calculate_breakeven(5000.0, 50.5, 50.0)
        assert be == pytest.approx(101.01, rel=1e-12)

    def test_zero_shares_raises(self):
        with pytest.raises(ValueError, match="zero"):
            calculate_breakeven(1000.0, 10.0, 0.0)


class TestROI:
    def test_profit(self):
        # current=2250, cost=1750
        # abs = 500, pct = (500/1750)*100 = 28.5714...%
        pct, absolute = calculate_roi(2250.0, 1750.0)
        assert absolute == pytest.approx(500.0, rel=1e-12)
        assert pct == pytest.approx((500.0 / 1750.0) * 100.0, rel=1e-12)

    def test_loss(self):
        pct, absolute = calculate_roi(1500.0, 2000.0)
        assert absolute == pytest.approx(-500.0, rel=1e-12)
        assert pct == pytest.approx(-25.0, rel=1e-12)

    def test_breakeven_zero_return(self):
        pct, absolute = calculate_roi(1000.0, 1000.0)
        assert absolute == 0.0
        assert pct == 0.0

    def test_large_gain(self):
        # 10x return
        pct, absolute = calculate_roi(10000.0, 1000.0)
        assert absolute == pytest.approx(9000.0, rel=1e-12)
        assert pct == pytest.approx(900.0, rel=1e-12)

    def test_zero_cost_raises(self):
        with pytest.raises(ValueError, match="zero"):
            calculate_roi(1000.0, 0.0)


class TestCAGR:
    def test_one_year_exactly(self):
        # begin=1000, end=1100, 365 days → CAGR = 10%
        cagr = calculate_cagr(1000.0, 1100.0, 365)
        assert cagr == pytest.approx(0.10, rel=1e-9)

    def test_two_years_exactly(self):
        # begin=1000, end=1210, 730 days → CAGR = 10%
        # 1210/1000 = 1.21, sqrt(1.21) = 1.1, 1.1-1 = 0.1
        cagr = calculate_cagr(1000.0, 1210.0, 730)
        assert cagr == pytest.approx(0.10, rel=1e-9)

    def test_half_year(self):
        # 180 days, begin=1000, end=1050
        # years = 180/365
        # CAGR = (1.05)^(365/180) - 1
        cagr = calculate_cagr(1000.0, 1050.0, 180)
        expected = (1050.0 / 1000.0) ** (365.0 / 180.0) - 1.0
        assert cagr == pytest.approx(expected, rel=1e-12)

    def test_three_years(self):
        # begin=5000, end=6655.05, 1095 days
        # years = 3.0
        # growth = 6655.05/5000 = 1.33101
        # CAGR = 1.33101^(1/3) - 1 ≈ 0.10 (10%)
        cagr = calculate_cagr(5000.0, 6655.05, 1095)
        expected = (6655.05 / 5000.0) ** (1.0 / 3.0) - 1.0
        assert cagr == pytest.approx(expected, rel=1e-9)

    def test_exponent_precision_not_lost(self):
        # Odd holding period to stress precision
        cagr = calculate_cagr(10000.0, 12345.6789, 547)
        years = 547.0 / 365.0
        expected = (12345.6789 / 10000.0) ** (1.0 / years) - 1.0
        assert cagr == pytest.approx(expected, rel=1e-12)

    def test_loss_cagr_is_negative(self):
        cagr = calculate_cagr(1000.0, 900.0, 365)
        assert cagr == pytest.approx(-0.10, rel=1e-9)

    def test_zero_days_raises(self):
        with pytest.raises(ValueError, match="positive"):
            calculate_cagr(1000.0, 1100.0, 0)

    def test_negative_days_raises(self):
        with pytest.raises(ValueError, match="positive"):
            calculate_cagr(1000.0, 1100.0, -30)

    def test_zero_beginning_raises(self):
        with pytest.raises(ValueError, match="positive"):
            calculate_cagr(0.0, 1100.0, 365)

    def test_negative_ending_raises(self):
        with pytest.raises(ValueError, match="negative"):
            calculate_cagr(1000.0, -100.0, 365)


class TestRealReturn:
    def test_positive_inflation(self):
        # nominal=10%, inflation=5%
        # real = (1.10 / 1.05) - 1 = 0.047619...
        real = calculate_real_return(0.10, 0.05)
        assert real == pytest.approx((1.10 / 1.05) - 1.0, rel=1e-12)

    def test_equal_nominal_and_inflation(self):
        # nominal=10%, inflation=10% → real = 0%
        real = calculate_real_return(0.10, 0.10)
        assert real == pytest.approx(0.0, abs=1e-15)

    def test_inflation_exceeds_nominal(self):
        # nominal=5%, inflation=10% → negative real
        real = calculate_real_return(0.05, 0.10)
        expected = (1.05 / 1.10) - 1.0
        assert real == pytest.approx(expected, rel=1e-12)
        assert real < 0.0

    def test_zero_inflation(self):
        # real == nominal when no inflation
        real = calculate_real_return(0.15, 0.0)
        assert real == pytest.approx(0.15, rel=1e-12)

    def test_high_inflation_scenario(self):
        # nominal=20%, inflation=50%
        real = calculate_real_return(0.20, 0.50)
        expected = (1.20 / 1.50) - 1.0
        assert real == pytest.approx(expected, rel=1e-12)
        assert real < 0.0

    def test_deflation(self):
        # inflation=-2% (deflation)
        real = calculate_real_return(0.05, -0.02)
        expected = (1.05 / 0.98) - 1.0
        assert real == pytest.approx(expected, rel=1e-12)
        assert real > 0.05

    def test_minus_one_inflation_raises(self):
        with pytest.raises(ValueError, match="-100%"):
            calculate_real_return(0.10, -1.0)
