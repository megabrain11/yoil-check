"""Shared helpers for the test suite."""

import datetime as dt

from yoil_check import check_text

TODAY = dt.date(2026, 12, 5)


def check(text, **kwargs):
    kwargs.setdefault("today", TODAY)
    return check_text(text, **kwargs)


def codes(findings):
    return [f.code for f in findings]


def messages(findings):
    return [f.message for f in findings]
