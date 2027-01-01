# TS-2000 emulator

Runs the real main-processor firmware of the Kenwood TS-2000 in your web browser, behind a front panel you can click. Every digit and icon on the display comes from the firmware.

**Status: experimental.** Run it now: https://billytech.org/ham/kenwood/ts-2000/emulator/ or download `ts2000-emulator.html` from the [releases](https://github.com/Billytech-org/ts2000-emulator/releases).

**There is nothing from Kenwood in here.** You load the firmware updater you downloaded from Kenwood for your own radio. It is unpacked on your computer and never uploaded; the page isn't allowed to make network connections.

## Use it

1. Open `ts2000-emulator.html` in Chrome, Edge, Firefox or Safari. It is one file and works offline. (Tested in Chromium, Firefox and WebKit, the engine inside Safari. A real Safari on a Mac or iPhone hasn't been tried by us.)
2. Choose your updater, V1.00 to V1.12 (`TS2K_112.zip`, for example). The .zip, .exe or .cab all work.
3. The radio switches itself on.

| To do this | Do that |
|---|---|
| Press a key | Click it |
| Use the orange function on a key | Right-click it, or press FUNC first |
| Turn a knob | Drag round it, or scroll. Shift = 10 steps |
| Switch the sub receiver on or off | Click the inner SUB knob |
| Switch off | Press the power key. It holds long enough for the firmware to save |
| Send Morse by hand | `[` dot, `]` dash, `\` straight key, or the buttons under Sound |
| Record a message | Right-click 1, 2 or 3. In CW use the paddle and CLR to finish. For voice, tick "Voice recorder fitted", then hold the key and speak |
| Have the display read aloud | Tick "Voice unit fitted" and turn the sound on. PF repeats it, PF again stops it |
| Hold a key while switching on | Click it while the radio is off (click again to let go), then press power |
| Control it from other software | "Serial port" in the page (Chrome or Edge, with a virtual COM port pair), or `tools/cat_server.py` |

## Keys held at power-on

| Key | What the firmware does |
|---|---|
| A/B | Partial reset. Asks first: A/B again = yes, any other key = no |
| A=B | Full reset, asks the same way. Memories and settings are lost |
| LSB/USB | Editor for the frequencies where the mode changes by itself. CLR leaves it |
| N.R. and MIC together | Shows the firmware checksum |
| FUNC | Demonstration on or off. It pauses for 10 seconds when you touch something. The whale is our own drawing |

"1.2 GHz unit fitted" in the page turns the radio into one with the 1.2 GHz option, like a TS-2000X: 1240 to 1300 MHz, 10 W.

## Looks and Windows

The radio is drawn like the real one. Beside the status line you can choose another look: FrankenVerter, Night red, Olive, Sand, Arctic white or Rescue orange. **Colours** lets you set your own: body, front, keys, legends, metal trim, knob marks, model name, satellite keys, display light and ink, and the page. Your choice is kept in this browser and changes only the colours, so the running radio isn't disturbed. "Like the radio" sets nothing, so it looks exactly as before.

On Windows you can install it as a program: `ts2000-emulator-setup-VERSION.exe` from the releases installs it for your user account (no administrator rights) and opens it in a Microsoft Edge app window. It is the same page and makes no network connections. Uninstall it under Settings > Apps.

## Radio in, sound and data out

Press **Turn on sound**, then pick a station under **Tune to**. A practice band of 13 made-up stations is on the air: Morse, voice-like SSB, AM, FM with and without tones, packet and a DX cluster. You can add your own, all at the same time:

* up to four **IQ recordings** (two-channel WAV, 24 kHz to several MHz wide) or **live IQ** from a sound card, or **an RTL-SDR stick** (see below). Each covers its own piece of spectrum, so the main and sub receivers can listen to different ones;
* up to three **sound files**, or a **live sound input**, sent as FM, SSB or AM stations.

### An RTL-SDR stick

Press **Connect an RTL-SDR stick**, pick it in the browser's list, and the radio hears what the stick's antenna hears. The stick follows the dial of the main or the sub receiver, 240 kHz wide. It only receives: nothing you do here transmits.

* Chrome or Edge on a computer. Firefox and Safari have no WebUSB.
* RTL2832U sticks with an R820T, R860 or R828D tuner. Most start at about 29 MHz. An RTL-SDR Blog V4 should do short wave by itself, and a V3 with **Direct sampling, Q**; neither has been tried.
* On Windows the stick needs the WinUSB driver, as for other SDR programs (Zadig installs it). On Linux the television driver may hold the stick: `sudo modprobe -r dvb_usb_rtl28xxu`.
* **ppm** corrects a stick that is off frequency. Cheap ones can be 60 ppm out, which is 27 kHz on 70 cm.
* The S-meter isn't calibrated. It is set so that the stick's own noise sits near the bottom.
* The practice stations switch off when you connect, so you don't mistake them for real ones.

Sound goes to any output you choose, with main on the left and sub on the right if you set menu 16 that way, and can be recorded. Data goes out of the radio's own PC port: radio commands, or decoded packets as text or KISS ("Talk to the packet modem").

## Transmit

Hold **Hold to talk** or the space bar, or press SEND. The voice is a test tone, made-up speech, a sound file or your microphone. The firmware decides the rest: mode, frequency, split, repeater shift, power, tones, DCS, narrow or wide, transmit filter and speech processor.

* **Share the air:** open the emulator in two tabs and the radios hear each other, on any frequency and in any mode. This works on the web page, not with saved copies of the file. Both tabs keep their settings in the same place, so the last one you switch off wins.
* **Record what it sends** saves an IQ recording that you can load back into the emulator or into SDR software.
* **Packet:** talk to the modem, set `MYCALL`, then `CONV` and type. `UNPROTO APRS VIA WIDE1-1`, `BTEXT` and `BEACON EVERY 6` (a minute) work too, and so does KISS.
* **Connections:** `C N0CALL` connects to a station, also through repeaters (`C N0CALL VIA N0DIG`). Type, press Ctrl-C to get back to commands, and `D` to hang up. `PACLEN`, `FRACK`, `RETRY` and the other commands in the radio's manual are there.
* **9600 baud:** menu 47, or `HB 9600`. The 9.6k, STA and CON lights on the panel work.

## Sky Command and repeaters

Kenwood's Sky Command II+ works: one TS-2000 (the Commander) runs another one (the Transporter) by radio. Open two tabs and send these from the **PC commands** box:

| | Both tabs | Then, Transporter | Then, Commander |
|---|---|---|---|
| Call signs | `EX0620100N0AAA;` `EX0620200N0AAA-1;` | | |
| Frequencies | `SB1;FC00446500000;` `FA00145500000;MD4;` | | |
| Menu 62E | | `EX06205003;` | `EX06205002;`, then press [SUB] |

After a few seconds the Commander shows the other radio's frequency. Its dial and mode keys work the other radio, and its voice goes out there. `EX06205000;` leaves the mode. The firmware refuses new call signs until you do. The K-type (US) repeaters are in menu 61A: `EX06101001;` locked band, `EX06101002;` cross band. Close the squelch on both receivers first.

Nothing reaches a real antenna: it is all numbers inside your browser.

## What works, and what doesn't

Works: every key and knob, both displays, menus, memories, both receivers at once, all modes, filters, AGC, RF gain, noise reduction, notch, equalisers, squelch, CTCSS and DCS, S-meters, transmitting in every mode, satellite mode, Sky Command II+, repeaters, scanning, packet at 1200 and 9600 baud with and without connections, packet cluster tune, PC commands, the Morse keyer with paddle and message memories, the voice recorder, the voice unit that reads the display aloud, and VOX.

The signal processing is our own program obeying Kenwood's firmware, because Kenwood's updater doesn't contain theirs. So it shows how the radio behaves, not how well it hears. The band limits are a reconstruction, and nothing has been checked against a real radio yet.

Checked with V1.02, 1.03, 1.05, 1.06, 1.08, 1.09, 1.10 and 1.12. V1.00, 1.04, 1.07 and 1.11 are recognised by Kenwood's published checksums but haven't been tried.

## Build it

    pip install ziglang==0.13.0      # C to WebAssembly compiler
    make -C engine wasm              # browser engine
    python3 build.py                 # -> dist/ts2000-emulator.html

    make -C engine                   # optional: native engine, needs a C compiler
    node tools/import.mjs TS2K_112.zip local/     # -> local/ts2k_112.bin, for the tools and tests
    python3 tests/run_tests.py       # regression tests
    make -C engine dsp_test && engine/dsp_test      # signal processor, measured
    node tests/modem.mjs             # packet modem
    node tests/lcd.mjs               # menu texts on the display
    TS2000_ROM=local/ts2k_112.bin node tests/sky.mjs     # Sky Command, repeaters, sub-receiver tones, 430 MHz modes, connected packet, menus you can hear
    python3 tests/signal_test.py TS2K_112.zip OUTDIR     # signals through the whole radio, in a browser
    python3 tests/air_test.py TS2K_112.zip OUTDIR        # two radios talking to each other
    python3 tests/ui_test.py TS2K_112.zip OUTDIR      # the page, clicked through in a browser
    python3 tests/browsers_test.py TS2K_112.zip OUTDIR firefox    # or webkit
    python3 tests/memory_test.py TS2K_112.zip OUTDIR    # Morse and voice messages
    python3 tests/power_test.py TS2K_112.zip OUTDIR     # keys held at power-on
    python3 tests/theme_test.py OUTDIR [TS2K_112.zip] # themes and own colours
    sh windows/build.sh && sh windows/test_wine.sh    # Windows installer (needs makensis, Wine for the test)
    python3 tools/cat_server.py      # the radio without a screen, PC commands on 127.0.0.1:4532
    tools/release_check.py           # run before publishing anything

How it works: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md). How the firmware was worked out: https://billytech.org/ham/kenwood/ts-2000/

MIT licence. Not affiliated with, endorsed by or supported by JVCKENWOOD; see [NOTICE](NOTICE).
