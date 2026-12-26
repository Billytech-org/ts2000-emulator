"""Two emulators in one browser, on the air together: voice, Morse, packet, tone and DCS squelch, power, split, recording.
   python3 tests/air_test.py UPDATER.zip OUTDIR [chromium path]"""
import sys,pathlib,base64,threading,http.server,functools
import numpy as np
from playwright.sync_api import sync_playwright as P
D=pathlib.Path(__file__).resolve().parent.parent/'dist'; FW,OUT=sys.argv[1:3]; R=[]
def ok(n,v): R.append(bool(v)); print('PASS' if v else 'FAIL',n,flush=True)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(H,directory=str(D))); threading.Thread(target=srv.serve_forever,daemon=True).start()
with P() as p:
    b=p.chromium.launch(executable_path=sys.argv[3] if len(sys.argv)>3 else None,args=['--no-sandbox','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows','--disable-background-timer-throttling'])
    class Rig:
        def __init__(s,n):
            s.g=b.new_context(viewport={'width':1500,'height':1300}) if n is None else n.new_page(); s.n=s
        def boot(s,name):
            g=s.g; g.on('pageerror',lambda e:print('E',name,str(e)[:300])); g.on('console',lambda m:print('C',name,m.text[:200]) if m.type=='error' else None); g.goto(f'http://127.0.0.1:{srv.server_port}/ts2000-emulator.html')
            if g.evaluate("!fw"): g.wait_for_timeout(600)
            if g.evaluate("!fw"): g.set_input_files('#pick',FW)
            [g.wait_for_timeout(300) for _ in range(200) if not g.evaluate('EMU.st.on')]; g.wait_for_timeout(1000); g.evaluate("(()=>{window.CAP=null;window.onSound=a=>{if(CAP)CAP.push(a.slice())};window.K=[];const co=catOut;catOut=x=>{K.push(...x);co(x)};return 0})()"); s.cat('SB0;')
        def cat(s,c,t=600): s.g.evaluate("s=>EMU.catSend(s)",c); s.g.wait_for_timeout(t)
        def pan(s,c): return s.g.evaluate("c=>[...(EMU.pan[c]||[])]",c)
        def key(s,c,*v): s.g.evaluate("([c,v])=>EMU.send(c,...v)",[c,list(v)])
        def start(s): s.g.evaluate("(()=>{CAP=[];return 0})()")
        def stop(s): return np.frombuffer(base64.b64decode(s.g.evaluate("(()=>{let n=0;for(const c of CAP)n+=c.length;const r=new Float32Array(n);let o=0;for(const c of CAP){r.set(c,o);o+=c.length}CAP=null;let t='';const b=new Uint8Array(r.buffer);for(let i=0;i<b.length;i+=8192)t+=String.fromCharCode(...b.subarray(i,i+8192));return btoa(t)})()")),'<f4').reshape(-1,2)
    rms=lambda x:float(np.sqrt(np.mean(x**2)+1e-12))
    def peak(x): x=x[:,0]; f=np.abs(np.fft.rfft(x*np.hanning(len(x)))); f[:int(40*len(x)/12000)]=0; return float(np.argmax(f)*12000/len(x))
    def level(x,h): x=x[:,0]; f=np.abs(np.fft.rfft(x*np.hanning(len(x)))); k=int(h*len(x)/12000); return f[k-3:k+4].max()/np.median(f[int(300*len(x)/12000):int(2800*len(x)/12000)])
    ctx=b.new_context(viewport={'width':1500,'height':1300},accept_downloads=True); A=Rig(ctx); A.boot('A'); B=Rig(ctx); B.boot('B')
    for r in (A,B): r.g.uncheck('#demo')
    def over(a,b2,t=1800):   # A holds the talk button, B listens
        a.g.evaluate("SIG.talk(true)"); a.g.wait_for_timeout(900); b2.start(); b2.g.wait_for_timeout(t); x=b2.stop(); m=(a.pan(0x51)[0],a.pan(0x53)[0],b2.pan(0x51)[0]); a.g.evaluate("SIG.talk(false)"); a.g.wait_for_timeout(1500); return x,m
    for r in (A,B): r.cat('FA00146520000;MD4;',800); r.key(0x6e,115)
    x,m=over(A,B); ok(f'FM: B hears {peak(x):.0f} Hz, level {rms(x):.3f}; A sends on the PTT pin with {m[1]} of 30 on its power meter',abs(peak(x)-1000)<4 and rms(x)>.02 and m[0]&4 and m[1]>=26 and m[2]&1)
    B.start(); B.g.wait_for_timeout(700); ok('and B goes quiet afterwards',rms(B.stop())<1e-3)
    A.cat('PC005;'); x,m=over(A,B,700); ok(f'5 W: {m[1]} of 30',1<=m[1]<=5); A.cat('PC100;')
    A.cat('TO1;TN12;'); B.cat('CN12;CT1;'); x,_=over(A,B); B.cat('CN20;'); y,_=over(A,B); ok(f'tone squelch between them: right tone {rms(x):.3f}, wrong tone {rms(y):.5f}',rms(x)>.02 and rms(y)<1e-3); A.cat('TO0;'); B.cat('CT0;')
    A.cat('QC010;DQ1;'); B.cat('QC010;DQ1;'); x,_=over(A,B); B.cat('QC020;'); y,_=over(A,B); ok(f'DCS squelch between them: right code {rms(x):.3f}, wrong code {rms(y):.5f}',rms(x)>.02 and rms(y)<1e-3); A.cat('DQ0;'); B.cat('DQ0;')
    A.cat('FW0000;'); B.cat('FW0000;'); x,_=over(A,B); ok(f'narrow FM: {peak(x):.0f} Hz',abs(peak(x)-1000)<4); A.cat('FW0001;'); B.cat('FW0001;')
    for r in (A,B): r.cat('FA00014195000;MD2;',900)
    x,_=over(A,B); ok(f'USB: {peak(x):.0f} Hz, {20*np.log10(level(x,1000)):.0f} dB over the noise',abs(peak(x)-1000)<4); B.cat('MD1;',900); y,_=over(A,B); ok(f'on LSB B cannot copy it: {20*np.log10(level(y,1000)):.0f} dB',level(y,1000)<level(x,1000)/20); B.cat('MD2;')
    A.cat('FB00014205000;FR0;FT1;',900); B.cat('FA00014205000;',900); x,_=over(A,B); ok(f'split: A listens on 14.195, B hears it on 14.205: {peak(x):.0f} Hz',abs(peak(x)-1000)<4); A.cat('FR0;FT0;'); B.cat('FA00014195000;')
    for r in (A,B): r.cat('FA00009600000;MD5;',900)
    for r in (A,B): r.cat('FA00014286000;MD5;',900)
    x,_=over(A,B); ok(f'AM: {peak(x):.0f} Hz',abs(peak(x)-1000)<4)
    for r in (A,B): r.cat('FA00007025000;MD3;',900)
    B.key(0x6e,0)   # open B's squelch: a closed one takes 45 ms to open and clips the first dash
    A.cat('VX1;KS020;'); B.start(); A.g.fill('#cwt','CQ TEST'); A.g.click('#cw button'); A.g.wait_for_timeout(5500); x=B.stop()[:,0]; e=np.abs(np.convolve(x*np.exp(-2j*np.pi*800*np.arange(len(x))/12000),np.ones(180)/180,'same')); on=e>e.max()*.45; ed=np.flatnonzero(np.diff(on.astype(int))); ev=[((i+1)/12000,bool(on[i+1])) for i in ed]
    while ev and not ev[0][1]: ev.pop(0)
    sys.path.insert(0,str(D.parent/'tools')); from morse_decode import decode; ok('Morse from A, read from B\'s speaker: '+repr(decode(ev)[0]) if len(ev)>5 else 'Morse: nothing',len(ev)>5 and decode(ev)[0]=='CQ TEST'); A.cat('VX0;'); B.key(0x6e,115)
    for r in (A,B): r.cat('SB1;FC00145010000;',1200)
    for r,c in ((A,'N0AAA'),(B,'N0BBB')):
        r.g.click('#tncb'); r.g.wait_for_timeout(1000)
        for l in (f'MYCALL {c}','UNPROTO CQ VIA WIDE1-1','CONV'): r.g.fill('#cat',l); r.g.press('#cat','Enter'); r.g.wait_for_timeout(700)
    def say(a,b2,t): a.g.fill('#cat',t); a.g.press('#cat','Enter'); [a.g.wait_for_timeout(400) for _ in range(20) if t not in b2.g.inner_text('#log')]; f=t in b2.g.inner_text('#log'); f or print('   sender:',a.g.inner_text('#mtr'),repr(a.g.inner_text('#log')[-90:]),'| hears:',b2.g.inner_text('#mtr'),repr(b2.g.inner_text('#log')[-90:])); return f
    ok('packet from A to B',say(A,B,'hello from A')); ok('packet from B to A',say(B,A,'and hello from B')); print('   '+[l for l in A.g.inner_text('#log').split('\n') if 'N0BBB>' in l][-1:][0] if 'N0BBB>' in A.g.inner_text('#log') else '   (nothing)')
    fr=A.g.evaluate("[...MODEM.frame('N0AAA','APRS',[],'>sent with KISS')]"); A.g.evaluate("(()=>{W.postMessage({cat:[3]});return 0})()"); A.g.wait_for_timeout(400)
    for l in ('KISS ON','RESTART'): A.g.fill('#cat',l); A.g.press('#cat','Enter'); A.g.wait_for_timeout(800)
    A.g.evaluate("f=>{W.postMessage({cat:[192,0,...f,192]})}",fr); A.g.wait_for_timeout(5000); ok('a KISS frame from the PC port goes out and B decodes it','sent with KISS' in B.g.inner_text('#log')); A.g.evaluate("(()=>{W.postMessage({cat:[192,255,192]});return 0})()"); A.g.wait_for_timeout(400); A.g.click('#tncb'); B.g.evaluate("(()=>{W.postMessage({cat:[3]});return 0})()"); B.g.wait_for_timeout(300); B.g.click('#tncb')
    A.cat('SB0;FA00146520000;MD4;',800); A.g.click('#rtx'); over(A,B,1500)
    with A.g.expect_download() as d: A.g.click('#rtx')
    f=OUT+'/'+d.value.suggested_filename; d.value.save_as(f); B.g.uncheck('#share'); B.cat('SB0;MD4;'); B.g.set_input_files('#iqf',f); B.g.wait_for_timeout(1500); B.cat('MD4;',900); B.start(); B.g.wait_for_timeout(1500); x=B.stop(); ok(f'recording of the transmission ({d.value.suggested_filename}) played back as IQ: {peak(x):.0f} Hz',abs(peak(x)-1000)<4)
    print(A.g.inner_text('#speed'),'|',B.g.inner_text('#speed')); A.g.evaluate("SIG.talk(true)"); A.g.wait_for_timeout(1200); A.g.screenshot(path=OUT+'/tx.png'); b.close()
print(sum(R),'of',len(R)); sys.exit(not all(R))
