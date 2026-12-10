#!/bin/bash
# wifi-watchdog: re-join WiFi when the board's network has stopped working.
# Installed as /usr/local/sbin/wifi-watchdog, run once a minute by wifi-watchdog.timer (as root).
#
# Each run decides one of:
#   ok        an ESTABLISHED connection is up (the tunnel's first hop), or the gateway answers
#             ARP and one of PROBES accepts a TCP connection (or no PROBES are set).
#   local     wlan0 not joined, no IPv4 address, or the gateway does not answer ARP.
#             Re-join after LOCAL_MIN (3) such minutes in a row.
#   upstream  the gateway answers but no probe connects. Re-join after UPSTREAM_MIN (15)
#             minutes: probably not ours to fix, but a re-join is cheap.
# Re-join = `systemctl restart ifup@wlan0` (ifdown, then ifup as at boot: wpa_supplicant and a
# fresh DHCP exchange). It runs in the unit that owns wlan0's daemons, so they outlive this
# oneshot service. If that unit fails, it falls back to ifdown/ifup in a scope.
#
# Why it tests the gateway: from 2026-12-10 13:30Z the campus WiFi passed no frame from the
# board for 6 h. wpa_supplicant kept joining access points, each disassociated it after
# ~2 min (reason 108), and wlan0 kept its old lease, so "joined with an address" (all the
# first version checked) stayed true while the gateway's ARP failed. A fresh DHCP exchange
# (ifdown/ifup by hand) fixed it at once.
#
# It never touches the recorder and never reboots. Before the first re-join of an outage it
# saves the network state to /home/xilinx/netdrop_auto_<UTC>.txt (the newest 20 are kept).
#
# /etc/default/wifi-watchdog (site-specific, not in git) may set:
#   ESTABLISHED="addr:port ..."   connections whose being up means all is well (the tunnel)
#   PROBES="addr:port ..."        TCP probes tried only when no ESTABLISHED connection is up
# Testing: WD_DRYRUN=1 decides and prints, changes nothing, keeps its own state;
#          WD_FORCE=1 re-joins now; WD_GW, WD_ESTABLISHED, WD_PROBES override.
set -u
ESTABLISHED=""
PROBES="1.1.1.1:443"
LOCAL_MIN=3
UPSTREAM_MIN=15
[ -r /etc/default/wifi-watchdog ] && . /etc/default/wifi-watchdog
ESTABLISHED=${WD_ESTABLISHED-$ESTABLISHED}
PROBES=${WD_PROBES-$PROBES}
DRY=${WD_DRYRUN:-0}
FORCE=${WD_FORCE:-0}
D=/run/wifi-watchdog
[ "$DRY" = 1 ] && D=/run/wifi-watchdog-dry
mkdir -p "$D"

log() {
  if [ "$DRY" = 1 ]; then echo "wifi-watchdog: $*"; else logger -t wifi-watchdog "$*"; fi
}

ip link show wlan0 > /dev/null 2>&1 || exit 0                  # no adapter plugged in

established() {   # one of ESTABLISHED is an established TCP connection
  local hp
  for hp in $ESTABLISHED; do
    [ -n "$(ss -Htn state established "( dst ${hp%:*} and dport = :${hp##*:} )")" ] && return 0
  done
  return 1
}

probe() {         # one of PROBES accepts a TCP connection (none set counts as yes)
  local hp
  [ -z "$PROBES" ] && return 0
  for hp in $PROBES; do
    timeout 8 bash -c "exec 3<>/dev/tcp/${hp%:*}/${hp##*:}" 2> /dev/null && return 0
  done
  return 1
}

gateway_arp() {   # the default gateway on wlan0 answers a fresh ARP exchange
  local gw
  gw=${WD_GW:-$(ip -4 route show default dev wlan0 | awk '{print $3; exit}')}
  [ -n "$gw" ] || return 1
  [ -z "${WD_GW:-}" ] && ip neigh flush dev wlan0 to "$gw" 2> /dev/null
  ping -c 3 -i 0.5 -W 1 -I wlan0 "$gw" > /dev/null 2>&1
  ip neigh show "$gw" dev wlan0 | grep -q lladdr
}

why=""
if ! iw dev wlan0 link | grep -q '^Connected'; then why="not joined"; kind=local
elif ! ip -4 addr show wlan0 | grep -q 'inet '; then why="no IPv4 address"; kind=local
elif established; then kind=ok
elif ! gateway_arp; then why="gateway does not answer ARP"; kind=local
elif probe; then kind=ok
else why="gateway answers, no probe connects"; kind=upstream
fi

n=$(cat "$D/count" 2> /dev/null || echo 0)
if [ "$kind" = ok ] && [ "$FORCE" != 1 ]; then
  [ "$n" -gt 0 ] && log "network ok again after $n min"
  [ "$DRY" = 1 ] && log "ok"
  echo 0 > "$D/count"
  rm -f "$D/snapped"
  exit 0
fi
[ "$FORCE" = 1 ] && why="forced: ${why:-a test}"
n=$((n + 1))
echo "$n" > "$D/count"
log "$why ($n min)"
limit=$LOCAL_MIN
[ "$kind" = upstream ] && limit=$UPSTREAM_MIN
[ "$FORCE" = 1 ] && limit=0
[ "$n" -ge "$limit" ] || exit 0

if [ ! -e "$D/snapped" ]; then        # one snapshot per outage, before its first re-join
  f=/home/xilinx/netdrop_auto_$(date -u +%Y%m%dT%H%M%SZ).txt
  [ "$DRY" = 1 ] && f=$D/netdrop_dry.txt
  {
    echo "# wifi-watchdog, before re-joining: $why ($n min)"
    date -u; uptime
    ip -br addr; ip route; ip neigh show dev wlan0
    iw dev wlan0 link; wpa_cli -i wlan0 status
    echo "## tunnel log"; tail -20 /home/xilinx/pynq-tunnel.log
    echo "## wpa_supplicant, dhclient (wlan0), wifi-watchdog, last 40 min"
    journalctl --no-pager -o short-iso --since "40 min ago" \
      -t wpa_supplicant -t dhclient -t wifi-watchdog | grep -v eth0 | tail -150
    echo "## kernel, last 40 min (Leo Bodnar HID lines left out)"
    journalctl --no-pager -o short-iso -k --since "40 min ago" \
      | grep -v -E 'hid-generic|hiddev' | tail -60
  } > "$f" 2>&1
  chown xilinx:xilinx "$f" 2> /dev/null
  touch "$D/snapped"
  ls -1t /home/xilinx/netdrop_auto_*.txt 2> /dev/null | tail -n +21 | xargs -r rm -f
  log "saved $f"
fi

echo 0 > "$D/count"
if [ "$DRY" = 1 ]; then
  log "would re-join: systemctl restart ifup@wlan0"
  exit 0
fi
log "re-joining: systemctl restart ifup@wlan0 ($why)"
if ! systemctl restart ifup@wlan0.service; then
  log "ifup@wlan0 failed to restart; ifdown/ifup in a scope instead"
  ifdown --force wlan0 > /dev/null 2>&1
  systemd-run --scope --quiet --unit="wifi-rejoin-$(date +%s)" ifup wlan0 > /dev/null 2>&1
fi
for i in $(seq 60); do                # ifup returns before DHCP is done
  ip -4 addr show wlan0 | grep -q 'inet ' && break
  sleep 1
done
log "after re-join (${i} s): $(ip -4 -br addr show wlan0 | awk '{print $3}')" \
    "$(iw dev wlan0 link | awk '/^Connected/{print $3} /signal/{print $2 " dBm"}' | tr '\n' ' ')"
