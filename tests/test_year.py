"""Year inference: written > nearest earlier year in the document > --year > today."""

import datetime as dt
import unittest

from tests.util import check, codes


class YearInferenceTests(unittest.TestCase):
    def test_written_year_wins_over_context(self):
        self.assertEqual(check("2026년 계획\n2027년 3월 7일(일)", year=2025), [])

    def test_preceding_year_in_document(self):
        self.assertEqual(check("# 2027년 일정\n\n3월 7일(일)"), [])
        (found,) = check("# 2027년 일정\n\n3월 7일(월)")
        self.assertEqual(
            found.message, "2027년 3월 7일은 일요일입니다(적힌 요일: 월) [연도 추정: 1행의 2027년]"
        )
        self.assertEqual((found.year_inferred, found.year_source), (True, "document"))

    def test_nearest_preceding_year(self):
        self.assertEqual(check("2026년 결산\n2027년 계획\n3월 7일(일)"), [])

    def test_year_on_same_line_before_date(self):
        self.assertEqual(check("2027년 상반기: 3월 7일(일)"), [])

    def test_year_after_date_does_not_count(self):
        (found,) = check("3월 7일(일) 행사는 2027년에도 열립니다")
        self.assertEqual(found.year, 2026)
        self.assertEqual(found.year_source, "today")

    def test_option_year_when_document_has_none(self):
        self.assertEqual(check("3월 7일(일)", year=2027), [])
        (found,) = check("3월 7일(월)", year=2027)
        self.assertEqual(found.year_source, "option")
        self.assertIn("[연도 추정: --year 2027]", found.message)

    def test_document_year_beats_option(self):
        self.assertEqual(check("2027년\n3월 7일(일)", year=2026), [])

    def test_today_year_fallback(self):
        self.assertEqual(check("3월 7일(일)", today=dt.date(2027, 1, 1)), [])
        (found,) = check("3월 7일(월)", today=dt.date(2027, 1, 1))
        self.assertEqual(found.year_source, "today")
        self.assertIn("[연도 추정: 기준일 2027-01-01의 연도]", found.message)

    def test_numeric_date_sets_context(self):
        self.assertEqual(check("2027.1.4(월) 시작\n3월 7일(일)"), [])

    def test_range_end_written_year_sets_context(self):
        text = "2027년 12월 30일(목)~2028.1.3(월)\n1월 5일(수)"
        self.assertEqual(check(text), [])

    def test_year_inside_url_ignored(self):
        self.assertEqual(check("자료: https://example.com/2025년/\n3월 7일(일)", year=2027), [])

    def test_year_inside_code_block_ignored(self):
        self.assertEqual(check("```\n2025년\n```\n3월 7일(일)", year=2027), [])

    def test_option_year_out_of_range(self):
        with self.assertRaises(ValueError):
            check("3월 7일(일)", year=1800)

    def test_each_file_starts_fresh(self):
        check("2025년", path="a.md")
        self.assertEqual(codes(check("3월 7일(일)", year=2027, path="b.md")), [])


if __name__ == "__main__":
    unittest.main()
