"""Kiểm thử biên tuần và múi giờ Asia/Ho_Chi_Minh của báo cáo."""

from datetime import date, datetime, timedelta, timezone

from app.report_dates import (
    VIETNAM_TIME,
    local_midnight,
    week_bounds,
    week_start_of,
)


def test_week_start_of_thursday_returns_monday():
    assert week_start_of(date(2026, 12, 10)) == date(2026, 12, 7)


def test_week_start_of_sunday_stays_in_current_week():
    assert week_start_of(date(2026, 12, 13)) == date(2026, 12, 7)


def test_week_start_of_monday_returns_itself():
    assert week_start_of(date(2026, 12, 14)) == date(2026, 12, 14)


def test_local_midnight_uses_vietnam_offset():
    assert local_midnight(date(2026, 12, 7)).utcoffset() == timedelta(hours=7)


def test_week_bounds_span_exactly_seven_days():
    start, end = week_bounds(date(2026, 12, 7))
    assert end - start == timedelta(days=7)


def test_week_bounds_end_is_next_monday_midnight():
    _, end = week_bounds(date(2026, 12, 7))
    assert end == local_midnight(date(2026, 12, 14))


def test_utc_evening_converts_to_next_vietnam_week():
    moment_utc = datetime(2026, 12, 13, 17, 30, tzinfo=timezone.utc)
    moment_vietnam = moment_utc.astimezone(VIETNAM_TIME)

    assert moment_vietnam.date() == date(2026, 12, 14)
    assert (moment_vietnam.hour, moment_vietnam.minute) == (0, 30)
    assert week_start_of(moment_vietnam.date()) == date(2026, 12, 14)
