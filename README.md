# TS-2000 emulator

Runs the real main-processor firmware of the Kenwood TS-2000 in your web browser, behind a front panel you can click. Every digit and icon on the display comes from the firmware.

**Status: experimental.** Run it now: https://billytech.org/ham/kenwood/ts-2000/emulator/ or download `ts2000-emulator.html` from the [releases](https://github.com/Billytech-org/ts2000-emulator/releases).

**There is nothing from Kenwood in here.** You load the firmware updater you downloaded from Kenwood for your own radio. It is unpacked on your computer and never uploaded; the page isn't allowed to make network connections.

## Use it

1. Open `ts2000-emulator.html` in Chrome or Edge. It is one file and works offline. (Tested in Chromium. Firefox and Safari haven't been tried.)
2. Choose your updater, V1.00 to V1.12 (`TS2K_112.zip`, for example). The .zip, .exe or .cab all work.
3. The radio switches itself on.

| To do this | Do that |
|---|---|
| Press a key | Click it |
| Use the orange function on a key | Right-click it, or press FUNC first |
| Turn a knob | Drag round it, or scroll. Shift = 10 steps |
| Switch the sub receiver on or off | Click the inner SUB knob |
| Switch off | Press the power key. It holds long enough for the firmware to save |
| Control it from other software | "Serial port" in the page (Chrome or Edge, with a virtual COM port pair), or `tools/cat_server.py` |

## What works, and what doesn't

Works: all 55 keys and 11 knobs, both displays, menus, memories, satellite mode, split, scanning, tones, transmit state, the S-meter, PC commands and the built-in Morse keyer (with sound).

Doesn't: there is no receiver audio and no radio signal. The signal processors, the packet modem and the front-panel processor have their own programs, which Kenwood's updater doesn't contain, so small stand-ins answer for them. The band limits are a reconstruction. Nothing has been checked against a real radio yet.

Checked with V1.02, 1.03, 1.05, 1.06, 1.08, 1.09, 1.10 and 1.12. V1.00, 1.04, 1.07 and 1.11 are recognised by Kenwood's published checksums but haven't been tried.

## Build it

    pip install ziglang==0.13.0      # C to WebAssembly compiler
    make -C engine wasm              # browser engine
    python3 build.py                 # -> dist/ts2000-emulator.html

    make -C engine                   # optional: native engine, needs a C compiler
    node tools/import.mjs TS2K_112.zip local/     # -> local/ts2k_112.bin, for the tools and tests
    python3 tests/run_tests.py       # regression tests
    python3 tools/cat_server.py      # the radio without a screen, PC commands on 127.0.0.1:4532
    tools/release_check.py           # run before publishing anything

How it works: [docs/HOW_IT_WORKS.md](docs/HOW_IT_WORKS.md). How the firmware was worked out: https://billytech.org/ham/kenwood/ts-2000/

MIT licence. Not affiliated with, endorsed by or supported by JVCKENWOOD; see [NOTICE](NOTICE).
