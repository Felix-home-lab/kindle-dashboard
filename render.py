"""Familien-Dashboard für Kindle Paperwhite 3 (1072x1448, Graustufen).

Erzeugt day0.png (heute) bis day6.png in einem Ausgabeordner.

  python render.py --out site/xyz            # echte Daten (ICS_URL als Umgebungsvariable)
  python render.py --out preview --demo      # Beispieldaten, ohne Internet
"""
import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import reminders
import sources
from sources import TZ, WD

W, H = 1072, 1448
BLACK, DARK, MID, LIGHT, WHITE = 0, 60, 140, 215, 255
M = 60
FONT_DIR = Path(__file__).parent / "fonts"
WEEKDAYS = ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"]
MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
          "September", "Oktober", "November", "Dezember"]

# Standort: Köln Innenstadt. Genauer per Umgebungsvariable LAT/LON.
LAT = float(os.environ.get("LAT") or "50.94")
LON = float(os.environ.get("LON") or "6.96")
PAGES = 7

_fonts = {}


def font(weight, size):
    key = (weight, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(str(FONT_DIR / f"Inter-{weight}.otf"), size)
    return _fonts[key]


# ---------------- Icons ----------------
def _w(s, f=0.06):
    return max(3, int(s * f))


def icon_sun(d, cx, cy, s):
    r = s * 0.22
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=BLACK, width=_w(s))
    for i in range(8):
        a = i * math.pi / 4
        d.line([cx + s * .32 * math.cos(a), cy + s * .32 * math.sin(a),
                cx + s * .45 * math.cos(a), cy + s * .45 * math.sin(a)], fill=BLACK, width=_w(s))


def icon_cloud(d, cx, cy, s):
    w = _w(s)
    parts = [(-0.22, 0.05, 0.2), (0.0, -0.08, 0.27), (0.22, 0.05, 0.2)]
    for fill, shrink in ((BLACK, 0), (WHITE, w)):
        for dx, dy, r in parts:
            R = s * r - shrink
            d.ellipse([cx + dx * s - R, cy + dy * s - R, cx + dx * s + R, cy + dy * s + R], fill=fill)
        d.rectangle([cx - s * .22, cy + s * .05, cx + s * .22, cy + s * .25 - shrink], fill=fill)


def icon_rain(d, cx, cy, s):
    icon_cloud(d, cx, cy - s * .1, s)
    for dx in (-0.18, 0.0, 0.18):
        x = cx + dx * s
        d.line([x, cy + s * .25, x - s * .06, cy + s * .42], fill=BLACK, width=_w(s, .05))


def icon_snow(d, cx, cy, s):
    icon_cloud(d, cx, cy - s * .1, s)
    r = max(3, s * .035)
    for dx, dy in ((-0.18, .3), (0.0, .38), (0.18, .3)):
        x, y = cx + dx * s, cy + dy * s
        d.ellipse([x - r, y - r, x + r, y + r], fill=BLACK)


def icon_storm(d, cx, cy, s):
    icon_cloud(d, cx, cy - s * .1, s)
    x, y = cx, cy + s * .2
    d.polygon([(x + s * .05, y), (x - s * .08, y + s * .14), (x, y + s * .14),
               (x - s * .06, y + s * .3), (x + s * .1, y + s * .1), (x + s * .02, y + s * .1)], fill=BLACK)


def icon_partly(d, cx, cy, s):
    icon_sun(d, cx + s * .15, cy - s * .15, s * .7)
    icon_cloud(d, cx - s * .05, cy + s * .08, s * .85)


ICONS = {"sun": icon_sun, "cloud": icon_cloud, "rain": icon_rain, "partly": icon_partly,
         "snow": icon_snow, "storm": icon_storm}


# ---------------- Layout-Helfer ----------------
def text(d, xy, s, f, fill=BLACK, anchor="la"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def fit(d, s, f, maxw):
    if d.textlength(s, font=f) <= maxw:
        return s
    while s and d.textlength(s + "…", font=f) > maxw:
        s = s[:-1]
    return s.rstrip() + "…"


def section_title(d, y, title):
    text(d, (M, y), title.upper(), font("Bold", 26), fill=MID)
    d.line([M, y + 42, W - M, y + 42], fill=LIGHT, width=2)


# ---------------- Seite ----------------
def render_page(day, page, now, cal, weather, alert, path):
    img = Image.new("L", (W, H), WHITE)
    d = ImageDraw.Draw(img)

    # Kopf
    head = "Heute" if page == 0 else ("Morgen" if page == 1 else WEEKDAYS[day.weekday()])
    text(d, (M, 50), head, font("Bold", 92))
    sub = f"{WEEKDAYS[day.weekday()]}, " if page <= 1 else ""
    text(d, (M, 160), f"{sub}{day.day}. {MONTHS[day.month - 1]}", font("Regular", 40), fill=DARK)
    for i in range(PAGES):
        x, r = W - M - (PAGES - 1 - i) * 30, (9 if i == page else 6)
        if i == page:
            d.ellipse([x - r, 100 - r, x + r, 100 + r], fill=BLACK)
        else:
            d.ellipse([x - r, 100 - r, x + r, 100 + r], outline=BLACK, width=2)

    y = 220
    if alert:
        d.rectangle([0, y, W, y + 74], fill=BLACK)
        tx, ty = M + 22, y + 37
        d.polygon([(tx, ty - 22), (tx - 24, ty + 18), (tx + 24, ty + 18)], fill=WHITE)
        text(d, (tx, ty + 4), "!", font("Black", 28), fill=BLACK, anchor="mm")
        f = font("SemiBold", 30)
        text(d, (M + 66, y + 37), fit(d, "DWD: " + alert, f, W - M - 66 - M), f, fill=WHITE, anchor="lm")
        y += 74
    y += 25

    # Wetter
    w = weather
    if w:
        ICONS[w["icon"]](d, M + 90, y + 90, 180)
        text(d, (M + 220, y + 5), f"{w['temp']}°", font("Bold", 130))
        text(d, (M + 470, y + 20), f"max {w['tmax']}°", font("SemiBold", 38))
        text(d, (M + 470, y + 68), f"min {w['tmin']}°", font("Regular", 38), fill=DARK)
        text(d, (M + 470, y + 116), f"Regen {w['rain']} %", font("Regular", 38), fill=DARK)
        text(d, (M + 225, y + 160), w["text"], font("Medium", 32), fill=DARK)
        y += 212
        cw = (W - 2 * M) / 4
        for i, (label, ic, t, rain) in enumerate(w["hours"][:4]):
            cx = M + cw * i + cw / 2
            if i:
                d.line([M + cw * i, y, M + cw * i, y + 150], fill=LIGHT, width=2)
            text(d, (cx, y), label, font("Medium", 26), fill=DARK, anchor="ma")
            ICONS[ic](d, cx, y + 62, 60)
            text(d, (cx, y + 98), f"{t}°", font("Bold", 30), anchor="ma")
            text(d, (cx, y + 134), f"Regen {rain} %", font("Regular", 22), fill=MID, anchor="ma")
        y += 172
    else:
        text(d, (M, y + 40), "Keine Wetterdaten", font("Medium", 40), fill=MID)
        y += 384

    # Anziehen
    section_title(d, y, "Anziehen" if page else "Heute anziehen")
    y += 58
    x, f = M, font("SemiBold", 34)
    for item in (w["wear"] if w else []):
        tw = d.textlength(item, font=f)
        if x + tw + 48 > W - M:
            break
        d.rounded_rectangle([x, y, x + tw + 48, y + 64], radius=32, outline=BLACK, width=3)
        text(d, (x + 24, y + 32), item, f, anchor="lm")
        x += tw + 64
    y += 86

    # Termine
    section_title(d, y, "Termine")
    y += 58
    events = cal.get(day, [])
    # so viele Zeilen wie Platz, aber genug Raum für "Danach" lassen
    max_rows = max(3, min(8, (H - 58 - 8 - 260 - y) // 54))
    if not events:
        text(d, (M, y), "Keine Termine", font("Medium", 36), fill=MID)
        y += 58
    for idx, (_, t, title, place) in enumerate(events[:max_rows]):
        if idx == max_rows - 1 and len(events) > max_rows:
            text(d, (M + 190, y), f"+ {len(events) - idx} weitere", font("Medium", 34), fill=MID)
            y += 54
            break
        allday = t in ("ganztägig", "Merken")
        if t == "Merken":
            fm = font("Bold", 24)
            tw0 = d.textlength("MERKEN", font=fm)
            d.rounded_rectangle([M, y + 2, M + tw0 + 20, y + 40], radius=8, fill=BLACK)
            text(d, (M + 10, y + 21), "MERKEN", fm, fill=WHITE, anchor="lm")
            ft = font("SemiBold", 38)
            text(d, (M + 190, y), fit(d, title, ft, W - M - (M + 190)), ft)
            y += 54
            continue
        past = (not allday) and day == now.date() and t < now.strftime("%H:%M")
        col = MID if past else BLACK
        text(d, (M, y + (6 if allday else 0)), t, font("Medium" if allday else "Bold", 28 if allday else 34),
             fill=MID if (allday or past) else BLACK)
        ft = font("Medium" if past else "SemiBold", 38)
        title_s = fit(d, title, ft, W - M - (M + 190))
        text(d, (M + 190, y), title_s, ft, fill=col)
        tw = d.textlength(title_s, font=ft)
        if place and M + 190 + tw + 60 < W - M:
            fp = font("Regular", 32)
            text(d, (M + 190 + tw + 18, y + 6), fit(d, "· " + place, fp, W - M - (M + 190 + tw + 18)), fp, fill=MID)
        y += 54
    y += 12

    # Danach: die zwei Folgetage nebeneinander, Termine untereinander
    footer_top = H - 58
    bottom = footer_top - 8
    row_h = 40
    if y + 58 + 56 + row_h <= bottom:
        section_title(d, y, "Danach")
        y += 58
        colw = (W - 2 * M - 30) / 2
        fl, ft = font("Regular", 28), font("Medium", 28)
        for k in (1, 2):
            nd = day + dt.timedelta(days=k)
            x0, yy = M + (k - 1) * (colw + 30), y
            if k == 2:
                d.line([x0 - 15, y, x0 - 15, bottom], fill=LIGHT, width=2)
            nw = WEATHER_CACHE.get(nd)
            if nw:
                ICONS[nw["icon"]](d, x0 + 22, yy + 20, 46)
                text(d, (x0 + colw, yy + 4), f"{nw['tmax']}°/{nw['tmin']}°", font("Regular", 28), fill=DARK, anchor="ra")
            label = "Morgen" if (nd - now.date()).days == 1 else WEEKDAYS[nd.weekday()]
            text(d, (x0 + 58, yy), label, font("Bold", 32))
            yy += 54
            evs = cal.get(nd, [])
            if not evs:
                text(d, (x0, yy), "keine Termine", fl, fill=MID)
            for i, (_, t, title, place) in enumerate(evs):
                rest = len(evs) - i
                if yy + row_h > bottom or (rest > 1 and yy + 2 * row_h > bottom):
                    text(d, (x0, yy), f"+ {rest} weitere", ft, fill=MID)
                    break
                allday = t in ("ganztägig", "Merken")
                if t == "Merken":
                    text(d, (x0, yy), fit(d, "! " + title, font("Bold", 28), colw), font("Bold", 28))
                elif allday:
                    text(d, (x0, yy), fit(d, title, ft, colw), ft)
                else:
                    text(d, (x0, yy), t, ft, fill=DARK)
                    text(d, (x0 + 88, yy), fit(d, title, fl, colw - 88), fl)
                yy += row_h

    # Fußzeile
    d.line([0, footer_top, W, footer_top], fill=BLACK, width=2)
    fz = font("Medium", 28)
    if page > 0:
        text(d, (M, H - 29), "◀  zurück", fz, fill=DARK, anchor="lm")
    text(d, (W / 2, H - 29), f"Stand {now:%H:%M} Uhr", font("Regular", 26), fill=MID, anchor="mm")
    if page < PAGES - 1:
        text(d, (W - M, H - 29), "weiter  ▶", fz, fill=DARK, anchor="rm")
    img.save(path, optimize=True)


WEATHER_CACHE = {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--demo", action="store_true", help="Beispieldaten aus fixtures/ verwenden")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now(TZ)

    if args.demo:
        import demo
        cal, weather, alerts = demo.data(now)
    else:
        ics = (os.environ.get("ICS_URL") or "").strip()
        if not ics:
            print("WARNUNG: Secret ICS_URL fehlt oder ist leer")
        try:
            cal = sources.fetch_calendar(ics_url=ics) if ics else {}
        except Exception as exc:
            print("Kalender nicht abrufbar:", exc)
            cal = {}
        weather = sources.fetch_weather(LAT, LON)
        alerts = sources.fetch_alerts(LAT, LON)

    reminders.add_to(cal, [now.date() + dt.timedelta(days=k) for k in range(PAGES + 3)])
    alert = sources.alert_text(alerts, now)
    for k in range(PAGES + 2):
        dd = now.date() + dt.timedelta(days=k)
        WEATHER_CACHE[dd] = sources.day_weather(weather, dd, now)
    for page in range(PAGES):
        day = now.date() + dt.timedelta(days=page)
        render_page(day, page, now, cal, WEATHER_CACHE[day], alert if page < 2 else None,
                    out / f"day{page}.png")
    (out / "stand.txt").write_text(now.isoformat(timespec="minutes") + "\n")
    print(f"{PAGES} Seiten nach {out} geschrieben.")


if __name__ == "__main__":
    main()
