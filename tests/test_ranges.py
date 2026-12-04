"""Ranges and lists: day-only ends, month and year crossings."""

import unittest

from tests.util import check, codes, messages


class RangeTests(unittest.TestCase):
    def test_day_only_end_correct(self):
        self.assertEqual(check("2027년 3월 7일(일)~11일(목)"), [])

    def test_day_only_end_wrong(self):
        (found,) = check("2027년 3월 7일(일)~11일(금)")
        self.assertEqual(found.message, "2027년 3월 11일은 목요일입니다(적힌 요일: 금)")
        self.assertEqual(found.column, 16)
        self.assertEqual(found.text, "11일(금)")
        self.assertFalse(found.year_inferred)

    def test_full_end_with_spaces(self):
        self.assertEqual(check("2027년 3월 7일(일) ~ 3월 11일(목)"), [])
        self.assertEqual(codes(check("2027년 3월 7일(일) ~ 3월 11일(수)")), ["weekday-mismatch"])

    def test_numeric_month_day_range(self):
        self.assertEqual(check("3/7(일)~3/11(목)", year=2027), [])
        found = check("3/7(일)~3/11(화)", year=2027)
        self.assertEqual(len(found), 1)
        self.assertIn("3월 11일은 목요일", found[0].message)

    def test_dotted_range(self):
        self.assertEqual(check("2027.3.7(일)~3.11(목)"), [])
        self.assertEqual(codes(check("2027.3.7(일)~3.11(금)")), ["weekday-mismatch"])

    def test_cross_month_full(self):
        self.assertEqual(check("2027년 3월 30일(화)~4월 2일(금)"), [])

    def test_cross_month_day_only(self):
        self.assertEqual(check("2027년 3월 30일(화)~2일(금)"), [])
        (found,) = check("2027년 3월 30일(화)~2일(목)")
        self.assertEqual(found.message, "2027년 4월 2일은 금요일입니다(적힌 요일: 목)")
        self.assertFalse(found.year_inferred)

    def test_cross_year_full(self):
        self.assertEqual(check("2027년 12월 30일(목)~1월 2일(일)"), [])
        (found,) = check("2027년 12월 30일(목)~1월 2일(월)")
        self.assertEqual(
            found.message,
            "2028년 1월 2일은 일요일입니다(적힌 요일: 월) [연도 추정: 범위 앞 날짜의 다음 해로 봄]",
        )
        self.assertEqual(found.year_source, "range")

    def test_cross_year_day_only(self):
        self.assertEqual(check("2027년 12월 30일(목)~2일(일)"), [])
        self.assertIn("2028년 1월 2일은 일요일", check("2027년 12월 30일(목)~2일(토)")[0].message)

    def test_explicit_year_end(self):
        self.assertEqual(check("2027년 12월 30일(목)~2028년 1월 3일(월)"), [])

    def test_fullwidth_and_wave_tildes(self):
        self.assertEqual(check("2027년 3월 7일(일)～11일(목)"), [])
        self.assertEqual(check("2027년 3월 7일(일)〜11일(목)"), [])
        self.assertEqual(codes(check("2027년 3월 7일(일)～11일(일)")), ["weekday-mismatch"])

    def test_hyphen_separator(self):
        self.assertEqual(check("3/7(일)-3/11(목)", year=2027), [])
        self.assertEqual(codes(check("3/7(일) - 3/11(월)", year=2027)), ["weekday-mismatch"])

    def test_buteo_separator(self):
        self.assertEqual(check("2027년 3월 7일(일)부터 11일(목)까지"), [])
        self.assertEqual(codes(check("2027년 3월 7일(일)부터 11일(수)까지")), ["weekday-mismatch"])

    def test_list_of_days(self):
        self.assertEqual(check("2027년 3월 7일(일), 8일(월), 9일(화)"), [])
        self.assertEqual(check("2027년 3월 7일(일)·8일(월) 및 10일(수)"), [])
        found = check("2027년 3월 7일(일), 8일(월), 9일(수)")
        self.assertEqual(messages(found), ["2027년 3월 9일은 화요일입니다(적힌 요일: 수)"])

    def test_list_does_not_roll_month(self):
        self.assertEqual(check("2027년 1월 31일(일), 30일(토)"), [])
        (found,) = check("2027년 1월 31일(일), 30일(금)")
        self.assertIn("2027년 1월 30일은 토요일", found.message)

    def test_range_words_followed_by_duration(self):
        for text in ["2027년 4월 28일(수)부터 5일 동안", "2027년 2월 27일(토)부터 30일 동안 진행",
                     "2027년 2월 27일(토)부터 30일간", "2027년 2월 27일(토)부터 30일씩",
                     "2027년 2월 27일(토)부터 30일 만에", "2027년 2월 27일(토)~30일째",
                     "2027년 2월 27일(토)부터 30일 이내"]:
            with self.subTest(text=text):
                self.assertEqual(check(text), [])

    def test_list_without_weekday_is_not_a_date(self):
        # "30일 동안" is a duration, not February 30.
        self.assertEqual(check("2027년 2월 27일, 30일 동안 진행"), [])

    def test_range_end_can_be_impossible(self):
        found = check("2027년 2월 27일~30일")
        self.assertEqual(codes(found), ["invalid-date"])
        self.assertIn("2027년 2월 30일은 없는 날짜입니다", found[0].message)

    def test_duration_suffix_is_not_a_range_end(self):
        self.assertEqual(check("2027년 2월 27일~30일간 진행"), [])
        self.assertEqual(check("2027년 2월 27일~30일차"), [])

    def test_guessed_year_range_crossing_new_year(self):
        (found,) = check("12월 30일(목)~1월 2일(월)", year=2027)
        self.assertEqual(found.code, "weekday-mismatch")
        self.assertIn("[연도 추정: --year 2027, 범위 앞 날짜의 다음 해로 봄]", found.message)

    def test_range_inherits_inferred_year(self):
        (found,) = check("3월 7일(일)~11일(금)", year=2027)
        self.assertTrue(found.year_inferred)
        self.assertIn("[연도 추정: --year 2027]", found.message)


if __name__ == "__main__":
    unittest.main()
