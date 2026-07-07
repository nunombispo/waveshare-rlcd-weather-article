# Waveshare Weather — Home Screen

Minimal MicroPython project for the [Waveshare ESP32-S3 4.2" Reflective LCD](https://www.waveshare.com/esp32-s3-rlcd-4.2.htm). Companion code for a [developer-service.blog](https://developer-service.blog) article.

Renders a single **home page** with live weather from [Open-Meteo](https://open-meteo.com/), plus header (clock, WiFi, battery) and footer (date, last updated).

## Layout

```
main.py          entry point, WiFi, fetch loop
home.py          home screen layout
chrome.py        header and footer
icons.py         WiFi / battery glyphs
weather_icons.py WMO weather bitmaps
weather.py       Open-Meteo current conditions
wifi.py          STA connection
http_client.py   HTTP client
config.py        load config.json
cache.py         offline weather cache
clock.py         NTP + date/time labels
battery.py       ADC battery level
display.py       ST7305 setup + drawing helpers
st7305.py        low-level panel driver
pins.py          board pin map
text_sizes.py    font size tokens
boot.py          create /data/cache on boot
```

## Flash to the board

1. Install [MicroPython](https://micropython.org/download/ESP32_GENERIC_S3/) on the ESP32-S3.
2. Copy every `.py` file in this folder to the device root.
3. Copy `config.example.json` to `/data/config.json` on the device and edit WiFi + location.
4. Copy `boot.py` to the device root (creates cache directory).
5. **Hardware reset** (not IDE soft reboot).

On boot: connect WiFi → NTP sync → fetch weather → draw home screen. Weather refetches every 10 minutes (configurable). Clock and battery update every minute.

## Config

`/data/config.json` (preferred) or `config.json` in the device root:

```json
{
  "wifi": { "ssid": "...", "password": "..." },
  "location": {
    "latitude": 38.7223,
    "longitude": -9.1393,
    "name": "Lisbon"
  },
  "utc_offset_hours": 1,
  "intervals": { "weather_minutes": 10 }
}
```

If WiFi fails, the last cached forecast in `/data/cache/` is still shown.

## Full firmware

The complete multi-page firmware lives in the parent repo under `quiet_forecast/`.
