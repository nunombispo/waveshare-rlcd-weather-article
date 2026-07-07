"""WiFi and battery status icons."""

SEGMENT_BODY_W = 38
SEGMENT_BODY_H = 16
SEGMENT_BAR_W = 5
SEGMENT_BAR_GAP = 1
SEGMENT_PAD = 3
SEGMENT_NUB_W = 3
SEGMENT_NUB_H = 8


def _blit_mono(disp, data, width, height, x, y, scale=1):
    for row in range(height):
        bits = data[row]
        for col in range(width):
            if bits & (1 << (width - 1 - col)):
                if scale == 1:
                    disp.pixel(x + col, y + row, 1)
                else:
                    px = x + col * scale
                    py = y + row * scale
                    for dy in range(scale):
                        for dx in range(scale):
                            disp.pixel(px + dx, py + dy, 1)


def _segment_track_w(bar_count):
    return bar_count * SEGMENT_BAR_W + (bar_count - 1) * SEGMENT_BAR_GAP


def _draw_segment_icon(disp, x, y, filled, bar_count, nub=False):
    body_w = SEGMENT_BODY_W
    body_h = SEGMENT_BODY_H
    disp.rect(x, y, body_w, body_h, fill=False)

    if nub:
        nub_y = y + (body_h - SEGMENT_NUB_H) // 2
        disp.rect(x + body_w, nub_y, SEGMENT_NUB_W, SEGMENT_NUB_H, fill=True)

    track_w = _segment_track_w(bar_count)
    inner_w = body_w - 2 * SEGMENT_PAD
    inner_h = body_h - 2 * SEGMENT_PAD
    inner_x = x + SEGMENT_PAD + max(0, (inner_w - track_w) // 2)
    inner_y = y + SEGMENT_PAD
    filled = max(0, min(bar_count, int(filled)))

    bx = inner_x
    for i in range(bar_count):
        if i < filled:
            disp.rect(bx, inner_y, SEGMENT_BAR_W, inner_h, fill=True)
        bx += SEGMENT_BAR_W + SEGMENT_BAR_GAP


WIFI_BAR_COUNT = 4
WIFI_ICON_W = SEGMENT_BODY_W
WIFI_ICON_H = SEGMENT_BODY_H


def draw_wifi(disp, x, y, connected=True, level=4):
    filled = 0
    if connected and level > 0:
        filled = min(WIFI_BAR_COUNT, int(level))
    _draw_segment_icon(disp, x, y, filled, WIFI_BAR_COUNT, nub=False)


BATTERY_BAR_COUNT = 5
BATTERY_ICON_W = SEGMENT_BODY_W + SEGMENT_NUB_W
BATTERY_ICON_H = SEGMENT_BODY_H


def draw_battery(disp, x, y, percent=None, charging=False):
    if charging:
        filled = BATTERY_BAR_COUNT
    elif percent is None or percent <= 0:
        filled = 0
    else:
        filled = min(BATTERY_BAR_COUNT, (int(percent) + 19) // 20)
    _draw_segment_icon(disp, x, y, filled, BATTERY_BAR_COUNT, nub=True)
