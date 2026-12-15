"""Tests for fox.py core functions."""

import os
import sys

# Add SOURCE to path so we can import fox
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "SOURCE"))

import fox


class TestNormalizeDate:
    """Tests for normalize_date function."""

    def test_mm_yy(self):
        assert fox.normalize_date("01/20") == "01/20"
        assert fox.normalize_date("12/99") == "12/99"
        assert fox.normalize_date("03/15") == "03/15"

    def test_mm_dash_yy(self):
        assert fox.normalize_date("01-20") == "01/20"
        assert fox.normalize_date("12-99") == "12/99"

    def test_single_digit_month(self):
        assert fox.normalize_date("1/20") == "01/20"
        assert fox.normalize_date("9/20") == "09/20"

    def test_spanish_month_abbreviations(self):
        assert fox.normalize_date("ENE/20") == "01/20"
        assert fox.normalize_date("FEB/20") == "02/20"
        assert fox.normalize_date("MAR/20") == "03/20"
        assert fox.normalize_date("ABR/20") == "04/20"
        assert fox.normalize_date("MAY/20") == "05/20"
        assert fox.normalize_date("JUN/20") == "06/20"
        assert fox.normalize_date("JUL/20") == "07/20"
        assert fox.normalize_date("AGO/20") == "08/20"
        assert fox.normalize_date("SEP/20") == "09/20"
        assert fox.normalize_date("OCT/20") == "10/20"
        assert fox.normalize_date("NOV/20") == "11/20"
        assert fox.normalize_date("DIC/20") == "12/20"

    def test_invalid_month(self):
        try:
            fox.normalize_date("13/20")
            assert False, "Should have raised ValueError"
        except ValueError:
            pass

        try:
            fox.normalize_date("XYZ/20")
            assert False, "Should have raised ValueError"
        except ValueError:
            pass

    def test_invalid_format(self):
        try:
            fox.normalize_date("2020")
            assert False, "Should have raised ValueError"
        except ValueError:
            pass


class TestNormalizeNumber:
    """Tests for normalize_number function."""

    def test_simple_number(self):
        assert fox.normalize_number("100") == 100.0
        assert fox.normalize_number("0") == 0.0
        assert fox.normalize_number("3.14") == 3.14

    def test_spanish_thousands_separator(self):
        # In Spanish format, . is thousands separator and , is decimal
        assert fox.normalize_number("1.000") == 1000.0
        assert fox.normalize_number("1.234.567") == 1234567.0

    def test_spanish_decimal_separator(self):
        # When no thousands separator, , is decimal
        assert fox.normalize_number("3,14") == 3.14
        assert fox.normalize_number("0,5") == 0.5

    def test_mixed_format(self):
        # Both , and . means . is thousands, , is decimal
        assert fox.normalize_number("1.234,56") == 1234.56
        assert fox.normalize_number("12.345.678,90") == 12345678.90


class TestSortByMonth:
    """Tests for sort_by_month function."""

    def test_sort_chronological(self):
        rows = [("03/20", 100), ("01/20", 50), ("02/20", 75)]
        result = fox.sort_by_month(rows)
        assert result == [("01/20", 50), ("02/20", 75), ("03/20", 100)]

    def test_multiple_years(self):
        rows = [("01/21", 100), ("01/20", 50), ("01/22", 75)]
        result = fox.sort_by_month(rows)
        assert result == [("01/20", 50), ("01/21", 100), ("01/22", 75)]

    def test_empty_list(self):
        assert fox.sort_by_month([]) == []


class TestFormatMoney:
    """Tests for format_money function."""

    def test_format_money(self):
        assert fox.format_money(1000) == "$1.000,00"
        assert fox.format_money(0) == "$0,00"
        assert fox.format_money(1234.56) == "$1.234,56"


if __name__ == "__main__":
    import pytest
    pytest.main([__file__])
