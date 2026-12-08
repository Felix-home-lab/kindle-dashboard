"""Wiederkehrende Erinnerungen. Wochentage: 0=Montag ... 6=Sonntag."""

REMINDERS = [
    {"days": [6, 0], "text": "Apfelbacher Bestellung"},
    {"days": [3], "text": "Apfelbacher Kiste rausstellen"},
]


def add_to(cal, days):
    """Erinnerungen als eigene Einträge in den Kalender-Dict einfügen (oben einsortiert)."""
    for day in days:
        for r in REMINDERS:
            if day.weekday() in r["days"]:
                cal.setdefault(day, []).insert(0, ("00:00", "Merken", r["text"], ""))
