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
wmo.py           WMO weather-code labels
wifi.py          STA connection
http_client.py   HTTP client (not named network.py — clashes with built-in)
config.py        load config.json
cache.py         offline weather cache
clock.py         NTP + date/time labels
battery.py       ADC battery level
display.py       ST7305 setup + drawing helpers
st7305.py        low-level panel driver
pins.py          board pin map
text_sizes.py    font size tokens
boot.py          create /data/cache on boot
sync_device.py   host-side deploy script (not copied to the board)
```

## Flash to the board

1. Install [MicroPython](https://micropython.org/download/ESP32_GENERIC_S3/) on the ESP32-S3.
2. Install [mpremote](https://docs.micropython.org/en/latest/reference/mpremote.html) on your PC: `python -m pip install mpremote`
3. Copy `config.example.json` to `/data/config.json` on the device and edit WiFi + location (or use `--with-config` below).
4. Deploy from this folder:

```bash
python sync_device.py --port COM5
```

After a full device erase or fresh MicroPython flash, run once with `--force`. Use `--dry-run` to preview changes without touching the board.

```bash
python sync_device.py --port COM5 --force
python sync_device.py --port COM5 --with-config   # also push config.example.json → /data/config.json
python sync_device.py --dry-run
```

The script uploads every root `.py` file except `sync_device.py`, then hard-resets the board (use `--no-reset` to skip). **Hardware reset** after first upload is recommended if the display stays blank.

### Manual copy

You can also copy every `.py` file except `sync_device.py` to the device root with Thonny or mpremote. `boot.py` must be on the device — MicroPython runs it before `main.py`.

## Runtime

On boot: connect WiFi → NTP sync → fetch weather → draw home screen.

| What | Interval |
|------|----------|
| Weather API fetch | 10 min (configurable) |
| Clock / battery / screen redraw | ~1 min |
| Footer “updated” label | e.g. `5m`, `2h` (no “ago”) |

Temperature is drawn as a number, a small circle for °, then `C` — the built-in 8×8 font has no degree glyph.

If WiFi fails, the last cached forecast in `/data/cache/` is still shown.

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
