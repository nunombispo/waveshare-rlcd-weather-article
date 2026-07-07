"""Waveshare weather home screen — live data via WiFi + Open-Meteo."""

import gc
import time

import cache
from battery import Battery
from clock import Clock
from config import load_config
from display import Display
from home import render_home
from weather import Weather
from wifi import WiFi


def build_state(config, clock, wifi, weather, battery):
    cur = weather.current()
    loc = config.get("location", {})
    bat = battery.status()
    return {
        "location": loc.get("name", ""),
        "temperature": cur.get("temperature"),
        "humidity": cur.get("humidity"),
        "feels_like": cur.get("feels_like"),
        "uv_index": cur.get("uv_index"),
        "weather_code": cur.get("weather_code", 3),
        "condition": cur.get("condition", "Waiting"),
        "time": clock.format_time(),
        "wifi": wifi.status(),
        "battery": bat,
        "page_index": 0,
        "page_count": 1,
        "date_label": clock.format_date(),
        "updated_label": weather.updated_label(),
    }


def main():
    config = load_config()
    cache.ensure_cache_dir()

    disp = Display()
    wifi = WiFi(config)
    weather = Weather(config)
    battery = Battery()
    clock = Clock(config)

    wifi.connect()
    if wifi.is_connected():
        clock.sync_ntp()
        weather.fetch()
    else:
        print("Offline — using cached weather if available")

    gc.collect()

    interval = int(config.get("intervals", {}).get("weather_minutes", 10)) * 60
    last_minute = -1
    last_weather = time.time()
    dirty = True

    while True:
        now = time.time()
        t = clock.now_local()

        if not wifi.is_connected():
            wifi.connect()

        if wifi.is_connected() and now - last_weather >= interval:
            if weather.fetch():
                dirty = True
            last_weather = now

        if t[4] != last_minute:
            last_minute = t[4]
            battery.poll()
            dirty = True

        if dirty:
            render_home(disp, build_state(config, clock, wifi, weather, battery))
            disp.refresh()
            dirty = False

        time.sleep(1)


if __name__ == "__main__":
    main()
