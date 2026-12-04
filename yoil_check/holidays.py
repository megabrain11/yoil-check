"""Korean public holiday data: the bundled table and user holiday files."""

from __future__ import annotations

import datetime as _dt
import os
import re
from typing import Dict, FrozenSet, Iterable, Mapping, Optional

Holidays = Dict[_dt.date, str]

_DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "holidays_kr.tsv")
_LINE_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[ \t]+(.*))?$")

_bundled_cache: Optional[Holidays] = None


class HolidayFileError(ValueError):
    """A holiday file could not be read or has a malformed line."""


def parse_holiday_lines(lines: Iterable[str], source: str = "<holidays>") -> Holidays:
    """Parse ``YYYY-MM-DD [name]`` lines. ``#`` starts a comment line."""
    result: Holidays = {}
    for number, raw in enumerate(lines, start=1):
        line = raw.strip().lstrip("﻿")
        if not line or line.startswith("#"):
            continue
        match = _LINE_RE.match(line)
        if not match:
            raise HolidayFileError(
                f"{source}:{number}: 날짜 형식이 아닙니다(YYYY-MM-DD 이름): {line!r}"
            )
        year, month, day, name = match.groups()
        try:
            date = _dt.date(int(year), int(month), int(day))
        except ValueError:
            raise HolidayFileError(f"{source}:{number}: 없는 날짜입니다: {line!r}") from None
        name = (name or "").strip() or "휴일"
        if date in result and name not in result[date].split(" · "):
            result[date] = result[date] + " · " + name
        else:
            result[date] = name
    return result


def load_holiday_file(path: str) -> Holidays:
    """Read a user holiday file (UTF-8, BOM allowed)."""
    try:
        with open(path, "r", encoding="utf-8-sig") as handle:
            return parse_holiday_lines(handle.read().splitlines(), source=path)
    except UnicodeDecodeError:
        raise HolidayFileError(f"{path}: UTF-8로 읽을 수 없습니다") from None
    except OSError as exc:
        raise HolidayFileError(f"{path}: 파일을 읽을 수 없습니다({exc.strerror or exc})") from None


def bundled_holidays() -> Holidays:
    """Return a copy of the bundled, officially verified holiday table."""
    global _bundled_cache
    if _bundled_cache is None:
        with open(_DATA_FILE, "r", encoding="utf-8") as handle:
            _bundled_cache = parse_holiday_lines(handle.read().splitlines(), source=_DATA_FILE)
    return dict(_bundled_cache)


def bundled_years() -> FrozenSet[int]:
    """Years covered by the bundled table (each verified against official sources)."""
    return frozenset(date.year for date in bundled_holidays())


def merge_holidays(*tables: Mapping[_dt.date, str]) -> Holidays:
    """Merge holiday tables; names on the same date are joined with ' · '."""
    merged: Holidays = {}
    for table in tables:
        for date, name in table.items():
            if date in merged and name not in merged[date].split(" · "):
                merged[date] = merged[date] + " · " + name
            else:
                merged[date] = name
    return merged
