"""Wi-Fi connection management."""

import gc
import time

_network = None
_stats = None


def _import_network():
    global _network
    if _network is None:
        import network
        _network = network
    return _network


def _wlan_stats(network):
    global _stats
    if _stats is None:
        fail = set()
        for name in (
            "STAT_WRONG_PASSWORD",
            "STAT_NO_AP_FOUND",
            "STAT_CONNECT_FAIL",
            "STAT_ASSOC_FAIL",
            "STAT_BEACON_TIMEOUT",
            "STAT_HANDSHAKE_TIMEOUT",
        ):
            if hasattr(network, name):
                fail.add(getattr(network, name))
        if not fail:
            fail = {-1, -2, -3, 201, 202, 203, 204, 200}
        _stats = {
            "got_ip": getattr(network, "STAT_GOT_IP", 1010),
            "connecting": getattr(network, "STAT_CONNECTING", 1001),
            "fail": fail,
        }
    return _stats


def _sta_if(network):
    try:
        return network.WLAN.IF_STA
    except AttributeError:
        return network.STA_IF


def _ap_if(network):
    try:
        return network.WLAN.IF_AP
    except AttributeError:
        return network.AP_IF


class WiFi:
    def __init__(self, config):
        self.config = config
        self.wlan = None
        self._backoff_until = 0
        self._fail_streak = 0
        self._busy = False

    def _credentials(self):
        wifi = self.config.get("wifi", {})
        ssid = str(wifi.get("ssid", "")).strip()
        password = wifi.get("password", "")
        if password is None:
            password = ""
        return ssid, str(password)

    def _ensure_wlan(self):
        if self.wlan is not None:
            return self.wlan
        gc.collect()
        network = _import_network()
        self.wlan = network.WLAN(_sta_if(network))
        return self.wlan

    def _disable_ap(self, network):
        try:
            ap = network.WLAN(_ap_if(network))
            if ap.active():
                ap.active(False)
                time.sleep_ms(200)
        except Exception:
            pass

    def _activate_sta(self, wlan):
        network = _import_network()
        self._disable_ap(network)
        if not wlan.active():
            wlan.active(True)
            time.sleep_ms(1000)

    def _wait_for(self, wlan, timeout):
        network = _import_network()
        stats = _wlan_stats(network)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                if wlan.isconnected():
                    return True
                status = wlan.status()
                if status == stats["got_ip"]:
                    return True
                if status in stats["fail"]:
                    return False
            except Exception:
                pass
            time.sleep_ms(250)
        return wlan.isconnected()

    def _try_connect(self, wlan, ssid, password, timeout):
        network = _import_network()
        stats = _wlan_stats(network)
        self._activate_sta(wlan)
        if wlan.isconnected():
            return True
        try:
            status = wlan.status()
            if status == stats["connecting"]:
                if self._wait_for(wlan, 8):
                    return True
                wlan.disconnect()
                time.sleep_ms(800)
        except Exception:
            pass
        wlan.connect(ssid, password)
        return self._wait_for(wlan, timeout)

    def connect(self, timeout=25, force=False):
        now = time.time()
        if self._busy:
            return self.is_connected()
        if not force and now < self._backoff_until:
            return self.is_connected()
        if self.is_connected():
            return True

        ssid, password = self._credentials()
        if not ssid:
            print("WiFi: no SSID in config")
            return False

        self._busy = True
        try:
            wlan = self._ensure_wlan()
            print("WiFi: connecting...")
            if self._try_connect(wlan, ssid, password, timeout):
                self._fail_streak = 0
                self._backoff_until = 0
                print("WiFi OK:", wlan.ifconfig()[0])
                return True
            self._fail_streak += 1
            backoff = min(600, 60 * self._fail_streak)
            self._backoff_until = time.time() + backoff
            print("WiFi failed, retry in {}s".format(backoff))
            return False
        except OSError as e:
            print("WiFi error:", e)
            return False
        finally:
            self._busy = False

    def is_connected(self):
        if self.wlan is None:
            return False
        try:
            return self.wlan.isconnected()
        except OSError:
            return False

    def status(self):
        if not self.is_connected():
            return {"connected": False, "level": 0}
        level = 3
        try:
            rssi = self.wlan.status("rssi")
            if rssi is not None:
                if rssi >= -55:
                    level = 4
                elif rssi >= -65:
                    level = 3
                elif rssi >= -75:
                    level = 2
                else:
                    level = 1
        except (OSError, TypeError, ValueError):
            pass
        return {"connected": True, "level": level}
