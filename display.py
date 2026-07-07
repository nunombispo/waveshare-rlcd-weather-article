"""Display facade over the ST7305 reflective panel."""

from machine import Pin, SPI

import pins
from text_sizes import SIZE_LARGE, SIZE_MEDIUM, SIZE_SMALL, SIZE_XL, text_px


class Display:
    MARGIN = 16
    HEADER_H = 24
    FOOTER_H = 24
    CONTENT_GAP = 8

    SIZE_SMALL = SIZE_SMALL
    SIZE_MEDIUM = SIZE_MEDIUM
    SIZE_LARGE = SIZE_LARGE
    SIZE_XL = SIZE_XL

    def __init__(self, panel=None):
        if panel is None:
            panel = self._create_panel()
        self.panel = panel

    @property
    def WIDTH(self):
        return self.panel.WIDTH

    @property
    def HEIGHT(self):
        return self.panel.HEIGHT

    @staticmethod
    def _create_panel():
        miso = Pin(pins.LCD_SPI_MISO_DUMMY, Pin.IN)
        spi = SPI(
            pins.LCD_SPI_ID,
            baudrate=1_000_000,
            polarity=0,
            phase=0,
            sck=Pin(pins.LCD_SCK),
            mosi=Pin(pins.LCD_MOSI),
            miso=miso,
        )
        cs = Pin(pins.LCD_CS, Pin.OUT, value=1)
        dc = Pin(pins.LCD_DC, Pin.OUT, value=0)
        rst = Pin(pins.LCD_RST, Pin.OUT, value=1)
        from st7305 import ST7305

        return ST7305(spi, cs, dc, rst)

    def fill(self, color=0):
        self.panel.fill(color)

    def hline(self, x, y, w, color=1):
        self.panel.hline(x, y, w, color)

    def rect(self, x, y, w, h, color=1, fill=False):
        self.panel.rect(x, y, w, h, color, fill)

    def circle(self, cx, cy, r, color=1, fill=False):
        self.panel.circle(cx, cy, r, color, fill)

    def text(self, string, x, y, color=1, size=SIZE_SMALL):
        self.panel.text(string, x, y, color, size)

    def text_width(self, string, size=SIZE_SMALL):
        return self.panel.text_width(string, size)

    def pixel(self, x, y, color=1):
        self.panel.pixel(x, y, color)

    def refresh(self):
        self.panel.refresh()

    def content_area(self):
        y = self.MARGIN + self.HEADER_H + self.CONTENT_GAP
        bottom = self.HEIGHT - self.MARGIN - self.FOOTER_H - self.CONTENT_GAP
        h = bottom - y
        return self.MARGIN, y, self.WIDTH - 2 * self.MARGIN, h

    @staticmethod
    def text_px(size=SIZE_SMALL):
        return text_px(size)
