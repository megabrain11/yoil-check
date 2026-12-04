"""Command-line interface: ``yoil-check [options] PATH...``."""

from __future__ import annotations

import argparse
import datetime as _dt
import fnmatch
import json
import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

from . import __version__
from . import holidays as _holidays
from .core import MAX_YEAR, MIN_YEAR, SEVERITY_RANK, Finding, scan_text, today_kst

EXIT_OK, EXIT_FINDINGS, EXIT_USAGE = 0, 1, 2
DEFAULT_EXTS = ".md,.txt"
MARKDOWN_EXTS = (".md", ".markdown")
_SKIP_DIRS = {"node_modules", "__pycache__"}


class InputError(Exception):
    """A file could not be read or decoded."""


def decode_bytes(data: bytes, name: str) -> Tuple[str, Optional[str]]:
    """Decode UTF-8 (BOM allowed), falling back to CP949/EUC-KR.

    Returns the text and a note when the fallback was used.
    """
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        raise InputError(f"{name}: UTF-16 파일은 읽지 않습니다. UTF-8로 저장해 주세요")
    if data.startswith(b"\xef\xbb\xbf"):
        data = data[3:]
    elif b"\x00" in data:
        raise InputError(f"{name}: 텍스트 파일이 아닌 것 같습니다(NUL 바이트가 있음)")
    try:
        return data.decode("utf-8"), None
    except UnicodeDecodeError:
        pass
    try:
        text = data.decode("cp949")
    except UnicodeDecodeError:
        raise InputError(
            f"{name}: UTF-8로도 CP949(EUC-KR)로도 읽을 수 없습니다. UTF-8로 저장해 주세요"
        ) from None
    return text, f"{name}: UTF-8이 아니어서 CP949(EUC-KR)로 읽었습니다"


def _parse_exts(value: str) -> List[str]:
    exts = []
    for part in value.split(","):
        part = part.strip().lower()
        if part:
            exts.append(part if part.startswith(".") else "." + part)
    return exts


def _is_excluded(relative: str, patterns: Sequence[str]) -> bool:
    """Match a glob against the relative path or its last part."""
    relative = os.path.normpath(relative).replace(os.sep, "/")
    name = relative.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(relative, p) or fnmatch.fnmatch(name, p) for p in patterns)


def collect_inputs(
    paths: Sequence[str], exts: Sequence[str], excludes: Sequence[str] = ()
) -> Tuple[List[str], List[str]]:
    """Expand directories, drop excluded and duplicate paths.

    Returns (inputs, errors); ``-`` means stdin.
    """
    found: List[str] = []
    errors: List[str] = []
    for path in paths:
        if path == "-":
            found.append(path)
        elif os.path.exists(path) and _is_excluded(path, excludes):
            continue
        elif os.path.isdir(path):
            for root, dirs, files in os.walk(path):
                dirs[:] = sorted(
                    d for d in dirs
                    if not d.startswith(".") and d not in _SKIP_DIRS
                    and not _is_excluded(os.path.relpath(os.path.join(root, d), path), excludes)
                )
                for name in sorted(files):
                    full = os.path.join(root, name)
                    if os.path.splitext(name)[1].lower() in exts and not _is_excluded(
                        os.path.relpath(full, path), excludes
                    ):
                        found.append(full)
        elif os.path.isfile(path):
            found.append(path)
        else:
            errors.append(f"{path}: 파일이나 폴더가 없습니다")
    inputs: List[str] = []
    seen = set()
    for path in found:
        key = path if path == "-" else os.path.normcase(os.path.realpath(path))
        if key not in seen:
            seen.add(key)
            inputs.append(path)
    return inputs, errors


def _read_input(path: str) -> Tuple[str, str, Optional[str]]:
    if path == "-":
        data = sys.stdin.buffer.read()
        name = "<stdin>"
    else:
        name = path
        try:
            with open(path, "rb") as handle:
                data = handle.read()
        except OSError as exc:
            raise InputError(f"{path}: 파일을 읽을 수 없습니다({exc.strerror or exc})") from None
    text, note = decode_bytes(data, name)
    return name, text, note


def _parse_date(value: str) -> _dt.date:
    try:
        return _dt.date.fromisoformat(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"YYYY-MM-DD 형식이 아닙니다: {value!r}") from None


def _parse_year(value: str) -> int:
    try:
        year = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"연도는 숫자여야 합니다: {value!r}") from None
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise argparse.ArgumentTypeError(f"연도는 {MIN_YEAR}~{MAX_YEAR} 사이여야 합니다: {year}")
    return year


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yoil-check",
        description="한국어 문서의 날짜에 적힌 요일이 맞는지, 없는 날짜가 아닌지 검사합니다.",
        epilog="종료 코드: 0 문제 없음, 1 --fail-on 이상의 문제 있음, 2 사용법·파일 오류",
    )
    parser.add_argument("paths", nargs="+", metavar="PATH",
                        help="검사할 파일이나 폴더. 표준 입력은 -")
    parser.add_argument("--year", type=_parse_year,
                        help="연도 없는 날짜에 쓸 연도(문서 앞쪽에 적힌 연도가 없을 때)")
    parser.add_argument("--today", type=_parse_date,
                        help="기준일 YYYY-MM-DD (기본: 오늘, 서울 시간)")
    parser.add_argument("--holidays", action="store_true",
                        help="공휴일인 날짜를 경고합니다(내장 자료: 확인된 연도만)")
    parser.add_argument("--holiday-file", action="append", default=[], metavar="FILE",
                        help="추가 휴일 파일(한 줄에 YYYY-MM-DD 이름). 여러 번 쓸 수 있고 --holidays를 켭니다")
    parser.add_argument("--past", action="store_true", help="기준일보다 이전 날짜를 경고합니다")
    parser.add_argument("--format", choices=("text", "json"), default="text", help="출력 형식(기본 text)")
    parser.add_argument("-q", "--quiet", action="store_true",
                        help="아무것도 출력하지 않고 종료 코드로만 알립니다(파일 오류는 표시)")
    parser.add_argument("--fail-on", choices=("error", "warning", "never"), default="error",
                        help="종료 코드 1을 낼 기준(기본 error)")
    parser.add_argument("--ext", default=DEFAULT_EXTS,
                        help=f"폴더에서 찾을 확장자, 쉼표로 구분(기본 {DEFAULT_EXTS})")
    parser.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                        help="건너뛸 파일·폴더 패턴(예: examples, '*.txt', 'docs/old/*'). 직접 준 경로에도 "
                             "적용됩니다. 여러 번 쓸 수 있습니다")
    parser.add_argument("--markdown", action="store_true",
                        help="모든 입력(표준 입력 포함)을 마크다운으로 보고 코드 블록을 건너뜁니다. "
                             ".md·.markdown 파일은 이 옵션 없이도 마크다운으로 봅니다")
    parser.add_argument("--include-code", action="store_true",
                        help="마크다운 코드 블록(``` 또는 ~~~) 안도 검사합니다")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def _write(stream, text: str) -> None:
    try:
        stream.write(text)
    except UnicodeEncodeError:
        encoding = getattr(stream, "encoding", None) or "ascii"
        stream.write(text.encode(encoding, "backslashreplace").decode(encoding))


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    today = args.today or today_kst()

    table: Optional[Dict[_dt.date, str]] = None
    if args.holidays or args.holiday_file:
        tables = [_holidays.bundled_holidays()]
        for path in args.holiday_file:
            try:
                tables.append(_holidays.load_holiday_file(path))
            except _holidays.HolidayFileError as exc:
                _write(sys.stderr, f"yoil-check: {exc}\n")
                return EXIT_USAGE
        table = _holidays.merge_holidays(*tables)

    exts = _parse_exts(args.ext)
    inputs, errors = collect_inputs(args.paths, exts, args.exclude)
    notes: List[str] = []
    findings: List[Finding] = []
    years_seen = set()
    checked = 0
    for path in inputs:
        try:
            name, text, note = _read_input(path)
        except InputError as exc:
            errors.append(str(exc))
            continue
        if note:
            notes.append(note)
        markdown = args.markdown or os.path.splitext(path)[1].lower() in MARKDOWN_EXTS
        found, years = scan_text(
            text, path=name, year=args.year, today=today, holidays=table,
            past=args.past, include_code=args.include_code, markdown=markdown,
        )
        findings.extend(found)
        years_seen |= years
        checked += 1

    if table is not None:
        missing = sorted(years_seen - _holidays.bundled_years())
        if missing:
            known = ", ".join(str(y) for y in sorted(_holidays.bundled_years()))
            what = "--holiday-file의 휴일만 검사했습니다" if args.holiday_file else "공휴일을 검사하지 않았습니다"
            notes.append(
                "내장 공휴일 자료가 없는 연도: " + ", ".join(f"{y}년" for y in missing)
                + f" — 이 연도는 {what} (내장 자료: {known}년)"
            )

    n_errors = sum(1 for f in findings if f.severity == "error")
    n_warnings = sum(1 for f in findings if f.severity == "warning")

    for message in errors:
        _write(sys.stderr, f"yoil-check: {message}\n")
    try:
        _report(args, today, findings, notes, errors, checked, n_errors, n_warnings)
    except BrokenPipeError:
        # The reader went away (e.g. "| head -1"): stop writing, no traceback.
        try:
            devnull = os.open(os.devnull, os.O_WRONLY)
            os.dup2(devnull, sys.stdout.fileno())
        except (OSError, ValueError, AttributeError):
            pass

    if errors:
        return EXIT_USAGE
    threshold = {"error": 2, "warning": 1, "never": 99}[args.fail_on]
    if any(SEVERITY_RANK[f.severity] >= threshold for f in findings):
        return EXIT_FINDINGS
    return EXIT_OK


def _report(args, today, findings, notes, errors, checked, n_errors, n_warnings) -> None:
    if not args.quiet:
        if args.format == "json":
            payload = {
                "version": __version__,
                "today": today.isoformat(),
                "findings": [f.to_dict() for f in findings],
                "summary": {"files": checked, "errors": n_errors, "warnings": n_warnings},
                "notes": notes,
                "input_errors": errors,
            }
            _write(sys.stdout, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        else:
            for finding in findings:
                _write(sys.stdout, finding.format() + "\n")
            sys.stdout.flush()
            for note in notes:
                _write(sys.stderr, f"yoil-check: 참고: {note}\n")
            if n_errors or n_warnings:
                summary = f"오류 {n_errors}건, 경고 {n_warnings}건"
            else:
                summary = "문제 없음"
            _write(sys.stderr, f"yoil-check: 파일 {checked}개 검사, {summary}\n")


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
