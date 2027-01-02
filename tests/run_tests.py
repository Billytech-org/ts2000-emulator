#!/usr/bin/env python3
"""Regression tests. They need your own firmware images: TS2000_ROMS=folder with ts2k_112.bin etc. (tools/import.mjs makes them)."""
import sys,tempfile,pathlib,subprocess; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'tools'))
from radio import Radio,ROOT,ENGINE,ROMS
from concurrent.futures import ThreadPoolExecutor
SUM={'102':'BB7D','103':'4611','104':'BDEF','105':'1D3F','106':'AF27','108':'8119','109':'8BC9','110':'5355','111':'2BF7','112':'EFBA'}   # Kenwood's published revision history
tmp=pathlib.Path(tempfile.mkdtemp()); T=[]
def test(f): T.append(f); return f
def eq(a,b,m=''): assert a==b,f'{m} got {a!r}, want {b!r}'
EE=tmp/'ee.bin'
for v,s in SUM.items():
    if not (ROMS/f'ts2k_{v}.bin').exists(): continue
    def f(v=v,s=s):
        r=Radio(v,power=False); r.run(1.5); eq(r.peek(0xffc196,2).hex().upper(),s,'checksum'); r.cmd('run 0.5','press-power'); r.run(1.5)
        eq(r.cat('ID;FA;FB;FC;MD;',0.4),'ID019;FA00014000000;FB00014000000;FC00144000000;MD2;'); eq(r.panel[0x3f].hex()[:8],'00d59f80','panel main'); eq(r.panel[0x8f].hex()[:8],'08954400','panel sub'); r.close()
    f.__name__=f'V{v[0]}.{v[1:]}: firmware computes its published checksum {s}, boots to 14.000 USB / 144.000 FM'; T.append(f)
@test
def cat_set_and_read():
    r=Radio(eeprom=EE)
    for c,q,a in (('FA00007100000;','FA;','FA00007100000;'),('MD1;','MD;','MD1;'),('FA00435000000;','FA;','FA00435000000;'),('MD4;','MD;','MD4;'),('PC050;','PC;','PC050;'),('NR1;','NR;','NR1;'),('RT1;RU00100;','IF;',None)):
        r.cat(c,.3); x=r.cat(q); 
        if a: eq(x,a,c)
    r.close()
@test
def dial_is_10_hz_per_step():
    r=Radio(eeprom=EE); r.dial(1); r.dial(100); r.dial(-1); eq(r.cat('FA;'),'FA00014001000;'); r.dial(13); eq(r.cat('FA;'),'FA00014001130;','13 steps'); r.close()
@test
def keys_change_the_radio():
    r=Radio(eeprom=EE); r.key('T'); eq(r.cat('FA;'),'FA00018068000;','BAND+'); r.key('U'); r.key('M'); eq(r.cat('MD;'),'MD1;','LSB/USB'); r.key('^'); eq(r.cat('FT;'),'FT1;','SPLIT'); r.key('^'); r.key('6'); eq(r.panel[0x51][0]&4,4,'SEND'); r.key('6'); eq(r.panel[0x51][0]&4,0,'SEND off'); r.close()
@test
def memory_channel_survives_power_cycle():
    r=Radio(eeprom=EE); r.cat('MW0005000071234501000808000000000000000000HELLO;',.6); r.cat('FA00021195000;PC050;'); e=tmp/'m.bin'; r.power_off(); r.cmd('save '+str(e)); r.close(); r=Radio(eeprom=e); r.cat('ID;'); eq(r.cat('FA;PC;',.4),'FA00021195000;PC050;'); eq(r.cat('MR0005;'),'MR0005000071234501000808000000000000000000HELLO;'); r.cat('MC005;FR2;',.6); eq(r.panel[0x3f].hex()[:8],f'{7123450:08x}'); assert b'HELLO' in r.panel[0x62]; r.close()
@test
def main_s_meter_follows_dsp2_word_9f():
    r=Radio(eeprom=tmp/'c.bin'); o=[]
    for v in (0,0x120,0x240,0x3ff): r.cmd(f'dspw 2 9f {v<<6:x}'); r.run(.8); o.append(int(r.cat('SM0;')[3:7]))
    assert o[0]==0 and o==sorted(o) and o[-1]>=15,o; r.close()
@test
def satellite_mode_and_menu():
    r=Radio(eeprom=EE); r.key('\\',t=.6); eq((int.from_bytes(r.panel[0x3f][:4]),int.from_bytes(r.panel[0x8f][:4])),(435900000,145900000)); r.key('\\',t=.6); r.key('b',t=.5); assert r.panel[0x30][0]&4; r.raw(0x6a,1,13); eq(r.panel[0x3e][1],1); r.close()
@test
def front_panel_menu():
    r=Radio(eeprom=EE); r.key('Q'); eq(r.panel[0xc0].hex()+r.panel[0xc1].hex(),'000003','menu 00 = 3'); r.raw(0x6a,12,13); r.raw(0x6a,1,13); eq(r.panel[0xc0][0],13,'menu number 13 (0D) survives'); r.key('T'); eq(r.cat('EX0130000;'),'EX01300006;'); r.key('Q'); r.close()
@test
def func_layer_and_direct_entry():
    r=Radio(eeprom=EE); r.raw(ord('7'),0x22,13); eq(r.cat('AN;'),'AN2;','FUNC+AT'); r.raw(ord('H'),0x22,13); eq(r.panel[0x67][0],7,'FUNC+MIC = carrier'); r.raw(ord('H'),0x22,13)
    for k in 'F;>;D@A;F': r.key(k,t=.1)
    r.run(.3); f=int(r.cat('FA;')[2:-1]); r.close(); r=Radio(eeprom=EE)
    for k in 'F;>=F': r.key(k,t=.1)
    r.run(.3); eq(r.cat('FA;'),'FA00143000000;'); r.close()
@test
def panel_pots():
    r=Radio(eeprom=EE)
    for c,q,w in ((0x6d,'AG0;','AG0064;'),(0x6e,'SQ0;','SQ0064;'),(0x6f,'AG1;','AG1064;'),(0x70,'SQ1;','SQ1064;')): r.raw(c,64,13); eq(r.cat(q),w)
    r.close()
@test
def scan_moves_and_stops():
    r=Radio(eeprom=EE); r.key('X'); r.run(1); a=r.cat('FA;'); assert a!='FA00014000000;'; r.key('X'); b=r.cat('FA;'); r.run(.5); eq(r.cat('FA;'),b); r.close()
@test
def menu_setting_by_cat():
    r=Radio(eeprom=EE)
    for v in '102': r.cat(f'EX0000000{v};',.4); eq(r.cat('EX0000000;'),f'EX0000000{v};')
    r.close()
@test
def power_off_and_on_by_cat():
    r=Radio(eeprom=EE); eq(r.cat('PS;'),'PS1;'); r.cat('PS0;',2); eq(r.cat('FA;',.5),''); eq(r.cat('PS;'),'PS0;'); r.cat('PS1;',2); eq(r.cat('PS;'),'PS1;'); eq(r.cat('FA;'),'FA00014000000;'); r.close()
@test
def ky_sends_real_morse():
    from morse_decode import decode
    x='run 2\npress-power\nrun 1.5\ntx 2 MD3;VX1;KS020;\nrun 0.5\ntrace io 1\ntx 2 KY CQ TEST                 ;\nrun 5.5\n'
    e=subprocess.run([ENGINE,ROMS/'ts2k_112.bin','-e',EE],input=x,capture_output=True,text=True).stderr
    ev=[(float(l[1:l.index(']')]),'02->01' in l) for l in e.splitlines() if 'LATCH4 02->01' in l or 'LATCH4 01->02' in l]
    while not ev[0][1]: ev.pop(0)
    eq(decode(ev)[0],'CQ TEST')
def one(f):
    try: f(); return True,f.__name__
    except Exception as e: return False,f'{f.__name__}: {type(e).__name__} {e}'
r=Radio(); r.cmd(f'save {EE}'); r.close(); b=bytearray(EE.read_bytes())
for i in range(5):   # made-up S-meter calibration
    for a,v in ((0x3f30,0x120),(0x3f32,0x320),(0x3f34,0x60)): b[a+6*i:a+6*i+2]=v.to_bytes(2)
(tmp/'c.bin').write_bytes(b)
with ThreadPoolExecutor(8) as p: R=list(p.map(one,T))
for ok,n in R: print('PASS' if ok else 'FAIL',n)
print(sum(o for o,_ in R),'of',len(R),'passed'); sys.exit(not all(o for o,_ in R))
