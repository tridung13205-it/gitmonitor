from datetime import date, datetime, time, timedelta, timezone


VIETNAM_TIME = timezone(timedelta(hours=7))


def local_midnight(day: date) -> datetime:
    """Thời điểm 00:00 của ngày `day` theo múi giờ Việt Nam."""
    return datetime.combine(day, time.min, VIETNAM_TIME)


def week_start_of(day: date) -> date:
    """Thứ Hai của tuần chứa `day`."""
    return day - timedelta(days=day.weekday())


def week_bounds(week_start: date) -> tuple[datetime, datetime]:
    """Trả về (đầu tuần, hết tuần) theo giờ Việt Nam, dạng datetime có timezone."""
    start = local_midnight(week_start)
    end = local_midnight(week_start + timedelta(days=7))
    return start, end
