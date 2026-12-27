"""Signals through the whole radio in Chromium: tune, listen, measure.   python3 tests/signal_test.py UPDATER.zip OUTDIR [chromium path]"""
import sys,pathlib,base64,struct,math,wave
import numpy as np
from playwright.sync_api import sync_playwright as P
PAGE=(pathlib.Path(__file__).resolve().parent.parent/'dist/ts2000-emulator.html').as_uri(); FW,OUT=sys.argv[1:3]; R=[]
def ok(n,v): R.append(bool(v)); print('PASS' if v else 'FAIL',n,flush=True)
def iqwav(path,fc,rate,sec,tones,fm=None):   # tones: (offset Hz, dBFS)
    t=np.arange(int(rate*sec))/rate; x=sum(10**(a/20)*np.exp(2j*np.pi*o*t) for o,a in tones) if tones else 0*t
    if fm: o,af,a=fm; x=x+10**(a/20)*np.exp(1j*(2*np.pi*o*t+3*np.sin(2*np.pi*af*t)))
    d=np.empty(2*len(t),'<i2'); d[0::2]=np.real(x)*32767; d[1::2]=np.imag(x)*32767; w=wave.open(path,'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(rate); w.writeframes(d.tobytes()); w.close()
with P() as p:
    b=p.chromium.launch(executable_path=sys.argv[3] if len(sys.argv)>3 else None,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required','--use-fake-ui-for-media-stream','--use-fake-device-for-media-stream']); g=b.new_page(viewport={'width':1600,'height':1500}); g.on('console',lambda m:print('C',m.text[:200])); g.on('pageerror',lambda e:print('E',str(e)[:300]))
    g.goto(PAGE); g.set_input_files('#pick',FW); [g.wait_for_timeout(300) for _ in range(150) if not g.evaluate('EMU.st.on')]; g.wait_for_timeout(1200)
    g.evaluate("window.CAP=null; window.onSound=a=>{ if(CAP) CAP.push(a.slice()) }")
    cat=lambda s,t=700:(g.evaluate("s=>EMU.catSend(s)",s),g.wait_for_timeout(t))
    def cap(ms):
        g.evaluate('CAP=[]'); g.wait_for_timeout(ms); s=g.evaluate("(()=>{let n=0;for(const c of CAP)n+=c.length;const r=new Float32Array(n);let o=0;for(const c of CAP){r.set(c,o);o+=c.length}CAP=null;let s='';const b=new Uint8Array(r.buffer);for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode(...b.subarray(i,i+8192));return btoa(s)})()"); return np.frombuffer(base64.b64decode(s),'<f4').reshape(-1,2)
    rms=lambda x:float(np.sqrt(np.mean(x**2)+1e-12))
    def peak(x): w=np.hanning(len(x)); f=np.abs(np.fft.rfft(x*w)); f[:int(40*len(x)/12000)]=0; return float(np.argmax(f)*12000/len(x))
    pan=lambda c:g.evaluate("c=>[...(EMU.pan[c]||[])]",c)
    key=lambda c,b2=None:g.evaluate("([c,v])=>EMU.send(c,...v)",[c,b2])
    cat('SB0;')   # sub receiver off
    cat('FA00007025000;MD3;',1500); x=cap(6000); ok(f'40 m Morse is heard at the 800 Hz pitch: {peak(x[:,0]):.0f} Hz',abs(peak(x[:,0])-800)<15); e=np.abs(x[:,0]); env=np.convolve(e,np.ones(240)/240,'same'); ok(f'and it is keyed on and off: {np.percentile(env,95)/np.percentile(env,10):.0f} to 1',np.percentile(env,95)>3*np.percentile(env,10))
    cat('FA00014195000;MD2;',2500); x=cap(3000); sm=max((g.wait_for_timeout(100),pan(0x53)[0])[1] for _ in range(12)); ok(f'20 m voice: audio {rms(x):.3f}, S-meter {sm} of 16',rms(x)>.02 and sm>=7); cat('MD1;',2000); y=cap(2500); hf=lambda z:(lambda f:f[int(len(f)*.25):].sum()/f.sum())(np.abs(np.fft.rfft(z[:,0]))**2); w=x[:,0]
    cat('FA00010000000;MD5;',2500); x=cap(3000); f=np.abs(np.fft.rfft(x[:,0]*np.hanning(len(x)))); ok('AM time ticks give 1000 Hz',f[int(980*len(x)/12000):int(1020*len(x)/12000)].max()>5*np.median(f[int(300*len(x)/12000):int(3000*len(x)/12000)]))
    cat('FA00146520000;MD4;',800); key(0x6e,[110]); L=[];B=[]
    for _ in range(20): x=cap(500); L.append(rms(x)); B.append(pan(0x51)[0]&1)
    ok(f'FM squelch opens and shuts with the station: busy {"".join(map(str,B))}',2<sum(B)<18); 
    key(0x6e,[0]); cat('FA00146000000;',900); n0=rms(cap(700)); key(0x6e,[110]); g.wait_for_timeout(700); n1=rms(cap(700)); ok(f'empty channel: hiss {n0:.3f} with SQL open, {n1:.5f} shut',n0>.01 and n1<1e-3)
    cat('FA00146940000;CN12;CT1;',1700); a=max(rms(cap(700)) for _ in range(3)); cat('CN20;',1700); c=max(rms(cap(700)) for _ in range(3)); cat('CT0;'); ok(f'tone squelch: 100.0 Hz lets the repeater in ({a:.3f}), another tone does not ({c:.5f})',a>.01 and c<1e-3)
    cat('SB1;FC00435300000;FA00014195000;MD2;',2000); key(0x70,[0]); x=cap(4000); key(0x6d,[0]); g.wait_for_timeout(400); y=cap(3000); ok(f'both receivers together {rms(x):.3f}; main volume at zero leaves 70 cm alone, {peak(y[:,1]):.0f} Hz',rms(x)>.02 and abs(peak(y[:,1])-750)<15); key(0x6d,[190])
    v=g.evaluate("EMU.packets"); cat('FC00144390000;',9000); n=g.evaluate("EMU.packets")-v; ok(f'packets decoded from the sub receiver: {n}',n>=2)
    g.click('#tncb'); g.wait_for_timeout(500); g.evaluate("document.querySelector('#log').textContent=''"); g.fill('#cat','MYCALL N0TEST'); g.press('#cat','Enter'); [g.wait_for_timeout(500) for _ in range(40) if 'N0TEST-9>APRS' not in g.inner_text('#log')]; t=g.inner_text('#log'); ok('the firmware passes the modem through to the PC port','was NOCALL' in t and 'N0TEST-9>APRS,WIDE1-1:' in t); print('   '+'\n   '.join(t.strip().split('\n')[-5:])); g.click('#tncb'); g.wait_for_timeout(500); cat('ID;'); ok('and back to radio commands','ID019;' in g.inner_text('#log'))
    g.click('#tncb'); g.wait_for_timeout(1200)
    for s in ('KISS ON','RESTART'): g.fill('#cat',s); g.press('#cat','Enter'); g.wait_for_timeout(1200)
    g.evaluate("(()=>{window.K=[];const co=catOut;catOut=b=>{K.push(...b);co(b)};return 0})()"); g.wait_for_timeout(9500); k=g.evaluate("(()=>{const f=[];let c=null,e=0;for(const b of K){if(b===192){if(c&&c.length>1){const p=MODEM.parse(Uint8Array.from(c.slice(1)));f.push(p?p.src+'>'+p.dst:'bad')}c=[]}else if(c){if(b===219){e=1;continue}c.push(e?(b===220?192:219):b);e=0}}return f})()"); ok(f'KISS frames through the PC port: {k}',len(k)>=2 and 'bad' not in k)
    g.evaluate("(()=>{W.postMessage({cat:[192,255,192]});return 0})()"); g.wait_for_timeout(400); g.click('#tncb'); g.wait_for_timeout(500)
    cat('FC00144950000;',900); key(0x66,[0x22]); g.wait_for_timeout(9500); spot=bytes(pan(0x76)).decode('latin1').strip(); cat('PK;'); pk=[l for l in g.inner_text('#log').split('\n') if l.startswith('< PK')][-1]; f=int(pk[4:15]); key(0x66,[0x20]); key(0x66,[0x21]); g.wait_for_timeout(700); t=int.from_bytes(bytes(pan(0x3f)),'big'); ok(f'DX cluster: spot of {spot} on the display, SET tunes to {t}',spot in('N0TEST','N0CCC') and t==f in(14195000,7025000)); g.locator('#radio').screenshot(path=OUT+'/pct.png'); key(0x66,[0x22]); g.wait_for_timeout(500)
    iqwav(OUT+'/iq_14200000Hz.wav',14200000,96000,2,[(11000,-30),(-20000,-10)]); iqwav(OUT+'/iq_435000kHz.wav',435e6,192000,1,[],(50000,1500,-20)); cat('SB0;'); g.set_input_files('#iqf',OUT+'/iq_14200000Hz.wav'); g.wait_for_timeout(1200); cat('FA00014210000;MD2;',2000); x=cap(2000); ok(f'IQ recording 1: carrier 1 kHz up gives {peak(x[:,0]):.0f} Hz',abs(peak(x[:,0])-1000)<5)
    g.set_input_files('#iqf',OUT+'/iq_435000kHz.wav'); g.wait_for_timeout(1500); cat('FA00014210000;MD2;SB1;FC00435050000;',2500); key(0x6d,[0]); g.wait_for_timeout(500); y=cap(2000); key(0x6d,[190]); key(0x6f,[0]); g.wait_for_timeout(500); x=cap(2000); key(0x6f,[190]); ok(f'two IQ recordings on two receivers at once: {peak(x[:,0]):.0f} and {peak(y[:,0]):.0f} Hz',abs(peak(x[:,0])-1000)<5 and abs(peak(y[:,0])-1500)<5)
    g.fill('#fmhz','146.55'); w=wave.open(OUT+'/t.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes((np.sin(2*np.pi*1234*np.arange(88200)/44100)*20000).astype('<i2').tobytes()); w.close(); g.set_input_files('#auf',OUT+'/t.wav'); g.wait_for_timeout(2500); cat('SB0;',900); x=cap(1500); ok(f'sound file as an FM station: {peak(x[:,0]):.0f} Hz',abs(peak(x[:,0])-1234)<6)
    g.fill('#fmhz','146.58'); g.click('#lau'); g.wait_for_timeout(3500); x=cap(3000); ok(f'live sound input as a station (fake device beeps): peak {np.abs(x).max():.3f}, {g.inner_text("#note")[:40]}',np.abs(x).max()>.02 and len(g.query_selector_all('#srcs li'))==4)
    cat('FA00014195000;MD2;',1500); cat('TX;',500); x=cap(800); ok('transmitting mutes the main receiver',rms(x)<1e-3); cat('RX;',300); g.click('#snd'); g.wait_for_timeout(1500); cat('FA00014210000;',2500); q=g.evaluate("(()=>{const f=new Float32Array(tap.frequencyBinCount);tap.getFloatFrequencyData(f);let m=0;f.forEach((v,i)=>{if(v>f[m])m=i});return [m*12000/8192,f[m]]})()"); ok(f'sound really leaves the audio output: {q[0]:.0f} Hz at {q[1]:.0f} dB, {g.evaluate("out.constructor.name")}',abs(q[0]-1000)<5 and q[1]>-60); print(g.inner_text('#speed'),'|',g.inner_text('#mtr')); g.screenshot(path=OUT+'/sig.png'); b.close()
print(sum(R),'of',len(R)); sys.exit(not all(R))
