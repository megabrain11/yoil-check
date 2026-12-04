"""Text that looks a little like a date but is not one."""

import unittest

from tests.util import check


class FalsePositiveTests(unittest.TestCase):
    def test_plain_decimals(self):
        self.assertEqual(check("평균 점수는 3.7점, 성장률 12.5%입니다"), [])

    def test_decimal_followed_by_other_paren(self):
        self.assertEqual(check("3.7(일부 항목 제외)"), [])

    def test_fraction_without_weekday(self):
        self.assertEqual(check("참석률 3/7, 진행률 1/2"), [])

    def test_paren_il_not_after_date(self):
        self.assertEqual(check("작업량(일) 기준, 5(일) 소요"), [])

    def test_except_sundays(self):
        self.assertEqual(check("7일(일요일 제외) 동안 진행"), [])
        self.assertEqual(check("2027년 3월 1일부터 7일(일요일 제외) 동안"), [])

    def test_zero_is_not_month_or_day(self):
        self.assertEqual(check("0.5(일) 소요"), [])

    def test_urls(self):
        self.assertEqual(check("https://example.com/2027-03-07(월)"), [])
        self.assertEqual(check("www.example.com/news/2027.3.7(월)"), [])
        self.assertEqual(check("[보기](https://example.com/2027/3/7(월))"), [])
        self.assertEqual(check("<http://example.com/3/7(월)>"), [])

    def test_date_after_url_is_still_checked(self):
        found = check("https://example.com/a 2027년 3월 7일(월)")
        self.assertEqual(len(found), 1)

    def test_versions_and_ids(self):
        self.assertEqual(check("v1.2(일) 버전, build-2027.3.7(월)"), [])

    def test_ip_address_and_phone(self):
        self.assertEqual(check("192.168.0.1 / 010-1234-5678 / 02-123-4567"), [])

    def test_time_is_not_a_date(self):
        self.assertEqual(check("14:30(월) 시작"), [])

    def test_iso_datetime(self):
        self.assertEqual(check("2027-03-07T09:00:00+09:00"), [])

    def test_longer_numbers(self):
        self.assertEqual(check("주문번호 12027.3.7(월), 20271-03-07(월)"), [])

    def test_labels_and_percent_after_month_day(self):
        for text in ["평점 4.5(토)", "점유율 3.2(수)%", "그림 2.3(월)", "표 3.8(화)", "식 1.2(월)",
                     "비율 3.2(수)", "Fig. 2.3(월)", "Table 3.8(화)", "제3장 2.3(월)", "3.2(수)％"]:
            with self.subTest(text=text):
                self.assertEqual(check(text, year=2027), [])

    def test_month_day_still_checked_without_label(self):
        self.assertEqual(len(check("회의 3.7(월)", year=2027)), 1)

    def test_month_day_without_weekday_is_ignored(self):
        self.assertEqual(check("3/40 페이지, 13/7 비율, 2.30 버전"), [])


if __name__ == "__main__":
    unittest.main()
