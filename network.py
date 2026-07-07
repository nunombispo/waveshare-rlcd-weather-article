"""HTTP client for ESP32 (TLS + memory)."""

import gc
import time

try:
    import urequests as requests
except ImportError:
    import requests  # type: ignore


def _attempt_get(url, timeout):
    resp = requests.get(url, timeout=timeout)
    try:
        if resp.status_code != 200:
            raise OSError("HTTP " + str(resp.status_code))
        return resp.json()
    finally:
        resp.close()


def get_json(url, timeout=20, retries=2):
    gc.collect()

    urls = [url]
    if url.startswith("https://"):
        urls.append("http://" + url[8:])

    last_err = None
    for try_url in urls:
        for _ in range(retries):
            try:
                return _attempt_get(try_url, timeout)
            except OSError as e:
                last_err = e
                print("Network error:", e)
                gc.collect()
                time.sleep_ms(800)
            except Exception as e:
                last_err = e
                print("Network error:", e)
                gc.collect()
                time.sleep_ms(800)

    if last_err is not None:
        raise last_err
    raise OSError("request failed")
