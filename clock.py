"""Clock formatting and NTP sync."""

import time

try:
    import ntptime
except ImportError:
    ntptime = None

_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


import wmo


class Clock:
    def __init__(self, config):
        self._offset = int(config.get("utc_offset_hours", 0)) * 3600

    def sync_ntp(self):
        if ntptime is None:
            return False
        try:
            ntptime.settime()
            print("NTP synced")
            return True
        except Exception as e:
            print("NTP error:", e)
            return False

    def now_local(self):
        return time.gmtime(time.time() + self._offset)

    def format_time(self):
        t = self.now_local()
        return "{:02d}:{:02d}".format(t[3], t[4])

    def format_date(self):
        t = self.now_local()
        return "{} {} {}".format(wmo.weekday_short(t), t[2], _MONTHS[t[1] - 1])
