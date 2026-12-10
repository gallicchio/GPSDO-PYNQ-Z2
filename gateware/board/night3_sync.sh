#!/bin/bash
# bell's side of the long run (night3_revb.sh): every 30 minutes, MOVE the PYNQ's finished
# recordings into LOCAL (rsync --remove-source-files, so the PYNQ's 5 GB never fills), and
# copy its text logs (events, log, temps, heater, bringup) without removing them.
#
#   setsid nohup ./night3_sync.sh night3_20261125T1600Z > /dev/null 2>&1 &
#
# Recordings reach night3/ on the PYNQ by mv from the directory they are written in, so every
# file there is complete.  It stops when night3/stop exists on the PYNQ and nothing is left.
PYNQ=${PYNQ_HOST:-xilinx@192.168.8.182}
cd "$(dirname "$0")" || exit 1
LOCAL=${1:?usage: night3_sync.sh LOCAL_DIR}; mkdir -p "$LOCAL"
while true; do
  {
    echo "$(date -u +%FT%TZ) sync"
    rsync -a --remove-source-files --include='*.npz' --exclude='*' "$PYNQ:gpsdo-dmtd/night3/" "$LOCAL/"
    rsync -a --exclude='*.npz' "$PYNQ:gpsdo-dmtd/night3/" "$LOCAL/"
    echo "  rc=$?; $(ls "$LOCAL"/*.npz 2>/dev/null | wc -l) recordings here; PYNQ: $(ssh $PYNQ 'df -h --output=avail ~ | tail -1') free"
  } >> "$LOCAL/sync.log" 2>&1
  if [ -f "$LOCAL/stop" ] && ! ssh $PYNQ 'ls gpsdo-dmtd/night3/*.npz' > /dev/null 2>&1; then exit 0; fi
  sleep 1800
done
