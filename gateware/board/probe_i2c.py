#!/usr/bin/env python3
"""Read every I2C device on the front-end board, writing nothing that changes it.

    ./pynq-run probe_i2c.py            # loads the overlay, then reads
    ./pynq-run probe_i2c.py --no-load  # the overlay is already in the PL

Rev B bring-up, 2026-11-23: the first look at a board before bringup.py writes
anything.  The only writes on the bus are register POINTERS (a TMP1075's and the
Si5351's address byte, the DS2482's Set Read Pointer), which select what is read
and change no setting.  In particular the MCP4725 heater DAC is only READ: its
DAC register and its EEPROM, so it shows whether the part still holds the factory
mid-scale that bringup.py's first step exists to clear.
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from driver.i2c_devices import (PynqBus, scan, EXPECTED_DEVICES, Si5351, TMP1075,  # noqa: E402
                                MCP4725, DS2482)


def volts(code):
    return MCP4725.VREF * code / 4096.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--no-load', action='store_true')
    ap.add_argument('--bit', default=os.path.join(HERE, 'dmtd_top.bit'))
    a = ap.parse_args()
    from pynq import Overlay
    ol = Overlay(a.bit, download=not a.no_load)
    bus = PynqBus(ol.axi_iic_0)

    found = scan(bus)
    print('scan: %s' % ' '.join('0x%02X' % x for x in sorted(found)))
    extra = sorted(set(found) - set(EXPECTED_DEVICES))
    missing = sorted(set(EXPECTED_DEVICES) - set(found))
    print('  not on the schematic: %s' % (extra or 'none'))
    print('  missing: %s' % (missing or 'none'))

    print('\nMCP4725 heater DAC (0x61), read only')
    if MCP4725.ADDR in found:
        d = MCP4725(bus).read()
        print('  DAC register: code %4d (%.3f V)  PD %d  ready %d  por %d'
              % (d['code'], volts(d['code']), d['pd'], d['ready'], d['por']))
        print('  EEPROM      : code %4d (%.3f V)  PD %d  -> %s'
              % (d['eeprom_code'], volts(d['eeprom_code']), d['eeprom_pd'],
                 'SAFE (powers up off)' if d['eeprom_code'] == 0 and d['eeprom_pd'] == 1
                 else 'NOT SAFE: powers up at this code'))
        # what the gates see now: PD 0 drives the code; PD 1/2/3 pulls VOUT to ground
        # through 1k/100k/500k inside the part (datasheet 5.2), and R5xxx's 100k too
        print('  HTR_DRIVE now: %s' % ('%.3f V (driven)' % volts(d['code'])
                                       if d['pd'] == 0 else '~0 V (powered down, PD %d)' % d['pd']))

    print('\nTMP1075 board thermometers')
    for i in range(8):
        addr = 0x48 + i
        if addr not in found:
            print('  0x%02X absent' % addr)
            continue
        t = TMP1075(bus, addr)
        hi, lo = bus.write_read(addr, bytes([TMP1075.REG_DIEID]), 2)
        print('  0x%02X  %8.4f C   config 0x%04X   die id 0x%04X'
              % (addr, t.read_c(), t.config(), (hi << 8) | lo))

    print('\nSi5351 (0x60), read only')
    if Si5351.ADDR in found:
        chip = Si5351(bus)
        st = chip.status
        print('  status  :', st)
        print('  sticky  :', chip.sticky())
        print('  reference seen on: %s' % {'A': 'XA (rev A)', 'B': 'CLKIN (rev B, the TCXO)',
                                          None: 'NEITHER: no reference'}[Si5351.rev_of(st)])
        regs = {r: chip.read_reg(r) for r in (2, 3, 9, 15, 16, 17, 18, 19, 20, 21, 22, 23, 183)}
        print('  regs    : ' + '  '.join('%d=0x%02X' % kv for kv in regs.items()))

    print('\nDS2482-100 1-Wire bridge (0x18), read only')
    if DS2482.ADDR in found:
        st = bus.write_read(DS2482.ADDR, bytes([DS2482.CMD_SET_PTR, DS2482.PTR_STATUS]), 1)[0]
        cfg = bus.write_read(DS2482.ADDR, bytes([DS2482.CMD_SET_PTR, DS2482.PTR_CONFIG]), 1)[0]
        names = ['1WB', 'PPD', 'SD', 'LL', 'RST', 'SBR', 'TSB', 'DIR']
        print('  status 0x%02X: %s' % (st, ' '.join(n for k, n in enumerate(names) if st >> k & 1)
                                       or 'all clear'))
        print('  config 0x%02X  (LL = the 1-Wire line level; RST = reset since power-up)' % cfg)
    return 0


if __name__ == '__main__':
    sys.exit(main())
