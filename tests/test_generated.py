"""Cross-check weekday logic against datetime for every day of 2024-2030."""

import datetime as dt
import unittest

from yoil_check import WEEKDAY_CHARS
from tests.util import check

FORMATS = {
    "korean": lambda d, w: f"{d.year}년 {d.month}월 {d.day}일({w})",
    "korean-long-bare": lambda d, w: f"{d.year}년 {d.month}월 {d.day}일 {w}요일",
    "dotted": lambda d, w: f"{d.year}. {d.month}. {d.day}.({w})",
    "dashed": lambda d, w: f"{d:%Y-%m-%d}({w}요일)",
    "slashed": lambda d, w: f"{d.year}/{d.month}/{d.day}（{w}）",
}


def all_days():
    day = dt.date(2024, 1, 1)
    while day.year <= 2030:
        yield day
        day += dt.timedelta(days=1)


DAYS = list(all_days())


class GeneratedWeekdayTests(unittest.TestCase):
    def test_day_count(self):
        self.assertEqual(len(DAYS), 2557)

    def _correct(self, fmt):
        text = "\n".join(FORMATS[fmt](d, WEEKDAY_CHARS[d.weekday()]) for d in DAYS)
        self.assertEqual(check(text), [])

    def _wrong(self, fmt, shift):
        text = "\n".join(FORMATS[fmt](d, WEEKDAY_CHARS[(d.weekday() + shift) % 7]) for d in DAYS)
        found = check(text)
        self.assertEqual(len(found), len(DAYS))
        for day, finding in zip(DAYS, found):
            actual = WEEKDAY_CHARS[day.weekday()]
            written = WEEKDAY_CHARS[(day.weekday() + shift) % 7]
            self.assertEqual(finding.code, "weekday-mismatch")
            self.assertEqual(finding.date, day)
            self.assertEqual(
                finding.message,
                f"{day.year}년 {day.month}월 {day.day}일은 {actual}요일입니다(적힌 요일: {written})",
            )

    def test_korean_correct(self):
        self._correct("korean")

    def test_korean_wrong(self):
        self._wrong("korean", 1)

    def test_korean_long_bare_correct(self):
        self._correct("korean-long-bare")

    def test_korean_long_bare_wrong(self):
        self._wrong("korean-long-bare", 3)

    def test_dotted_correct(self):
        self._correct("dotted")

    def test_dotted_wrong(self):
        self._wrong("dotted", 6)

    def test_dashed_correct(self):
        self._correct("dashed")

    def test_dashed_wrong(self):
        self._wrong("dashed", 2)

    def test_slashed_correct(self):
        self._correct("slashed")

    def test_slashed_wrong(self):
        self._wrong("slashed", 5)

    def test_month_day_with_option_year(self):
        for year in range(2024, 2031):
            days = [d for d in DAYS if d.year == year]
            with self.subTest(year=year):
                ok = "\n".join(f"{d.month}/{d.day}({WEEKDAY_CHARS[d.weekday()]})" for d in days)
                self.assertEqual(check(ok, year=year), [])
                bad = "\n".join(f"{d.month}월 {d.day}일({WEEKDAY_CHARS[(d.weekday() + 4) % 7]})" for d in days)
                self.assertEqual(len(check(bad, year=year)), len(days))

    def test_every_day_range_with_day_only_end(self):
        # "M월 D일(요)~D+1일(요)" for every day whose next day is in the same month.
        lines = []
        for d in DAYS:
            nxt = d + dt.timedelta(days=1)
            if nxt.month == d.month:
                lines.append(
                    f"{d.year}년 {d.month}월 {d.day}일({WEEKDAY_CHARS[d.weekday()]})"
                    f"~{nxt.day}일({WEEKDAY_CHARS[nxt.weekday()]})"
                )
        self.assertEqual(check("\n".join(lines)), [])


if __name__ == "__main__":
    unittest.main()
