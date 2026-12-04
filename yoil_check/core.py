"""Find Korean-style dates in text and check them.

Checks: weekday mismatch (error), impossible date (error), public holiday
(warning, opt-in) and date before the reference day (warning, opt-in).
"""

from __future__ import annotations

import calendar
import datetime as _dt
import re
from dataclasses import asdict, dataclass
from typing import Dict, List, Mapping, Optional, Set, Tuple

from . import holidays as _holidays

WEEKDAY_CHARS = "월화수목금토일"  # index == datetime.date.weekday()
KST = _dt.timezone(_dt.timedelta(hours=9), "KST")
MIN_YEAR = 1900
MAX_YEAR = 2099
SEVERITY_RANK = {"warning": 1, "error": 2}

# Max days per month in any year (Feb 29 exists in leap years).
_MAX_DAYS = {1: 31, 2: 29, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}

_SP = r"[ \t 　]"  # spaces allowed inside a date (half/full width)
_WD = r"[월화수목금토일]"


def _date_pattern(guarded: bool) -> str:
    # Guards stop matches inside longer numbers, versions, IDs and words.
    kor_guard = r"(?<![0-9])" if guarded else ""
    num_guard = r"(?<![0-9A-Za-z./\-])" if guarded else ""
    return "|".join(
        [
            # 2027년 3월 7일 / 3월 7일 / 2027년3월7일
            rf"{kor_guard}(?:(?P<ky>\d{{4}}){_SP}*년{_SP}*)?"
            rf"(?P<km>\d{{1,2}}){_SP}*월{_SP}*(?P<kd>\d{{1,2}}){_SP}*일",
            # 2027.3.7 / 2027. 3. 7. / 2027.03.07.
            rf"{num_guard}(?P<dy>\d{{4}})\.{_SP}*(?P<dm>\d{{1,2}})\.{_SP}*(?P<dd>\d{{1,2}})"
            rf"(?!\d)(?:{_SP}*\.(?!{_SP}*\d))?",
            # 2027-03-07
            rf"{num_guard}(?P<hy>\d{{4}})-(?P<hm>\d{{1,2}})-(?P<hd>\d{{1,2}})(?!-?\d)",
            # 2027/3/7
            rf"{num_guard}(?P<sy>\d{{4}})/(?P<sm>\d{{1,2}})/(?P<sd>\d{{1,2}})(?!/?\d)",
            # '25. 3. 7. / ’25.3.7  -- two-digit year after an apostrophe
            rf"{num_guard}['\u2018\u2019](?P<ay>\d{{2}})\.{_SP}*(?P<am>\d{{1,2}})\.{_SP}*(?P<ad>\d{{1,2}})"
            rf"(?!\d)(?:{_SP}*\.(?!{_SP}*\d))?",
            # 3/7 , 3.7 , 3. 7.  -- only accepted when a weekday follows
            rf"{num_guard}(?P<mm>\d{{1,2}})(?P<msep>[./])(?P<msp>{_SP}*)(?P<md>\d{{1,2}})(?!\d)"
            rf"(?P<mdot>\.(?!\d))?",
        ]
    )


_DATE_RE = re.compile(_date_pattern(guarded=True))
_DATE_AT_RE = re.compile(_date_pattern(guarded=False))  # for range/list continuations
# Weekday right after a date: (월) (월요일) （월） or a bare 월요일.
_WD_RE = re.compile(
    rf"{_SP}*(?:[(（]{_SP}*(?P<p>{_WD})(?:요일)?{_SP}*[)）]|(?P<b>{_WD})요일)"
)
# Day-only continuation: "11일" in "3월 7일(일)~11일(목)".
# Not when the number is a duration or count ("5일 동안", "30일간", "3일째").
_DAY_ONLY_RE = re.compile(
    rf"(?P<od>\d{{1,2}}){_SP}*일"
    rf"(?!간|차|째|치|분|씩|동안|이내|만에|정도|가량|여|이상|이하|미만|후|전|뒤|[0-9])"
    rf"(?!{_SP}+(?:동안|씩|이내|만에|정도|가량|이상|이하|미만|(?:후|뒤|전)(?![가-힣])))"
)
_RANGE_SEP_RE = re.compile(rf"{_SP}*(?:[~～〜\-–—]|부터){_SP}*")
_LIST_SEP_RE = re.compile(rf"{_SP}*(?:[,，·ㆍ・]|및|와|과){_SP}*")
# Month/day numbers that are really something else.
_MD_APOSTROPHE_YEAR_RE = re.compile(rf"['\u2018\u2019]\d{{2}}\.?{_SP}*$")  # "'25. " before "3. 7."
_MD_LIST_OR_YEAR_RE = re.compile(rf"(?<![0-9])\d{{2}}\.(?P<sp>{_SP}*)$")  # "25. " or list item "10. "
_MD_LABEL_RE = re.compile(
    rf"(?<![가-힣A-Za-z])(?:그림|표|식|절|장|조|항|쪽|평점|점수|평균|점유율|비율|비중|지분율|"
    rf"성장률|증가율|감소율|배율|버전|Fig(?:ure)?\.?|Table|Tab\.|Eq\.?|Ver\.?){_SP}*$",
    re.IGNORECASE,
)
_MD_PERCENT_RE = re.compile(rf"{_SP}*[%％]")
_YEAR_TOKEN_RE = re.compile(rf"(?<![0-9])((?:19|20)\d\d){_SP}*년")
_URL_RE = re.compile(r"(?:[A-Za-z][A-Za-z0-9+.\-]*://|www\.)\S+")
_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_DISABLE_LINE_RE = re.compile(r"yoil-check:[ \t]*disable-line\b")
# Region markers must be a whole comment at the end of a line, e.g.
# "<!-- yoil-check: disable -->" or "# yoil-check: enable", so prose that only
# mentions them does not switch anything.
_REGION_RE = re.compile(
    r"(?:<!--|#|//|/\*|;|%)[ \t]*yoil-check:[ \t]*(?P<what>disable|enable)[ \t]*(?:-->|\*/)?[ \t]*$"
)
_DISABLE_NEXT_RE = re.compile(r"yoil-check:[ \t]*disable-next-line\b")
_LINE_SPLIT_RE = re.compile(r"\r\n|\r|\n")


@dataclass(frozen=True)
class Finding:
    """One problem found in the text."""

    path: str
    line: int  # 1-based
    column: int  # 1-based, in characters
    end_column: int  # 1-based, exclusive
    severity: str  # "error" or "warning"
    code: str  # weekday-mismatch | invalid-date | holiday | past-date
    message: str
    text: str  # the date as written
    year: int
    month: int
    day: int
    year_inferred: bool
    year_source: str  # written | document | option | today | range
    weekday_written: Optional[str] = None
    weekday_actual: Optional[str] = None

    @property
    def date(self) -> Optional[_dt.date]:
        try:
            return _dt.date(self.year, self.month, self.day)
        except ValueError:
            return None

    def format(self) -> str:
        return f"{self.path}:{self.line}:{self.column}: {self.severity}: {self.message}"

    def to_dict(self) -> dict:
        data = asdict(self)
        date = self.date
        data["date"] = date.isoformat() if date else None
        return data


@dataclass
class _Year:
    value: int
    inferred: bool
    source: str
    note: str  # shown as "[연도 추정: note]"


@dataclass
class _Mention:
    start: int
    end: int
    year: Optional[int]  # as written
    month: int
    day: int
    weekday: Optional[int]
    skip: bool = False  # written year outside MIN_YEAR..MAX_YEAR


# Years taken only from the reference date: a weekday that fits the next or
# previous year is then an ambiguous-year warning. Years from the document or
# --year are trusted, so a wrong weekday stays an error.
_GUESSED_SOURCES = ("today",)


def _next_year(start: _Year) -> _Year:
    """Year of a range end that passes New Year ("12월 30일~1월 2일")."""
    if start.source in ("document", "option", "today"):
        return _Year(start.value + 1, True, start.source, f"{start.note}, 범위 앞 날짜의 다음 해로 봄")
    return _Year(start.value + 1, True, "range", "범위 앞 날짜의 다음 해로 봄")


def today_kst() -> _dt.date:
    """Today's date in Asia/Seoul (UTC+9, no daylight saving)."""
    return _dt.datetime.now(KST).date()


def _weekday_from(match: Optional["re.Match[str]"]) -> Optional[int]:
    if not match:
        return None
    char = match.group("p") or match.group("b")
    return WEEKDAY_CHARS.index(char)


def _mention_from_date_match(m: "re.Match[str]", line: str) -> Optional[_Mention]:
    g = m.groupdict()
    md_form = False
    if g["km"] is not None:
        year, month, day = g["ky"], g["km"], g["kd"]
    elif g["dm"] is not None:
        year, month, day = g["dy"], g["dm"], g["dd"]
    elif g["hm"] is not None:
        year, month, day = g["hy"], g["hm"], g["hd"]
    elif g["sm"] is not None:
        year, month, day = g["sy"], g["sm"], g["sd"]
    elif g["am"] is not None:
        short = int(g["ay"])  # same pivot as datetime.strptime("%y")
        year, month, day = str(short + (1900 if short >= 69 else 2000)), g["am"], g["ad"]
    else:
        year, month, day = None, g["mm"], g["md"]
        md_form = True
    wd_match = _WD_RE.match(line, m.end())
    if md_form:
        # "3.7" or "1/2" alone is a number, not a date. So are "표 3.8(화)",
        # "점유율 3.2(수)%" and the "3. 7." of a two-digit-year date "25. 3. 7.".
        if wd_match is None or int(month) == 0 or int(day) == 0:
            return None
        before = line[max(0, m.start() - 12) : m.start()]
        if (
            _two_digit_year_before(m, before)
            or _MD_LABEL_RE.search(before)
            or _MD_PERCENT_RE.match(line, wd_match.end())
        ):
            return None
    end = wd_match.end() if wd_match else m.end()
    mention = _Mention(
        start=m.start(),
        end=end,
        year=int(year) if year is not None else None,
        month=int(month),
        day=int(day),
        weekday=_weekday_from(wd_match),
    )
    if mention.year is not None and not MIN_YEAR <= mention.year <= MAX_YEAR:
        mention.skip = True
    return mention


def _two_digit_year_before(m: "re.Match[str]", before: str) -> bool:
    """Is this month/day really the "3. 7." of a two-digit-year date?

    True after an apostrophe ("'25. 3. 7.") or for "25. 3. 7." / "25.3.7" where
    the dots and spacing match. A list number ("10. 3/8", "12. 3.8") is not a year.
    """
    if _MD_APOSTROPHE_YEAR_RE.search(before):
        return True
    prefix = _MD_LIST_OR_YEAR_RE.search(before)
    if not prefix or m.group("msep") != ".":
        return False
    spacing = prefix.group("sp")
    if spacing != m.group("msp"):
        return False
    return spacing == "" or m.group("mdot") is not None


def _match_continuation(line: str, pos: int) -> Optional[Tuple[_Mention, bool]]:
    """Match ``~ 11일(목)`` / ``, 3월 8일(월)`` right after a date.

    Returns the mention and whether it is a range (True) or list item (False).
    """
    for sep_re, is_range in ((_RANGE_SEP_RE, True), (_LIST_SEP_RE, False)):
        sep = sep_re.match(line, pos)
        if not sep:
            continue
        start = sep.end()
        m = _DATE_AT_RE.match(line, start)
        if m:
            # Full dates after a list separator are found by the normal scan.
            mention = _mention_from_date_match(m, line) if is_range else None
            if mention is not None:
                return mention, is_range
            continue
        d = _DAY_ONLY_RE.match(line, start)
        if d:
            wd_match = _WD_RE.match(line, d.end())
            if wd_match is None and not is_range:
                continue
            mention = _Mention(
                start=d.start(),
                end=wd_match.end() if wd_match else d.end(),
                year=None,
                month=-1,  # day-only: month comes from the previous date
                day=int(d.group("od")),
                weekday=_weekday_from(wd_match),
            )
            return mention, is_range
    return None


def _in_spans(pos: int, spans: List[Tuple[int, int]]) -> Optional[int]:
    for start, end in spans:
        if start <= pos < end:
            return end
    return None


def _ymd_text(year: Optional[int], month: int, day: int) -> str:
    if year is None:
        return f"{month}월 {day}일"
    return f"{year}년 {month}월 {day}일"


class _Scanner:
    def __init__(
        self,
        path: str,
        year: Optional[int],
        today: _dt.date,
        holidays: Optional[Mapping[_dt.date, str]],
        past: bool,
        include_code: bool,
        markdown: bool = True,
    ) -> None:
        self.path = path
        self.markdown = markdown
        self.option_year = year
        self.today = today
        self.holidays = holidays
        self.past = past
        self.include_code = include_code
        self.findings: List[Finding] = []
        self.years_seen: Set[int] = set()
        self.context: Optional[Tuple[int, int]] = None  # (year, line number)

    # -- year inference -------------------------------------------------
    def _resolve_year(self, mention: _Mention) -> _Year:
        if mention.year is not None:
            return _Year(mention.year, False, "written", "")
        if self.context is not None:
            year, line_no = self.context
            return _Year(year, True, "document", f"{line_no}행의 {year}년")
        if self.option_year is not None:
            return _Year(self.option_year, True, "option", f"--year {self.option_year}")
        return _Year(self.today.year, True, "today", f"기준일 {self.today.isoformat()}의 연도")

    # -- checks -----------------------------------------------------------
    def _emit(self, line_no, line, mention, year, severity, code, message,
              written=None, actual=None, note=True):
        if year.inferred and note:
            message += f" [연도 추정: {year.note}]"
        self.findings.append(
            Finding(
                path=self.path,
                line=line_no,
                column=mention.start + 1,
                end_column=mention.end + 1,
                severity=severity,
                code=code,
                message=message,
                text=line[mention.start : mention.end],
                year=year.value,
                month=mention.month,
                day=mention.day,
                year_inferred=year.inferred,
                year_source=year.source,
                weekday_written=written,
                weekday_actual=actual,
            )
        )

    def _evaluate(self, line_no: int, line: str, mention: _Mention, year: _Year, report: bool) -> None:
        y, mo, d = year.value, mention.month, mention.day
        if not 1 <= mo <= 12:
            if report:
                shown = _ymd_text(y if not year.inferred else None, mo, d)
                self._emit(line_no, line, mention, year, "error", "invalid-date",
                           f"{shown}은 없는 날짜입니다(달은 1~12월)", note=False)
            return
        exact_max = calendar.monthrange(y, mo)[1]
        if not 1 <= d <= exact_max:
            if report:
                year_dependent = 1 <= d <= _MAX_DAYS[mo]  # only Feb 29 depends on the year
                if year_dependent or not year.inferred:
                    message = f"{_ymd_text(y, mo, d)}은 없는 날짜입니다({y}년 {mo}월은 {exact_max}일까지)"
                else:
                    message = f"{_ymd_text(None, mo, d)}은 없는 날짜입니다({mo}월은 {_MAX_DAYS[mo]}일까지)"
                self._emit(line_no, line, mention, year, "error", "invalid-date", message,
                           note=year_dependent)
            return
        date = _dt.date(y, mo, d)
        self.years_seen.add(y)
        if not report:
            return
        actual = date.weekday()
        other = self._other_year_match(year, mo, d, mention.weekday) if mention.weekday is not None else None
        if mention.weekday is not None and mention.weekday != actual and other is not None:
            self._emit(
                line_no, line, mention, year, "warning", "ambiguous-year",
                f"{mo}월 {d}일은 {y}년이면 {WEEKDAY_CHARS[actual]}요일, "
                f"{other}년이면 {WEEKDAY_CHARS[mention.weekday]}요일입니다 — 연도를 적어 주세요",
                written=WEEKDAY_CHARS[mention.weekday], actual=WEEKDAY_CHARS[actual],
            )
        elif mention.weekday is not None and mention.weekday != actual:
            self._emit(
                line_no, line, mention, year, "error", "weekday-mismatch",
                f"{_ymd_text(y, mo, d)}은 {WEEKDAY_CHARS[actual]}요일입니다"
                f"(적힌 요일: {WEEKDAY_CHARS[mention.weekday]})",
                written=WEEKDAY_CHARS[mention.weekday], actual=WEEKDAY_CHARS[actual],
            )
        if self.holidays is not None and date in self.holidays:
            self._emit(line_no, line, mention, year, "warning", "holiday",
                       f"{_ymd_text(y, mo, d)}은 공휴일입니다({self.holidays[date]})")
        if self.past and date < self.today:
            self._emit(line_no, line, mention, year, "warning", "past-date",
                       f"{_ymd_text(y, mo, d)}은 기준일({self.today.isoformat()})보다 이전 날짜입니다")

    @staticmethod
    def _other_year_match(year: _Year, month: int, day: int, weekday: int) -> Optional[int]:
        """For a guessed year, the next or previous year whose weekday matches."""
        if year.source not in _GUESSED_SOURCES:
            return None
        for other in (year.value + 1, year.value - 1):
            try:
                if _dt.date(other, month, day).weekday() == weekday:
                    return other
            except ValueError:
                continue
        return None

    # -- scanning -----------------------------------------------------------
    def scan_line(self, line_no: int, line: str, report: bool) -> None:
        urls = [(m.start(), m.end()) for m in _URL_RE.finditer(line)]
        year_tokens = [
            (m.start(), int(m.group(1)))
            for m in _YEAR_TOKEN_RE.finditer(line)
            if _in_spans(m.start(), urls) is None
        ]
        token_index = 0
        pos = 0
        while True:
            m = _DATE_RE.search(line, pos)
            if not m:
                break
            url_end = _in_spans(m.start(), urls)
            if url_end is not None:
                pos = url_end
                continue
            mention = _mention_from_date_match(m, line)
            if mention is None:
                pos = m.start() + 1
                continue
            # Standalone years ("2027년 상반기") before this date set the context.
            while token_index < len(year_tokens) and year_tokens[token_index][0] < mention.start:
                self.context = (year_tokens[token_index][1], line_no)
                token_index += 1
            if mention.skip:
                pos = mention.end
            else:
                year = self._resolve_year(mention)
                self._evaluate(line_no, line, mention, year, report)
                if mention.year is not None:
                    self.context = (mention.year, line_no)
                pos = self._continue(line_no, line, mention, year, report)
            # Years written inside the dates just handled are already applied.
            while token_index < len(year_tokens) and year_tokens[token_index][0] < pos:
                token_index += 1
        for _, value in year_tokens[token_index:]:
            self.context = (value, line_no)

    def _continue(self, line_no: int, line: str, prev: _Mention, prev_year: _Year, report: bool) -> int:
        end = prev.end
        while 1 <= prev.month <= 12:
            found = _match_continuation(line, end)
            if not found:
                break
            mention, is_range = found
            if mention.skip:
                return mention.end
            if mention.month == -1:  # day-only: inherit month and year
                mention.month = prev.month
                y = prev_year.value
                if is_range and mention.day < prev.day:  # "30일~2일": next month
                    mention.month += 1
                    if mention.month == 13:
                        mention.month, y = 1, y + 1
                if y != prev_year.value:
                    year = _next_year(prev_year)
                else:
                    year = _Year(y, prev_year.inferred, prev_year.source, prev_year.note)
            elif mention.year is not None:
                year = _Year(mention.year, False, "written", "")
            elif (mention.month, mention.day) < (prev.month, prev.day):
                year = _next_year(prev_year)
            else:
                year = _Year(prev_year.value, prev_year.inferred, prev_year.source, prev_year.note)
            if year.value > MAX_YEAR:
                return mention.end
            self._evaluate(line_no, line, mention, year, report)
            if mention.year is not None:
                self.context = (mention.year, line_no)
            prev, prev_year, end = mention, year, mention.end
        return end

    def scan(self, text: str) -> None:
        fence: Optional[Tuple[str, int]] = None
        suppress_next = False
        disabled = False  # inside "yoil-check: disable" ... "yoil-check: enable"
        for line_no, line in enumerate(_LINE_SPLIT_RE.split(text), start=1):
            if self.markdown and not self.include_code:
                # Code blocks come first: markers shown inside them are examples.
                fence_match = _FENCE_RE.match(line)
                if fence is None and fence_match:
                    marker = fence_match.group(1)
                    fence = (marker[0], len(marker))
                    continue
                if fence is not None:
                    if (
                        fence_match
                        and fence_match.group(1)[0] == fence[0]
                        and len(fence_match.group(1)) >= fence[1]
                        and not fence_match.group(2).strip()
                    ):
                        fence = None
                    continue
            region = _REGION_RE.search(line)
            if region:
                disabled = region.group("what") == "disable"
                suppress_next = False
                continue
            if disabled:
                continue
            report = not (suppress_next or _DISABLE_LINE_RE.search(line))
            suppress_next = bool(_DISABLE_NEXT_RE.search(line))
            self.scan_line(line_no, line, report)


def scan_text(
    text: str,
    *,
    path: str = "<text>",
    year: Optional[int] = None,
    today: Optional[_dt.date] = None,
    holidays: Optional[Mapping[_dt.date, str]] = None,
    past: bool = False,
    include_code: bool = False,
    markdown: bool = True,
) -> Tuple[List[Finding], Set[int]]:
    """Lower-level scan. ``holidays`` is the table to warn on (None = off).

    Returns the findings and the set of years of all valid dates seen.
    """
    if year is not None and not MIN_YEAR <= year <= MAX_YEAR:
        raise ValueError(f"year must be between {MIN_YEAR} and {MAX_YEAR}")
    scanner = _Scanner(path, year, today or today_kst(), holidays, past, include_code, markdown)
    scanner.scan(text[1:] if text.startswith("﻿") else text)
    return scanner.findings, scanner.years_seen


def check_text(
    text: str,
    *,
    path: str = "<text>",
    year: Optional[int] = None,
    today: Optional[_dt.date] = None,
    holidays: bool = False,
    extra_holidays: Optional[Mapping[_dt.date, str]] = None,
    past: bool = False,
    include_code: bool = False,
    markdown: bool = True,
) -> List[Finding]:
    """Check Korean text and return a list of :class:`Finding`.

    - ``year``: year for dates written without one, used when the document has
      no earlier explicit year.
    - ``today``: reference date (default: today in Asia/Seoul).
    - ``holidays``: warn on bundled Korean public holidays.
    - ``extra_holidays``: more holiday dates ``{date: name}``. Like the CLI's
      ``--holiday-file``, this also turns on the bundled holidays.
    - ``past``: warn on dates before ``today``.
    - ``markdown``: treat the text as Markdown, i.e. skip fenced code blocks
      (default True; the CLI uses it only for .md/.markdown files).
    - ``include_code``: check fenced code blocks even in Markdown.
    """
    table: Optional[Dict[_dt.date, str]] = None
    if holidays or extra_holidays:
        table = _holidays.merge_holidays(_holidays.bundled_holidays(), extra_holidays or {})
    findings, _ = scan_text(
        text, path=path, year=year, today=today, holidays=table, past=past,
        include_code=include_code, markdown=markdown,
    )
    return findings
