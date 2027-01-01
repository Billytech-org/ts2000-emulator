"""The RTL-SDR stick code without a stick: a pretend USB device in the page answers the driver and sends a made-up FM signal 50 kHz above the middle of its range.
python3 tests/sdr_test.py UPDATER.zip OUTDIR      needs Chromium"""
import sys,pathlib,wave,array,math
from playwright.sync_api import sync_playwright as P
ROOT=pathlib.Path(__file__).resolve().parent.parent; FW,OUT=sys.argv[1:3]; R=[]
def ok(n,v): R.append(bool(v)); print('PASS' if v else 'FAIL',n)
FAKE='''(()=>{ let reg=0,n=0,t0=0; const S=window.FAKE={ctl:0,bulk:0,open:0,refuse:false,wrote:{}},out=a=>({status:'ok',data:new DataView(Uint8Array.from(a).buffer)});
 const dev={manufacturerName:'Test',productName:'Pretend stick',vendorId:0xbda,productId:0x2838,async open(){ if(S.refuse) throw new DOMException('Access denied.','SecurityError'); S.open++; },async close(){ S.open--; },async selectConfiguration(){},async claimInterface(){},async releaseInterface(){},async clearHalt(){},
  async controlTransferOut(s,d){ S.ctl++; const b=new Uint8Array(d.buffer||d); if((s.index&0xff00)===0x600&&s.value===0x34){ reg=b[0]; if(b.length>1) S.wrote[reg]=b[1]; } return {status:'ok',bytesWritten:b.length}; },
  async controlTransferIn(s,len){ S.ctl++; if((s.index&0xff00)===0x600) return s.value===0x34?out(reg===0?[0x69,0,0xff,0,0xff].slice(0,len):Array(len).fill(0xff)):out(Array(len).fill(0)); return out(Array(len).fill(0)); },
  async transferIn(e,len){ const k=len/2; t0||=performance.now(); n+=k; const due=t0+n/240,w=due-performance.now(); if(w>0) await new Promise(r=>setTimeout(r,w)); S.bulk++; const u=new Uint8Array(len),b=n-k; for(let i=0;i<k;i++){ const t=(b+i)/240000,p=2*Math.PI*50000*t+2.5*Math.sin(2*Math.PI*1000*t); u[2*i]=127.5+60*Math.cos(p)+Math.random(); u[2*i+1]=127.5+60*Math.sin(p)+Math.random(); } return {status:'ok',data:new DataView(u.buffer)}; } };
 Object.defineProperty(navigator,'usb',{configurable:true,value:{async requestDevice(o){ S.filters=o.filters; if(S.none) throw new DOMException('No device selected.','NotFoundError'); return dev; }}}); })();'''
with P() as p:
    b=p.chromium.launch(executable_path='/usr/bin/chromium' if pathlib.Path('/usr/bin/chromium').exists() else None,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required']); g=b.new_page(viewport={'width':1500,'height':1300},accept_downloads=True); err=[]; net=[]
    g.on('pageerror',lambda e:err.append(str(e)[:200])); g.on('request',lambda r:net.append(r.url) if r.url.startswith('http') else None); g.add_init_script(FAKE)
    def till(js,s=15):
        for _ in range(int(s*10)):
            if g.evaluate(js): return True
            g.wait_for_timeout(100)
        return False
    st=lambda:g.evaluate('EMU.SDR.state'); note=lambda:g.inner_text('#note'); main=lambda:int(g.inner_text('#mtr').split('Main ')[1].split(' dBm')[0].replace('nothing','-127').split(',')[0])
    g.goto((ROOT/'dist/ts2000-emulator.html').as_uri()); till("typeof window.EMU!=='undefined'",40)
    g.set_input_files('#pick',FW); ok('radio on',till('EMU.st.on',40)); g.wait_for_timeout(800); g.evaluate("EMU.catSend('SB0;FA00446550000;MD4;SQ0000;')"); g.wait_for_timeout(800)
    g.evaluate('FAKE.none=true'); g.click('#sdr'); ok('no stick chosen: says so',till("document.querySelector('#note').textContent.includes('No stick chosen')")); g.evaluate('FAKE.none=false')
    g.evaluate('FAKE.refuse=true'); g.click('#sdr'); ok('stick busy or no driver: says what to do',till("document.querySelector('#note').textContent.includes('WinUSB')")); g.evaluate('FAKE.refuse=false')
    g.click('#sdr'); ok('stick connects',till('EMU.SDR.state.on')); ok('tuned beside the dial',till('EMU.SDR.state.fc===446500000')); ok('practice stations switched off',not g.is_checked('#demo')); g.wait_for_timeout(1500)
    a=st()['seen']; g.wait_for_timeout(2000); r=(st()['seen']-a)/2; ok(f'{r/1000:.0f} thousand samples a second',200e3<r<280e3); lv=main()
    g.click('#rec'); g.wait_for_timeout(2500)
    with g.expect_download() as d: g.click('#rec')
    d.value.save_as(OUT+'/sdr.wav'); w=wave.open(OUT+'/sdr.wav'); q=array.array('h',w.readframes(w.getnframes()))[0::2]; q=q[len(q)//4:len(q)//4+w.getframerate()]; n=len(q); E=sum(x*x for x in q)/n+1e-9
    amp=lambda f:(sum(x*math.cos(2*math.pi*f*i/n) for i,x in enumerate(q))**2+sum(x*math.sin(2*math.pi*f*i/n) for i,x in enumerate(q))**2)*2/n/n/E; ok(f'its 1000 Hz tone is in the sound: {amp(1000)*100:.0f}% of the power',amp(1000)>.8)
    g.evaluate("EMU.catSend('FA00446580000;')"); g.wait_for_timeout(900); ok('a small step of the dial leaves the stick alone',st()['fc']==446500000); off=main(); ok(f'the meter: {lv} dBm on the signal, {off} dBm 30 kHz away',lv>off+25)
    g.evaluate("EMU.catSend('FA00435000000;')"); ok('a big step takes the stick along',till('EMU.SDR.state.fc===434950000')); g.evaluate("EMU.catSend('FA00014195000;MD2;')"); ok('short wave: says where this stick starts',till("document.querySelector('#note').textContent.includes('starts at 28.8')")); ok('and feeds the radio nothing',st()['fc']==0)
    g.select_option('#sdrh','q'); ok('direct sampling takes it there',till('EMU.SDR.state.fc===14145000')); g.select_option('#sdrh','off'); g.evaluate("EMU.catSend('FA00446550000;MD4;')"); ok('and back',till('EMU.SDR.state.fc===446500000')); ok('the note says it follows again',till("document.querySelector('#note').textContent.includes('again')")); g.wait_for_timeout(1000)
    g.select_option('#sdrg','20'); g.wait_for_timeout(900); ok(f'less stick gain reads higher for the same samples: {main()} dBm',main()>lv+20); g.fill('#sdrp','999'); g.press('#sdrp','Tab'); ok('ppm is kept within 200',g.input_value('#sdrp')=='200'); g.fill('#sdrp','0'); g.press('#sdrp','Tab'); g.wait_for_timeout(600)
    g.screenshot(path=OUT+'/sdr.png'); ok('it is in the list of signals','follows the dial' in g.inner_text('#srcs')); g.click('#srcs button:not(.lk)'); ok('Remove disconnects it',till('!EMU.SDR.state.on')); ok('the USB device is closed',till('FAKE.open===0')); ok('it can be connected again',(g.click('#sdr'),till('EMU.SDR.state.on&&EMU.SDR.state.fc>0'))[1]); g.click('#sdr'); ok('and disconnected',till('!EMU.SDR.state.on&&FAKE.open===0'))
    ok(f'no page errors {err}',not err); ok(f'no network requests {net}',not net); b.close()
print(f'{sum(R)} of {len(R)}'); sys.exit(0 if all(R) else 1)
