#!/usr/bin/env python3
"""Drive ts2kemu from Python: CAT, keys, encoders, and the state of every H8S->panel message."""
import subprocess, re, pathlib, itertools
import os
ROOT=pathlib.Path(__file__).resolve().parent.parent; ENGINE=ROOT/'engine/ts2kemu'
ROMS=pathlib.Path(os.environ.get('TS2000_ROMS',ROOT/'local'))   # your own images: ts2k_112.bin ... never part of this repository
os.environ.setdefault('TS2K_DSP2',str(ROOT/'web/dsp2_tables.txt'))
LINE=re.compile(r'^\[([\d.]+)\] SCI(\d)>((?: [0-9a-f]{2})+)')
class Radio:
    def __init__(s,ver='112',eeprom=None,power=True,rom=None,settle=1.5):
        a=[str(ENGINE),str(rom or ROMS/f'ts2k_{ver}.bin')]+(['-e',str(eeprom)] if eeprom else [])
        s.p=subprocess.Popen(a,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,bufsize=1,start_new_session=True)   # own session: Ctrl-C must not kill the radio before it has saved
        s.panel={}; s.log=[]; s.cat_out=''; s.other=[]; s.n=itertools.count(); s.cmd('trace sci 7')
        if power: s.cmd('run 2'); s.cmd('press-power'); s.cmd(f'run {settle}')
    def cmd(s,*lines):
        t=f'@@{next(s.n)}'; s.p.stdin.write('\n'.join(lines)+f'\necho {t}\n'); s.p.stdin.flush(); out=[]
        for l in s.p.stdout:
            l=l.rstrip('\n')
            if l==t: return out
            m=LINE.match(l)
            if not m: out.append(l); s.other.append(l); continue
            b=bytes.fromhex(m[3].replace(' ','')); c=int(m[2])
            if c==0: s.panel[b[0]]=b[1:-1]; s.log.append((float(m[1]),b[:-1]))
            elif c==2: s.cat_out+=b.decode('latin1')
        raise RuntimeError('emulator ended: '+'\n'.join(out[-5:]))
    def run(s,t): return s.cmd(f'run {t}')
    def cat(s,c,t=0.25): s.cat_out=''; s.cmd(f'tx 2 {c}',f'run {t}'); return s.cat_out
    def raw(s,*b,t=0.2): s.cmd('txh 0 '+' '.join(f'{x:02x}' for x in b),f'run {t}')
    def key(s,code,hold=False,t=0.25):
        code=ord(code) if isinstance(code,str) else code; s.raw(code,0x20,0x0d,t=0.05)
        if hold: s.raw(code,0x22,0x0d,t=0.6)
        s.raw(code,0x21,0x0d,t=t)
    def dial(s,n,t=0.25):
        if 13 in ((n&0xffff)>>8,n&255): s.dial(n-1,0.05); n=1      # 0D ends a message, so it can never be sent as a value
        n&=0xffff; s.raw(0x68,n>>8,n&255,0x0d,t=t)
    def power_off(s): s.cmd('pin 1 4 0','run 1','pin 1 4 1','run 1')   # a proper power-off: this is when the firmware saves VFO and settings
    def peek(s,a,n): return bytes.fromhex(s.cmd(f'peek {a:x} {n:x}')[-1].split(':')[1].replace(' ',''))
    def diff(s,f):
        a=dict(s.panel); i=len(s.log); f(); return {k:(a.get(k),v) for k,v in s.panel.items() if a.get(k)!=v}, s.log[i:]
    def close(s): s.p.stdin.close(); s.p.wait()
def show(d): return '  '.join(f'{k:02x}:{(o or b"").hex()}>{n.hex()}' for k,(o,n) in sorted(d.items()))
