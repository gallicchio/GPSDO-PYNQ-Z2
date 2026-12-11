# Runs ON the PYNQ (bash -s), read-only: prints one "KEY value" line per item for roofmon.py.
R=$(sed -n 's/^RUN=//p' ~/gpsdo-dmtd/gpsdo-week.env)
cd "$R" 2>/dev/null || { echo "ERR no run dir $R"; exit 0; }
now=$(date +%s); echo "NOW $now"
d=$(ls -d "$R"/cont_* 2>/dev/null | tail -1)
echo "RECDIR $(basename "$d")"
p=$(cat "$d/pid" 2>/dev/null); [ -n "$p" ] && [ -d "/proc/$p" ] && echo "RECPID alive" || echo "RECPID dead"
[ -f "$d/done" ] && echo "RECDONE yes"
l=$(grep ' chunk ' "$d/log.txt" 2>/dev/null | tail -1); echo "CHUNK $l"
echo "CHUNKAGE $(( now - $(stat -c %Y "$d/log.txt" 2>/dev/null || echo 0) ))"
echo "EVENT $(tail -1 events.txt 2>/dev/null)"
echo "SUPERVISOR $(systemctl is-active gpsdo-week) $(systemctl is-active serial-log) $(systemctl is-active pynq-tunnel)"
echo "TEMPS $(tail -1 temps.txt 2>/dev/null)"
echo "TEMPERR $(tail -10 temps.txt 2>/dev/null | grep -c ERROR)"
echo "TEMPAGE $(( now - $(stat -c %Y temps.txt 2>/dev/null || echo 0) ))"
x=/sys/bus/iio/devices/iio:device0
echo "DIE $(awk -v r="$(cat $x/in_temp0_raw)" -v o="$(cat $x/in_temp0_offset)" -v s="$(cat $x/in_temp0_scale)" 'BEGIN{printf "%.1f", (r+o)*s/1000}')"
echo "WIFI $(iw dev wlan0 link 2>/dev/null | awk '/signal/{print $2}') $(iw dev wlan0 link 2>/dev/null | awk '/SSID/{print $2}')"
echo "DISK $(df -BM --output=avail / | tail -1 | tr -d ' M')"
echo "MEM $(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)"
echo "LOAD $(cut -d' ' -f1 /proc/loadavg)"
echo "USBDISC $(dmesg | grep -ciE 'usb .*disconnect')"
echo "UVOLT $(dmesg | grep -ciE 'under-?voltage|over-?current')"
S=$(ls -d serial_* 2>/dev/null | tail -1)
for u in tm4 tm4313 zyt_samsung_bnc bg7tbl_green_silver lbe1421_drone lbe1421_cart tf_gnssdo fe5680a_rb; do
  f=$(ls -t "$S"/${u}_*.log 2>/dev/null | head -1)
  echo "SAGE $u $(( now - $(stat -c %Y "$f" 2>/dev/null || echo 0) ))"
done
T=$(ls -t "$S"/tm4_*.log | head -1)
for c in 80 64 65 52; do echo "TM4 $(grep -a "#$c," "$T" | tail -1 | cut -f2 | tr -d '\r')"; done
Z=$(ls -t "$S"/zyt_samsung_bnc_*.log | head -1)
z=$(tail -400 "$Z" | cut -f2 | tr -d '\r' | sed 's/\\x0d//g')
# (each answer is the line after its query; skip the query lines, or a poll between a query and
# its answer reads the query itself: a false "ZYT lost lock", 2026-12-11 11:02Z)
echo "ZYT GPSL $(echo "$z" | grep -A1 'LED:GPSL?' | grep -v -e 'LED:GPSL?' -e '^--$' | tail -1)"
echo "ZYT TFOM $(echo "$z" | grep -o 'TFOM *[0-9]*  *FFOM *[0-9]*' | tail -1 | tr -s ' ')"
echo "ZYT HARD $(echo "$z" | grep -A1 'ALAR:HARD?' | grep -v -e 'ALAR:HARD?' -e '^--$' | tail -1)"
echo "ZYT OPER $(echo "$z" | grep -A1 'ALAR:OPER?' | grep -v -e 'ALAR:OPER?' -e '^--$' | tail -1)"
echo "ZYT ACQ $(echo "$z" | grep -o 'ACQUISITION .*' | tail -1 | tr -s ' .')"
echo "ZYT SURVEY $(echo "$z" | grep -o 'Survey: *[0-9/]*' | tail -1 | tr -d ' ')"
echo "ZYT TEMP $(echo "$z" | grep -o 'Temp = [0-9.]*' | tail -1)"
echo "ZYT ANT $(echo "$z" | grep -o 'ANT V=[0-9.]*V, I=[0-9.]*mA' | tail -1)"
F=$(ls -t "$S"/tf_gnssdo_*.log | head -1)
echo "TF CLOCK $(grep -a 'clock state' "$F" | tail -1 | cut -f2 | tr -d '\r')"
echo "TF SATS $(grep -a 'satellites in use' "$F" | tail -1 | cut -f2 | tr -d '\r' | awk '{print $NF}')"
for u in tm4313 bg7tbl_green_silver lbe1421_drone lbe1421_cart; do
  f=$(ls -t "$S"/${u}_*.log | head -1)
  echo "GGA $u $(grep -a 'GGA,' "$f" | tail -1 | cut -f2 | cut -d, -f7,8)"
done
echo "TM4313TXT $(grep -a 'GPTXT' "$(ls -t "$S"/tm4313_*.log | head -1)" | tail -1 | cut -d, -f5 | cut -d'*' -f1)"
# Leo Bodnar: the newest block per serial
awk '/^== 20/{blk=1} /^== usb/{u=$2} u && /gps_lock|pll_locked|antenna_ok/{v[u" "$1]=$2} END{for(k in v) print "LB", k, v[k]}' <(tail -40 lb_status.txt)
echo "LBAGE $(( now - $(stat -c %Y lb_status.txt 2>/dev/null || echo 0) ))"
echo "RB $(grep -a 'R=' "$(ls -t "$S"/fe5680a_rb_*.log | head -1)" | tail -1 | cut -f2 | cut -c1-40)"
