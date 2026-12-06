#!/bin/sh
# Gemeinsame Funktionen für das Familien-Dashboard
DIR=/mnt/us/extensions/dashboard
. "$DIR/dashboard.conf"
LOG="$DIR/log.txt"
CACHE="$DIR/cache"
mkdir -p "$CACHE"

log() {
  echo "$(date '+%Y-%m-%d %H:%M:%S') $*" >> "$LOG"
  # Log klein halten
  if [ "$(wc -c < "$LOG")" -gt 200000 ]; then
    tail -n 500 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
  fi
}

wifi_up() {
  lipc-set-prop com.lab126.cmd wirelessEnable 1 2>/dev/null
  i=0
  while [ $i -lt 60 ]; do
    state=$(lipc-get-prop com.lab126.wifid cmState 2>/dev/null)
    [ "$state" = "CONNECTED" ] && return 0
    sleep 1; i=$((i + 1))
  done
  log "WLAN nicht verbunden (Status: $state)"
  return 1
}

# fetch URL ZIELDATEI
fetch() {
  rm -f "$2.part"
  if command -v curl >/dev/null 2>&1; then
    if curl -fsS --max-time 60 -o "$2.part" "$1" 2>>"$LOG"; then
      mv "$2.part" "$2"; return 0
    fi
    log "curl mit Zertifikatsprüfung fehlgeschlagen, versuche ohne"
    if curl -fsSk --max-time 60 -o "$2.part" "$1" 2>>"$LOG"; then
      log "HINWEIS: Abruf klappt nur ohne Zertifikatsprüfung"
      mv "$2.part" "$2"; return 0
    fi
  fi
  if wget -q -O "$2.part" "$1" 2>>"$LOG"; then
    mv "$2.part" "$2"; return 0
  fi
  log "Abruf fehlgeschlagen: $1"
  rm -f "$2.part"
  return 1
}

show() {
  eips -c >/dev/null 2>&1
  eips -f -g "$1" >/dev/null 2>&1 || log "eips konnte $1 nicht anzeigen"
}

battery() {
  gasgauge-info -c 2>/dev/null || lipc-get-prop com.lab126.powerd battLevel 2>/dev/null
}
