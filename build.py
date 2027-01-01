#!/usr/bin/env python3
"""Pack everything into one HTML file that works offline: dist/ts2000-emulator.html   (run `make -C engine wasm` first)"""
import base64,pathlib,hashlib
R=pathlib.Path(__file__).resolve().parent; V=(R/'VERSION').read_text().strip(); r=lambda f:(R/'web'/f).read_text()
h=r('index.html')
import re
def rtl():   # the vendored stick driver (Apache-2.0) as one scope: the files joined, without import, export and source-map lines
    o=[]
    for f in 'errors rtldevice rtlcom r8xx r820t r828d rtl2832u'.split():
        s=r(f'vendor/webrtlsdr/{f}.js'); s=re.sub(r'(?ms)^import .*?;\n','',s); s=re.sub(r'(?m)^//# sourceMappingURL.*$','',s); o.append(re.sub(r'(?m)^export (?=class|const|var|function)','',s))
    j='\n'.join(o); assert not re.search(r'(?m)^(import|export) ',j); return '/* webrtlsdr 3.0.7, (c) Jacobo Tarrio Barreiro and Google Inc., Apache License 2.0: http://www.apache.org/licenses/LICENSE-2.0 */\nconst RTL=(()=>{'+j+'\nreturn { RTL2832U_Provider }; })();\n'
h=h.replace('/*WORKER*/',r('worker.js').replace('/*MODEM*/',r('modem.js'))); h=h.replace('/*APP*/',r('app.js').replace('/*SIGNALS*/',r('signals.js')+rtl()+r('sdr.js')))
for k,f in dict(STYLE='style.css',FIRMWARE='firmware.js',THEMES='themes.js',LCD='lcd.js',RADIO='radio.js',MODEM='modem.js',TABLES='dsp2_tables.txt').items():
    assert '</script' not in r(f).lower(),f; assert h.count(f'/*{k}*/')==1; h=h.replace(f'/*{k}*/',r(f))
h=h.replace('/*WASM*/',base64.b64encode((R/'engine/engine.wasm').read_bytes()).decode()).replace('__VERSION__',V)
(R/'dist').mkdir(exist_ok=True); o=R/'dist/ts2000-emulator.html'; o.write_text(h); print(o.name,len(h)//1024,'KB',hashlib.sha256(h.encode()).hexdigest()[:16])
