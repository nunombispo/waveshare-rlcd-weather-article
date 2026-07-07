"""Battery voltage via ADC (GPIO4, 3x divider)."""

import time

from machine import ADC, Pin

import pins

_DIVIDER = 3.0
_SAMPLES = 16


def _voltage_to_percent(voltage):
    if voltage is None:
        return None
    if voltage < 3.0:
        return 0
    if voltage > 4.12:
        return 100
    return int(round((voltage - 3.0) / 1.12 * 100))


def _adc_atten():
    return getattr(ADC, "ATTN_12DB", ADC.ATTN_11DB)


class Battery:
    def __init__(self, pin=None):
        self.adc = ADC(Pin(pin or pins.BATTERY_ADC_PIN))
        self.adc.atten(_adc_atten())
        self._use_uv = hasattr(self.adc, "read_uv")
        self._cache = None

    def _sample_pin_volts(self):
        if self._use_uv:
            total = 0
            for _ in range(_SAMPLES):
                total += self.adc.read_uv()
                time.sleep_ms(2)
            return (total / _SAMPLES) / 1_000_000.0
        total = 0
        for _ in range(_SAMPLES):
            total += self.adc.read()
            time.sleep_ms(2)
        return (total / _SAMPLES) / 4095.0 * 3.3

    def poll(self):
        try:
            voltage = self._sample_pin_volts() * _DIVIDER
            prev = self._cache
            charging = prev.get("charging", False) if prev else False
            if prev is not None:
                prev_v = prev.get("voltage")
                if prev_v is not None:
                    if voltage > prev_v + 0.04:
                        charging = True
                    elif voltage < prev_v - 0.02:
                        charging = False
            self._cache = {
                "percent": _voltage_to_percent(voltage),
                "charging": charging,
            }
        except Exception as e:
            print("Battery error:", e)

    def status(self):
        if self._cache is None:
            self.poll()
        return self._cache or {"percent": None, "charging": False}
