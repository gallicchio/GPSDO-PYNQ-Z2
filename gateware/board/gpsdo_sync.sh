#!/bin/bash
# bell's side of the PYNQ's recorders: through the PYNQ's reverse tunnel, MOVE the finished
# data off the PYNQ into LOCAL/<same path>/ and COPY the text logs.
#
#   finished data, moved:  *.npz (gpsdo_run.sh, cont_record.py), *.npz.bz2 (week_record.py's
#                          chunks), *.log.bz2 (serial_log.py's finished hours), each untouched
#                          for a minute (so never one still being written; .part files never)
#   copied every time:     everything else (events, temps, status, lb_status, meta.json, the
#                          serial log of the current hour, ...)
#
#   ./gpsdo_sync.sh --once LOCAL PATTERN...     one pass (cron, with flock)
#   ./gpsdo_sync.sh LOCAL PATTERN...            a pass every 20 min until LOCAL/stop exists
#
# PATTERNs are directories under ~/gpsdo-dmtd on the PYNQ, globbed there: e.g.
#   */15 * * * * cd ~/pcbs/GPSDO-PYNQ-Z2/gateware/board && flock -n /tmp/gpsdo_sync.lock \
#       ./gpsdo_sync.sh --once gpsdo_units_20261209 'baseline_2*' 'roof_2*' > /dev/null 2>&1
# The log of every pass is LOCAL/sync.log.
HERE=$(cd "$(dirname "$0")" && pwd)
ONCE=no; [ "$1" = --once ] && { ONCE=yes; shift; }
LOCAL=${1:?usage: gpsdo_sync.sh [--once] LOCAL PATTERN...}; shift
mkdir -p "$HERE/$LOCAL"; cd "$HERE/$LOCAL" || exit 1
# Its own key, ~/.ssh/pynq_sync (no passphrase: cron has no ssh-agent).  The PYNQ accepts it
# only through the tunnel (from="127.0.0.1,::1"), with no forwarding and no terminal.
SSHOPTS="-i $HOME/.ssh/pynq_sync -o IdentitiesOnly=yes -o HostKeyAlias=pynq-z2 -o UserKnownHostsFile=$HERE/pynq_known_hosts -o StrictHostKeyChecking=yes -o BatchMode=yes -o ConnectTimeout=8 -o ServerAliveInterval=30"
port() {
  for p in 22022 22023 22024 22025 22026 22027; do
    ssh -n -p $p $SSHOPTS xilinx@localhost true 2>/dev/null && { echo $p; return 0; }
  done; return 1
}
pass() {
  echo "$(date -u +%FT%TZ) sync"
  P=$(port) || { echo "  no tunnel"; return; }
  E="ssh -p $P $SSHOPTS"
  dirs=$($E -n xilinx@localhost "cd gpsdo-dmtd && ls -d $* 2>/dev/null")
  for d in $dirs; do
    mkdir -p "$d"
    $E -n xilinx@localhost "cd gpsdo-dmtd/$d && find . -type f \( -name '*.npz' -o -name '*.npz.bz2' -o -name '*.log.bz2' \) -mmin +1 -printf '%P\n'" > .list_$$
    rsync -a --remove-source-files --files-from=.list_$$ -e "$E" "xilinx@localhost:gpsdo-dmtd/$d/" "$d/"; rc=$?
    echo "  $d: moved $(wc -l < .list_$$) files, rc=$rc"
    rsync -a --exclude='*.npz' --exclude='*.bz2' --exclude='*.part' -e "$E" "xilinx@localhost:gpsdo-dmtd/$d/" "$d/"
    rm -f .list_$$
  done
  echo "  PYNQ free: $($E -n xilinx@localhost 'df -h --output=avail ~ | tail -1')"
}
if [ $ONCE = yes ]; then
  pass "$@" >> sync.log 2>&1
  exit 0
fi
while true; do
  pass "$@" >> sync.log 2>&1
  [ -f stop ] && exit 0
  sleep 1200
done
