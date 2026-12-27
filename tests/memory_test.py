"""Message memories by mouse and keyboard in the page: Morse from the paddle, voice on the recorder board, kept over a reload.
   python3 tests/memory_test.py UPDATER.zip OUTDIR [chromium path]"""
import sys,pathlib
from playwright.sync_api import sync_playwright as P
PAGE=(pathlib.Path(__file__).resolve().parent.parent/'dist/ts2000-emulator.html').as_uri(); FW,OUT=sys.argv[1:3]; R=[]
def ok(n,v): R.append(bool(v)); print('PASS' if v else 'FAIL',n,flush=True)
with P() as p:
    b=p.chromium.launch(executable_path=sys.argv[3] if len(sys.argv)>3 else None,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required']); g=b.new_page(viewport={'width':1500,'height':1400}); g.on('pageerror',lambda e:ok('page error '+str(e)[:200],False)); g.goto(PAGE); g.set_input_files('#pick',FW)
    up=lambda:([g.wait_for_timeout(200) for _ in range(150) if not g.evaluate('!!window.EMU&&EMU.st.on')],g.wait_for_timeout(1300)); up(); g.uncheck('#demo')
    def at(k): x,y=g.evaluate("k=>{const b=[...document.querySelectorAll('.key')].find(x=>x.dataset.k===k).getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]}",k); g.mouse.move(x,y)
    def click(k,hold=70,btn='left'): at(k); g.mouse.down(button=btn); g.wait_for_timeout(hold); g.mouse.up(button=btn); g.wait_for_timeout(350)
    pan=lambda c:g.evaluate("c=>[...(EMU.pan[c]||[])]",c); cat=lambda s,t=500:(g.evaluate('s=>EMU.catSend(s)',s),g.wait_for_timeout(t)); shot=lambda n:g.locator('#radio').screenshot(path=OUT+f'/mem_{n}.png')
    cat('FA00007025000;MD3;VX0;'); click(';',btn='right'); ok('right-click 1 in CW: ready for the paddle',pan(0x69)==[5]); shot('cw'); g.keyboard.press(']',delay=60); g.wait_for_timeout(200); g.locator('#dot').click(delay=50); g.wait_for_timeout(300); ok('keyboard and button paddle record',pan(0x69)==[8]); click('K'); ok('CLR ends it',pan(0x69)==[0]); click(';'); ok('1 plays it',pan(0x69)==[9]); g.wait_for_timeout(1500)
    cat('FA00014195000;MD2;'); click(';',btn='right'); ok('in SSB without the board: refused',pan(0x69)==[0]); g.check('#dru'); g.wait_for_timeout(1500); up(); cat('FA00014195000;MD2;'); click(';',btn='right'); ok('with the board: ready',pan(0x69)==[1]); shot('wait'); at(';'); g.mouse.down(); g.wait_for_timeout(1200); ok('recording while held',(pan(0x6b) or [0])[0]>25); shot('rec'); g.mouse.up(); g.wait_for_timeout(500); ok('letting go ends it',pan(0x69)==[0]); click(';'); ok('plays',pan(0x69)==[4]); shot('play'); g.wait_for_timeout(1500); ok('and stops',pan(0x69)==[0])
    click('pwr'); g.wait_for_timeout(3500); g.reload(); g.wait_for_timeout(800); up(); ok('the board is still fitted',g.is_checked('#dru')); g.evaluate("(()=>{window.CAP=[];window.onSound=a=>CAP.push(...a);return 0})()"); cat('FA00014195000;MD2;'); click(';'); s=pan(0x69); g.wait_for_timeout(500); hz=g.evaluate("(()=>{const x=CAP.filter((_,i)=>i%2===0).slice(-3600);let m=0,b=0;for(let h=300;h<3000;h+=10){let c=0,s=0;x.forEach((v,i)=>{c+=v*Math.cos(2*Math.PI*h*i/12000);s+=v*Math.sin(2*Math.PI*h*i/12000)});if(c*c+s*s>m){m=c*c+s*s;b=h}}return b})()"); ok(f'and the message survived a reload: {hz:.0f} Hz',s==[4] and abs(hz-1000)<=10); b.close()
print(sum(R),'of',len(R)); sys.exit(sum(R)!=len(R))
