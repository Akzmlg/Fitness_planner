import calendar
from datetime import date, timedelta


def fmt(x):
    """Красивое число: 20.0 -> '20', 20.5 -> '20.5'."""
    try:
        f = float(x)
    except (TypeError, ValueError):
        return str(x)
    if f.is_integer():
        return str(int(f))
    return ("%.2f" % f).rstrip("0").rstrip(".")


def shift_date(d, mode, direction):
    """Сдвиг даты для режима day/week/month."""
    if mode == "day":
        return d + timedelta(days=direction)
    if mode == "week":
        return d + timedelta(weeks=direction)
    month = d.month - 1 + direction
    year = d.year + month // 12
    month = month % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def day_colors(d, current_date, view_mode):
    """Цвета фона/текста для ячейки календаря."""
    today = date.today()
    is_today = (d == today)
    is_cur_week = (d - timedelta(days=d.weekday())) == \
                  (today - timedelta(days=today.weekday()))
    if is_today:
        bg = "#cfe3ff"
    elif is_cur_week:
        bg = "#eef5ff"
    else:
        bg = "white"
    fg = "black"
    if view_mode == "month" and d.month != current_date.month:
        fg = "#aaaaaa"
    return bg, fg