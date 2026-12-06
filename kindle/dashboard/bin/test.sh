#!/bin/sh
# Einmaliger Test: WLAN, Download, Anzeige. Ergebnis steht in log.txt
. /mnt/us/extensions/dashboard/bin/common.sh
log "=== Test gestartet ==="
log "Firmware: $(cat /etc/prettyversion.txt 2>/dev/null | head -1)"
log "curl: $(curl --version 2>/dev/null | head -1)"
log "Akku: $(battery)"
wifi_up && log "WLAN ok"
if fetch "$BASE_URL/day0.png" "$CACHE/day0.png"; then
  log "Download ok ($(wc -c < "$CACHE/day0.png") Bytes)"
  show "$CACHE/day0.png"
  log "Anzeige ok"
else
  eips 2 10 "Download fehlgeschlagen - siehe log.txt" >/dev/null 2>&1
fi
log "=== Test beendet ==="
