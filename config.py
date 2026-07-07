"""Load WiFi and location settings from JSON."""

import json

try:
    import ujson as json  # noqa: F811
except ImportError:
    pass

_DEFAULT = {
    "wifi": {"ssid": "", "password": ""},
    "location": {"latitude": 51.5074, "longitude": -0.1278, "name": "London"},
    "utc_offset_hours": 0,
    "intervals": {"weather_minutes": 10},
}


def _merge(base, override):
    out = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            nested = dict(out[key])
            nested.update(value)
            out[key] = nested
        else:
            out[key] = value
    return out


def load_config():
    for path in ("/data/config.json", "config.json"):
        try:
            with open(path, "r") as f:
                data = json.load(f)
            if isinstance(data, dict):
                print("Config loaded:", path)
                return _merge(_DEFAULT, data)
        except (OSError, ValueError, TypeError):
            pass
    print("Config: using defaults (copy config.example.json)")
    return dict(_DEFAULT)
