"""Open-Meteo current weather."""

import gc

import cache
import http_client
import wmo

_BASE = "https://api.open-meteo.com/v1/forecast"


class Weather:
    def __init__(self, config):
        self.config = config
        self._current = None

    def _loc(self):
        loc = self.config.get("location", {})
        return loc.get("latitude", 51.5), loc.get("longitude", -0.1)

    def _url(self):
        lat, lon = self._loc()
        params = (
            "latitude={}&longitude={}"
            "&current=temperature_2m,relative_humidity_2m,apparent_temperature,"
            "weather_code,uv_index"
            "&timezone=auto"
        ).format(lat, lon)
        return _BASE + "?" + params

    def _parse(self, raw):
        cur = raw.get("current", {})
        code = cur.get("weather_code", 3)
        return {
            "temperature": cur.get("temperature_2m"),
            "feels_like": cur.get("apparent_temperature"),
            "humidity": cur.get("relative_humidity_2m"),
            "uv_index": cur.get("uv_index"),
            "weather_code": code,
            "condition": wmo.label(code),
        }

    def fetch(self):
        try:
            raw = http_client.get_json(self._url())
            self._current = self._parse(raw)
            cache.save("weather_current", self._current)
            gc.collect()
            print("Weather updated")
            return True
        except Exception as e:
            print("Weather fetch error:", e)
            return False

    def current(self):
        if self._current is None:
            self._current = cache.load_data("weather_current")
        return self._current or {}

    def updated_label(self):
        return cache.age_label("weather_current")
