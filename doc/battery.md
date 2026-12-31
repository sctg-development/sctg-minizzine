# Protected cell

A CR2032 is a primary lithium cell: charged, it can leak, catch fire or burst. The module has a charger for the clock cell, and **software decides** whether it
runs. A protection for an instrument must not depend on software.

```
BT1 (+) --- R1 10 kohm --- D1 BAT54WS --- VBAT of the module (contact 76)
```

| Part | Work | What it gives |
|---|---|---|
| D1 | The current only goes from the cell to the module | The cell cannot be charged, whatever the software asks |
| R1 | Limits the current | 3.3 V / 10 kohm = **0.33 mA** at most when something is in short circuit after it, 1.1 mW in R1 |

The order cell, R1, D1, module matters: R1 stands against the holder with nothing between them, so a short circuit anywhere further is limited too.
If D1 fails in short circuit, R1 still limits a charge: half a volt more than the cell gives 0.05 mA.

All of this is **calculated**. To measure on the first board: current of the clock without 5 V, voltage on TP5, and reverse current of D1 at the highest
temperature of the instrument (a Schottky diode leaks more when it is hot).

## Three holders, one footprint

| Holder | Mounting |
|---|---|
| Q&J CR2032-BS-6-1 (LCSC C70377) | surface, by the assembler. The one in the parts list |
| Keystone 1060 | surface, same place |
| Keystone 1059 | through holes, soldered by hand |

The plus is at the end near R1. Both signs are printed upright on the board and not in the footprint: a minus turned by a quarter of a turn over a track
looked like a plus.
