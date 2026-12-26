# How it works

| Part | File |
|---|---|
| H8S/2600 processor | engine/h8s.c |
| Timers, serial ports, ADC, settings memory, latches, DSP ports | engine/machine.c |
| Browser and command-line front ends | engine/web.c, engine/cli.c |
| Finds the firmware in the user's file | web/firmware.js |
| Front panel / display / glue / engine thread | web/radio.js, lcd.js, app.js, worker.js |

The peripherals are event driven: the engine works out when the next timer match, serial bit or conversion is due and runs the processor straight to it. Any access to a register brings them up to date first.

## Firmware import
zip (or self-extracting exe) > InstallShield 5 cabinet (512-byte header, then 16-bit length + raw deflate blocks) > updater program > plain 256 KB image. An image is accepted only if the 16-bit sum of its bytes is one Kenwood published.

## Panel protocol (serial port 0, 115200 baud)
Each message is a code, a payload of fixed length and `0D`. A payload byte may itself be `0D`, so cut by length. `panel_len()` in machine.c has the table.

From the panel: `code 20 0D` press, `code 21 0D` release, `code 22 0D` FUNC + key. The FUNC key itself is handled by the panel processor and never sent.

| Keys, in code order | |
|---|---|
| `1`-`:` | PF, ATT, PRE, VOX, PROC, SEND, AT, N.R., A.N., B.C. |
| `;`-`F` | 1 to 9, decimal point, 0, ENT |
| `H`-`P` | MIC, PWR, KEY, CLR, DISP, LSB/USB, CW/FSK, FM/AM, 1MHz |
| `Q`-`Y` | MENU, CTRL, TF-SET, +, -, MAIN, SUB, SCAN, CALL |
| `Z`-`f` | MR, M.IN (quick), SATL, A/B, SPLIT, VFO/M, A=B, M>VFO, M.IN, RIT, XIT, CLEAR, SET |
| `g` | push on the SUB knob |

Knobs: `h` + 16-bit steps main dial; `i` RIT/SUB, `j` MULTI, `k` LO, `l` HI + signed byte; `m` main AF, `n` main SQL, `o` sub AF, `p` sub SQL, `q` RF gain, `r` manual BC + position 0-255. Never send `0D` as a value.

## Reconstructed data
The firmware reads its band limits from the second signal processor's flash at start-up. `web/dsp2_tables.txt` replaces them. Grades: A pinned down, B likely, C placeholder. The S-meter calibration is written once, into a new settings memory, and is made up.
