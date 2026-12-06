# Familien-Dashboard für einen alten Kindle

Erzeugt stündlich ein Graustufenbild (1072 × 1448, Kindle Paperwhite 3) mit
Terminen, Wetter, DWD-Warnungen und Kleidungstipp. GitHub Actions rendert die
Bilder und veröffentlicht sie über GitHub Pages; der Kindle holt sie ab.

## Einrichtung

1. Settings → Pages → Source: **GitHub Actions**
2. Settings → Secrets and variables → Actions → **Secrets**:
   - `ICS_URL`: iCal-Adresse des Familienkalenders
   - `DASH_TOKEN`: zufälliger Ordnername, z. B. `d-x7k2…`
3. Optional unter **Variables**: `LAT`, `LON` (Standard: Köln Innenstadt)
4. Actions → „Dashboard bauen“ → **Run workflow**

Bilder: `https://<org>.github.io/<repo>/<DASH_TOKEN>/day0.png` … `day6.png`

## Lokal testen

    pip install -r requirements.txt
    python render.py --out preview --demo

## Kindle

`kindle/dashboard` ist eine KUAL-Erweiterung. In `dashboard.conf` die
Bildadresse eintragen und den Ordner nach `extensions/` auf den Kindle kopieren.
Beenden der Daueranzeige: Power-Taste 20–40 s halten (Neustart).

Quellen: Open-Meteo (Wetter), Bright Sky / DWD (Warnungen).
