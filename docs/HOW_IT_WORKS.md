# How it works

| Part | File |
|---|---|
| H8S/2600 processor | engine/h8s.c |
| Timers, serial ports, ADC, settings memory, latches, DSP ports | engine/machine.c |
| Browser and command-line front ends | engine/web.c, engine/cli.c |
| Signal processor: receivers, filters, AGC, tones, meters | engine/dsp.c |
| Packet modem and TNC | web/modem.js |
| Radio signals, recordings, live inputs | web/signals.js |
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

## The signal processors
Kenwood's DSP programs aren't in the updater, so `engine/dsp.c` is our own. The real firmware controls it, through the words it writes to the two DSPs. Worked out by changing one setting at a time and watching the writes, V1.12:

| Word | Meaning |
|---|---|
| 82 | bit 15 receive, 14 FM wide, 12 tone squelch or tone, 9 speech processor, 2 transmit monitor, 1 AGC off |
| 83 | three digits: transmit mode, main mode, sub mode. 1 LSB, 2 USB, 3 CW-R, 4 CW, 5 AM, 6 FM, 7 FSK-R, 8 FSK. Sub: 2 AM, 3 FM |
| 84 | filter. SSB, FM: low cut, high cut + 1. AM: 1, low, high + 1. CW: 2, centre (400 Hz + 50 per step), width. FSK: 4, 0, width |
| 85 / 86 | transmit filter / transmit EQ, receive EQ, speaker swap, speaker layout |
| 87 | AF volume: main, sub |
| 88 (DSP2) | RF gain, AGC speed |
| 89 | 4000 NR1, 2000 NR2, 1000 beat cancel, 800 manual beat cancel, 400 auto notch, 100 NR on sub, low byte NR level |
| 8A | notch speed, manual beat cancel frequency |
| 8B | CW pitch in the second digit (400 Hz + 50 per step), rise time, FSK shift, polarity, tone |
| 8C / 92 / 94 | CTCSS receive / tone transmit / DCS: bit 15 on, then the number in the usual list |
| 8F (DSP1) | beep pitch: 12000 x value / 65536 Hz. The values are exact musical notes, which gives away the 12 kHz audio rate |
| 90 | side-tone, beep and monitor volume, one digit each |
| 9A / 9B | microphone gain, 0-100; in FM bit 9 is set and the low bits are menu 41 (low, mid, high) / packet output level |

What the firmware reads: DSP2 word 9F is the SSB, CW and AM signal strength. Analogue inputs 0 and 1 are the FM meters, main and sub. Input 4 is squelch noise (sub on multiplexer 0 and 1, main on 2 and 3). DSP1 word A2 is voice-operated transmit.

The pitch and level choices that the firmware doesn't spell out (AGC times, noise reduction strength, the manual beat cancel scale) are ours. There is no 9600 baud yet.

## Transmit
* Output latch 4 is the transmit switch, two bits a band: 01 send and 02 receive for HF and 50 MHz, 04 and 08 for 144, 10 and 20 for 430. If a receive bit stays on while a send bit is on, the sub band is transmitting. Morse is keyed here too.
* Microphone PTT is pin P9.6 (low = talk), a second PTT is P9.7. The packet modem's transmit line is input latch 0, bit 1.
* While sending, the main frequency on the display is the true transmit frequency, with split, XIT and repeater shift already applied.
* Power is a 12-bit serial word to a DAC (clock P1.5, data P1.3, select latch 2 bit 3): address 8, then 7F, 64, 46, 2D, 23 for 100, 50, 25, 10 and 5 W on HF. Those five bytes are at 3F58 in the settings memory.
* The power meter is analogue input 2. The voltages for each power step are words at 3F90 (HF), 3F9A (144), 3FA4 (430) and 3FAE (1.2 GHz), highest power first. A new settings memory has none, so we write made-up ones.
* Emulators in other tabs exchange 24 kHz IQ over a BroadcastChannel. The listener buffers a fifth of a second.

## Packet
The firmware sends `HB 1200` to its modem at power-on, and `restart` when you press P.C.T. `TC 0;` connects the PC port straight to the modem, `TC 1;` goes back (the modem sees those characters too, so send a carriage return first next time). DX spots must have the usual 75-column layout, with the `Z` of the time in the last column.
