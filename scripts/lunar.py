"""Pure-Python Chinese Lunar calendar converter (2025-2045).

Uses standard bit-packed lunisolar year metadata (Purple Mountain Observatory /
Hong Kong Observatory convention, GB/T 33661-2017):
  - Bits 0..3   : leap month number (0 if none, 1..12 otherwise)
  - Bits 4..15  : regular months 1..12 length (bit 15 = month 1; 1=30d, 0=29d)
  - Bit 16      : leap month length (1=30d, 0=29d)
"""

from __future__ import annotations

from datetime import date
from typing import Optional, Tuple

BASE_LUNAR_YEAR = 2025
# Lunar 2025-01-01 corresponds to Gregorian 2025-01-29 (CST / UTC+8).
BASE_SOLAR_DATE = date(2025, 1, 29)

# Verified lunar year bitmasks for 2025..2045 (index = lunar_year - 2025).
LUNAR_INFO = (
    0x0A6E6,  # 2025 (leap 6)
    0x0A4E0,  # 2026
    0x0D260,  # 2027
    0x0EA65,  # 2028 (leap 5)
    0x0D530,  # 2029
    0x05AA0,  # 2030
    0x076A3,  # 2031 (leap 3)
    0x096D0,  # 2032
    0x04AFB,  # 2033 (leap 11)
    0x04AD0,  # 2034
    0x0A4D0,  # 2035
    0x1D0B6,  # 2036 (leap 6, 30d)
    0x0D250,  # 2037
    0x0D520,  # 2038
    0x0DD45,  # 2039 (leap 5)
    0x0B5A0,  # 2040
    0x056D0,  # 2041
    0x055B2,  # 2042 (leap 2)
    0x049B0,  # 2043
    0x0A577,  # 2044 (leap 7)
    0x0A4B0,  # 2045
)


def leap_month(year: int) -> int:
    return LUNAR_INFO[year - BASE_LUNAR_YEAR] & 0xF


def leap_days(year: int) -> int:
    if leap_month(year):
        return 30 if (LUNAR_INFO[year - BASE_LUNAR_YEAR] & 0x10000) else 29
    return 0


def month_days(year: int, month: int) -> int:
    info = LUNAR_INFO[year - BASE_LUNAR_YEAR]
    return 30 if (info & (0x10000 >> month)) else 29


def year_days(year: int) -> int:
    info = LUNAR_INFO[year - BASE_LUNAR_YEAR]
    total = 348
    mask = 0x8000
    while mask > 0x8:
        if info & mask:
            total += 1
        mask >>= 1
    return total + leap_days(year)


def solar_to_lunar(target: date) -> Optional[Tuple[int, int, int, bool]]:
    """Convert Gregorian date to (lunar_year, lunar_month, lunar_day, is_leap).

    Returns None if the date is outside the supported 2025-2045 range.
    """
    offset = (target - BASE_SOLAR_DATE).days
    if offset < 0:
        return None

    max_year = BASE_LUNAR_YEAR + len(LUNAR_INFO) - 1
    lunar_year = BASE_LUNAR_YEAR
    while lunar_year <= max_year:
        days_in_year = year_days(lunar_year)
        if offset < days_in_year:
            break
        offset -= days_in_year
        lunar_year += 1
    else:
        return None

    lm = leap_month(lunar_year)
    months = []
    for m in range(1, 13):
        months.append((m, False, month_days(lunar_year, m)))
        if lm == m:
            months.append((m, True, leap_days(lunar_year)))

    for lunar_month, is_leap, days_in_month in months:
        if offset < days_in_month:
            return (lunar_year, lunar_month, offset + 1, is_leap)
        offset -= days_in_month

    return None
