# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Circuit of the mezzanine: the only source of the parts, of their values and of the nets.

``gen_schematic.py`` draws it, ``gen_board.py`` places it, ``check_netlist.py`` compares it with what KiCad understood.

A part is ``part(reference, symbol, value, footprint, {pin: net}, place, ...)``.  A net ``None`` means "not connected on purpose".
Places are in steps of 2.54 mm on an A2 page.

Choices that must survive a clean-up:

* **The cell can never be charged.**  D1 blocks the current towards the cell and R1 limits it if D1 fails in short circuit.  The order is
  cell, R1, D1, module: a short circuit anywhere after R1 is limited too.  The module is able to charge a cell, its software decides: this
  protection must not depend on software.  See doc/battery.md.
* **No USB port gives its 5 V back to the board.**  The contact VBUS of J7 supplies nothing, U1 and U2 block the reverse current.
* **The board takes its 5 V from the 40-pin connector only**, like a Raspberry Pi under its HAT.
"""
from module_pins import NAMES

R0603, R1206 = "Resistor_SMD:R_0603_1608Metric", "Resistor_SMD:R_1206_3216Metric"
C0603, C1206 = "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_1206_3216Metric"
LED0603, SOT23_5, SOT23_6 = "LED_SMD:LED_0603_1608Metric", "Package_TO_SOT_SMD:SOT-23-5", "Package_TO_SOT_SMD:SOT-23-6"
OWN = "minizzine:"                                      # footprints made by footprints.py

PARTS = {}
# Drawn wires: (net, points in steps of 2.54 mm).  They only help the reader: every net is defined by the pins of the parts.
WIRES = []
NOTES = []                                              # (text, x, y, size in mm)


def part(ref, symbol, value, footprint, pins, place, rotation=0, lcsc="", mpn="", wired=(), dnp=False, bom=True, side="top"):
    """Declare one part.

    ``pins`` gives the net of each pin, ``wired`` the pins that a drawn wire already reaches: they get no label.  ``dnp`` marks a place left
    empty, ``side`` the side of the board.  Raises ``ValueError`` for a reference used twice.
    """
    if ref in PARTS:
        raise ValueError(f"reference used twice: {ref}")
    PARTS[ref] = {"symbol": symbol, "value": value, "footprint": footprint, "pins": {str(k): v for k, v in pins.items()}, "place": place,
                  "rotation": rotation, "lcsc": lcsc, "mpn": mpn, "wired": {str(p) for p in wired}, "dnp": dnp, "bom": bom, "side": side}


def two(ref, symbol, value, footprint, first, second, place, **more):
    """Declare a part with two pins, "1" and "2"."""
    part(ref, symbol, value, footprint, {1: first, 2: second}, place, **more)


# --- Compute Module 5 ----------------------------------------------------------------------------------------------------------
# Names of the module that become a net of the board.  Every other contact is left open, as its data sheet allows.
USED = {"GND": "GND", "5V": "+5V", "3V3": "+3V3", "GPIO_VREF": "+3V3", "VBAT": "VBAT", "ID_SC": "ID_SC", "ID_SD": "ID_SD",
        "ETH_nLED2": "ETH_nLED2", "ETH_nLED3": "ETH_nLED3", "LED_nACT": "LED_nACT", "nRPIBOOT": "nRPIBOOT", "EEPROM_nWP": "EEPROM_nWP",
        "WL_nDIS": "WL_nDIS", "BT_nDIS": "BT_nDIS", "PWR_BUT": "PWR_BUT", "PMIC_EN": "PMIC_EN", "VBUS_EN": "VBUS_EN",
        # The pairs keep the ending _P and _N everywhere: KiCad and the router recognise a differential pair by it.
        "USB2_P": "USBC_D_P", "USB2_N": "USBC_D_N", "USB3_0_DP": "USBK_D_P", "USB3_0_DM": "USBK_D_N", "USB3_1_DP": "USBS_D_P",
        "USB3_1_DM": "USBS_D_N"}
USED.update({f"ETH{i}_{s}": f"ETH{i}_{s}" for i in range(4) for s in "PN"})
USED.update({f"GPIO{i}": f"GPIO{i}" for i in range(2, 28)})


def module_nets(first):
    """Nets of the 100 contacts of one connector, whose first contact is ``first`` on the module."""
    return {n: USED.get(NAMES[n + first - 1]) for n in range(1, 101)}


DF40 = "Connector_Hirose_DF40:Hirose_DF40C-100DS-0.4V_2x50_P0.4mm"
part("J1", "CM5_A", "DF40C-100DS-0.4V(51)", DF40, module_nets(1), (34, 14), lcsc="C597931", mpn="DF40C-100DS-0.4V(51)", side="bottom")
part("J2", "CM5_B", "DF40C-100DS-0.4V(51)", DF40, module_nets(101), (80, 14), lcsc="C597931", mpn="DF40C-100DS-0.4V(51)", side="bottom")
NOTES += [("COMPUTE MODULE 5, CONTACTS 1 TO 100", 26, 10, 2.5), ("COMPUTE MODULE 5, CONTACTS 101 TO 200", 72, 10, 2.5),
          ("Module under the board, 1.5 mm of stacking height.\\nUse a module with eMMC. Contact n of J2 is contact n + 100 of the module.", 26, 69, 1.8)]

# --- 40-pin connector, same place and same signals as on a Raspberry Pi 5 -------------------------------------------------------
HEADER = {1: "+3V3", 2: "+5V", 3: 2, 4: "+5V", 5: 3, 6: "GND", 7: 4, 8: 14, 9: "GND", 10: 15, 11: 17, 12: 18, 13: 27, 14: "GND", 15: 22, 16: 23,
          17: "+3V3", 18: 24, 19: 10, 20: "GND", 21: 9, 22: 25, 23: 11, 24: 8, 25: "GND", 26: 7, 27: "ID_SD", 28: "ID_SC", 29: 5, 30: "GND",
          31: 6, 32: 12, 33: 13, 34: "GND", 35: 19, 36: 16, 37: 26, 38: 20, 39: "GND", 40: 21}
part("J3", "HEADER40", "HAT", "Connector_PinHeader_2.54mm:PinHeader_2x20_P2.54mm_Vertical",
     {pin: f"GPIO{net}" if isinstance(net, int) else net for pin, net in HEADER.items()}, (124, 14), lcsc="C42372528", mpn="PZ2.54-2x20P")
NOTES += [("ANALYSER BOARD (HAT)", 118, 10, 2.5),
          ("The analyser gives the 5 V, pins 2 and 4: 2.5 A at most for the module, more with USB devices.", 112, 36, 1.8)]

# --- Supplies --------------------------------------------------------------------------------------------------------------------
# The converter is on the other board: the steps of current of the module are served here, against its contacts.
for i, (value, package, code) in enumerate((("100uF 6.3V", C1206, "C15008"), ("100uF 6.3V", C1206, "C15008"), ("10uF 50V", C1206, "C13585"),
                                            ("100nF 50V", C0603, "C14663"))):
    two(f"C{i + 1}", "C", value, package, "+5V", "GND", (114 + 6 * i, 43), lcsc=code)
two("C5", "C", "10uF 50V", C1206, "+3V3", "GND", (138, 43), lcsc="C13585")
two("C6", "C", "100nF 50V", C0603, "+3V3", "GND", (144, 43), lcsc="C14663")
NOTES += [("SUPPLIES", 112, 39.5, 2.5)]
two("R2", "R", "1k", R0603, "+3V3", "LED_PWR", (152, 42), lcsc="C21190", wired=(2,))
two("D2", "LED", "RED", LED0603, "GND", "LED_PWR", (152, 45), rotation=90, lcsc="C2286", mpn="KT-0603R", wired=(2,))
two("R3", "R", "1k", R0603, "+3V3", "LED_ACT", (160, 42), lcsc="C21190", wired=(2,))
two("D3", "LED", "GREEN", LED0603, "LED_nACT", "LED_ACT", (160, 45), rotation=90, lcsc="C2289", mpn="KT-0603YG", wired=(2,))

# --- Protected cell of the clock -------------------------------------------------------------------------------------------------
# One footprint for three holders with the same body: Q&J CR2032-BS-6-1 and Keystone 1060 (surface), Keystone 1059 (through holes).
part("BT1", "BATTERY", "CR2032", OWN + "CR2032_Holder_Universal", {1: "CELL", 2: "GND"}, (20, 88), lcsc="C70377", mpn="CR2032-BS-6-1", wired=(1,))
two("R1", "R", "10k 1%", R1206, "CELL", "CELL_R", (28, 85), rotation=90, lcsc="C132649", mpn="RC1206FR-0710KL", wired=(1, 2))
part("D1", "SCHOTTKY", "BAT54WS", "Diode_SMD:D_SOD-323", {2: "CELL_R", 1: "VBAT"}, (36, 85), rotation=180, lcsc="C124205", mpn="BAT54WS-7-F",
     wired=(2, 1))
two("C7", "C", "100nF 50V", C0603, "VBAT", "GND", (42, 86.5), lcsc="C14663", wired=(1,))
WIRES += [("CELL", [(20, 86), (20, 85), (26.5, 85)]), ("CELL_R", [(29.5, 85), (34.5, 85)]), ("VBAT", [(37.5, 85), (42, 85), (46, 85)])]
NOTES += [("PROTECTED CELL OF THE CLOCK", 16, 78, 2.5),
          ("D1: the cell can never be charged.  R1: 0.33 mA at most in a short circuit after it.\\n"
           "Order fixed: cell, R1, D1, module. R1 stands against the holder, with nothing between them.", 16, 96, 1.8)]
# Labels on a drawn wire: net, x, y, angle.  Every wired net needs one, or KiCad invents a name.
LABELS = [("VBAT", 46, 85, 0), ("CELL", 21, 85, 0), ("CELL_R", 30.5, 85, 0), ("LED_PWR", 152, 43.5, 180), ("LED_ACT", 160, 43.5, 180)]
# A wire that only passes over a pin is not connected to it: these points join them.
JUNCTIONS = [(42, 85)]

# --- Network ---------------------------------------------------------------------------------------------------------------------
part("J4", "RJ45", "HR911130A", OWN + "RJ45_Hanrun_HR911130A",
     {1: "ETH_CT", 2: "ETH0_P", 3: "ETH0_N", 4: "ETH1_P", 7: "ETH1_N", 5: "ETH2_P", 6: "ETH2_N", 8: "ETH3_P", 9: "ETH3_N", 10: "GND",
      11: "ETH_LEDG", 12: "ETH_nLED3", 14: "ETH_LEDY", 13: "ETH_nLED2", "SH": "GND"}, (84, 82), lcsc="C54408", mpn="HR911130A")
two("C8", "C", "100nF 50V", C0603, "ETH_CT", "GND", (74, 97), lcsc="C14663")
two("R4", "R", "470", R0603, "+3V3", "ETH_LEDG", (98, 95), lcsc="C23179")
two("R5", "R", "470", R0603, "+3V3", "ETH_LEDY", (104, 95), lcsc="C23179")
NOTES += [("NETWORK, 1 Gbit/s", 72, 78, 2.5)]

# --- USB ports -------------------------------------------------------------------------------------------------------------------
# K: keyboard, at the place of the upper USB port of a Raspberry Pi 5.  S: service, looks up beside the HAT.
for letter, connector, switch, guard, x, model, code, footprint in (
        ("K", "J6", "U1", "U3", 124, "LAIL-TYPE-A-4P-01Y-WC", "C55111712", OWN + "USB_A_Molex_67643_Horizontal_Edge"),
        ("S", "J5", "U2", "U4", 172, "LAIL-TYPE-A-4P-06Y-ZC", "C55553059", OWN + "USB_A_LAIL_06Y_Vertical")):
    n = 0 if letter == "K" else 1
    vbus = f"VBUS_{letter}"
    # Limit = 6800 / 10k = 0.68 A: enough for a USB 2.0 device, and a short circuit does not pull down the 5 V of the module.
    part(switch, "SY6280", "SY6280AAC", SOT23_5, {1: vbus, 2: "GND", 3: f"ISET_{letter}", 4: "VBUS_EN", 5: "+5V"}, (x, 82), lcsc="C55136",
         mpn="SY6280AAC")
    two(f"R{6 + n}", "R", "10k 1%", R0603, f"ISET_{letter}", "GND", (x - 6, 94), lcsc="C25804")
    two(f"C{9 + 2 * n}", "C", "10uF 50V", C1206, "+5V", "GND", (x, 94), lcsc="C13585")
    two(f"C{10 + 2 * n}", "C", "100uF 6.3V", C1206, vbus, "GND", (x + 6, 94), lcsc="C15008")
    part(guard, "USBLC6", "USBLC6-2SC6", SOT23_6, {1: f"USB{letter}_D_P", 6: f"USB{letter}_D_P", 3: f"USB{letter}_D_N", 4: f"USB{letter}_D_N",
                                                  2: "GND", 5: vbus}, (x + 22, 82), lcsc="C7519", mpn="USBLC6-2SC6")
    part(connector, "USB_A", "KEYBOARD" if letter == "K" else "SERVICE", footprint,
         {1: vbus, 2: f"USB{letter}_D_N", 3: f"USB{letter}_D_P", 4: "GND", "SH": "GND"}, (x + 22, 93), lcsc=code, mpn=model)
# The switches stay closed until the module has started, also when it is absent.
two("R8", "R", "10k 1%", R0603, "VBUS_EN", "GND", (112, 94), lcsc="C25804")
NOTES += [("USB OF THE KEYBOARD", 112, 78, 2.5), ("USB FOR SERVICE: START OR BACKUP", 160, 78, 2.5)]

# --- Programming port, bench only ------------------------------------------------------------------------------------------------
part("J7", "USB_C", "PROGRAMMING", OWN + "USB_C_Receptacle_HRO_TYPE-C-31-M-12_Edge",
     {**{p: "GND" for p in ("A1", "A12", "B1", "B12", "SH")}, **{p: "VBUS_C" for p in ("A4", "A9", "B4", "B9")}, "A5": "USBC_CC1", "B5": "USBC_CC2",
      "A6": "USBC_D_P", "B6": "USBC_D_P", "A7": "USBC_D_N", "B7": "USBC_D_N", "A8": None, "B8": None}, (28, 110), lcsc="C165948",
     mpn="TYPE-C-31-M-12")
two("R9", "R", "5.1k", R0603, "USBC_CC1", "GND", (44, 110), lcsc="C23186")
two("R10", "R", "5.1k", R0603, "USBC_CC2", "GND", (50, 110), lcsc="C23186")
part("U5", "USBLC6", "USBLC6-2SC6", SOT23_6, {1: "USBC_D_P", 6: "USBC_D_P", 3: "USBC_D_N", 4: "USBC_D_N", 2: "GND", 5: "VBUS_C"}, (64, 110),
     lcsc="C7519", mpn="USBLC6-2SC6")
two("C13", "C", "100nF 50V", C0603, "VBUS_C", "GND", (76, 110), lcsc="C14663")
# A button that is pushed from the edge, 1.35 mm high.  Not a header: with its jumper it could touch the HAT, and the HAT, which gives the 5 V, would hide it.
two("SW1", "BUTTON", "BOOT", "Button_Switch_SMD:SW_SPST_EVQP7A", "nRPIBOOT", "GND", (94, 110), lcsc="C79167", mpn="EVQP7A01P")
NOTES += [("PROGRAMMING, ON A BENCH ONLY", 16, 104, 2.5),
          ("VBUS of J7 supplies nothing: the 5 V always come from J3.\\nHold SW1 while the 5 V come, then use rpiboot on the computer.", 16, 124, 1.8)]

# --- Settings and test points ----------------------------------------------------------------------------------------------------
# Radio off by hardware: the antenna would look at a metal plate, and a flameproof enclosure has no use for a transmitter.
two("R11", "R", "0", R0603, "WL_nDIS", "GND", (112, 110), lcsc="C21189")
two("R12", "R", "0", R0603, "BT_nDIS", "GND", (120, 110), lcsc="C21189")
two("JP2", "SOLDER_JUMPER", "EEPROM LOCK", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", "EEPROM_nWP", "GND", (130, 110), bom=False)
for i, net in enumerate(("PMIC_EN", "PWR_BUT", "+5V", "+3V3", "VBAT", "GND")):
    part(f"TP{i + 1}", "TEST_POINT", net, "TestPoint:TestPoint_Pad_D1.5mm", {1: net}, (142 + 6 * i, 110), bom=False)
NOTES += [("SETTINGS AND TEST POINTS", 110, 104, 2.5),
          ("R11 and R12 fitted: Wi-Fi and Bluetooth off by hardware. Remove them to allow the software to use the radio.\\n"
           "JP2 closed: the start-up memory of the module cannot be written.", 110, 118, 1.8)]

# Nets made of supply symbols on the drawing, and nets that ERC must take as supplied.
POWER = ("GND", "+5V", "+3V3")


def nets():
    """``{net: sorted list of (reference, pin)}`` of the whole circuit, without the pins left open."""
    result = {}
    for ref, one in PARTS.items():
        for pin, net in one["pins"].items():
            if net:
                result.setdefault(net, []).append((ref, pin))
    return {net: sorted(pins) for net, pins in sorted(result.items())}


# A net with one pin is a mistake of name: nothing in KiCad would say it.
_alone = [net for net, pins in nets().items() if len(pins) < 2]
if _alone:
    raise ValueError(f"nets with a single pin: {_alone}")
