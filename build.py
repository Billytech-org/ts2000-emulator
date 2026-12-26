#!/usr/bin/env python3
"""Pack everything into one HTML file that works offline: dist/ts2000-emulator.html   (run `make -C engine wasm` first)"""
import base64,pathlib,hashlib
R=pathlib.Path(__file__).resolve().parent; V=(R/'VERSION').read_text().strip(); r=lambda f:(R/'web'/f).read_text()
h=r('index.html')
h=h.replace('/*WORKER*/',r('worker.js').replace('/*MODEM*/',r('modem.js'))); h=h.replace('/*APP*/',r('app.js').replace('/*SIGNALS*/',r('signals.js')))
for k,f in dict(STYLE='style.css',FIRMWARE='firmware.js',THEMES='themes.js',LCD='lcd.js',RADIO='radio.js',MODEM='modem.js',TABLES='dsp2_tables.txt').items():
    assert '</script' not in r(f).lower(),f; assert h.count(f'/*{k}*/')==1; h=h.replace(f'/*{k}*/',r(f))
h=h.replace('/*WASM*/',base64.b64encode((R/'engine/engine.wasm').read_bytes()).decode()).replace('__VERSION__',V)
(R/'dist').mkdir(exist_ok=True); o=R/'dist/ts2000-emulator.html'; o.write_text(h); print(o.name,len(h)//1024,'KB',hashlib.sha256(h.encode()).hexdigest()[:16])
