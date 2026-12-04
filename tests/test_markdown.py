"""Code blocks, suppression comments, BOM and line endings."""

import unittest

from tests.util import check, codes


class CodeBlockTests(unittest.TestCase):
    def test_fenced_code_skipped_by_default(self):
        self.assertEqual(check("```\n2027년 3월 7일(월)\n```"), [])

    def test_include_code(self):
        found = check("```text\n2027년 3월 7일(월)\n```", include_code=True)
        self.assertEqual(codes(found), ["weekday-mismatch"])
        self.assertEqual(found[0].line, 2)

    def test_tilde_fence(self):
        self.assertEqual(check("~~~\n2027년 3월 7일(월)\n~~~"), [])

    def test_shorter_fence_does_not_close(self):
        self.assertEqual(check("````\n```\n2027년 3월 7일(월)\n````"), [])

    def test_unclosed_fence_runs_to_end(self):
        self.assertEqual(check("```\n2027년 3월 7일(월)\n\n3월 8일(화)"), [])

    def test_line_numbers_after_fence(self):
        found = check("```\nx\n```\n2027년 3월 7일(월)")
        self.assertEqual(found[0].line, 4)

    def test_plain_text_does_not_skip_fences(self):
        self.assertEqual(len(check("~~~~~~~~\n2027년 3월 7일(월)", markdown=False)), 1)
        self.assertEqual(len(check("```\n2027년 3월 7일(월)\n```", markdown=False)), 1)

    def test_inline_code_is_checked(self):
        self.assertEqual(codes(check("`2027년 3월 7일(월)`")), ["weekday-mismatch"])


class SuppressionTests(unittest.TestCase):
    def test_disable_line_html_comment(self):
        self.assertEqual(check("2027년 3월 7일(월) <!-- yoil-check: disable-line -->"), [])

    def test_disable_line_hash_comment(self):
        self.assertEqual(check("2027년 3월 7일(월)  # yoil-check: disable-line"), [])

    def test_disable_next_line(self):
        text = "<!-- yoil-check: disable-next-line -->\n2027년 3월 7일(월)\n2027년 3월 8일(화)"
        found = check(text)
        self.assertEqual([f.line for f in found], [3])

    def test_disable_next_line_keeps_own_line(self):
        text = "2027년 3월 7일(월) <!-- yoil-check: disable-next-line -->\n2027년 3월 8일(화)"
        self.assertEqual([f.line for f in check(text)], [1])

    def test_disable_enable_region(self):
        text = ("2027년 3월 7일(월)\n<!-- yoil-check: disable -->\n| 2027년 3월 8일(화) |\n"
                "2027년 3월 9일(수)\n<!-- yoil-check: enable -->\n2027년 3월 10일(목)")
        self.assertEqual([f.line for f in check(text)], [1, 6])

    def test_disable_region_without_enable_runs_to_end(self):
        self.assertEqual(check("# yoil-check: disable\n2027년 3월 7일(월)\n2027년 3월 8일(화)"), [])

    def test_disable_line_is_not_a_region(self):
        text = "2027년 3월 7일(월) <!-- yoil-check: disable-line -->\n2027년 3월 8일(화)"
        self.assertEqual([f.line for f in check(text)], [2])

    def test_suppressed_line_still_sets_year(self):
        text = "2027년 계획 <!-- yoil-check: disable-line -->\n3월 7일(일)"
        self.assertEqual(check(text, year=2026), [])


class TextShapeTests(unittest.TestCase):
    def test_bom(self):
        found = check("﻿2027년 3월 7일(월)")
        self.assertEqual((found[0].line, found[0].column), (1, 1))

    def test_crlf_and_cr(self):
        self.assertEqual(check("a\r\n2027년 3월 7일(월)\r\n")[0].line, 2)
        self.assertEqual(check("a\rb\r2027년 3월 7일(월)")[0].line, 3)

    def test_empty_text(self):
        self.assertEqual(check(""), [])


if __name__ == "__main__":
    unittest.main()
