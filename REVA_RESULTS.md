# What rev A measured (October 2026)

Rev A's floor is kept here for the record. Rev B's floor, measured the same way and set under the
thirteen units it measured, is in [`analysis/README.md`](analysis/README.md#rev-bs-floor-what-the-board-can-measure) and
[`analysis/floor_compare_revb/`](analysis/floor_compare_revb/README.md). Rev A itself is the tag
`GPSDO-PYNQ-Z2-revA`, and what was wrong with it is in [`REVB_CHANGES.md`](REVB_CHANGES.md).

One oven oscillator was split to several inputs, so the inputs agree and what is left is the board.

| | measured |
|---|---|
| One beat edge, two inputs from one source | 5.4 ps rms: the counter's own step |
| Allan deviation | 2.8e-12 at 1 s, 2.8e-13 at 10 s, 2.8e-15 at 1000 s (50 Hz bandwidth) |
| Time deviation | 0.18 ps at 1 s, 0.06 ps at 10 s, 0.19 ps at 1000 s |
| Against two GPSDOs' own difference | the floor is 25 times below it at 1 s, 800 times at 10 s |

![Allan deviation against averaging time: rev A's floor, the RFSoC 4x2's floor, an analog DMTD estimate, and two pairs of GPSDOs measured on the RFSoC](analysis/floor_compare/floor_compare_adev.png)

- These figures are for channels on the same helper buffer. Rev A has five buffers, and across
  them it is 12 times worse at 1 s. Rev B has one tree.
- The pair above is co-phased on the helper grid. Rev B's co-phased pair is within about 10 % of
  it (TDEV 0.20 ps at 1 s), and rev B's median pair is about 1.6x noisier at short tau.
- The GPSDO curves here were taken on another instrument, the RFSoC 4x2.
- How it was measured: [`analysis/floor_compare/`](analysis/floor_compare/README.md).
