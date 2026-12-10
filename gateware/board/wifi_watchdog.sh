#!/bin/bash
# wifi-watchdog: re-join WiFi when wlan0 has had no association or no IPv4 address for 3 minutes.
# Installed as /usr/local/sbin/wifi-watchdog, run once a minute by wifi-watchdog.timer (as root).
# wpa_supplicant and dhclient normally recover by themselves; this is for the cases they don't
# (an adapter that wedged, a lease that lapsed while out of range), with no one at the board.
STATE=/run/wifi-watchdog.count
ip link show wlan0 > /dev/null 2>&1 || exit 0                  # no adapter plugged in
if iw dev wlan0 link | grep -q '^Connected' && ip -4 addr show wlan0 | grep -q 'inet '; then
  echo 0 > "$STATE"
  exit 0
fi
n=$(( $(cat "$STATE" 2>/dev/null || echo 0) + 1 ))
echo "$n" > "$STATE"
logger -t wifi-watchdog "wlan0 not joined or no address ($n min)"
if [ "$n" -ge 3 ]; then
  logger -t wifi-watchdog "re-joining: ifdown/ifup wlan0"
  ifdown --force wlan0 > /dev/null 2>&1
  ifup wlan0 > /dev/null 2>&1
  echo 0 > "$STATE"
fi
