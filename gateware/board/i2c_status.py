#!/usr/bin/env python3
"""The AXI IIC controller's state, and an optional soft reset of the controller.

    ./pynq-run i2c_status.py [--reset]

Prints the status register (SR, 0x104): BB is "bus busy", set while SDA or SCL is held
low or a transfer is under way.  After a soft reboot of the PYNQ the board stays powered, so
a slave interrupted mid-transfer can hold SDA low; pynq's XIic_Send then waits forever
(2026-12-10 05:03Z, bringup's bus scan).  --reset soft-resets the controller (SOFTR,
0x040 := 0xA); it cannot release a slave.  Needs dmtd_top.bit in the PL.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pynq import PL, Overlay                      # noqa: E402

if not str(PL.bitfile_name).endswith('dmtd_top.bit'):
    print('PL holds %s, not dmtd_top.bit' % PL.bitfile_name)
    sys.exit(1)
ol = Overlay(os.path.join(HERE, 'dmtd_top.bit'), download=False)
iic = ol.ip_dict['axi_iic_0']
from pynq import MMIO                              # noqa: E402
m = MMIO(iic['phys_addr'], iic['addr_range'])
NAMES = ['ABGC', 'AAS', 'BB', 'SRW', 'TX_FIFO_Full', 'RX_FIFO_Full', 'RX_FIFO_Empty', 'TX_FIFO_Empty']


def show(tag):
    sr, cr = m.read(0x104), m.read(0x100)
    bits = [n for i, n in enumerate(NAMES) if sr >> i & 1]
    print('%-6s SR 0x%02X %s   CR 0x%02X   GPO 0x%X' % (tag, sr, ' '.join(bits), cr, m.read(0x124)))
    return sr


sr = show('now')
if '--reset' in sys.argv:
    m.write(0x040, 0xA)
    sr = show('reset')
sys.exit(1 if sr & 0x4 else 0)
