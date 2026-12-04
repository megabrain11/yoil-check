"""Every supported date form, with right and wrong weekdays."""

import unittest

from tests.util import check, codes, messages


class KoreanFormTests(unittest.TestCase):
    def test_full_paren_correct(self):
        self.assertEqual(check("2027년 3월 7일(일)"), [])

    def test_full_paren_wrong(self):
        found = check("2027년 3월 7일(월)")
        self.assertEqual(codes(found), ["weekday-mismatch"])
        self.assertEqual(found[0].message, "2027년 3월 7일은 일요일입니다(적힌 요일: 월)")
        self.assertEqual(found[0].severity, "error")

    def test_space_before_long_paren(self):
        self.assertEqual(check("2027년 3월 7일 (일요일)"), [])
        self.assertEqual(codes(check("2027년 3월 7일 (토요일)")), ["weekday-mismatch"])

    def test_long_weekday_in_paren_reports_short_char(self):
        found = check("2027년 3월 7일(월요일)")
        self.assertEqual(found[0].message, "2027년 3월 7일은 일요일입니다(적힌 요일: 월)")

    def test_bare_long_weekday(self):
        self.assertEqual(check("2027년 3월 7일 일요일"), [])
        self.assertEqual(codes(check("2027년 3월 7일 월요일에 만나요")), ["weekday-mismatch"])

    def test_no_spaces(self):
        self.assertEqual(check("2027년3월7일(일)"), [])
        self.assertEqual(codes(check("2027년3월7일(월)")), ["weekday-mismatch"])

    def test_month_day_only(self):
        self.assertEqual(check("3월 7일(일)", year=2027), [])
        self.assertEqual(codes(check("3월 7일(월)", year=2027)), ["weekday-mismatch"])

    def test_month_day_bare_long(self):
        self.assertEqual(check("12월 7일 월요일", year=2026), [])
        self.assertEqual(codes(check("12월 7일 화요일", year=2026)), ["weekday-mismatch"])

    def test_fullwidth_parens(self):
        self.assertEqual(check("2027년 3월 7일（일）"), [])
        self.assertEqual(codes(check("2027년 3월 7일（월）")), ["weekday-mismatch"])
        self.assertEqual(codes(check("2027년 3월 7일 （월요일）")), ["weekday-mismatch"])

    def test_fullwidth_space_and_inner_spaces(self):
        self.assertEqual(codes(check("2027년 3월 7일　(월)")), ["weekday-mismatch"])
        self.assertEqual(codes(check("2027년 3월 7일( 월 )")), ["weekday-mismatch"])

    def test_no_weekday_no_finding(self):
        self.assertEqual(check("2027년 3월 7일에 만나요"), [])


class NumericFormTests(unittest.TestCase):
    def test_dotted(self):
        self.assertEqual(check("2027.3.7(일)"), [])
        self.assertEqual(codes(check("2027.3.7(월)")), ["weekday-mismatch"])

    def test_dotted_with_spaces_and_trailing_dot(self):
        self.assertEqual(check("2027. 3. 7.(일)"), [])
        self.assertEqual(codes(check("2027. 3. 7.(토)")), ["weekday-mismatch"])
        self.assertEqual(codes(check("2027. 3. 7. (월요일)")), ["weekday-mismatch"])

    def test_dotted_zero_padded(self):
        self.assertEqual(check("2027.03.07(일)"), [])

    def test_dashed(self):
        self.assertEqual(check("2027-03-07(일)"), [])
        self.assertEqual(codes(check("2027-03-07(월)")), ["weekday-mismatch"])

    def test_dashed_bare_long(self):
        self.assertEqual(codes(check("2027-03-07 월요일")), ["weekday-mismatch"])

    def test_slashed(self):
        self.assertEqual(check("2027/3/7(일)"), [])
        self.assertEqual(codes(check("2027/3/7(화)")), ["weekday-mismatch"])

    def test_month_day_slash(self):
        self.assertEqual(check("3/7(일)", year=2027), [])
        self.assertEqual(codes(check("3/7(월)", year=2027)), ["weekday-mismatch"])

    def test_month_day_dot(self):
        self.assertEqual(check("3.7(일)", year=2027), [])
        self.assertEqual(codes(check("3.7.(월)", year=2027)), ["weekday-mismatch"])
        self.assertEqual(codes(check("3. 7.(월)", year=2027)), ["weekday-mismatch"])


class FindingFieldTests(unittest.TestCase):
    def test_position_and_text(self):
        (found,) = check("일정: 2027년 3월 7일(월) 확인")
        self.assertEqual((found.line, found.column, found.end_column), (1, 5, 19))
        self.assertEqual(found.text, "2027년 3월 7일(월)")
        self.assertEqual((found.weekday_written, found.weekday_actual), ("월", "일"))
        self.assertEqual((found.year, found.month, found.day), (2027, 3, 7))

    def test_several_dates_on_one_line(self):
        found = check("2027년 3월 7일(월), 그리고 2027.3.9(수) 회의")
        self.assertEqual(messages(found), [
            "2027년 3월 7일은 일요일입니다(적힌 요일: 월)",
            "2027년 3월 9일은 화요일입니다(적힌 요일: 수)",
        ])

    def test_format_and_to_dict(self):
        (found,) = check("\n2027-03-07(월)", path="a.md")
        self.assertEqual(found.format(), "a.md:2:1: error: 2027년 3월 7일은 일요일입니다(적힌 요일: 월)")
        data = found.to_dict()
        self.assertEqual(data["date"], "2027-03-07")
        self.assertEqual(data["code"], "weekday-mismatch")
        self.assertFalse(data["year_inferred"])
        self.assertEqual(data["year_source"], "written")


if __name__ == "__main__":
    unittest.main()
