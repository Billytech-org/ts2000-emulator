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

From the panel: `code 21 0D` press, `code 20 0D` release, `code 24 0D` still held after a while (TF-SET, CLR, DISP, 1MHz, quick M.IN), `code 23 0D` the same for + and - and AT, `code 22 0D` FUNC + key. The FUNC key itself is handled by the panel processor and never sent.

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
| 82 | bit 15 receive, 14 FM wide, 12 tone squelch or tone, 9 speech processor, 3 the sub band sends, 2 transmit monitor, 1 AGC off |
| 83 | four digits: routing, transmit mode, main mode, sub mode. 1 LSB, 2 USB, 3 CW-R, 4 CW, 5 AM, 6 FM, 7 FSK-R, 8 FSK. Sub: 2 AM, 3 FM (1: FM, seen on 118 MHz). Above 300 MHz the spectrum is upside down, so the sidebands are swapped (1 USB, 2 LSB, 3 CW, 4 CW-R, 7 FSK, 8 FSK-R) and FM is 9. Routing 3: send the other receiver's audio instead of the microphone (repeater, Sky Command) |
| 84 | filter. SSB, FM: low cut, high cut + 1. AM: 1, low, high + 1. CW: 2, centre (400 Hz + 50 per step), width. FSK: 4, 0, width |
| 85 / 86 | transmit filter / transmit EQ, receive EQ, speaker swap, speaker layout |
| 87 | AF volume: main, sub |
| 88 (DSP2) | RF gain, AGC speed |
| 89 | 4000 NR1, 2000 NR2, 1000 beat cancel, 800 manual beat cancel, 400 auto notch, 100 NR on sub, low byte NR level |
| 8A | notch speed, manual beat cancel frequency |
| 8B | CW pitch in the second digit (400 Hz + 50 per step), rise time, FSK shift, polarity, tone |
| 8C / 92 / 94 | main: CTCSS receive / tone transmit / DCS. Bit 15 on, then the number in the usual list, from 0 |
| 8D / 93 / 95 | the same for the sub band |
| 8F (DSP1) | beep pitch: 12000 x value / 65536 Hz. The values are exact musical notes, which gives away the 12 kHz audio rate |
| 90 | side-tone, beep and monitor volume, one digit each |
| 9A / 9B | microphone gain, 0-100; in FM bit 9 is set and the low bits are menu 41 (low, mid, high) / packet output level |

What the firmware reads: DSP2 word 9F is the SSB, CW and AM signal strength. Analogue inputs 0 and 1 are the FM meters, main and sub. Input 4 is squelch noise (sub on multiplexer 0 and 1, main on 2 and 3). DSP1 word A2 is a set of flags: bit 0 voice-operated transmit, bit 1 sub and bit 2 main "tone or code fits, or none asked for". Without the last two there is no repeater and no Sky Command voice.

The pitch and level choices that the firmware doesn't spell out (AGC times, noise reduction strength, the manual beat cancel scale) are ours. There is no 9600 baud yet.

## Keys held at power-on
* After the start message `10` the panel sends each held key once as code, `25`, `0D`. The firmware knows `]` A/B, `` ` `` A=B, `M` LSB/USB, `8` N.R., `H` MIC and `G` FUNC. (`G` is never sent for a normal FUNC press.)
* It answers with panel message `64`: 1 checksum (text in `3D`), 2 auto-mode editor (point number in `3E`), 3 full reset question, 4 partial reset question, 0 finished. The words on a real display come from the panel CPU, which we don't have, so ours are our own.
* The demonstration is bit 2 of panel message `70`, kept in the settings memory at 00B5 bit 7. A blank settings memory comes up with it set.

## The page and the engine
* The engine runs in a worker and sends the page an update about 60 times a second. The page answers each one. With four unanswered the engine waits and collects, so a slow computer shows the present, not what happened 20 seconds ago. Only old sound is thrown away.
* Panel message `35` says which source is in use; while a menu is open it says menu set A (1) or B (2). `61` is the cursor position in a text entry. Up to 0.10.1 we took `61` for the menu set and always showed A.

## 1.2 GHz
* Input latch 0, bit 4 = unit fitted. Without it the firmware refuses everything above 1240 MHz. Latch 4: 40 send, 80 receive. The sub receiver doesn't cover the band.
* The spectrum is turned over, as on 430 MHz. Automatic frequency control (ALT) is panel message `32` bit 4.

## Message memories
* **Which is press?** Up to 0.8.0 we had press and release the wrong way round. `21` is press: TF-SET shows the transmit frequency from `21` until `20`, and the voice recorder records from `21` until `20`, and the manual says to hold both.
* **Morse.** Paddle: B3 dash, B4 dot; straight key: P9.5; all low when pressed. The firmware's keyer drives the key line B6, for each dot and dash, whether or not it transmits. Three memories in the settings memory, filled from the paddle.
* **Voice** needs the DRU-3A board, which we made up from what the firmware sends. Clock P1.5, data P1.3, select E5, two bytes, lowest bit first: operation x 4 + address bits 8 and 9, then address bits 0 to 7. 9 and 11 set the address, 1 records, 3 plays, 8, 10 and 15 stop. The address counts in 0.1 s: channel 1 from 0, 2 from 300, 3 from 450. P9.2 goes high at the end of a message. At power-on the firmware makes E5 an input: low means the board is there.
* While a message plays, word 82 bit 11 is set (we then send the message, not the microphone) and the top digit of word 90 is its volume, menu 14.
* Panel message `69`: 1 to 3 voice channel ready or recording, 5 to 7 Morse channel ready, 8 Morse recording, 4 voice playing, 9 Morse playing. `6A` is the queue of channels, `6B` the seconds left.
* **VOX:** word 82 bit 8 on, word 8E gain 0 to 9. The DSP answers in bit 0 of A2, and the firmware does the delay.

## Voice unit (VS-3)
* Same clock and data pins as the recorder, highest bit first, select = output latch 2 bit 7 low. P9.1 low = busy. At power-on the firmware sends 20 and looks for a busy signal: that is how it knows the unit is there.
* It takes one word ahead and is busy while that place is full. 20 ends the phrase, and the firmware waits until all of it is spoken before it sends 80, stop. There is no other way to interrupt it, so a stop comes at the end of a word.
* Codes, named after the announcement table in the operating manual: 06 to 1F letters A to Z, 50 short pause, 51 pause of 200 ms, 52 high, 53 middle, 54 low, 57 enter, 60 megahertz, 64 dB, 65 dash, 67 open, 68 channel, 6A menu, 6B on, 6C off, 70 to 79 digits, 7A point, 7B VFO, 7C MR, 7E call. AA is skipped by the firmware.
* Volume is the third digit of word 91, menu 15.
* The voice is ours: `tools/mkvoice.py` has espeak-ng speak the words and squeezes them to 21 KB with linear prediction. On 80 random frequencies a speech recogniser (Vosk) got 97 % of the words, and never took one digit for another.

## Menus and what they do
Every menu was stepped through its range with the `EX` command. Ranges and factory settings agree with the operating manual.
* **Display.** Message `C0` is menu and sub-menu, `C1` the setting as a number, `78` the call signs of 62A and 62B, `79` the digits of 61C. The words are ours. Other signs: `33` bits 5 and 6 = transmit and receive equaliser, `38` bit 2 = receive aerial (menu 18), `40` / `90` = automatic simplex check, `48` = tuner at work, `65` = filter display (1 SSB, 2 AM, 3 FM, 4 CW, 5 FSK, 6 packet) with the two knob positions in `6D`.
* **PF keys** (51): 0 to 62 a menu, then 63 VOICE1, VOICE2, RX MONI, DSP MONI, QUICK MR, QUICK M.IN, SPLIT, TF-SET, A/B, VFO/M, A=B, SCAN, M>VFO, M.IN, CW TUNE, CH1, CH2, CH3, FINE, CLR, CALL, CTRL, 1MHz, ANT 1/2, NB, N.R., B.C., A.N. (90), and 99 off.
* **Word 86:** equalisers, the top digit for transmitting, the second for receiving. 1 high boost, 2 formant pass, 3 bass boost, 4 conventional, 5 user. The manual gives words and a small drawing, so our curves are approximations. The user curve stays flat.
* **Word 85:** transmit filter. 0 to 5 = 500-2500, 400-2600, 300-2700, 200-2800, 100-2900, 10-3000 Hz. With the speech processor nothing starts below 200 Hz.
* **Word 8B:** bits 4-6 Morse rise time (1, 2, 3, 4 = 1, 2, 4, 6 ms), bits 2-3 FSK shift, bit 1 high tone, bit 0 polarity. The firmware ends the transmission together with the dot, so the signal has to fade after that.
* **Word 84 = 1001 to 1008:** packet filter. Centres 1000, 1700, 2210 Hz and PSK, narrow and wide. The order follows the manual's table and the widths are our guess.

## Transmit
* Output latch 4 is the transmit switch, two bits a band: 01 send and 02 receive for HF and 50 MHz, 04 and 08 for 144, 10 and 20 for 430. If a receive bit stays on while a send bit is on, the sub band is transmitting. Morse is keyed here too.
* Microphone PTT is pin P9.6 (low = talk), a second PTT is P9.7. The packet modem's transmit line is input latch 0, bit 1.
* While sending, the main frequency on the display is the true transmit frequency, with split, XIT and repeater shift already applied.
* Power is a 12-bit serial word to a DAC (clock P1.5, data P1.3, select latch 2 bit 3): address 8, then 7F, 64, 46, 2D, 23 for 100, 50, 25, 10 and 5 W on HF. Those five bytes are at 3F58 in the settings memory.
* The power meter is analogue input 2. The voltages for each power step are words at 3F90 (HF), 3F9A (144), 3FA4 (430) and 3FAE (1.2 GHz), highest power first. A new settings memory has none, so we write made-up ones.
* Emulators in other tabs exchange 24 kHz IQ over a BroadcastChannel. The listener buffers a fifth of a second.

## Sky Command II+ and repeaters
* Menu 62E (`EX0620500` + 0 off, 1 client, 2 Commander, 3 Transporter), call signs 62A and 62B, tone 62C.
* The firmware sets its modem to `E OFF`, `MY` call, `U SC2`, `K`. Every command is an unconnected packet to `SC2` holding plain PC commands; each answer comes back in a packet of its own. Packets from other call signs are ignored.
* Transporter: HF on the main side; commands, answers and the Commander's voice on the UHF frequency. `MO1;` moves the sub band to the VHF frequency and sends the HF sound there. Voice needs the tone of menu 62C.
* While HF sound goes out on 144 MHz the display shows that frequency on the sub side, but the sub receiver's tuning chip (output latch 0 bit 6, clock P1.1, data P1.2) is not rewritten: it stays on the UHF frequency, so commands are still heard.
* A TM-D710 works as Commander: its exact packets (`PS;`, `AI0;ID;IF;FT;`, `MD3;MD;`, `RT1;RT;`, `RU00010;IF;`, `RC;`, `FT1;IF;FT;`, `FR1;IF;FT;`, `FA00014076000;IF;`, `MO1;`) were played to the firmware on the air. `FR2;`, to memory, is answered `?;`. Tested with emulators only.
* Commander: [SUB] starts it in V1.12 (the manual says [MAIN]). It sends `PS;`, `AI0;ID;IF;FT;` and `NB;PR;AN;AC;NR;BC;NT;`, then one packet per key or dial movement.
* Repeaters: menu 61A. The firmware keys one band when the other opens and its tone flag is set.

## Packet
The modem waits until nobody else is sending a packet, plus a short random time.
* **Speed:** the firmware sends `HB 1200` or `HB 9600` for menu 47, or 62D in Sky Command. It writes no other word to the DSPs.
* **9600 baud** is scrambled two-level FSK (x^17 + x^12 + 1), +-3 kHz. It bypasses the audio filters both ways: our modem gets the FM detector at 24 kHz and moves the carrier directly. Checked against Direwolf 1.6: it reads all 100 of our packets at both speeds; of its own noisy 9600 baud test file it reads 65 and we read 61.
* **Connections** are AX.25 2.0, one at a time, up to 4 frames waiting for an answer (the manual doesn't say how many the real modem allows). Commands, limits and power-on values are the ones in the radio's manual, which is why control frames aren't shown until you say `MCOM ON`.

The firmware sends `HB 1200` to its modem at power-on, and `restart` when you press P.C.T. `TC 0;` connects the PC port straight to the modem, `TC 1;` goes back (the modem sees those characters too, so send a carriage return first next time). DX spots must have the usual 75-column layout, with the `Z` of the time in the last column.
