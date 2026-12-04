"""yoil-check: catch wrong weekdays and impossible dates in Korean text."""

from .core import WEEKDAY_CHARS, Finding, check_text, scan_text

__version__ = "0.1.0"

__all__ = ["Finding", "check_text", "scan_text", "WEEKDAY_CHARS", "__version__"]
