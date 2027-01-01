# Minizzine

A small carrier board for the **Raspberry Pi Compute Module 5**, in the shape of a Raspberry Pi: 85 x 56 mm, same screws, same 40-pin connector. It lets an
instrument designed around a Raspberry Pi use a compute module with its own flash memory, without a new board for the instrument.

![Minizzine seen from above](doc/pictures/minizzine.jpg)

> **Revision A is a draft: calculated and checked by programs, never manufactured, never measured.** Do not order it before
> [the open questions](doc/open-questions.md) have an answer.

| | |
|---|---|
| Computer | Compute Module 5 with eMMC, under the board, 1.5 mm of stacking height |
| Supply | 5 V from the 40-pin connector only |
| Network | 1 Gbit/s, horizontal RJ45 |
| USB for the keyboard | USB-A 2.0, horizontal, limited to 0.68 A |
| USB for service | USB-A 2.0 **that looks up**, to start from a key or to save data without taking the board out, limited to 0.68 A |
| Programming | USB-C, and a BOOT button on the same edge: both are reached with the HAT in place. USB-C does not supply the board |
| Clock | CR2032 cell that **cannot be charged**, by hardware |
| Radio | Wi-Fi and Bluetooth off by hardware; remove two resistors to use them |
| Left out on purpose | PCIe, HDMI, camera, USB 3, microSD |

| Ports | Below, with the place of the module |
|---|---|
| ![Ports](doc/pictures/minizzine-ports.jpg) | ![Lower side](doc/pictures/minizzine-below.jpg) |

## Files

| Folder | Contents |
|---|---|
| `hardware/kicad` | Schematic and board for KiCad 10, footprints, 3D models. **Made by the scripts**, never changed by hand |
| `hardware/production` | Files for the manufacturer |
| `hardware/tools` | The scripts: `design.py` is the circuit, `gen_board.py` the placement and the tracks |
| `doc` | [Manual](doc/README.md) |

```sh
python3 -m pip install --no-deps --upgrade --target hardware/tools -r hardware/requirements.txt    # once: tools shared with other boards
sh hardware/tools/route_board.sh        # schematic, board and all checks, about four minutes
sh hardware/tools/make_production.sh    # files for the manufacturer
sh hardware/tools/make_pictures.sh      # the pictures above
```

## Order the board, assembled

This tutorial uses [JLCPCB](https://jlcpcb.com), which makes the board, buys the parts and solders them. You need three files of
[`hardware/production`](hardware/production), and no knowledge of KiCad. Allow half an hour.

> Read [the open questions](doc/open-questions.md) first. Until a revision has been measured, an order is an experiment, at your own risk.

| File | Contents |
|---|---|
| `minizzine-gerbers.zip` | the four copper layers, the mask, the print and the holes |
| `bom.csv` | the parts to buy, with their LCSC code |
| `cpl.csv` | the place and the angle of each part |

### 1. The board

On the [quote page](https://cart.jlcpcb.com/quote), press **Add gerber file** and give the zip. The page must find **4 layers, 85 x 56 mm**. Then change
only these lines:

| Line | Choice | Why |
|---|---|---|
| Surface Finish | **ENIG** | flat pads for the contacts of the module, 0.4 mm apart |
| Specify Stackup | **Yes**, then **JLC04161H-7628** | the widths of the network and USB pairs are calculated for it |
| PCB Qty | 5 | the smallest quantity |

![Options of the board](doc/order/1-board.jpg)

### 2. The assembly

Switch **PCB Assembly** on, lower on the same page, then choose **Standard** and **Both Sides**: the module is on one side and the connectors on the other.
Leave the rest as it is. *Depanel boards & edge rail* is worth choosing if you do not want to break the two edge strips yourself.
Press **Next**, and sign in: from here the site needs an account.

![Options of the assembly](doc/order/2-assembly.jpg)

### 3. The parts

Give `bom.csv` and `cpl.csv`, then press **Process BOM & CPL**. The page must say **22 parts detected, 22 parts confirmed**. If a part is out of stock,
do not take the first one that is offered: compare its drawing with the footprint.

![List of the parts](doc/order/3-parts.jpg)

### 4. The angles: the step not to skip

The site draws the parts on the board. Compare both sides with this picture. The magenta dot of each circuit must be beside the small white triangle, the
**+** of the holder beside the **+** of the board, and the pegs of the network connector in their holes. The place of J5 stays empty, because the catalogue has no
drawing of it.

`cpl.csv` already corrects four parts that the catalogue draws with another angle. If one is wrong again, correct `TURNS` in `hardware/tools/jlcpcb_files.py`.

![Preview of the parts](doc/order/4-placement.jpg)

### 5. The price

Quote of **31 December 2026**, for **five assembled boards delivered in France**:

| | |
|---|---:|
| Boards | $25.30 |
| Parts | $40.58 |
| Assembly | $125.29 |
| **Total of the site, before transport and tax** | **$191.17** |
| DHL Express with taxes paid by the sender (DDP), 2 to 4 working days | $25.05 |
| French VAT, 20 % of both | about $43.24 |
| **Delivered** | **about $259, or $52 a board** |
| Fee of the carrier for advancing the tax | from 16.67 €, may be discounted with DDP |

The first four lines come from the quote. The transport is the price that the site shows for 0.82 kg, and the parcel is announced at 0.85 kg: the estimate of
the first picture only counts the bare boards. The VAT is calculated here, and a customs duty may be added: the site shows the
exact amount at the payment. No coupon is counted. The Compute Module 5 and the CR2032 cell are **not** included.

![Price](doc/order/5-price.jpg)

Choose a *product description*, save to the cart and pay. JLCPCB may ask a question by e-mail before it starts: answer it the same day, as the order waits.

### 6. When the boards arrive

1. Look at the angles again, with the picture above.
2. Without module nor cell, measure between 5 V (TP3) and ground (TP6), then between 3.3 V (TP4) and ground: neither may be a short circuit.
3. Without module, give 5 V to the 40-pin connector from a supply limited to 100 mA.
4. Only then mount the module, and tell us what you measured: [open an issue](https://github.com/sctg-development/sctg-minizzine/issues).

This project has no commercial link with JLCPCB. Its name and the pictures of its site belong to it.

## Licence

Hardware and scripts: [CERN-OHL-S-2.0](LICENSE.md), Copyright (c) 2026 Ronan Le Meillat, SCTG Development.

The footprints whose name ends with `_Edge` come from the KiCad library, and the 3D models of `hardware/kicad/minizzine.3dshapes` from
[eda-3d-mcp](https://github.com/sctg-development/eda-3d-mcp): both are under CC-BY-SA 4.0, with the exception of KiCad for designs.

The logo of SCTG Development shows who made the board. It is not under this licence: replace it on a modified board.

Raspberry Pi is a trademark of Raspberry Pi Ltd. This project is not made nor approved by them.
