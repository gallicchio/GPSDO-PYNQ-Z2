#!/bin/bash
# The supervisor of the long runs with all 13 units (from 2026-12-10): first the undisciplined
# baseline in the basement, then about a week on the roof of Parsons with GPS.
# gpsdo-week.service runs it as xilinx; RUN comes from ~/gpsdo-dmtd/gpsdo-week.env.
#
#   always       week_record.py: every transition of all 13 units and every pps edge, without a
#                break, into RUN/cont_<UTC>/ (a new directory per start).  Restarted if it exits
#                or its heartbeat goes stale; bringup.py first if the PL does not hold
#                dmtd_top.bit (after a reboot boot.py loads base.bit) or the helper is dead.
#   every 10 s   the serial queries in week_queries.sh (sourced every tick with T = the tick
#                number, so it sets its own cadences; edit it, no restart).  The answers land
#                in serial_log.py's files.  (Only the TF-GNSSDO and the Rb are asked anything:
#                the ZYT's box polls its UCCM every 4 s itself, the TM-4 and the NMEA units
#                broadcast, and a write could collide with the ZYT's controller or reach the
#                TM-4's NVRAM.)
#   every 20 s   the Leo Bodnars' HID status (lb_status.txt): gps_lock, pll_locked, antenna_ok,
#                so a lock is timed to 20 s
#   every 60 s   the recorder check, and a check that temps_loop.py (the board's thermometers
#                and the 1-Wire probes, every 60 s, into temps.txt) is running and writing
#   every 5 min  a status line (status.txt): uptime, free space, NTP offset, the last chunk
#   heater       off
#
#   sudo systemctl stop gpsdo-week     the recorder finishes its chunk; it stays down until
#                                      started again (or the next boot)
#   touch RUN/stop                     the same, from inside the run
# What is plugged in where: driver/cabling.py, copied into RUN at every start.
# The work is all inside main(), called on the last line: bash parses the whole function
# before running it, so editing this file cannot derail a copy that is running.
cd /home/xilinx/gpsdo-dmtd || exit 1
RUN=${1:?usage: gpsdo_week.sh RUN_DIR}; mkdir -p "$RUN"; rm -f "$RUN/stop"
INPUTS=1,2,3,4,5,6,7,8,9,10,11,12,13
log() { echo "$(date -u +%FT%TZ) $*" >> "$RUN/events.txt"; }
ask() {                          # ask USB_SERIAL 'text': write a query; serial_log.py logs the answer
  local p; p=$(ls /dev/serial/by-id/*"$1"* 2>/dev/null | head -1)
  [ -n "$p" ] && sudo sh -c "printf '$2' > '$p'"
}
newest() { ls -d "$RUN"/cont_* 2>/dev/null | tail -1; }
rec_pid() {                      # the newest recorder's pid, if it has not written `done`
  local d; d=$(newest)
  [ -n "$d" ] && [ -f "$d/pid" ] && [ ! -f "$d/done" ] && cat "$d/pid"
}
rec_alive() {                    # running, with a heartbeat (or a start) in the last 200 s
  local d p f; d=$(newest); p=$(rec_pid); [ -n "$p" ] || return 1
  sudo kill -0 "$p" 2>/dev/null || return 1
  f=$d/alive; [ -f "$f" ] || f=$d/meta.json        # the poll loop's own mark, not the writer's
  [ $(( $(date +%s) - $(stat -c %Y "$f") )) -lt 200 ]
}
stop_rec() {
  local p i; p=$(rec_pid); [ -n "$p" ] || return 0
  sudo kill -TERM "$p" 2>/dev/null
  for i in $(seq 1 90); do sudo kill -0 "$p" 2>/dev/null || return 0; sleep 1; done
  sudo kill -KILL "$p" 2>/dev/null; log "recorder $p did not stop: killed"
}
# Every step that touches I2C, USB or the PL has a timeout: pynq's XIic_Send has none, and
# once hung for good (2026-12-10 05:03Z, after a reboot).
bringup() {
  stop_rec
  timeout -k 10 300 ./pynq-run bringup.py --inputs $INPUTS > "$RUN/bringup_$(date -u +%Y%m%dT%H%M%SZ).txt" 2>&1
  log "bringup rc=$? ($1)"
}
core_ok() { timeout -k 10 120 ./pynq-run core_ok.py >> "$RUN/core_ok.txt" 2>&1; }
start_rec() {
  # After a soft reboot the board stays powered and the helper keeps running: only the
  # bitstream is missing.  Load it, and run bringup (I2C) only if the helper is not running.
  if core_ok; then
    log "core ok: $(tail -1 "$RUN/core_ok.txt")"
  else
    log "core not ready: $(tail -1 "$RUN/core_ok.txt")"
    timeout -k 10 180 ./pynq-run load_bit.py >> "$RUN/core_ok.txt" 2>&1
    log "bitstream load rc=$?: $(tail -1 "$RUN/core_ok.txt")"
    if core_ok; then
      log "core ok after the load: $(tail -1 "$RUN/core_ok.txt")"
    else
      log "helper not running: $(tail -1 "$RUN/core_ok.txt")"; bringup "helper not running"
    fi
  fi
  timeout -k 10 120 ./pynq-run heater.py off >> "$RUN/heater.txt" 2>&1
  setsid ./pynq-run week_record.py "$RUN" 60 >> "$RUN/recorder.out" 2>&1 < /dev/null &
  local i; for i in $(seq 1 120); do      # the overlay's .hwh takes ~40 s to parse
    d=$(newest); [ -n "$d" ] && [ -f "$d/pid" ] && [ "$d" != "$1" ] && break; sleep 2
  done
  log "recorder started: $(newest)"
}

main() {
# CPU 1 is the recorder's poll loop: hardware interrupts to CPU 0 (systemd's own default
# affinity is CPU 0 too: /etc/systemd/system.conf.d/gpsdo-cpu.conf)
echo 1 | sudo tee /proc/irq/default_smp_affinity > /dev/null 2>&1
for f in /proc/irq/*/smp_affinity; do echo 1 | sudo tee "$f" > /dev/null 2>&1; done
cp driver/cabling.py "$RUN/cabling_$(date -u +%Y%m%dT%H%M%SZ).py"
log "supervisor start; booted $(uptime -s); $(grep -o "CABLED = '[^']*'" driver/cabling.py)"
T=0; tl_start=0
while [ ! -f "$RUN/stop" ]; do
  t0=$(date +%s)
  if (( T % 6 == 0 )); then
    if ! rec_alive; then
      d=$(newest); why="not running"
      [ -n "$d" ] && [ -f "$d/done" ] && why="exited ($(cat "$d/done"))"
      [ -n "$d" ] && [ ! -f "$d/done" ] && [ -f "$d/pid" ] && why="stalled or gone"
      log "recorder $why: restarting"
      if [ -n "$d" ] && grep -q "HELPER DEAD" "$d/heartbeat" 2>/dev/null; then
        bringup "helper dead"
      fi
      stop_rec
      start_rec "$d"
    fi
    # (the recorder pins its own poll thread to CPU 1 at nice -20; this service, and so
    # temps.py and lb_read, stay on CPU 0: CPUAffinity in gpsdo-week.service)
    # temps_loop.py: running, and written in the last 5 min (I2C can hang), else restart it
    if rec_alive && [ $(( $(date +%s) - tl_start )) -gt 180 ]; then
      tl=$(cat "$RUN/temps.pid" 2>/dev/null)
      age=$(( $(date +%s) - $(stat -c %Y "$RUN/temps.txt" 2>/dev/null || echo 0) ))
      if [ -z "$tl" ] || ! sudo kill -0 "$tl" 2>/dev/null || [ $age -gt 300 ]; then
        [ -n "$tl" ] && sudo kill -KILL "$tl" 2>/dev/null
        setsid nice -n 10 ./pynq-run temps_loop.py "$RUN/temps.txt" 60 >> "$RUN/temps_loop.out" 2>&1 < /dev/null &
        tl_start=$(date +%s); log "temps loop (re)started (last write ${age} s ago)"
      fi
    fi
  fi
  [ -f week_queries.sh ] && . ./week_queries.sh
  if (( T % 2 == 0 )); then
    { echo "== $(date -u +%FT%TZ)"; timeout -k 5 30 nice -n 10 sudo env LB_KEEP_DETACHED=1 python3 lb/lb_read.py 2>&1; } >> "$RUN/lb_status.txt"
  fi
  if (( T % 30 == 0 )); then
    echo "$(date -u +%FT%TZ) $(uptime -p); free $(df -h --output=avail . | tail -1 | tr -d ' ');" \
         "ntp $(timedatectl timesync-status 2>/dev/null | awk '/Offset/ {print $2}' | head -1);" \
         "$(tail -1 "$(newest)/heartbeat" 2>/dev/null)" >> "$RUN/status.txt"
  fi
  T=$((T + 1))
  while [ "$(date +%s)" -lt $((t0 + 10)) ] && [ ! -f "$RUN/stop" ]; do sleep 1; done
done
stop_rec
tl=$(cat "$RUN/temps.pid" 2>/dev/null); [ -n "$tl" ] && sudo kill "$tl" 2>/dev/null
timeout -k 10 120 ./pynq-run heater.py off >> "$RUN/heater.txt" 2>&1
log "stopped ($RUN/stop): recorder stopped, heater off"
}
main "$@"; exit $?
