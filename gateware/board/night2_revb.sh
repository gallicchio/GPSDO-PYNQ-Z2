#!/bin/bash
# Rev B, night 2 (from 2026-11-24 ~21:45Z): characterise the board before the 24 h GPSDO run.
#
#   Splitter (one source) on units 1, 2, 6, 10, 11 (ports 1, 2, 8, 6, 5: 10 and 11 swapped
#   from night 1); locked 33120As on 4 and 9; HO on 13.  The heater on E3646A output 2 at 12 V.
#
#   every 5 min   20 s of beats on all eight units, and the thermometers
#   every hour    instead a continuous 300 s on units 1, 2, 10, 11 (rev A's 300 s set; six
#                 units would not fit in the PYNQ's memory), for tau 4-60 s
#   heater        fully on from +6 h to +8 h and from +10 h to +12 h: the board alone warms,
#                 for a ps/K to set against rev A's N1
#
# Run by gpsdo-night2.service, so it survives a reset of the Zynq (one happened while
# cables were moved, 2026-11-24 ~21:29Z): the schedule is kept in night2/start_epoch, the
# Si5351 is re-programmed at every start, and again whenever a recording finds the helper
# dead.  It stops at +22 h and disables its service.
cd ~/gpsdo-dmtd || exit 1
D=night2; mkdir -p $D
[ -f $D/start_epoch ] || date +%s > $D/start_epoch
START=$(cat $D/start_epoch); END=$((START + 22 * 3600))
UNITS="1 2 4 6 9 10 11 13"; INPUTS=1,2,4,6,9,10,11,13; LONG="1 2 10 11"
log() { echo "$(date -u +%FT%TZ) $*" >> $D/events.txt; }
finish() { ./pynq-run heater.py off >> $D/heater.txt 2>&1; log "done: heater off"
           sudo systemctl disable gpsdo-night2.service >> $D/events.txt 2>&1; exit 0; }
[ "$(date +%s)" -ge $END ] && finish
bringup() { ./pynq-run bringup.py --inputs $INPUTS > $D/bringup_$(date -u +%Y%m%dT%H%M%S).txt 2>&1
            log "bringup rc=$? ($1)"; H=unknown; }
log "start; booted $(uptime -s)"
bringup "start"
want() { e=$(( $(date +%s) - START ))
         if [ $e -ge 21600 -a $e -lt 28800 ] || [ $e -ge 36000 -a $e -lt 43200 ]; then echo on; else echo off; fi; }
last_long=$(cat $D/last_long 2>/dev/null || echo 0)
while [ "$(date +%s)" -lt $END ]; do
  t0=$(date +%s)
  w=$(want)
  if [ "$w" != "$H" ]; then ./pynq-run heater.py $w >> $D/heater.txt 2>&1; H=$w; log "heater $w"; fi
  if [ $((t0 - last_long)) -ge 3600 ]; then
    ./pynq-run beats.py record 300 $LONG >> $D/log.txt 2>&1
    last_long=$t0; echo $t0 > $D/last_long
  else
    ./pynq-run beats.py record 20 $UNITS >> $D/log.txt 2>&1
  fi
  mv beats_*.npz $D/ 2>/dev/null
  echo "$(date -u +%FT%TZ) heater=$H $(./pynq-run temps.py 2>&1 | tail -1)" >> $D/temps.txt
  tail -1 $D/log.txt | grep -q "helper 0.000 Hz" && bringup "helper dead"
  s=$((300 - ($(date +%s) - t0))); [ $s -gt 0 ] && sleep $s
done
finish
