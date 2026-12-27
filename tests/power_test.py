"""Keys held at power-on, by clicks in the page: resets (confirm and cancel), auto-mode editor, checksum, demonstration.
   python3 tests/power_test.py UPDATER.zip OUTDIR [chromium path]"""
import sys,pathlib
from playwright.sync_api import sync_playwright as P
PAGE=(pathlib.Path(__file__).resolve().parent.parent/'dist/ts2000-emulator.html').as_uri(); FW,OUT=sys.argv[1:3]; R=[]
def ok(n,v): R.append(bool(v)); print('PASS' if v else 'FAIL',n,flush=True)
with P() as p:
    b=p.chromium.launch(executable_path=sys.argv[3] if len(sys.argv)>3 else None,args=['--no-sandbox']); g=b.new_page(viewport={'width':1500,'height':900}); g.on('pageerror',lambda e:ok('page error '+str(e)[:200],False)); g.goto(PAGE); g.set_input_files('#pick',FW)
    up=lambda:([g.wait_for_timeout(200) for _ in range(150) if not g.evaluate('!!window.EMU&&EMU.st.on')],g.wait_for_timeout(1300)); up(); g.uncheck('#demo')
    def click(k,hold=70): x,y=g.evaluate("k=>{const b=[...document.querySelectorAll('.key')].find(x=>x.dataset.k===k).getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]}",k); g.mouse.move(x,y); g.mouse.down(); g.wait_for_timeout(hold); g.mouse.up(); g.wait_for_timeout(350)
    pan=lambda c:g.evaluate("c=>[...(EMU.pan[c]||[])]",c); hz=lambda:int.from_bytes(bytes(pan(0x3f)),'big')
    def cat(s,t=500): g.evaluate("s=>{document.querySelector('#log').textContent='';EMU.catSend(s)}",s); g.wait_for_timeout(t); return [l[2:] for l in g.inner_text('#log').split('\n') if l[:1]=='<']
    def off(): click('pwr'); [g.wait_for_timeout(200) for _ in range(40) if g.evaluate('EMU.st.on')]; g.wait_for_timeout(1200)
    def on(*keys): off(); [click(k) for k in keys]; click('pwr'); up()
    text=lambda k:''.join('#' if g.evaluate("([k,c,j])=>document.querySelector(`#L_${k}${c}_${j}`).classList.contains('on')",[k,c,j]) else '.' for c in range(65) for j in range(7))
    def setup(): cat('FA00007123000;MD1;'); cat('MW0005001455000004000808000000000000000000N0TEST;'); cat('EX01200007;'); g.wait_for_timeout(300)
    state=lambda:(hz(),'014550000' in ''.join(cat('MR0005;')),cat('EX0120000;'))
    ok('a new radio does not start in the demonstration',not pan(0x70)[0]&4); setup(); s0=state(); print('  ',s0); ok('test settings are in',s0==(7123000,True,['EX01200007;']))
    on(']'); ok('A/B: the radio asks first',pan(0x64)==[4]); g.locator('#radio').screenshot(path=OUT+'/pw_partial.png'); click('K'); g.wait_for_timeout(500); ok('any other key cancels, nothing lost',pan(0x64)==[0] and state()==s0)
    on(']'); click(']'); g.wait_for_timeout(2500); s=state(); print('  ',s); ok('partial reset: VFO back to 14.000, memory and menu kept',s==(14000000,True,['EX01200007;']))
    on('`'); ok('A=B: the radio asks first',pan(0x64)==[3]); click('K'); ok('cancelled, memory kept',pan(0x64)==[0] and state()[1]); on('`'); click('`'); g.wait_for_timeout(3000); s=state(); print('  ',s); ok('full reset: VFO, memory and menu cleared',s[0]==14000000 and not s[1] and s[2]!=['EX01200007;'])
    on('8','H'); ok('N.R. + MIC: checksum '+repr(bytes(pan(0x3d)).decode().strip()),pan(0x64)==[1] and bytes(pan(0x3d)).decode().strip()==g.evaluate("fw.sum.toString(16).toUpperCase().padStart(4,'0')")); g.locator('#radio').screenshot(path=OUT+'/pw_sum.png')
    on('8'); ok('N.R. alone: a normal start',pan(0x64) in ([],[0]))
    on('M'); f=hz(); ok(f'LSB/USB: auto-mode editor, first point {f/1e6:.3f} MHz',pan(0x64)==[2]); g.locator('#radio').screenshot(path=OUT+'/pw_auto.png'); click('K'); g.wait_for_timeout(3000); ok('CLR leaves it (the radio restarts)',pan(0x64)==[0])
    on('func'); ok('FUNC: demonstration on',pan(0x70)[0]&4 and g.evaluate('EMU.st.demo')); a=text('x')+text('y'); [g.wait_for_timeout(60) for _ in range(120) if not 1250<g.evaluate('performance.now()%5200')<1500]; g.locator('#radio').screenshot(path=OUT+'/pw_demo.png'); g.wait_for_timeout(700); ok('and it moves',a!=text('x')+text('y')); click('A'); g.wait_for_timeout(200); ok('a key press pauses it',not g.evaluate('EMU.st.demo'))
    on(); ok('a plain restart does not end it',pan(0x70)[0]&4); on('func'); ok('FUNC again: demonstration off',not pan(0x70)[0]&4 and not g.evaluate('EMU.st.demo'))
    g.evaluate("(async()=>{const e=await getEE(false);e[0xb5]|=0x80;await DB.put('ee',e);await DB.del('demofix')})()"); g.wait_for_timeout(900); g.reload(); g.wait_for_timeout(800); up(); ok('settings from an older version: demonstration bit cleared once',not pan(0x70)[0]&4)
    off(); click(']'); h=g.evaluate("document.querySelectorAll('.key.hold').length"); click(']'); ok('clicking twice lets the key go',h==1 and g.evaluate("document.querySelectorAll('.key.hold').length")==0); b.close()
print(sum(R),'of',len(R)); sys.exit(sum(R)!=len(R))
