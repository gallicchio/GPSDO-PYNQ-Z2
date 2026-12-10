"""What is plugged into each channel of the board now.  Edit this when the cabling changes.

dmtd_constants.UNIT_NAMES is the design's plan, generated from gen/design.py with the
schematic; it does not move when a cable does.  This file is the bench.  The driver
prints these names (selftest, pps errors), and recordings can be labelled with them.

The authority is DroneSDR/GPSDO-comparison/GPSDO-PCB-Test-Setup.md (the table, the
adapter serial numbers, the probes).  Keep the two in step.
"""

CABLED = '2026-12-10 00:30Z'   # date of the cabling below (2026-12-09 before the 1/9 swap)
SOURCE = 'DroneSDR/GPSDO-comparison/GPSDO-PCB-Test-Setup.md'

# Beat channel n (unit n+1, as printed beside the SMAs) -> the 10 MHz on it.
BEAT_NAMES = [
    'TM4313',                              # unit 1 (from 2026-12-10; the LB Mini before)
    'PLL-GPSDO BG7TBL tape',               # unit 2
    'LBE-1421 drone',                      # unit 3
    'PLL-GPSDO BG7TBL no tape',            # unit 4
    'LBE-1421 cart',                       # unit 5
    'Amazon knob screen',                  # unit 6
    'BG7TBL GPSDO green+silver 2019',      # unit 7
    'Spectrum Instruments TM-4',           # unit 8
    'PLL-GPSDO BG7TBL black box',          # unit 9 (from 2026-12-10; the TM4313 before)
    'HP 10811B',                           # unit 10
    'TF-GNSSDO-10 IRIG-B',                 # unit 11
    'ZYT GPSDO 2019 (Samsung) BNC',        # unit 12
    'FE-5680A Rb',                         # unit 13 (not the null channel today)
]

# pps input n (P(n+1)) -> the 1 pps on it.  None where nothing is plugged in.
PPS_NAMES = [
    'TM4313',                              # P1 (from 2026-12-10; the black PLL-GPSDO box before)
    'PLL-GPSDO BG7TBL tape',               # P2
    'LBE-1421 drone',                      # P3
    'PLL-GPSDO BG7TBL no tape',            # P4
    'LBE-1421 cart',                       # P5
    'Amazon knob screen',                  # P6
    'BG7TBL GPSDO green+silver 2019',      # P7
    'Spectrum Instruments TM-4',           # P8
    'PLL-GPSDO BG7TBL black box',          # P9 (from 2026-12-10; the TM4313 before)
    None,                                  # P10 (the HP 10811B has no pps)
    'TF-GNSSDO-10 IRIG-B',                 # P11
    'ZYT GPSDO 2019 (Samsung) BNC',        # P12
]

# Today unit 13 carries the Rb, not the Si5351's null signal, so there is no null
# channel.  dmtd.phases_ps() and absolute_phases_ps() still default to
# dmtd_constants.NULL_CHANNEL (unit 13): with this cabling that means "against the
# Rb".  Pass reference= explicitly.
HAS_NULL = False


def beat_name(n):
    return BEAT_NAMES[n] or '(nothing)'


def pps_name(n):
    return PPS_NAMES[n] or '(nothing)'
