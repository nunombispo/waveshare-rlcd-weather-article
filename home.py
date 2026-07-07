"""Home screen — current weather at a glance."""

from chrome import draw_footer, draw_header
from text_sizes import text_px
from weather_icons import ICON_W, draw_weather_icon

_ICON_SCALE = 4
_ICON_PX = ICON_W * _ICON_SCALE
_LEFT_COL_W = _ICON_PX + 8
_COL_GAP = 12
_ROW_GAP = 14
_LOC_GAP = 16


def _lh(size):
    return text_px(size)


def _temp_value(celsius):
    if celsius is None:
        return "--"
    rounded = round(float(celsius))
    if abs(float(celsius) - rounded) < 0.05:
        return str(int(rounded))
    return "{:.1f}".format(celsius)


def _temp_width(disp, celsius, size):
    value = _temp_value(celsius)
    char_px = text_px(size)
    if value == "--":
        return len(value) * char_px
    gap = max(2, char_px // 8)
    deg = max(4, char_px // 4)
    return len(value) * char_px + gap + deg + gap + char_px


def _draw_temp(disp, celsius, x, y, size):
    value = _temp_value(celsius)
    char_px = text_px(size)
    disp.text(value, x, y, size=size)
    if value == "--":
        return
    x += len(value) * char_px
    gap = max(2, char_px // 8)
    x += gap
    r = max(2, char_px // 6)
    disp.circle(x + r, y + char_px // 4, r, fill=True)
    x += r * 2 + gap
    disp.text("C", x, y, size=size)


def _col_temp(disp, celsius, col_x, col_w, y, size):
    tw = _temp_width(disp, celsius, size)
    x = col_x + max(0, (col_w - tw) // 2)
    _draw_temp(disp, celsius, x, y, size)


def _col_feels(disp, celsius, col_x, col_w, y, size):
    prefix = "Feels "
    tw = disp.text_width(prefix, size) + _temp_width(disp, celsius, size)
    x = col_x + max(0, (col_w - tw) // 2)
    disp.text(prefix, x, y, size=size)
    _draw_temp(disp, celsius, x + disp.text_width(prefix, size), y, size)


def _format_uv(value):
    if value is None:
        return None
    rounded = round(float(value))
    if abs(float(value) - rounded) < 0.05:
        return str(int(rounded))
    return "{:.1f}".format(value)


def _truncate(disp, text, max_w, size):
    if disp.text_width(text, size) <= max_w:
        return text
    trimmed = text
    while len(trimmed) > 1 and disp.text_width(trimmed + "...", size) > max_w:
        trimmed = trimmed[:-1]
    return trimmed + "..."


def _col_text(disp, text, col_x, col_w, y, size):
    line = _truncate(disp, text, col_w, size)
    tw = disp.text_width(line, size)
    x = col_x + max(0, (col_w - tw) // 2)
    disp.text(line, x, y, size=size)


def _text_stack_height(disp, has_loc, has_humidity, has_feels, has_uv):
    h = 0
    if has_loc:
        h += _lh(disp.SIZE_MEDIUM) + _LOC_GAP
    h += _lh(disp.SIZE_XL) + _ROW_GAP
    if has_humidity:
        h += _lh(disp.SIZE_MEDIUM) + _ROW_GAP
    h += _lh(disp.SIZE_MEDIUM)
    if has_feels:
        h += _ROW_GAP + _lh(disp.SIZE_MEDIUM)
    if has_uv:
        h += _ROW_GAP + _lh(disp.SIZE_MEDIUM)
    return h


def render_home(disp, state):
    """Draw the home page. *state* is a plain dict (see main.py for fields)."""
    loc = state.get("location", "")
    temp = state.get("temperature")
    humidity = state.get("humidity")
    feels = state.get("feels_like")
    uv = state.get("uv_index")
    code = state.get("weather_code", 3)
    condition = state.get("condition", "Waiting")

    hum_str = None
    if humidity is not None:
        hum_str = str(int(humidity)) + "%"

    uv_str = _format_uv(uv)
    has_feels = feels is not None
    has_uv = uv_str is not None

    disp.fill(0)
    draw_header(
        disp,
        "Home",
        state.get("time", "--:--"),
        state.get("battery"),
        state.get("wifi"),
    )
    cx, cy, cw, ch = disp.content_area()

    right_x = cx + _LEFT_COL_W + _COL_GAP
    right_w = cw - _LEFT_COL_W - _COL_GAP

    text_h = _text_stack_height(disp, bool(loc), hum_str is not None, has_feels, has_uv)
    block_h = max(_ICON_PX, text_h)
    block_y = cy + max(0, (ch - block_h) // 2)

    icon_x = cx + (_LEFT_COL_W - _ICON_PX) // 2
    icon_y = block_y + (block_h - _ICON_PX) // 2
    draw_weather_icon(disp, code, icon_x, icon_y, scale=_ICON_SCALE)

    y = block_y + (block_h - text_h) // 2
    if loc:
        _col_text(disp, loc, right_x, right_w, y, disp.SIZE_MEDIUM)
        y += _lh(disp.SIZE_MEDIUM) + _LOC_GAP

    _col_temp(disp, temp, right_x, right_w, y, disp.SIZE_XL)
    y += _lh(disp.SIZE_XL) + _ROW_GAP

    if hum_str:
        _col_text(disp, hum_str, right_x, right_w, y, disp.SIZE_MEDIUM)
        y += _lh(disp.SIZE_MEDIUM) + _ROW_GAP

    _col_text(disp, condition, right_x, right_w, y, disp.SIZE_MEDIUM)
    y += _lh(disp.SIZE_MEDIUM) + _ROW_GAP

    if has_feels:
        _col_feels(disp, feels, right_x, right_w, y, disp.SIZE_MEDIUM)
        y += _lh(disp.SIZE_MEDIUM) + _ROW_GAP

    if has_uv:
        _col_text(disp, "UV " + uv_str, right_x, right_w, y, disp.SIZE_MEDIUM)

    draw_footer(
        disp,
        state.get("page_index", 0),
        state.get("page_count", 1),
        state.get("date_label", ""),
        state.get("updated_label", ""),
    )
