#!/bin/bash
# Rev B, first night (2026-11-23): every 5 minutes, 20 s of beats on the seven driven
# units (splitter on 1, 2, 10, 11; locked 33120As on 4 and 9; HO on 13) and the eight
# thermometers.  Passive: it records, and changes nothing on the board.  13 hours.
cd ~/gpsdo-dmtd
D=night_$(date -u +%Y%m%dT%H%MZ); mkdir -p $D
for i in $(seq 1 156); do
  t0=$(date +%s)
  ./pynq-run beats.py record 20 1 2 4 9 10 11 13 >> $D/log.txt 2>&1
  mv beats_1_2_4_9_10_11_13_*.npz $D/ 2>/dev/null
  echo "$(date -u +%FT%TZ) $(./pynq-run temps.py 2>&1 | tail -1)" >> $D/temps.txt
  w=$(( 300 - ($(date +%s) - t0) )); [ $w -gt 0 ] && sleep $w
done
echo "$(date -u +%FT%TZ) done" >> $D/log.txt
