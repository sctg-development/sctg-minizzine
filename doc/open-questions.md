# Open questions

Nothing here has been measured. A line leaves this table with a document or a test record.

**Closed.** 1: the owner accepted the protection of the cell, one Schottky diode and one resistor, on 2026-12-31 (issue 5). It is a design decision:
no auditor has read it. An instrument that uses this board has it examined with the rest of its file.

| # | Question | Who | Before |
|---|---|---|---|
| 2 | Check by the manufacturer (DFM), and impedances of its stack | owner | order |
| 3 | A second person compares the 200 contacts with the official carrier board | owner | order |
| 4 | 5 V: six contacts of 0.3 A make 1.8 A, and the module can ask for 2.5 A at its peak. Measure the consumption with the real program | measurement | series |
| 5 | The RJ45 is given for 0 to 70 °C. Highest temperature inside the enclosure? | measurement | series |
| 6 | Reverse current of D1 when hot | measurement | series |
| 7 | No part limits the 5 V: an overvoltage from the HAT reaches the module. Is the HAT protected? | owner | series |
| 8 | Which connector mates best: Hirose DF40C (used here), or the Amphenol 10164227-1001A1RLF of the official board? | supplier | order |
| 9 | Height under the board for the module, and its thermal contact with the plate | measurement | order |
| 10 | The head of a screw of the module passes close to the holder of the cell: choose a head of 5 mm at most | measurement | order |
| 11 | A module without radio is a better choice in a flameproof enclosure than a radio that is switched off | owner | series |
| 12 | Close JP2, the lock of the start-up memory, in the factory? | owner | series |
| 13 | The BOOT button is given for -20 to 70 °C, less than the other small parts. Is it enough for the enclosure? | measurement | series |
| 14 | The board says "NOT FOR MANUFACTURING" while its production files are published. Remove these words, and "DRAFT", when the questions above marked "order" are closed | owner | order |
| 15 | The angles were compared on the preview of the manufacturer, which has no drawing of J5. Ask for the picture of the first board before the others | owner | order |
| 16 | J6: its data sheet gives 2.71 mm between the contacts and the legs of the shell on the drawing of the part, but 2.40 mm on the advised holes. Our holes follow 2.71 mm. Try a real connector in the holes | measurement | order |
