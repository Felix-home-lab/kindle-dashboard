"""Datenquellen: Familienkalender (ICS), Wetter (Open-Meteo), Warnungen (DWD via Bright Sky)."""
import datetime as dt
from zoneinfo import ZoneInfo

import icalendar
import recurring_ical_events
import requests

TZ = ZoneInfo("Europe/Berlin")
UA = {"User-Agent": "kindle-dashboard (private family display)"}


# ---------------- Kalender ----------------
def fetch_calendar(ics_url=None, ics_file=None, days=9):
    """Liefert {date: [(sort_key, zeit_text, titel, ort), ...]} für heute + days."""
    if ics_file:
        raw = open(ics_file, "rb").read()
    else:
        r = requests.get(ics_url, headers=UA, timeout=30)
        r.raise_for_status()
        raw = r.content
        # Nur Zahlen ausgeben: die Logs eines öffentlichen Repos sind öffentlich
        print(f"Kalender: HTTP {r.status_code}, {len(raw)} Bytes, Typ {r.headers.get('Content-Type')}")
    cal = icalendar.Calendar.from_ical(raw)
    all_events = list(cal.walk("VEVENT"))
    print(f"Kalender: {len(all_events)} Termine im Feed insgesamt")
    if all_events:
        starts = sorted(str(e.get("DTSTART").dt)[:10] for e in all_events if e.get("DTSTART"))
        print(f"Kalender: frühester {starts[0]}, spätester {starts[-1]}")
    today = dt.datetime.now(TZ).date()
    start = dt.datetime.combine(today, dt.time(), TZ)
    end = start + dt.timedelta(days=days)
    out = {}
    for ev in recurring_ical_events.of(cal).between(start, end):
        title = str(ev.get("SUMMARY", "")).strip() or "(ohne Titel)"
        place = str(ev.get("LOCATION", "") or "").strip().split(",")[0]
        s = ev.decoded("DTSTART")
        e = ev.decoded("DTEND") if ev.get("DTEND") else None
        if isinstance(s, dt.datetime):
            s = s.astimezone(TZ) if s.tzinfo else s.replace(tzinfo=TZ)
            out.setdefault(s.date(), []).append((s.strftime("%H:%M"), s.strftime("%H:%M"), title, place))
        else:  # ganztägig, ggf. mehrtägig
            last = (e - dt.timedelta(days=1)) if isinstance(e, dt.date) and e > s else s
            d = s
            while d <= last:
                out.setdefault(d, []).append(("00:00", "ganztägig", title, place))
                d += dt.timedelta(days=1)
    print(f"Kalender: {sum(len(v) for v in out.values())} Termine in den nächsten {days} Tagen")
    for d in out:
        out[d].sort(key=lambda x: (x[1] != "ganztägig", x[0], x[2]))
    return out


# ---------------- Wetter ----------------
def fetch_weather(lat, lon):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat, "longitude": lon, "timezone": "Europe/Berlin", "forecast_days": 8,
        "current": "temperature_2m,weather_code",
        "hourly": "temperature_2m,precipitation_probability,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
    }
    r = requests.get(url, params=params, headers=UA, timeout=30)
    r.raise_for_status()
    return r.json()


def fetch_alerts(lat, lon):
    try:
        r = requests.get("https://api.brightsky.dev/alerts", params={"lat": lat, "lon": lon},
                         headers=UA, timeout=30)
        r.raise_for_status()
        return r.json().get("alerts", [])
    except Exception as exc:  # Warnungen sind nice-to-have
        print("Warnungen nicht abrufbar:", exc)
        return []


def icon_for(code):
    if code is None:
        return "cloud"
    if code <= 1:
        return "sun"
    if code == 2:
        return "partly"
    if code in (71, 73, 75, 77, 85, 86):
        return "snow"
    if code in (95, 96, 99):
        return "storm"
    if code >= 51:
        return "rain"
    return "cloud"  # 3, 45, 48 (bedeckt, Nebel)


TEXT = {0: "Sonnig", 1: "Überwiegend sonnig", 2: "Wechselnd bewölkt", 3: "Bedeckt",
        45: "Nebel", 48: "Nebel mit Reif", 51: "Leichter Niesel", 53: "Niesel", 55: "Starker Niesel",
        56: "Gefrierender Niesel", 57: "Gefrierender Niesel", 61: "Leichter Regen", 63: "Regen",
        65: "Starker Regen", 66: "Gefrierender Regen", 67: "Gefrierender Regen", 71: "Leichter Schnee",
        73: "Schnee", 75: "Starker Schnee", 77: "Schneegriesel", 80: "Regenschauer", 81: "Regenschauer",
        82: "Heftige Schauer", 85: "Schneeschauer", 86: "Schneeschauer", 95: "Gewitter",
        96: "Gewitter mit Hagel", 99: "Gewitter mit Hagel"}


def wear_for(tmin, tmax, rain, code):
    items = []
    if tmin is not None and tmin <= 8:
        items.append("Mütze")
    if tmin is not None and tmin <= 4:
        items += ["Schal", "Handschuhe"]
    if code in (71, 73, 75, 77, 85, 86) or (tmax is not None and tmax <= 1):
        items.append("Schneehose")
    if rain is not None and rain >= 50:
        items += ["Regenjacke", "Gummistiefel"]
    elif rain is not None and rain >= 30:
        items.append("Regenjacke")
    if tmax is not None and tmax >= 24:
        items += ["Sonnenhut", "Sonnencreme"]
    if not items:
        items.append("Jacke" if (tmax or 0) < 18 else "T-Shirt")
    return items[:5]


def day_weather(w, day, now):
    """Wetter-Block für einen Tag aus der Open-Meteo-Antwort."""
    d = w["daily"]
    iso = day.isoformat()
    if iso not in d["time"]:
        return None
    i = d["time"].index(iso)
    code, tmax, tmin, rain = (d["weather_code"][i], d["temperature_2m_max"][i],
                              d["temperature_2m_min"][i], d["precipitation_probability_max"][i])
    h = w["hourly"]
    hours = []
    for hh in (7, 12, 16, 20):
        key = f"{iso}T{hh:02d}:00"
        if key in h["time"]:
            j = h["time"].index(key)
            hours.append((f"{hh} Uhr", icon_for(h["weather_code"][j]),
                          round(h["temperature_2m"][j]), h["precipitation_probability"][j] or 0))
    is_today = day == now.date()
    temp = round(w["current"]["temperature_2m"]) if is_today else round(tmax)
    return {
        "icon": icon_for(w["current"]["weather_code"] if is_today else code),
        "temp": temp, "temp_label": "jetzt" if is_today else "max",
        "tmax": round(tmax), "tmin": round(tmin), "rain": rain or 0,
        "text": TEXT.get(w["current"]["weather_code"] if is_today else code, ""), "hours": hours,
        "wear": wear_for(tmin, tmax, rain, code),
    }


def alert_text(alerts, now):
    active = []
    for a in alerts:
        try:
            exp = dt.datetime.fromisoformat(a["expires"]).astimezone(TZ) if a.get("expires") else None
        except Exception:
            exp = None
        if exp and exp < now:
            continue
        name = a.get("event_de") or a.get("headline_de") or "Wetterwarnung"
        name = name[0].upper() + name[1:].lower()
        until = f" · bis {WD[exp.weekday()]} {exp:%H:%M}" if exp else ""
        active.append(name + until)
    return active[0] if active else None


WD = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
