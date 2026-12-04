"""Impossible dates and leap years."""

import unittest

from tests.util import check, codes, messages


class InvalidDateTests(unittest.TestCase):
    def test_feb_29_non_leap(self):
        self.assertEqual(
            messages(check("2027년 2월 29일")),
            ["2027년 2월 29일은 없는 날짜입니다(2027년 2월은 28일까지)"],
        )

    def test_feb_29_leap_is_valid(self):
        self.assertEqual(check("2028년 2월 29일(화)"), [])
        self.assertEqual(check("2028-02-29"), [])

    def test_century_leap_rules(self):
        self.assertEqual(codes(check("1900년 2월 29일")), ["invalid-date"])
        self.assertEqual(check("2000년 2월 29일(화)"), [])

    def test_feb_30_without_year(self):
        (found,) = check("2월 30일")
        self.assertEqual(found.message, "2월 30일은 없는 날짜입니다(2월은 29일까지)")
        self.assertNotIn("연도 추정", found.message)

    def test_feb_29_with_inferred_year_shows_note(self):
        (found,) = check("2월 29일", year=2027)
        self.assertEqual(
            found.message,
            "2027년 2월 29일은 없는 날짜입니다(2027년 2월은 28일까지) [연도 추정: --year 2027]",
        )
        self.assertEqual(check("2월 29일", year=2028), [])

    def test_month_13(self):
        self.assertEqual(messages(check("13월 5일")), ["13월 5일은 없는 날짜입니다(달은 1~12월)"])
        self.assertEqual(
            messages(check("2027년 13월 5일")), ["2027년 13월 5일은 없는 날짜입니다(달은 1~12월)"]
        )

    def test_month_and_day_zero(self):
        self.assertEqual(codes(check("0월 5일")), ["invalid-date"])
        self.assertEqual(codes(check("3월 0일")), ["invalid-date"])

    def test_day_31_in_30_day_month(self):
        self.assertEqual(
            messages(check("2027년 4월 31일")),
            ["2027년 4월 31일은 없는 날짜입니다(2027년 4월은 30일까지)"],
        )
        self.assertEqual(messages(check("4월 31일(금)")), ["4월 31일은 없는 날짜입니다(4월은 30일까지)"])

    def test_numeric_forms(self):
        self.assertEqual(codes(check("2027-02-29")), ["invalid-date"])
        self.assertEqual(codes(check("2027.13.1")), ["invalid-date"])
        self.assertEqual(codes(check("2027/4/31")), ["invalid-date"])

    def test_invalid_date_with_weekday_reports_once(self):
        self.assertEqual(codes(check("2027년 2월 29일(월)")), ["invalid-date"])

    def test_thirteenth_month_salary_is_not_a_date(self):
        self.assertEqual(check("13월의 월급을 기다립니다"), [])

    def test_years_outside_range_are_ignored(self):
        self.assertEqual(check("1592년 4월 13일(월)"), [])
        self.assertEqual(check("2100년 1월 1일(월)"), [])


if __name__ == "__main__":
    unittest.main()
