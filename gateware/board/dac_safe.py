"""Read-only check, then the heater's DAC to its safe (off) code.  Run on the board:

    ./pynq-run dac_safe.py

Prints the MCP4725's register before and after Heater.make_safe().  Needs dmtd_top.bit
loaded (it does not download it).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pynq import Overlay
from driver.i2c_devices import PynqBus, MCP4725, Heater
bus = PynqBus(Overlay("dmtd_top.bit", download=False).axi_iic_0)
dac = MCP4725(bus)
print("before    :", dac.read())
print("make_safe :", Heater(dac).make_safe())
print("after     :", dac.read())
