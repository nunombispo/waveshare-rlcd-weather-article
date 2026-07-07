# ST7305 reflective LCD driver (MicroPython).
# 4.2" 400x300 — Waveshare ESP32-S3-RLCD-4.2 (display_bsp.cpp)
# Plain Python drawing (no viper) for stability on MP 1.28 + ESP32-S3.

import time
import framebuf

from text_sizes import clamp_size, text_px


def debug(msg):
    pass

_SPI_CHUNK = 4092

WIDTH = 400
HEIGHT = 300
_H4 = HEIGHT >> 2


def _rlcd_pixel(buf, h4, height, width, x, y, color):
    if x < 0 or y < 0 or x >= width or y >= height:
        return
    inv_y = height - 1 - y
    block_y = inv_y >> 2
    local_y = inv_y & 3
    byte_x = x >> 1
    local_x = x & 1
    idx = byte_x * h4 + block_y
    mask = 1 << (7 - ((local_y << 1) | local_x))
    if color:
        buf[idx] = buf[idx] | mask
    else:
        buf[idx] = buf[idx] & ~mask


def _draw_glyph_scaled(panel, glyph, h4, height, width, x, y, color, scale):
    dy = 0
    while dy < 8:
        row = glyph[dy]
        dx = 0
        while dx < 8:
            if row & (1 << (7 - dx)):
                px = x + (7 - dx) * scale
                py = y + dy * scale
                sy = 0
                while sy < scale:
                    sx = 0
                    while sx < scale:
                        _rlcd_pixel(panel, h4, height, width, px + sx, py + sy, color)
                        sx += 1
                    sy += 1
            dx += 1
        dy += 1


def _hline(buf, h4, height, width, x, y, w, color):
    i = 0
    while i < w:
        _rlcd_pixel(buf, h4, height, width, x + i, y, color)
        i += 1


def _vline(buf, h4, height, width, x, y, h, color):
    i = 0
    while i < h:
        _rlcd_pixel(buf, h4, height, width, x, y + i, color)
        i += 1


def _fill_rect(buf, h4, height, width, x, y, w, h, color):
    dy = 0
    while dy < h:
        dx = 0
        while dx < w:
            _rlcd_pixel(buf, h4, height, width, x + dx, y + dy, color)
            dx += 1
        dy += 1


def _line(buf, h4, height, width, x0, y0, x1, y1, color):
    dx = x1 - x0
    if dx < 0:
        dx = -dx
    sx = 1
    if x0 >= x1:
        sx = -1
    dy = y1 - y0
    if dy < 0:
        dy = -dy
    sy = 1
    if y0 >= y1:
        sy = -1
    err = dx - dy
    while True:
        if x0 >= 0 and x0 < width and y0 >= 0 and y0 < height:
            _rlcd_pixel(buf, h4, height, width, x0, y0, color)
        if x0 == x1 and y0 == y1:
            break
        e2 = err << 1
        if e2 > -dy:
            err -= dy
            x0 += sx
        if e2 < dx:
            err += dx
            y0 += sy


def _plot_circle_octants(buf, h4, height, width, cx, cy, x, y, color):
    px = cx + x
    py = cy + y
    if px >= 0 and px < width and py >= 0 and py < height:
        _rlcd_pixel(buf, h4, height, width, px, py, color)
    px = cx - x
    if px >= 0 and px < width and py >= 0 and py < height:
        _rlcd_pixel(buf, h4, height, width, px, py, color)
    py = cy - y
    if px >= 0 and px < width and py >= 0 and py < height:
        _rlcd_pixel(buf, h4, height, width, px, py, color)
    px = cx + x
    if px >= 0 and px < width and py >= 0 and py < height:
        _rlcd_pixel(buf, h4, height, width, px, py, color)

    px = cx + y
    py = cy + x
    if px >= 0 and px < width and py >= 0 and py < height:
        _rlcd_pixel(buf, h4, height, width, px, py, color)
    px = cx - y
    if px >= 0 and px < width and py >= 0 and py < height:
        _rlcd_pixel(buf, h4, height, width, px, py, color)
    py = cy - x
    if px >= 0 and px < width and py >= 0 and py < height:
        _rlcd_pixel(buf, h4, height, width, px, py, color)
    px = cx + y
    if px >= 0 and px < width and py >= 0 and py < height:
        _rlcd_pixel(buf, h4, height, width, px, py, color)


def _circle(buf, h4, height, width, cx, cy, r, color, fill):
    if r <= 0:
        if fill and r == 0:
            if cx >= 0 and cx < width and cy >= 0 and cy < height:
                _rlcd_pixel(buf, h4, height, width, cx, cy, color)
        return
    if fill:
        r2 = r * r
        dy = -r
        while dy <= r:
            yy = dy * dy
            dx = -r
            while dx <= r:
                if dx * dx + yy <= r2:
                    px = cx + dx
                    py = cy + dy
                    if px >= 0 and px < width and py >= 0 and py < height:
                        _rlcd_pixel(buf, h4, height, width, px, py, color)
                dx += 1
            dy += 1
    else:
        x = 0
        y = r
        d = 3 - (r << 1)
        while x <= y:
            _plot_circle_octants(buf, h4, height, width, cx, cy, x, y, color)
            if d > 0:
                y -= 1
                d -= (y << 2)
            d += (x << 2) + 6
            x += 1


class ST7305:
    """4.2\" 400x300 ST7305 — text and shapes."""

    WIDTH = WIDTH
    HEIGHT = HEIGHT

    SIZE_SMALL = 1
    SIZE_MEDIUM = 2
    SIZE_LARGE = 3
    SIZE_XL = 4

    def __init__(self, spi, cs_pin, dc_pin, res_pin):
        self.spi = spi
        self.cs = cs_pin
        self.dc = dc_pin
        self.rs = res_pin
        self.cmd = bytearray(1)
        debug("ST7305: allocating buffer...")
        self.buffer = bytearray(self.WIDTH * self.HEIGHT // 8)
        self._glyph = bytearray(8)
        self._glyph_fb = framebuf.FrameBuffer(
            self._glyph, 8, 8, framebuf.MONO_HMSB
        )
        self.caset = bytearray([0x12, 0x2A])
        self.raset = bytearray([0x00, 0xC7])
        debug("ST7305 buffer alloc OK")
        debug("ST7305: panel init...")
        self._init()
        debug("ST7305 init OK")

    def _write_data(self, data):
        self.cs.value(0)
        if isinstance(data, (bytearray, memoryview)):
            mv = memoryview(data)
            n = len(mv)
            i = 0
            while i < n:
                end = i + _SPI_CHUNK
                if end > n:
                    end = n
                self.spi.write(mv[i:end])
                i = end
        elif data:
            self.spi.write(bytearray(data))
        self.cs.value(1)

    def _send(self, command, data=None):
        self.cmd[0] = command
        self.dc.value(0)
        self.cs.value(0)
        self.spi.write(self.cmd)
        self.cs.value(1)
        self.dc.value(1)
        if data is not None:
            self._write_data(data)

    def _reset(self):
        time.sleep_ms(50)
        self.rs.value(0)
        time.sleep_ms(20)
        self.rs.value(1)
        time.sleep_ms(50)

    def _init(self):
        self._reset()
        for command in (
            (0xD6, [0x17, 0x02]),
            (0xD1, [0x01]),
            (0xC0, [0x11, 0x04]),
            (0xC1, [0x69, 0x69, 0x69, 0x69]),
            (0xC2, [0x19, 0x19, 0x19, 0x19]),
            (0xC4, [0x4B, 0x4B, 0x4B, 0x4B]),
            (0xC5, [0x19, 0x19, 0x19, 0x19]),
            (0xD8, [0x80, 0xE9]),
            (0xB2, [0x02]),
            (0xB3, [0xE5, 0xF6, 0x05, 0x46, 0x77, 0x77, 0x77, 0x77, 0x76, 0x45]),
            (0xB4, [0x05, 0x46, 0x77, 0x77, 0x77, 0x77, 0x76, 0x45]),
            (0x62, [0x32, 0x03, 0x1F]),
            (0xB7, [0x13]),
            (0xB0, [0x64]),
            (0x11, []),
            200,
            (0xC9, [0x00]),
            (0x36, [0x48]),
            (0x3A, [0x11]),
            (0xB9, [0x20]),
            (0xB8, [0x29]),
            (0x21, []),
            (0x2A, [0x12, 0x2A]),
            (0x2B, [0x00, 0xC7]),
            (0x35, [0x00]),
            (0xD0, [0xFF]),
            (0x38, []),
            (0x29, []),
        ):
            if isinstance(command, tuple):
                self._send(command[0], command[1])
            else:
                time.sleep_ms(command)

    def fill(self, color):
        val = 0xFF if color else 0x00
        buf = self.buffer
        for i in range(len(buf)):
            buf[i] = val

    def clear_text(self, color=0):
        self.fill(color)

    def _clip_rect(self, x, y, w, h):
        if w <= 0 or h <= 0:
            return None
        if x < 0:
            w += x
            x = 0
        if y < 0:
            h += y
            y = 0
        if x + w > self.WIDTH:
            w = self.WIDTH - x
        if y + h > self.HEIGHT:
            h = self.HEIGHT - y
        if w <= 0 or h <= 0:
            return None
        return x, y, w, h

    def pixel(self, x, y, color=1):
        if 0 <= x < self.WIDTH and 0 <= y < self.HEIGHT:
            _rlcd_pixel(self.buffer, _H4, self.HEIGHT, self.WIDTH, x, y, color)

    def hline(self, x, y, w, color=1):
        clipped = self._clip_rect(x, y, w, 1)
        if clipped is None:
            return
        x, y, w, _ = clipped
        _hline(self.buffer, _H4, self.HEIGHT, self.WIDTH, x, y, w, color)

    def vline(self, x, y, h, color=1):
        clipped = self._clip_rect(x, y, 1, h)
        if clipped is None:
            return
        x, y, _, h = clipped
        _vline(self.buffer, _H4, self.HEIGHT, self.WIDTH, x, y, h, color)

    def line(self, x0, y0, x1, y1, color=1):
        _line(self.buffer, _H4, self.HEIGHT, self.WIDTH, x0, y0, x1, y1, color)

    def rect(self, x, y, w, h, color=1, fill=False):
        clipped = self._clip_rect(x, y, w, h)
        if clipped is None:
            return
        x, y, w, h = clipped
        buf = self.buffer
        if fill:
            _fill_rect(buf, _H4, self.HEIGHT, self.WIDTH, x, y, w, h, color)
        else:
            _hline(buf, _H4, self.HEIGHT, self.WIDTH, x, y, w, color)
            _hline(buf, _H4, self.HEIGHT, self.WIDTH, x, y + h - 1, w, color)
            _vline(buf, _H4, self.HEIGHT, self.WIDTH, x, y, h, color)
            _vline(buf, _H4, self.HEIGHT, self.WIDTH, x + w - 1, y, h, color)

    def circle(self, cx, cy, r, color=1, fill=False):
        _circle(
            self.buffer, _H4, self.HEIGHT, self.WIDTH,
            cx, cy, r, color, 1 if fill else 0,
        )

    @staticmethod
    def text_scale_size(size=SIZE_SMALL):
        px = text_px(size)
        return px, px, px

    def text_width(self, string, size=SIZE_SMALL):
        return len(str(string)) * text_px(size)

    def text(self, string, x, y, color=1, size=SIZE_SMALL):
        size = clamp_size(size)
        char_px = text_px(size)
        cx = x
        for ch in str(string):
            if cx + char_px > self.WIDTH or y + char_px > self.HEIGHT:
                break
            if cx < 0:
                cx += char_px
                continue
            self._glyph_fb.fill(0)
            self._glyph_fb.text(ch, 0, 0, 1)
            _draw_glyph_scaled(
                self.buffer, self._glyph, _H4, self.HEIGHT, self.WIDTH,
                cx, y, color, char_px // 8,
            )
            cx += char_px

    def show_text(self):
        self.refresh()

    def refresh(self):
        self._send(0x2A, self.caset)
        self._send(0x2B, self.raset)
        self._send(0x2C, self.buffer)


ST7305_400x300 = ST7305
