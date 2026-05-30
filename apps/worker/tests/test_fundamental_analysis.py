import math

import pytest

from worker.core.fundamental_analysis import (
    calculate_dcf,
    calculate_graham,
    calculate_pe,
    run_fundamental_analysis,
)


class TestDCF:
    def test_basic_calculation(self):
        dcf = calculate_dcf(100_000_000, 0.05, 0.10)
        assert dcf is not None
        assert dcf == pytest.approx(100_000_000 * 1.05 / 0.05, rel=1e-9)

    def test_financials_sector_returns_none(self):
        assert calculate_dcf(100_000_000, 0.05, 0.10, sector="Financials") is None
        assert calculate_dcf(100_000_000, 0.05, 0.10, sector="financial services") is None
        assert calculate_dcf(100_000_000, 0.05, 0.10, sector="Banks") is None

    def test_tech_sector_allowed(self):
        dcf = calculate_dcf(100_000_000, 0.05, 0.10, sector="Technology")
        assert dcf is not None

    def test_industrials_allowed(self):
        dcf = calculate_dcf(100_000_000, 0.05, 0.10, sector="Industrials")
        assert dcf is not None

    def test_discount_lte_growth_returns_none(self):
        assert calculate_dcf(100_000_000, 0.10, 0.10) is None
        assert calculate_dcf(100_000_000, 0.12, 0.10) is None

    def test_negative_fcf_returns_none(self):
        assert calculate_dcf(-50_000_000, 0.05, 0.10) is None


class TestGraham:
    def test_basic_calculation(self):
        graham = calculate_graham(5.0, 40.0)
        assert graham is not None
        assert graham == pytest.approx(math.sqrt(22.5 * 5.0 * 40.0), rel=1e-9)

    def test_tech_sector_returns_none(self):
        assert calculate_graham(5.0, 40.0, sector="Technology") is None
        assert calculate_graham(5.0, 40.0, sector="tech") is None

    def test_retail_sector_returns_none(self):
        assert calculate_graham(5.0, 40.0, sector="Retail") is None
        assert calculate_graham(5.0, 40.0, sector="Consumer Cyclical") is None

    def test_communication_services_returns_none(self):
        assert calculate_graham(5.0, 40.0, sector="Communication Services") is None

    def test_financials_sector_allowed(self):
        graham = calculate_graham(5.0, 40.0, sector="Financials")
        assert graham is not None

    def test_industrials_allowed(self):
        graham = calculate_graham(5.0, 40.0, sector="Industrials")
        assert graham is not None

    def test_energy_allowed(self):
        graham = calculate_graham(5.0, 40.0, sector="Energy")
        assert graham is not None

    def test_negative_eps_returns_none(self):
        assert calculate_graham(-2.0, 40.0) is None

    def test_negative_book_value_returns_none(self):
        assert calculate_graham(5.0, -10.0) is None


class TestPE:
    def test_basic_calculation(self):
        pe = calculate_pe(150.0, 5.0)
        assert pe is not None
        assert pe == pytest.approx(30.0, rel=1e-9)

    def test_all_sectors_allowed(self):
        assert calculate_pe(150.0, 5.0, sector="Technology") is not None
        assert calculate_pe(150.0, 5.0, sector="Financials") is not None
        assert calculate_pe(150.0, 5.0, sector="Energy") is not None

    def test_zero_eps_returns_none(self):
        assert calculate_pe(150.0, 0.0) is None

    def test_negative_eps(self):
        pe = calculate_pe(150.0, -5.0)
        assert pe is not None
        assert pe < 0.0


class TestRunFundamentalAnalysis:
    def test_tech_sector_no_graham(self):
        result = run_fundamental_analysis(
            sector="Technology",
            price=150.0,
            eps=5.0,
            book_value=40.0,
            free_cash_flow=100_000_000,
        )
        assert result["dcf_value"] is not None
        assert result["pe_ratio"] is not None
        assert result["graham_value"] is None

    def test_financials_no_dcf(self):
        result = run_fundamental_analysis(
            sector="Financials",
            price=50.0,
            eps=4.0,
            book_value=35.0,
            free_cash_flow=80_000_000,
        )
        assert result["dcf_value"] is None
        assert result["pe_ratio"] is not None
        assert result["graham_value"] is not None

    def test_industrials_all_three(self):
        result = run_fundamental_analysis(
            sector="Industrials",
            price=200.0,
            eps=10.0,
            book_value=80.0,
            free_cash_flow=500_000_000,
        )
        assert result["dcf_value"] is not None
        assert result["pe_ratio"] is not None
        assert result["graham_value"] is not None

    def test_energy_all_three(self):
        result = run_fundamental_analysis(
            sector="Energy",
            price=100.0,
            eps=8.0,
            book_value=60.0,
            free_cash_flow=200_000_000,
        )
        assert result["dcf_value"] is not None
        assert result["pe_ratio"] is not None
        assert result["graham_value"] is not None

    def test_missing_data_produces_nones(self):
        result = run_fundamental_analysis(sector="Technology")
        assert result["dcf_value"] is None
        assert result["pe_ratio"] is None
        assert result["graham_value"] is None

    def test_sector_preserved_in_output(self):
        result = run_fundamental_analysis(sector="Technology", price=100.0, eps=5.0)
        assert result["sector"] == "Technology"
