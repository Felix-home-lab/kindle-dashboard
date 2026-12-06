#!/bin/sh
# Startet die Dauerschleife im Hintergrund (übersteht das Schließen von KUAL)
DIR=/mnt/us/extensions/dashboard
[ -f /tmp/dashboard.pid ] && kill "$(cat /tmp/dashboard.pid)" 2>/dev/null
nohup sh "$DIR/bin/loop.sh" >/dev/null 2>&1 &
