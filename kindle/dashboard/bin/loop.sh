#!/bin/sh
# Dauerschleife: stündlich Bild holen und anzeigen.
# Beenden: Power-Taste ca. 20-40 Sekunden halten -> Neustart in die normale Kindle-Oberfläche.
. /mnt/us/extensions/dashboard/bin/common.sh
echo $$ > /tmp/dashboard.pid
log "=== Dashboard gestartet, Akku $(battery) ==="

# Kindle-Oberfläche anhalten, damit sie das Bild nicht übermalt und Tipper nichts auslösen
lipc-set-prop com.lab126.powerd preventScreenSaver 1 2>/dev/null
sleep 2
stop lab126_gui >/dev/null 2>&1 || stop framework >/dev/null 2>&1
sleep 3

while true; do
  if wifi_up && fetch "$BASE_URL/day0.png" "$CACHE/day0.png"; then
    show "$CACHE/day0.png"
    log "Aktualisiert, Akku $(battery)"
  elif [ -f "$CACHE/day0.png" ]; then
    show "$CACHE/day0.png"
  fi
  # Schlafen bis zur nächsten FETCH_MINUTE
  now_min=$(date +%M | sed 's/^0//'); now_sec=$(date +%S | sed 's/^0//')
  wait=$(( (FETCH_MINUTE - now_min) * 60 - now_sec ))
  [ $wait -le 60 ] && wait=$((wait + 3600))
  sleep $wait
done
