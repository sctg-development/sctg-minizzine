# Copyright (c) 2026 SCTG Development - Ronan Le Meillat
# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Contacts of the Compute Module 5, from table 4 of its data sheet ("4.2. Pinout", edition of 8 June 2026).

The module has two connectors of 100 contacts.  J1 carries the contacts 1 to 100, J2 the contacts 101 to 200: contact ``n`` of J2 is the
contact ``n + 100`` of the module.  Nothing here is a choice of this board: change it only with a new edition of the data sheet.
"""

GND = (1, 2, 7, 8, 13, 14, 22, 23, 32, 33, 42, 43, 52, 53, 59, 60, 65, 66, 71, 74, 98, 107, 108, 113, 114, 119, 120, 125, 126, 131, 132, 137,
       138, 144, 150, 155, 156, 161, 162, 167, 168, 173, 174, 179, 180, 185, 186, 191, 192, 197, 198)
# Six contacts of 0.3 A make 1.8 A, less than the peak that the module can ask for: line 4 of doc/open-questions.md.
SUPPLY_5V = (77, 79, 81, 83, 85, 87)
# Outputs of the module, 300 mA for each contact.
SUPPLY_3V3 = (84, 86)

# GPIO number -> contact.  The GPIO have the same numbers as on the 40-pin connector of a Raspberry Pi 5.  GPIO 0 and 1 are not here: they are
# reserved for the memory of the HAT, and the module calls them ID_SD and ID_SC (contacts 36 and 35).
GPIO = {2: 58, 3: 56, 4: 54, 5: 34, 6: 30, 7: 37, 8: 39, 9: 40, 10: 44, 11: 38, 12: 31, 13: 28, 14: 55, 15: 51, 16: 29, 17: 50, 18: 49, 19: 26,
        20: 27, 21: 25, 22: 46, 23: 47, 24: 45, 25: 41, 26: 24, 27: 48}

# Every contact is named, also those that this board leaves open: the schematic shows the 200 contacts, so a person can compare them with the data
# sheet one by one.  The names are those of the module; ``design.USED`` says which ones become a net of the board, and under which name.  An "n"
# before a name means active at the low level.  A pair ends with _P and _N, except the USB 2.0 pairs of the USB 3 ports (DP and DM).
NAMES = {3: "ETH3_P", 4: "ETH1_P", 5: "ETH3_N", 6: "ETH1_N", 9: "ETH2_N", 10: "ETH0_N", 11: "ETH2_P", 12: "ETH0_P", 15: "ETH_nLED3",
         16: "FAN_TACHO", 17: "ETH_nLED2", 18: "ETH_SYNC", 19: "FAN_PWM", 20: "EEPROM_nWP", 21: "LED_nACT", 35: "ID_SC", 36: "ID_SD",
         57: "SD_CLK", 61: "SD_DAT3", 62: "SD_CMD", 63: "SD_DAT0", 64: "SD_DAT5", 67: "SD_DAT1", 68: "SD_DAT4", 69: "SD_DAT2", 70: "SD_DAT7",
         72: "SD_DAT6", 73: "SD_VDD_OVERRIDE", 75: "SD_PWR_ON", 76: "VBAT", 78: "GPIO_VREF", 80: "SCL0", 82: "SDA0", 88: "1V8", 89: "WL_nDIS",
         90: "1V8", 91: "BT_nDIS", 92: "PWR_BUT", 93: "nRPIBOOT", 94: "CC1", 95: "LED_nPWR", 96: "CC2", 97: "CAM_GPIO0", 99: "PMIC_EN",
         100: "CAM_GPIO1", 101: "USB_OTG_ID", 102: "PCIE_nCLKREQ", 103: "USB2_N", 104: "PCIE_nWAKE", 105: "USB2_P", 106: "PCIE_PWR_EN",
         109: "PCIE_nRST", 110: "PCIE_CLK_P", 111: "VBUS_EN", 112: "PCIE_CLK_N", 115: "MIPI0_D0_N", 116: "PCIE_RX_P", 117: "MIPI0_D0_P",
         118: "PCIE_RX_N", 121: "MIPI0_D1_N", 122: "PCIE_TX_P", 123: "MIPI0_D1_P", 124: "PCIE_TX_N", 127: "MIPI0_C_N", 128: "USB3_0_RX_N",
         129: "MIPI0_C_P", 130: "USB3_0_RX_P", 133: "MIPI0_D2_N", 134: "USB3_0_DP", 135: "MIPI0_D2_P", 136: "USB3_0_DM", 139: "MIPI0_D3_N",
         140: "USB3_0_TX_N", 141: "MIPI0_D3_P", 142: "USB3_0_TX_P", 143: "HDMI1_HPD", 145: "HDMI1_SDA", 146: "HDMI1_TX2_P", 147: "HDMI1_SCL",
         148: "HDMI1_TX2_N", 149: "HDMI1_CEC", 151: "HDMI0_CEC", 152: "HDMI1_TX1_P", 153: "HDMI0_HPD", 154: "HDMI1_TX1_N", 157: "USB3_1_RX_N",
         158: "HDMI1_TX0_P", 159: "USB3_1_RX_P", 160: "HDMI1_TX0_N", 163: "USB3_1_DP", 164: "HDMI1_CLK_P", 165: "USB3_1_DM", 166: "HDMI1_CLK_N",
         169: "USB3_1_TX_N", 170: "HDMI0_TX2_P", 171: "USB3_1_TX_P", 172: "HDMI0_TX2_N", 175: "MIPI1_D0_N", 176: "HDMI0_TX1_P",
         177: "MIPI1_D0_P", 178: "HDMI0_TX1_N", 181: "MIPI1_D1_N", 182: "HDMI0_TX0_P", 183: "MIPI1_D1_P", 184: "HDMI0_TX0_N", 187: "MIPI1_C_N",
         188: "HDMI0_CLK_P", 189: "MIPI1_C_P", 190: "HDMI0_CLK_N", 193: "MIPI1_D2_N", 194: "MIPI1_D3_N", 195: "MIPI1_D2_P", 196: "MIPI1_D3_P",
         199: "HDMI0_SDA", 200: "HDMI0_SCL"}
# The groups above are added here and not typed twice: a contact written in a group and in the table would hide one of the two.
NAMES.update({n: "GND" for n in GND})
NAMES.update({n: "5V" for n in SUPPLY_5V})
NAMES.update({n: "3V3" for n in SUPPLY_3V3})
NAMES.update({contact: f"GPIO{gpio}" for gpio, contact in GPIO.items()})
# A forgotten contact would make a wrong board: stop here.  The count of the grounds finds one that was typed twice or lost.  Two names exchanged
# are not seen by this line: ``check_module.py`` compares with the official board for that.
assert sorted(NAMES) == list(range(1, 201)) and len(GND) == len(set(GND)) == 51, "table of the module is not complete"
