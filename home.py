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


def _format_temp(celsius, unit="C"):
    if celsius is None:
        return "--"
    rounded = round(float(celsius))
    if abs(float(celsius) - rounded) < 0.05:
        value = str(int(rounded))
    else:
        value = "{:.1f}".format(celsius)
    return value + "\u00b0" + unit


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
    temp = _format_temp(state.get("temperature"))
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

    _col_text(disp, temp, right_x, right_w, y, disp.SIZE_XL)
    y += _lh(disp.SIZE_XL) + _ROW_GAP

    if hum_str:
        _col_text(disp, hum_str, right_x, right_w, y, disp.SIZE_MEDIUM)
        y += _lh(disp.SIZE_MEDIUM) + _ROW_GAP

    _col_text(disp, condition, right_x, right_w, y, disp.SIZE_MEDIUM)
    y += _lh(disp.SIZE_MEDIUM) + _ROW_GAP

    if has_feels:
        feels_line = "Feels " + _format_temp(feels)
        _col_text(disp, feels_line, right_x, right_w, y, disp.SIZE_MEDIUM)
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
