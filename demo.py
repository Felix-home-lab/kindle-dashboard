"""Beispieldaten für eine Vorschau ohne Internet (python render.py --out preview --demo)."""
import datetime as dt
import random

import sources
from sources import TZ


def data(now):
    today = now.date()
    d = lambda k: today + dt.timedelta(days=k)
    ics = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:demo"]

    def ev(day, start, end, title, place="", allday=False, rrule=None):
        ics.append("BEGIN:VEVENT")
        ics.append(f"UID:{random.random()}@demo")
        if allday:
            ics.append(f"DTSTART;VALUE=DATE:{day:%Y%m%d}")
            ics.append(f"DTEND;VALUE=DATE:{day + dt.timedelta(days=1):%Y%m%d}")
        else:
            ics.append(f"DTSTART;TZID=Europe/Berlin:{day:%Y%m%d}T{start}00")
            ics.append(f"DTEND;TZID=Europe/Berlin:{day:%Y%m%d}T{end}00")
        if rrule:
            ics.append("RRULE:" + rrule)
        ics.append(f"SUMMARY:{title}")
        if place:
            ics.append(f"LOCATION:{place}")
        ics.append("END:VEVENT")

    ev(d(0), "0930", "1030", "Schwimmkurs", "Agrippabad, Kämmergasse 1")
    ev(d(0), "1200", "1400", "Mittagessen bei Oma & Opa")
    ev(d(0), "1500", "1700", "Nikolausfeier Kita", "Turnhalle")
    ev(d(0), "", "", "Nikolaus", allday=True)
    ev(d(1), "0745", "0800", "Kita", rrule="FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR;COUNT=10")
    ev(d(1), "1630", "1700", "Kinderarzt", "Praxis am Ring")
    ev(d(1), "1900", "2100", "Elternabend Kita")
    ev(d(2), "0830", "1200", "Abas Workshop")
    ev(d(2), "1400", "1500", "Adventsbasteln", "Kita")
    ev(d(2), "1700", "1800", "Turnen", "TV Köln")
    ev(d(2), "1930", "2200", "Weihnachtsfeier Verein")
    ev(d(3), "", "", "Müllabfuhr Papier", allday=True)
    ics.append("END:VCALENDAR")
    raw = "\r\n".join(ics).encode()
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".ics", delete=False) as f:
        f.write(raw)
    cal = sources.fetch_calendar(ics_file=f.name)

    days = [d(k).isoformat() for k in range(9)]
    codes = [61, 63, 1, 3, 71, 2, 95, 0, 3]
    tmax = [5, 6, 4, 3, 1, 7, 9, 8, 6]
    tmin = [-1, 1, -2, 0, -3, 2, 4, 3, 1]
    rain = [70, 80, 10, 20, 60, 30, 75, 0, 10]
    hourly = {"time": [], "temperature_2m": [], "precipitation_probability": [], "weather_code": []}
    for k, iso in enumerate(days):
        for h in range(24):
            hourly["time"].append(f"{iso}T{h:02d}:00")
            hourly["temperature_2m"].append(tmin[k] + (tmax[k] - tmin[k]) * max(0, 1 - abs(h - 14) / 10))
            hourly["precipitation_probability"].append(rain[k] if 13 <= h <= 21 else rain[k] // 4)
            hourly["weather_code"].append(codes[k] if 13 <= h <= 21 else 3)
    weather = {"current": {"temperature_2m": 3.2, "weather_code": 61}, "hourly": hourly,
               "daily": {"time": days, "weather_code": codes, "temperature_2m_max": tmax,
                         "temperature_2m_min": tmin, "precipitation_probability_max": rain}}
    exp = (now + dt.timedelta(hours=20)).replace(minute=0).isoformat()
    alerts = [{"event_de": "GLÄTTE", "headline_de": "Amtliche WARNUNG vor GLÄTTE", "expires": exp}]
    return cal, weather, alerts
