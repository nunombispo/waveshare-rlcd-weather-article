"""Small JSON cache for offline weather."""

import json
import os
import time

try:
    import ujson as json  # noqa: F811
except ImportError:
    pass

CACHE_DIR = "/data/cache"


def ensure_cache_dir():
    try:
        os.mkdir("/data")
    except OSError:
        pass
    parts = CACHE_DIR.replace("\\", "/").split("/")
    acc = ""
    for part in parts:
        if not part:
            continue
        acc = acc + "/" + part if acc else part
        try:
            os.mkdir(acc)
        except OSError:
            pass


def _path(name):
    if name.endswith(".json"):
        return CACHE_DIR + "/" + name
    return CACHE_DIR + "/" + name + ".json"


def save(name, data):
    ensure_cache_dir()
    payload = {"fetched_at": time.time(), "data": data}
    with open(_path(name), "w") as f:
        json.dump(payload, f)


def load(name):
    try:
        with open(_path(name), "r") as f:
            return json.load(f)
    except (OSError, ValueError, TypeError):
        return None


def load_data(name):
    payload = load(name)
    if payload is None:
        return None
    return payload.get("data")


def fetched_at(name):
    payload = load(name)
    if payload is None:
        return None
    return payload.get("fetched_at")


def age_label(name):
    ts = fetched_at(name)
    if ts is None:
        return "No data"
    secs = int(time.time() - ts)
    if secs < 60:
        return str(secs) + "s ago"
    if secs < 3600:
        return str(secs // 60) + "m ago"
    return str(secs // 3600) + "h ago"
