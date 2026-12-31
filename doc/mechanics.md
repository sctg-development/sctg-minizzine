# Mechanics

Origin: upper left corner, seen from above with the 40-pin connector at the top. X to the right, Y down, in mm. The numbers live in `gen_board.py`.

| Item | Place |
|---|---|
| Board | 85 x 56, corners of 3 mm |
| Screws of a Raspberry Pi, 2.7 mm | (3.5, 3.5) (61.5, 3.5) (3.5, 52.5) (61.5, 52.5) |
| Screws of the module, 2.7 mm | (4, 12) (52, 12) (4, 45) (52, 45) |
| Outline of the module, below | 55 x 40, from (0.5, 8.5) |
| J1, contacts 1 to 100 | middle (25.5, 45.5), below |
| J2, contacts 101 to 200 | middle (25.5, 11.5), below |

- **The module hangs below the board**, so that its hot side can touch a metal plate. Check the height under the board before mounting it in the place of a
  Raspberry Pi: the spacers must be longer.
- **J5, the service port, looks up** beside the HAT, 13.8 mm high. J5, the RJ45 and the USB-A stand outside the 65 mm of a HAT.
- **Under a HAT** everything must stay lower than its spacers, about 11 mm with an ordinary 40-pin socket. This is why BOOT is a flat button on the edge and
  not a header with a jumper. Heights are in the next table.
- The RJ45 passes the edge by about 3.5 mm, and stands 0.47 mm away from its place on a Raspberry Pi 5: check the opening of an existing enclosure.

Heights above the board, read in the 3D models and not measured on parts:

| Part | Height, mm | Under a HAT |
|---|---:|---|
| Holder BT1, with its cell | 5.5 | yes |
| USB-C J7 | 3.3 | yes |
| Capacitors 1206, at most | 1.6 | yes |
| Button SW1 | 1.35 | yes |
| RJ45 J4 | 13.5 | no, beside it |
| Service USB J5 | 13.8 | no, beside it |

With 11 mm of spacers, 5.5 mm stay free above the holder: count the parts and the cut pins below the HAT.

## Is the module the right way round?

This is the fault that costs a module. `check_module.py` compares our board with the one that Raspberry Pi publishes, a source that our scripts do not use.
Result for this revision: **200 contacts, largest distance 0.000 mm**, and the signals were read side by side. A person must do it again before an order.
