"""Command line: output formats, exit codes, files, directories, stdin, encodings."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from yoil_check import __version__
from yoil_check.cli import decode_bytes, InputError, main

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAD = "# 2027년 일정\n\n- 워크숍: 3월 7일(월)\n- 마감: 2027-02-29\n"
GOOD = "# 2027년 일정\n\n- 워크숍: 3월 7일(일)\n"


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(list(argv))
        except SystemExit as exc:  # argparse
            code = exc.code
    return code, out.getvalue(), err.getvalue()


class CliTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="yoil-check-test-")

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def write(self, name, content, encoding="utf-8"):
        path = os.path.join(self.tmp, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        data = content if isinstance(content, bytes) else content.encode(encoding)
        with open(path, "wb") as handle:
            handle.write(data)
        return path


class ExitCodeTests(CliTestCase):
    def test_clean_file_exit_0(self):
        code, out, err = run("--today", "2026-12-05", self.write("ok.md", GOOD))
        self.assertEqual((code, out), (0, ""))
        self.assertIn("문제 없음", err)

    def test_errors_exit_1_and_text_format(self):
        path = self.write("bad.md", BAD)
        code, out, err = run("--today", "2026-12-05", path)
        self.assertEqual(code, 1)
        self.assertEqual(out.splitlines(), [
            f"{path}:3:8: error: 2027년 3월 7일은 일요일입니다(적힌 요일: 월) [연도 추정: 1행의 2027년]",
            f"{path}:4:7: error: 2027년 2월 29일은 없는 날짜입니다(2027년 2월은 28일까지)",
        ])
        self.assertIn("오류 2건", err)

    def test_missing_file_exit_2(self):
        code, out, err = run(os.path.join(self.tmp, "nope.md"))
        self.assertEqual(code, 2)
        self.assertIn("파일이나 폴더가 없습니다", err)

    def test_missing_file_still_reports_other_findings(self):
        code, out, _ = run(self.write("bad.md", BAD), os.path.join(self.tmp, "nope.md"))
        self.assertEqual(code, 2)
        self.assertEqual(len(out.splitlines()), 2)

    def test_no_paths_is_usage_error(self):
        code, _, err = run()
        self.assertEqual(code, 2)
        self.assertIn("usage", err.lower())

    def test_bad_options_are_usage_errors(self):
        self.assertEqual(run("--year", "1800", "x.md")[0], 2)
        self.assertEqual(run("--today", "2026/12/05", "x.md")[0], 2)
        self.assertEqual(run("--format", "xml", "x.md")[0], 2)

    def test_fail_on_warning(self):
        path = self.write("h.md", "2027년 5월 3일(월) 휴무")
        self.assertEqual(run("--holidays", path)[0], 0)
        self.assertEqual(run("--holidays", "--fail-on", "warning", path)[0], 1)

    def test_fail_on_never(self):
        self.assertEqual(run("--fail-on", "never", self.write("bad.md", BAD))[0], 0)

    def test_quiet(self):
        code, out, err = run("--quiet", self.write("bad.md", BAD))
        self.assertEqual((code, out, err), (1, "", ""))

    def test_version(self):
        code, out, _ = run("--version")
        self.assertEqual(code, 0)
        self.assertIn(__version__, out)


class JsonTests(CliTestCase):
    def test_json_output(self):
        path = self.write("bad.md", BAD)
        code, out, err = run("--format", "json", "--today", "2026-12-05", path)
        self.assertEqual(code, 1)
        self.assertEqual(err, "")
        data = json.loads(out)
        self.assertEqual(data["version"], __version__)
        self.assertEqual(data["today"], "2026-12-05")
        self.assertEqual(data["summary"], {"files": 1, "errors": 2, "warnings": 0})
        first = data["findings"][0]
        self.assertEqual(first["path"], path)
        self.assertEqual((first["line"], first["column"]), (3, 8))
        self.assertEqual(first["code"], "weekday-mismatch")
        self.assertEqual(first["date"], "2027-03-07")
        self.assertEqual((first["weekday_written"], first["weekday_actual"]), ("월", "일"))
        self.assertTrue(first["year_inferred"])
        self.assertEqual(first["year_source"], "document")
        self.assertIsNone(data["findings"][1]["date"])

    def test_json_clean(self):
        data = json.loads(run("--format", "json", self.write("ok.md", GOOD))[1])
        self.assertEqual(data["findings"], [])
        self.assertEqual(data["notes"], [])


class InputTests(CliTestCase):
    def test_directory_walk_uses_extensions(self):
        self.write("docs/a.md", "2027년 3월 7일(월)")
        self.write("docs/sub/b.txt", "2027년 3월 7일(화)")
        self.write("docs/c.py", "# 2027년 3월 7일(수)")
        self.write("docs/.hidden/d.md", "2027년 3월 7일(목)")
        self.write("docs/node_modules/e.md", "2027년 3월 7일(금)")
        code, out, err = run(os.path.join(self.tmp, "docs"))
        self.assertEqual(code, 1)
        self.assertEqual(len(out.splitlines()), 2)
        self.assertIn("파일 2개", err)

    def test_custom_extensions(self):
        self.write("docs/a.rst", "2027년 3월 7일(월)")
        self.write("docs/b.md", "2027년 3월 7일(월)")
        code, out, _ = run("--ext", "rst", os.path.join(self.tmp, "docs"))
        self.assertEqual(len(out.splitlines()), 1)
        self.assertIn("a.rst", out)

    def test_explicit_file_ignores_extension(self):
        code, out, _ = run(self.write("notes.html", "2027년 3월 7일(월)"))
        self.assertEqual(code, 1)

    def test_stdin_via_module(self):
        proc = subprocess.run(
            [sys.executable, "-m", "yoil_check", "--today", "2026-12-05", "-"],
            input="오늘은 2027년 3월 7일(월)\n".encode("utf-8"),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=ROOT,
        )
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(
            proc.stdout.decode("utf-8").strip(),
            "<stdin>:1:5: error: 2027년 3월 7일은 일요일입니다(적힌 요일: 월)",
        )

    def test_utf8_bom_file(self):
        path = self.write("bom.md", b"\xef\xbb\xbf" + "2027년 3월 7일(월)".encode("utf-8"))
        code, out, err = run(path)
        self.assertEqual(code, 1)
        self.assertIn(":1:1: error:", out)
        self.assertNotIn("CP949", err)

    def test_cp949_fallback(self):
        path = self.write("old.txt", "2027년 3월 7일(월)", encoding="cp949")
        code, out, err = run(path)
        self.assertEqual(code, 1)
        self.assertIn("2027년 3월 7일은 일요일입니다", out)
        self.assertIn("CP949(EUC-KR)로 읽었습니다", err)

    def test_undecodable_file(self):
        code, out, err = run(self.write("broken.md", b"\xff\xff\xfa\x80 date"))
        self.assertEqual(code, 2)
        self.assertIn("UTF-8로도 CP949(EUC-KR)로도 읽을 수 없습니다", err)

    def test_utf16_and_binary_rejected(self):
        with self.assertRaises(InputError):
            decode_bytes("2027년".encode("utf-16"), "u16.md")
        with self.assertRaises(InputError):
            decode_bytes(b"abc\x00def", "bin.md")

    def test_include_code_flag(self):
        path = self.write("code.md", "```\n2027년 3월 7일(월)\n```\n")
        self.assertEqual(run(path)[0], 0)
        self.assertEqual(run("--include-code", path)[0], 1)

    def test_fences_only_skipped_in_markdown_files(self):
        self.assertEqual(run(self.write("a.markdown", "~~~\n2027년 3월 7일(월)\n~~~\n"))[0], 0)
        txt = self.write("notice.txt", "~~~~~~~~~~~~\n2027년 3월 7일(월)\n")
        self.assertEqual(run(txt)[0], 1)
        self.assertEqual(run("--markdown", txt)[0], 0)

    def test_stdin_skips_fences_only_with_markdown_flag(self):
        data = "```\n2027년 3월 7일(월)\n```\n".encode("utf-8")
        for extra, expected in (([], 1), (["--markdown"], 0)):
            proc = subprocess.run(
                [sys.executable, "-m", "yoil_check", *extra, "-"],
                input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=ROOT,
            )
            self.assertEqual(proc.returncode, expected, extra)

    def test_duplicate_paths_are_checked_once(self):
        path = self.write("docs/bad.md", BAD)
        code, out, err = run(path, path, os.path.join(self.tmp, "docs"))
        self.assertEqual(len(out.splitlines()), 2)
        self.assertIn("파일 1개", err)

    def test_exclude(self):
        self.write("docs/a.md", "2027년 3월 7일(월)")
        self.write("docs/examples/b.md", "2027년 3월 7일(월)")
        self.write("docs/c.txt", "2027년 3월 7일(월)")
        root = os.path.join(self.tmp, "docs")
        self.assertEqual(len(run(root)[1].splitlines()), 3)
        code, out, _ = run("--exclude", "examples", "--exclude", "*.txt", root)
        self.assertEqual(len(out.splitlines()), 1)
        self.assertIn("a.md", out)

    def test_exclude_applies_to_explicit_paths(self):
        examples = os.path.dirname(self.write("examples/a.md", "2027년 3월 7일(월)"))
        code, out, err = run("--exclude", "examples", examples)
        self.assertEqual((code, out), (0, ""))
        self.assertIn("파일 0개", err)
        bad = self.write("notes/b.txt", "2027년 3월 7일(월)")
        self.assertEqual(run("--exclude", "*.txt", bad)[1], "")

    def test_broken_pipe_exits_quietly(self):
        path = self.write("big.txt", "2027년 3월 7일(월)\n" * 20000)
        proc = subprocess.Popen(
            [sys.executable, "-m", "yoil_check", path],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=ROOT,
        )
        proc.stdout.readline()
        proc.stdout.close()
        err = proc.stderr.read().decode("utf-8", "replace")
        proc.stderr.close()
        proc.wait()
        self.assertNotIn("Traceback", err)
        self.assertNotIn("BrokenPipeError", err)


class OptionTests(CliTestCase):
    def test_year_option(self):
        path = self.write("y.md", "3월 8일(월)")
        self.assertEqual(run("--year", "2027", path)[0], 0)
        self.assertEqual(run("--year", "2025", path)[0], 1)

    def test_ambiguous_year_is_a_warning(self):
        path = self.write("y.md", "1월 4일(월) 시무식")
        code, out, _ = run("--today", "2026-12-05", path)
        self.assertEqual(code, 0)
        self.assertIn("warning: 1월 4일은 2026년이면 일요일, 2027년이면 월요일입니다", out)
        self.assertEqual(run("--today", "2026-12-05", "--fail-on", "warning", path)[0], 1)

    def test_past_option(self):
        path = self.write("p.md", "2026년 3월 7일(토)")
        self.assertEqual(run("--today", "2026-12-05", path)[1], "")
        code, out, _ = run("--today", "2026-12-05", "--past", "--fail-on", "warning", path)
        self.assertEqual(code, 1)
        self.assertIn("warning: 2026년 3월 7일은 기준일(2026-12-05)보다 이전 날짜입니다", out)

    def test_holidays_note_for_years_without_data(self):
        path = self.write("h.md", "2027년 5월 3일(월), 2028년 1월 3일(월)")
        code, out, err = run("--holidays", path)
        self.assertIn("warning: 2027년 5월 3일은 공휴일입니다(대체공휴일(노동절))", out)
        self.assertIn("내장 공휴일 자료가 없는 연도: 2028년", err)
        self.assertIn("공휴일을 검사하지 않았습니다", err)

    def test_holiday_file(self):
        hfile = self.write("company.txt", "# 회사 휴일\n2028-01-03 창립기념일\n")
        path = self.write("h.md", "2028년 1월 3일(월)")
        code, out, err = run("--holiday-file", hfile, path)
        self.assertIn("warning: 2028년 1월 3일은 공휴일입니다(창립기념일)", out)
        self.assertIn("내장 공휴일 자료가 없는 연도: 2028년", err)
        self.assertIn("--holiday-file의 휴일만", err)

    def test_bad_holiday_file(self):
        hfile = self.write("bad.txt", "2028.01.03 창립기념일\n")
        code, _, err = run("--holiday-file", hfile, self.write("h.md", "x"))
        self.assertEqual(code, 2)
        self.assertIn("bad.txt:1:", err)

    def test_missing_holiday_file(self):
        code, _, err = run("--holiday-file", os.path.join(self.tmp, "none.txt"), self.write("h.md", "x"))
        self.assertEqual(code, 2)


class RepositoryTests(unittest.TestCase):
    def test_repository_checks_itself_clean(self):
        code, out, err = run("--today", "2026-12-05", "--exclude", "examples", ROOT)
        self.assertEqual((code, out), (0, ""), err)

    def test_sample_output_matches_readme(self):
        code, out, _ = run("--today", "2026-12-05", os.path.join(ROOT, "examples", "sample.md"))
        self.assertEqual(code, 1)
        with open(os.path.join(ROOT, "README.md"), encoding="utf-8") as handle:
            readme = handle.read()
        for line in out.splitlines():
            rel = line.replace(os.path.join(ROOT, "examples", "sample.md"), "examples/sample.md")
            self.assertIn(rel, readme)


if __name__ == "__main__":
    unittest.main()
