# Serial queries, sourced by gpsdo_week.sh every 10 s with T = the tick number (so each line
# sets its own cadence).  Edit freely: the next tick reads it.  The answers land in
# serial_log.py's files.  Only queries go here: nothing that changes a setting.
#   ask USB_SERIAL 'text'      (printf escapes: \r \n)
# Nothing is sent to the ZYT (its box polls the UCCM every 4 s, EFC included, and a write could
# collide with that controller), the TM-4 (it broadcasts #80 etc.; commands can reach NVRAM) or
# the NMEA units.  TF-GNSSDO: avoid `save` and `factory`.  Rb: never F=, R=, G=, E.
ask FTER3DQU 'clock\r\n'                                             # TF-GNSSDO: discipline state, 10 s
(( T % 3 == 0 )) && { sleep 1; ask FTER3DQU 'gnss\r\n'; }             # TF: satellites, quality, 30 s
(( T % 60 == 1 )) && { ask FTER3DQU 'uptime\r\n'; ask FTDI6J52 'S\r'; }   # TF uptime; Rb word: 10 min
true
