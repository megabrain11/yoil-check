"""Bundled holiday data, the substitute-holiday rule, holiday and past warnings."""

import datetime as dt
import unittest

from yoil_check import holidays as H
from tests.util import check, codes, messages

D = dt.date


def substitute_holidays(base):
    """Apply 관공서의 공휴일에 관한 규정 제3조 (2026-04-30 개정) to base holidays.

    ``base`` maps date -> (name, kind). Kinds follow 제2조 numbers:
    "national"(2호), "newyear"(3호), "seol"(4호), "buddha"(5호), "labor"(6호),
    "children"(7호), "memorial"(8호), "chuseok"(9호), "christmas"(10호), "election"(10의2호).
    """
    sat_sun_kinds = {"national", "buddha", "labor", "children", "christmas"}  # 제1항 제1호
    sunday_kinds = {"seol", "chuseok"}  # 제1항 제2호
    overlap_kinds = sat_sun_kinds | sunday_kinds  # 제1항 제3호
    rule_kinds = overlap_kinds | {"newyear", "memorial"}  # 제2호~제10호
    years = {d.year for d in base}
    holiday_days = set(base)
    for year in years:
        day = D(year, 1, 1)
        while day.year == year:
            if day.weekday() == 6:
                holiday_days.add(day)
            day += dt.timedelta(days=1)
    per_day = {}
    for day, (_, kind) in base.items():
        per_day.setdefault(day, []).append(kind)
    result = {}
    for day in sorted(base):
        name, kind = base[day]
        others = [k for k in per_day[day] if k != kind]
        triggered = (
            (kind in sat_sun_kinds and day.weekday() >= 5)
            or (kind in sunday_kinds and day.weekday() == 6)
            or (kind in overlap_kinds and day.weekday() < 5 and any(k in rule_kinds for k in others))
        )
        if not triggered:
            continue
        sub = day + dt.timedelta(days=1)
        # 제1항: first following non-holiday; 제2항: skip other substitutes; 제3항: not Saturday.
        while sub in holiday_days or sub.weekday() == 5:
            sub += dt.timedelta(days=1)
        holiday_days.add(sub)
        result[sub] = name
    return result


BASE_2026 = {
    D(2026, 1, 1): ("1월 1일", "newyear"),
    D(2026, 2, 16): ("설날", "seol"), D(2026, 2, 17): ("설날", "seol"), D(2026, 2, 18): ("설날", "seol"),
    D(2026, 3, 1): ("3·1절", "national"),
    D(2026, 5, 1): ("노동절", "labor"),
    D(2026, 5, 5): ("어린이날", "children"),
    D(2026, 5, 24): ("부처님 오신 날", "buddha"),
    D(2026, 6, 3): ("전국동시지방선거", "election"),
    D(2026, 6, 6): ("현충일", "memorial"),
    D(2026, 7, 17): ("제헌절", "national"),
    D(2026, 8, 15): ("광복절", "national"),
    D(2026, 9, 24): ("추석", "chuseok"), D(2026, 9, 25): ("추석", "chuseok"), D(2026, 9, 26): ("추석", "chuseok"),
    D(2026, 10, 3): ("개천절", "national"),
    D(2026, 10, 9): ("한글날", "national"),
    D(2026, 12, 25): ("기독탄신일", "christmas"),
}
BASE_2027 = {
    D(2027, 1, 1): ("1월 1일", "newyear"),
    D(2027, 2, 6): ("설날", "seol"), D(2027, 2, 7): ("설날", "seol"), D(2027, 2, 8): ("설날", "seol"),
    D(2027, 3, 1): ("3·1절", "national"),
    D(2027, 5, 1): ("노동절", "labor"),
    D(2027, 5, 5): ("어린이날", "children"),
    D(2027, 5, 13): ("부처님 오신 날", "buddha"),
    D(2027, 6, 6): ("현충일", "memorial"),
    D(2027, 7, 17): ("제헌절", "national"),
    D(2027, 8, 15): ("광복절", "national"),
    D(2027, 9, 14): ("추석", "chuseok"), D(2027, 9, 15): ("추석", "chuseok"), D(2027, 9, 16): ("추석", "chuseok"),
    D(2027, 10, 3): ("개천절", "national"),
    D(2027, 10, 9): ("한글날", "national"),
    D(2027, 12, 25): ("기독탄신일", "christmas"),
}


class BundledDataTests(unittest.TestCase):
    def test_only_verified_years(self):
        self.assertEqual(H.bundled_years(), frozenset({2026, 2027}))

    def test_counts(self):
        table = H.bundled_holidays()
        self.assertEqual(sum(1 for d in table if d.year == 2026), 22)
        self.assertEqual(sum(1 for d in table if d.year == 2027), 24)

    def test_substitute_rule_matches_bundled_data(self):
        table = H.bundled_holidays()
        for year, base in ((2026, BASE_2026), (2027, BASE_2027)):
            with self.subTest(year=year):
                expected = set(base) | set(substitute_holidays(base))
                self.assertEqual({d for d in table if d.year == year}, expected)
                for sub in substitute_holidays(base):
                    self.assertTrue(table[sub].startswith("대체공휴일("), table[sub])

    def test_substitutes_are_weekdays(self):
        for day, name in H.bundled_holidays().items():
            if name.startswith("대체공휴일"):
                self.assertLess(day.weekday(), 5, day)

    def test_labor_day_and_constitution_day_2026(self):
        table = H.bundled_holidays()
        self.assertEqual(table[D(2026, 5, 1)], "노동절")
        self.assertEqual(table[D(2026, 7, 17)], "제헌절")


class HolidayFileTests(unittest.TestCase):
    def test_parse_lines(self):
        table = H.parse_holiday_lines(
            ["﻿# 회사 휴일", "", "2028-01-03 창립기념일", "2028-01-04", "  2028-01-05\t워크숍 휴무  "]
        )
        self.assertEqual(table, {
            D(2028, 1, 3): "창립기념일", D(2028, 1, 4): "휴일", D(2028, 1, 5): "워크숍 휴무",
        })

    def test_bad_line(self):
        with self.assertRaises(H.HolidayFileError) as ctx:
            H.parse_holiday_lines(["2028-01-03", "2028/01/04 휴무"], source="h.txt")
        self.assertIn("h.txt:2:", str(ctx.exception))

    def test_impossible_date_in_file(self):
        with self.assertRaises(H.HolidayFileError):
            H.parse_holiday_lines(["2027-02-29 없는 날"])

    def test_merge_names(self):
        merged = H.merge_holidays({D(2027, 5, 5): "어린이날"}, {D(2027, 5, 5): "회사 휴무"})
        self.assertEqual(merged[D(2027, 5, 5)], "어린이날 · 회사 휴무")


class HolidayWarningTests(unittest.TestCase):
    def test_off_by_default(self):
        self.assertEqual(check("2027년 5월 3일(월)"), [])

    def test_substitute_holiday_warning(self):
        (found,) = check("2027년 5월 3일(월)", holidays=True)
        self.assertEqual((found.code, found.severity), ("holiday", "warning"))
        self.assertEqual(found.message, "2027년 5월 3일은 공휴일입니다(대체공휴일(노동절))")

    def test_weekday_error_and_holiday_warning(self):
        self.assertEqual(codes(check("2027년 5월 1일(금)", holidays=True)), ["weekday-mismatch", "holiday"])

    def test_holiday_without_weekday(self):
        self.assertEqual(codes(check("2026-06-03", holidays=True)), ["holiday"])

    def test_extra_holidays(self):
        found = check("2028년 1월 3일(월)", extra_holidays={D(2028, 1, 3): "창립기념일"})
        self.assertEqual(messages(found), ["2028년 1월 3일은 공휴일입니다(창립기념일)"])

    def test_extra_holidays_also_use_bundled_data(self):
        found = check("2027년 5월 3일(월)", extra_holidays={D(2028, 1, 3): "창립기념일"})
        self.assertEqual(codes(found), ["holiday"])

    def test_unknown_year_gives_no_warning(self):
        self.assertEqual(check("2028년 1월 1일(토)", holidays=True), [])

    def test_inferred_year_note(self):
        (found,) = check("# 2027년\n10월 11일(월)", holidays=True)
        self.assertEqual(found.message, "2027년 10월 11일은 공휴일입니다(대체공휴일(한글날)) [연도 추정: 1행의 2027년]")


class PastWarningTests(unittest.TestCase):
    def test_off_by_default(self):
        self.assertEqual(check("2026년 3월 7일(토)"), [])

    def test_past_date(self):
        (found,) = check("2026년 3월 7일(토)", past=True)
        self.assertEqual((found.code, found.severity), ("past-date", "warning"))
        self.assertEqual(found.message, "2026년 3월 7일은 기준일(2026-12-05)보다 이전 날짜입니다")

    def test_today_and_future_are_not_past(self):
        self.assertEqual(check("2026년 12월 5일(토), 2027-01-04(월)", past=True), [])

    def test_past_with_inferred_year(self):
        (found,) = check("3월 7일(토)", past=True)
        self.assertIn("[연도 추정: 기준일 2026-12-05의 연도]", found.message)


if __name__ == "__main__":
    unittest.main()
