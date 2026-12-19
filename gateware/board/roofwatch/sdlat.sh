#!/bin/bash
# Runs ON the PYNQ, read-only but for ~/sdlat.log: once a second, the SD card's write queue.
# Why (2026-12-19, GPSDO_QUIRKS.md "Recorder FIFO overflows"): every overflow is a stall at a chunk
# boundary, and the stalls grow; the card writes ~6 MB/min in bursts (most seconds idle, one second
# in 70 with 56 s of queued write time). This logs each second whose writes waited 10 s or more in
# all (ms_writing, field 8 of /sys/block/mmcblk0/stat), to set beside the overflows' stall times.
# Start: nohup timeout 7d bash sdlat.sh > /dev/null 2>&1 &   (stops itself after 7 days)
renice -n 19 -p $$ > /dev/null 2>&1; ionice -c 3 -p $$ > /dev/null 2>&1
S=/sys/block/mmcblk0/stat
p=($(cat $S))
echo "$(date -u +%FT%TZ) start: writes ms_writing inflight per second, logged when ms_writing >= 10000" >> ~/sdlat.log
while sleep 1; do
  c=($(cat $S))
  dms=$(( c[7] - p[7] ))
  if [ "$dms" -ge 10000 ]; then
    echo "$(date -u +%FT%T.%3NZ) writes=$(( c[4] - p[4] )) ms_writing=$dms inflight=${c[8]} sectors=$(( c[6] - p[6] ))" >> ~/sdlat.log
  fi
  p=("${c[@]}")
done
