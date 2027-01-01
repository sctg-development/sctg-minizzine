# Board

## One source, then scripts

| Step | Script | Result |
|---|---|---|
| Circuit | `design.py`, `module_pins.py` | parts, values, nets |
| Footprints | `footprints.py` | `minizzine.pretty` |
| Schematic | `gen_schematic.py` | `minizzine.kicad_sch`, project and its rules |
| Check of the schematic | `check_schematic.sh` | electrical rules, and net list compared with `design.py` |
| Placement, fast and power tracks | `gen_board.py` | board without the slow signals |
| Slow signals | `route_signals.py` | complete board |
| Ground vias, copper areas | `finish_board.py` | final board |

`route_board.sh` runs everything and writes the board only when KiCad finds nothing to report: no fault, no missing connection, no difference with the
schematic. Two runs give the same file, byte for byte; so a difference in Git is always a real change.

The reading of the logo and the routing of the slow signals come from the library [sctg-eda](https://github.com/sctg-development/sctg-eda), at the exact
commit of `hardware/requirements.txt`; the router itself is [KiCadRoutingTools](https://github.com/drandyhaas/KiCadRoutingTools). The library keeps a journal of
what was tried in `build/board/work/route/journal.json`. When a connection stays open, `closed()` of the library names the piece that closes its way.

**To change something**, edit `design.py` or `gen_board.py`, run `route_board.sh`, then look at the board: a program does not see a text that says the wrong thing.

## Layers

| Layer | Use |
|---|---|
| F.Cu | parts, network pairs 0 and 1, signals of the 40-pin connector, ground |
| In1.Cu | **ground, never cut**: reference of the pairs of F.Cu |
| In2.Cu | reference of the pairs of B.Cu: ground, and 5 V on the left, along the top and to the USB switches |
| B.Cu | module, network pairs 2 and 3, USB pairs, ground |

Vias of 0.6 mm with a hole of 0.3 mm, tracks of 0.2 mm or more except between the contacts of the module, clearance 0.16 mm. No via in a pad to solder, where the solder would flow
away: `finish_board.py` refuses it.

## Fast pairs

100 ohm for the network, 90 ohm for USB, calculated for the four-layer stack written in the board file. **Ask the manufacturer to confirm them, or to control the
impedance.** Pair 3 of the network has 2.5 to 3 mm of difference between its two tracks, near its contacts. This is about 20 ps, small beside the 8 ns of a symbol
at 1 Gbit/s; it is not measured.

On B.Cu the network pairs only pass over ground. The USB pairs also pass over the 5 V area: most of the programming pair, about 8 mm of the service
pair and 2.5 mm of the keyboard pair. Accepted for USB 2.0, whose return current passes from 5 V to ground by the capacitors; to look at first if an
eye diagram is poor.
