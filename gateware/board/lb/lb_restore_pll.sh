#!/bin/sh
# Put one LBE-1421 back to PLL (roof settings tests, SETTINGS_TESTS.md). Run by a transient
# systemd timer so the restore happens even with the tunnel or bell down. Retries while lb_read
# holds the unit; logs every try.  Usage: lb_restore_pll.sh <serial>
LOG=/home/xilinx/gpsdo-dmtd/roof_20261210/lb_restore_log.txt
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
  out=$(env LB_KEEP_DETACHED=1 python3 /home/xilinx/gpsdo-dmtd/lb/lb_usb.py --serial "$1" --pll-mode pll 2>&1)
  printf "%s try %s serial %s\n%s\n" "$(date -u +%FT%T.%3NZ)" "$i" "$1" "$out" >> "$LOG"
  echo "$out" | grep -q "FLL mode: *False" && exit 0
  sleep 5
done
exit 1
