#!/bin/bash
# Log a hand event (power, antenna, cable, touch, tent, fan ...) with the UTC time, for the long
# runs.  An unannotated step in the data cannot be told from a real one.
#
#   ./gpsdo_note.sh 'antenna off: ZYT and TM-4'
#   ./gpsdo_note.sh -t 2026-12-10T18:05Z 'powered units 1-3'     # an event in the past
#
# Appends "<UTC>\t<note>" to the current run's notes.txt on the PYNQ (RUN from gpsdo-week.env;
# the sync copies it back) and always to gpsdo_units_20261209/notes_bell.txt here, so a note is
# kept even when the tunnel is down.
HERE=$(cd "$(dirname "$0")" && pwd)
T=$(date -u +%FT%TZ)
[ "$1" = -t ] && { T=$2; shift 2; }
NOTE="$*"; [ -n "$NOTE" ] || { echo "usage: gpsdo_note.sh [-t UTC] 'what happened'" >&2; exit 1; }
printf '%s\t%s\t(written %s)\n' "$T" "$NOTE" "$(date -u +%FT%TZ)" >> "$HERE/gpsdo_units_20261209/notes_bell.txt"
printf '%s\t%s\n' "$T" "$NOTE" | "$HERE/pynq_ssh.sh" \
  '. ~/gpsdo-dmtd/gpsdo-week.env && cat >> "$RUN/notes.txt" && tail -1 "$RUN/notes.txt"' \
  || echo "(no tunnel: kept only in gpsdo_units_20261209/notes_bell.txt)"
