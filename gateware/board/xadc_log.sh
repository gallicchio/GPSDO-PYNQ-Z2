#!/bin/bash
# Read-only: the Zynq die temperature (XADC) once a minute into night3/xadc.txt, which
# night3_sync.sh copies to bell.  Started 2026-11-30 to follow a drift that the board
# thermometers do not see (the helper against the PS clock, and the pairs, from ~11-29 21:30Z).
D=/sys/bus/iio/devices/iio:device0
o=$(cat $D/in_temp0_offset); s=$(cat $D/in_temp0_scale)
while [ ! -f ~/gpsdo-dmtd/night3/stop ]; do
  r=$(cat $D/in_temp0_raw)
  echo "$(date -u +%FT%TZ) $(python3 -c "print(\"%.2f\" % (($r + $o) * $s / 1000))")" >> ~/gpsdo-dmtd/night3/xadc.txt
  sleep 60
done
