#!/bin/bash
# The first overnight run with real GPSDOs on every channel (from 2026-12-10): basement, no GPS.
# What is on each channel: driver/cabling.py, copied into the run directory at the start, and
# DroneSDR/GPSDO-comparison/GPSDO-PCB-Test-Setup.md.
#
#   every 5 min   20 s of beats on all 13 units; then 20 s of pps timestamps on P1-P12
#                 (pps_check.py); the board thermometers and the 1-Wire probes (temps.py); the
#                 Leo Bodnars' HID status (lb/lb_read.py, read-only); and status queries to the
#                 TF-GNSSDO (`clock`, `gnss`) and the Rb (`S`), whose answers land in
#                 serial_log.py's files with everything else the units print
#   every hour    instead of the 20 s: 300 s unbroken on units 2 3 4 5 (the drone candidates)
#   heater        off
#
# It does NOT run bringup.py at the start: the board is already programmed, and restarting
# the Si5351 would put a step into cont_record.py's recording of the HP oven test.  It does
# run it if the helper dies.
#
# Run as xilinx, detached:   setsid -f bash gpsdo_run.sh gpsdo_20261210 > /dev/null 2>&1 < /dev/null
# Stop:                      touch ~/gpsdo-dmtd/gpsdo_20261210/stop
# bell's gpsdo_sync.sh moves the recordings off.  Below 1 GB free, recording waits.
cd ~/gpsdo-dmtd || exit 1
D=${1:?usage: gpsdo_run.sh RUN_DIR}; mkdir -p "$D"
UNITS="1 2 3 4 5 6 7 8 9 10 11 12 13"; INPUTS=1,2,3,4,5,6,7,8,9,10,11,12,13; LONG="2 3 4 5"
log() { echo "$(date -u +%FT%TZ) $*" >> "$D/events.txt"; }
ask() {                         # ask USB_SERIAL 'text\r\n': write a query; serial_log.py logs the answer
  local p; p=$(ls /dev/serial/by-id/*"$1"* 2>/dev/null | head -1)
  [ -n "$p" ] && sudo sh -c "printf '$2' > '$p'"
}
cp driver/cabling.py "$D/cabling.py"
log "start; booted $(uptime -s); cabling $(grep -o "CABLED = '[^']*'" driver/cabling.py)"
./pynq-run heater.py off >> "$D/heater.txt" 2>&1; log "heater off"
last_long=0; low=no
while [ ! -f "$D/stop" ]; do
  if [ "$(df --output=avail -k . | tail -1)" -lt 1000000 ]; then
    [ $low = no ] && log "disk below 1 GB free: waiting"; low=yes; sleep 60; continue
  fi
  [ $low = yes ] && { log "disk ok again"; low=no; }
  t0=$(date +%s)
  if [ $((t0 - last_long)) -ge 3600 ]; then
    ./pynq-run beats.py record 300 $LONG >> "$D/log.txt" 2>&1; last_long=$t0
  else
    ./pynq-run beats.py record 20 $UNITS >> "$D/log.txt" 2>&1
  fi
  mv beats_*.npz "$D/" 2>/dev/null
  tail -1 "$D/log.txt" | grep -q "helper 0.000 Hz" && {
    ./pynq-run bringup.py --inputs $INPUTS > "$D/bringup_$(date -u +%Y%m%dT%H%M%S).txt" 2>&1
    log "helper dead: bringup rc=$?"; }
  ./pynq-run pps_check.py 20 >> "$D/pps.txt" 2>&1; mv pps_*.npz "$D/" 2>/dev/null
  echo "$(date -u +%FT%TZ) $(./pynq-run temps.py 2>&1 | tail -1)" >> "$D/temps.txt"
  { echo "== $(date -u +%FT%TZ)"; sudo python3 lb/lb_read.py 2>&1; } >> "$D/lb_status.txt"
  ask FTER3DQU 'clock\r\n'; sleep 1; ask FTER3DQU 'gnss\r\n'      # TF-GNSSDO-10
  ask FTDI6J52 'S\r'                                                 # FE-5680A Rb
  while [ "$(date +%s)" -lt $((t0 + 300)) ] && [ ! -f "$D/stop" ]; do sleep 2; done
done
./pynq-run heater.py off >> "$D/heater.txt" 2>&1
log "stopped ($D/stop): heater off"
