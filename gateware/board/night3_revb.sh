#!/bin/bash
# Rev B, the long run (from 2026-11-25 ~16:00Z): night 2's recording schedule with no end and
# the heater off, so the floor reaches days, plus a way for bell to borrow the board for tests.
#
#   The bench is night 2's: the splitter on units 1, 2, 6, 10, 11 (ports 1, 2, 8, 6, 5),
#   locked 33120As on 4 and 9, HO on 13.
#   2026-11-28 ~15:20Z: units 6 and 9 had lost their sources (REVC C6, C7), so Jason moved
#   their cables, each with 50R: splitter port 8 to unit 8, the bottom 33120A to unit 7.
#   Units 6 and 9 are on PARK.  The recording now takes 7 and 8 in their places.
#   2026-11-30 ~16:36Z: both cables, good for two days on 7 and 8, went back to 6 and 9, to
#   test those channels with known-good cables.  The recording takes 6 and 9 again.
#   2026-11-30 18:16-18:42Z: recabled to try the channels not yet measured (Jason).  The
#   splitter (BG7TBL) ports 6, 5, 2, 1 on units 3, 5, 7, 9 (one polarity: the floor), its
#   port 8 (the inverted half) on unit 12, the top 33120A on 6, the bottom one on 8, HO on 13.
#   Units 1, 2, 4, 10, 11 are on PARK.  (Before: ports 6, 2, 5, 1, 8 were on units 1, 2,
#   11, 10, 6.)  Unit 8's IN U.FL and HCLK's U.FL go to the scope, CH2 and CH3.
#
#   every 5 min   20 s of beats on all eight driven units, and the thermometers
#   every hour    instead a continuous 300 s on units 1, 2, 10, 11
#   heater        off (night 2 measured it twice)
#
# Run by gpsdo-night3.service; it runs until night3/stop exists.
#
# Borrowing the board.  A test on bell (hpcheck.py) writes night3/pause holding the epoch
# until which it wants the board.  The recorder finishes the recording it is in, writes
# night3/paused, and waits; it resumes when pause is gone or its time has passed (a test
# that died).  So a test waits for night3/paused before it records.
#
# Disk.  bell's night3_sync.sh moves the recordings off (rsync --remove-source-files).  If
# the free space still falls below 1 GB, recording waits, and events.txt says so.
cd ~/gpsdo-dmtd || exit 1
D=night3; mkdir -p $D
UNITS="3 5 6 7 8 9 12 13"; INPUTS=3,5,6,7,8,9,12,13; LONG="3 5 7 9"
log() { echo "$(date -u +%FT%TZ) $*" >> $D/events.txt; }
bringup() { ./pynq-run bringup.py --inputs $INPUTS > $D/bringup_$(date -u +%Y%m%dT%H%M%S).txt 2>&1
            log "bringup rc=$? ($1)"; }
held() {                       # 0 while a live pause holds the board
  [ -f $D/pause ] || return 1
  local u; u=$(head -c 20 $D/pause | tr -cd 0-9); u=${u:-0}
  [ "$(date +%s)" -lt "$u" ] && return 0
  log "stale pause removed (until $u)"; rm -f $D/pause; return 1
}
log "start; booted $(uptime -s)"
./pynq-run heater.py off >> $D/heater.txt 2>&1; log "heater off"
rm -f $D/paused
bringup "start"
last_long=$(cat $D/last_long 2>/dev/null || echo 0)
low=no
while [ ! -f $D/stop ]; do
  if held; then
    if [ ! -f $D/paused ]; then date +%s > $D/paused; log "paused for a test"; fi
    sleep 2; continue
  fi
  if [ -f $D/paused ]; then rm -f $D/paused; log "resumed"; fi
  if [ "$(df --output=avail -k . | tail -1)" -lt 1000000 ]; then
    [ $low = no ] && log "disk below 1 GB free: waiting"; low=yes; sleep 60; continue
  fi
  [ $low = yes ] && { log "disk ok again"; low=no; }
  t0=$(date +%s)
  if [ $((t0 - last_long)) -ge 3600 ]; then
    ./pynq-run beats.py record 300 $LONG >> $D/log.txt 2>&1
    last_long=$t0; echo $t0 > $D/last_long
  else
    ./pynq-run beats.py record 20 $UNITS >> $D/log.txt 2>&1
  fi
  mv beats_*.npz $D/ 2>/dev/null
  echo "$(date -u +%FT%TZ) heater=off $(./pynq-run temps.py 2>&1 | tail -1)" >> $D/temps.txt
  tail -1 $D/log.txt | grep -q "helper 0.000 Hz" && bringup "helper dead"
  while [ $(date +%s) -lt $((t0 + 300)) ] && [ ! -f $D/stop ] && ! held; do sleep 2; done
done
./pynq-run heater.py off >> $D/heater.txt 2>&1
log "stopped (night3/stop): heater off"
sudo systemctl disable gpsdo-night3.service >> $D/events.txt 2>&1
exit 0
