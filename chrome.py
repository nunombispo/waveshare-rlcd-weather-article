"""Header and footer chrome for every screen."""

from icons import BATTERY_ICON_H, BATTERY_ICON_W, WIFI_ICON_W, draw_battery, draw_wifi
from text_sizes import text_px

_HEADER_GAP = 8
_HEADER_ICON_GAP = 6
_CHROME_TEXT_DY = 3


def _line_h(size):
    return text_px(size)


def _chrome_line_gap(disp, text_h):
    band_h = disp.FOOTER_H
    return (band_h - text_h) // 2 + _CHROME_TEXT_DY


def _footer_top(disp):
    return disp.HEIGHT - disp.MARGIN - disp.FOOTER_H


def _truncate_text(disp, text, max_w, size):
    if disp.text_width(text, size) <= max_w:
        return text
    trimmed = text
    while len(trimmed) > 1 and disp.text_width(trimmed + "...", size) > max_w:
        trimmed = trimmed[:-1]
    return trimmed + "..."


def draw_divider(disp, y, margin=None):
    m = margin if margin is not None else disp.MARGIN
    disp.hline(m, y, disp.WIDTH - 2 * m)


def draw_header(disp, title, time_str, battery=None, wifi=None):
    m = disp.MARGIN
    top = m
    text_h = _line_h(disp.SIZE_MEDIUM)
    line_gap = _chrome_line_gap(disp, text_h)
    text_y = top
    icon_y = top + (text_h - BATTERY_ICON_H) // 2

    time_w = disp.text_width(time_str, disp.SIZE_MEDIUM)
    time_x = (disp.WIDTH - time_w) // 2
    battery_x = disp.WIDTH - m - BATTERY_ICON_W
    wifi_x = battery_x - _HEADER_ICON_GAP - WIFI_ICON_W

    title_max_w = max(0, time_x - m - _HEADER_GAP)
    if title_max_w > 0:
        title_line = _truncate_text(disp, title, title_max_w, disp.SIZE_MEDIUM)
        disp.text(title_line, m, text_y, size=disp.SIZE_MEDIUM)

    disp.text(time_str, time_x, text_y, size=disp.SIZE_MEDIUM)

    if wifi is not None:
        draw_wifi(
            disp,
            wifi_x,
            icon_y,
            connected=wifi.get("connected", False),
            level=wifi.get("level", 0),
        )

    if battery is not None:
        draw_battery(
            disp,
            battery_x,
            icon_y,
            percent=battery.get("percent"),
            charging=battery.get("charging", False),
        )

    draw_divider(disp, text_y + text_h + line_gap)


def draw_footer(disp, page_index, page_count, date_str="", updated_str=""):
    m = disp.MARGIN
    top = _footer_top(disp)
    text_h = _line_h(disp.SIZE_MEDIUM)
    line_gap = _chrome_line_gap(disp, text_h)
    draw_divider(disp, top)
    y = top + line_gap

    counter = "{}/{}".format(page_index + 1, max(1, page_count))
    disp.text(counter, m, y, size=disp.SIZE_MEDIUM)
    counter_right = m + disp.text_width(counter, disp.SIZE_MEDIUM)

    date_right = m
    if date_str:
        date_w = disp.text_width(date_str, disp.SIZE_MEDIUM)
        date_x = (disp.WIDTH - date_w) // 2
        date_right = date_x + date_w
        disp.text(date_str, date_x, y, size=disp.SIZE_MEDIUM)

    if updated_str:
        max_w = disp.WIDTH - m - max(counter_right + _HEADER_GAP, date_right + _HEADER_GAP)
        label = _truncate_text(disp, updated_str, max(0, max_w), disp.SIZE_MEDIUM)
        label_w = disp.text_width(label, disp.SIZE_MEDIUM)
        disp.text(label, disp.WIDTH - m - label_w, y, size=disp.SIZE_MEDIUM)
