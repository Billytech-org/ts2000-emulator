"""Click-through test of the page in Chromium.   python3 tests/ui_test.py UPDATER.zip OUTDIR [chromium path]"""
import sys,pathlib
from playwright.sync_api import sync_playwright as P
PAGE=(pathlib.Path(__file__).resolve().parent.parent/'dist/ts2000-emulator.html').as_uri(); FW=sys.argv[1]
S=sys.argv[2]+'/'
with P() as p:
    b=p.chromium.launch(executable_path=sys.argv[3] if len(sys.argv)>3 else None,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required']); g=b.new_page(viewport={'width':1600,'height':1050}); g.on('console',lambda m:print('C',m.text[:300])); g.on('pageerror',lambda e:print('E',str(e)[:400]))
    g.goto(PAGE); g.wait_for_timeout(700); g.screenshot(path=S+'u0.png')
    g.set_input_files('#pick',FW); [g.wait_for_timeout(300) for _ in range(120) if not g.evaluate('EMU.st.on')]; g.wait_for_timeout(1200)
    key=lambda k,btn='left':g.evaluate("([k,r])=>{const e=[...document.querySelectorAll('.key')].find(x=>x.dataset.k===k),b=e.getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]}",[k,0])
    def click(k,btn='left',hold=60): x,y=key(k); g.mouse.move(x,y); g.mouse.down(button=btn); g.wait_for_timeout(hold); g.mouse.up(button=btn); g.wait_for_timeout(260)
    pan=lambda c:g.evaluate("c=>[...(EMU.pan[c]||[])]",c)
    shot=lambda n:g.locator('#radio').screenshot(path=S+n)
    R=[]
    def ok(n,v): R.append(v); print('PASS' if v else 'FAIL',n)
    for k in 'F;>=F': click(k)
    ok('direct entry 143.000 by clicks',pan(0x3f)==[0x08,0x86,0x01,0xc0]); print(pan(0x3f))
    g.evaluate("EMU.catSend('FA00014195000;');$('#sig').value=640;sig()"); g.wait_for_timeout(500); click('8'); click('A'); click('7'); g.wait_for_timeout(500); shot('p1.png'); ok('NR, NB, AT lit',pan(0x33)[0]&1 and pan(0x38)[0]&0x48==0x48)
    click('7','right'); ok('right-click AT = antenna 2',pan(0x38)[0]&2==2); click('func'); click('7'); ok('FUNC then AT = antenna 1',pan(0x38)[0]&1==1)
    click('Q'); g.wait_for_timeout(200); x,y=g.evaluate("(()=>{const b=document.querySelector('[data-n=multi]').getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]})()"); g.mouse.move(x,y)
    for _ in range(13): g.mouse.wheel(0,-100); g.wait_for_timeout(40)
    g.wait_for_timeout(500); ok('menu 13 with the MULTI knob',pan(0xc0)==[13,0]); shot('p2.png'); click('Q')
    click('\\'); g.wait_for_timeout(500); shot('p3.png'); ok('satellite mode',pan(0x35)==[3]); click('\\')
    click('6'); g.wait_for_timeout(400); shot('p4.png'); ok('SEND transmits',pan(0x51)[0]&4==4); click('6')
    x,y=g.evaluate("(()=>{const b=document.querySelector('[data-n=main]').getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]})()"); f0=g.evaluate("EMU.pan[0x3f].reduce((a,v)=>a*256+v,0)"); g.mouse.move(x+90,y); g.mouse.down(); g.mouse.move(x,y+90,steps=20); g.mouse.up(); g.wait_for_timeout(500); f1=g.evaluate("EMU.pan[0x3f].reduce((a,v)=>a*256+v,0)"); ok(f'dial drag a quarter turn: {f1-f0} Hz',f1-f0 in (240,250))
    g.evaluate("EMU.catSend('MW0005001455000004000808000000000000000000N0TEST;')"); g.wait_for_timeout(700); click('_'); g.wait_for_timeout(600); shot('p5.png'); ok('memory 5 recalled',pan(0x3e)==[0,5]); click('_')
    g.evaluate("(()=>{window.N=0;const k=keying;keying=(e,u)=>{N+=e.length;k(e,u)};EMU.catSend('FA00007025000;MD3;VX1;KS020;')})()"); g.wait_for_timeout(500); g.click('#cw button'); g.wait_for_timeout(5500); n=g.evaluate('N'); ok(f'CQ TEST keys the transmitter: {n} edges',n==28); g.evaluate("EMU.catSend('VX0;')"); g.wait_for_timeout(300)
    click('pwr',hold=120); g.wait_for_timeout(3200); ok('power off',not g.evaluate('EMU.st.on')); shot('p6.png'); g.wait_for_timeout(900)
    g.reload(); g.wait_for_timeout(600); [g.wait_for_timeout(300) for _ in range(80) if not g.evaluate('EMU.st.on')]; g.wait_for_timeout(1200); click('_'); g.wait_for_timeout(600); ok('firmware and memory 5 survive a page reload',pan(0x3e)==[0,5]); print(g.inner_text('#bar').replace('\n',' | '),sum(map(bool,R)),'of',len(R)); b.close(); sys.exit(not all(R))
