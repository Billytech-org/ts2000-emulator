// Runs the engine off the main thread. In: {boot}, {key}, {cat}, {pin}, {station}, {iq}, {live}, {noise}, {getee}. Out: panel, audio, CAT, status.
/*MODEM*/
let E,M,cat=[],pan={},cur=[],q=[],busy=0,timer=0,last=0,debt=0,sp=0,panelOn=false,evs=[],aud=[],tnc=null,dem=null,fm=14e6,fs=144e6,liv={},packets=0,tlog='';
const LEN={0x10:0,0x11:0,0x3c:2,0x8c:2,0x3d:9,0x3e:2,0x3f:4,0x8f:4,0x53:2,0x56:2,0x71:2,0x7a:2,0x7f:8,0x8d:9,0xc0:2}, ONE=[0x30,0x31,0x32,0x33,0x34,0x35,0x36,0x37,0x38,0x39,0x3a,0x3b,0x50,0x51,0x52,0x61,0x64,0x65,0x66,0x67,0x6c,0x6d,0x6e,0x6f,0x70,0x80,0x81,0x8a,0x8b,0xb2,0xbc,0xbf,0xe4,0xe5]; for(const c of ONE) LEN[c]=1;
const mem=()=>new Uint8Array(E.memory.buffer);
// a value may itself be 0D, so messages are cut by their length, not at the first 0D
function panel(b){ cur.push(b); if(b!==13) return; const c=cur[0]; let n=LEN[c]; if(c===0x62) n=cur[1]===255?1:8; if(n!==undefined&&cur.length<n+2) return; const p=Uint8Array.from(cur.slice(1,-1)); cur=[]; if(p.length===0&&c===13) return; if(c===0x10) panelOn=true; if(c===0x11){ panelOn=false; pan={}; return; } pan[c]=p; }
function drain(){ const n=E.e_nout(),o=E.e_out(),m=mem(); for(let i=0;i<n;i+=2){ if(m[o+i]===0) panel(m[o+i+1]); else if(m[o+i]===2) cat.push(m[o+i+1]); else if(m[o+i]===3){ tlog=(tlog+String.fromCharCode(m[o+i+1])).slice(-400); tnc.input([m[o+i+1]]); } } const k=E.e_nev(); if(k){ const v=new Uint32Array(E.memory.buffer,E.e_ev(),k*3); for(let i=0;i<k;i++) evs.push([v[i*3],v[i*3+2]]); } }
let live=false;
const f32=(p,n)=>new Float32Array(E.memory.buffer,p,n), hz=k=>{ const p=pan[k]; return p?((p[0]<<24|p[1]<<16|p[2]<<8|p[3])>>>0):0; };
// 5 ms of radio and signal processing, steered by what the firmware shows on its panel
function step(){ const x=pan[0x51]?.[0]||0,v=pan[0x35]?.[0],m=pan[0x32]?.[0]&4?pan[0xbc]?.[0]:pan[0x6c]?.[0]; if(hz(0x3f)) fm=hz(0x3f); if(hz(0x8f)&&v!==0x13&&v!==0x12&&!(pan[0x34]?.[0]&12)) fs=hz(0x8f);
  E.e_step(fm,fs,panelOn?(x&15)|(m===3||m===7?16:0):0); aud.push(f32(E.e_audio(),120).slice()); if(panelOn){ const r=f32(E.e_raw(),120),c=pan[0x80]?.[0]&8?1:0; for(let i=c;i<120;i+=2) dem.push(r[i]); } }
function run(us){ while(us>0){ if(q.length&&!busy){ const a=q.shift(); for(const b of a) E.e_rx(0,b); busy=20000; } const s=Math.min(us,5000); if(us>=5000&&live) step(); else E.e_run(s); drain(); us-=s; if(busy) busy=Math.max(0,busy-s); } }
const join=a=>{ const r=new Float32Array(a.length*120); a.forEach((x,i)=>r.set(x,i*120)); return r; };
function loop(){ const t=performance.now(); debt=Math.min(debt+(t-last),120); last=t; const t0=t; let ms=0; while(debt>=5&&performance.now()-t0<40){ run(5000); debt-=5; ms+=5; } const d=performance.now()-t0; if(ms>=5&&d>.2) sp=sp?sp*.95+ms/d*.05:ms/d;
  postMessage({pan,on:panelOn,cat:cat.length?Uint8Array.from(cat):null,ev:evs.length?evs:null,us:E.e_us(),sp,bad:E.e_bad(),dirty:E.e_dirty(),aud:join(aud),lv:[E.e_info(0),E.e_info(1)],fm,fs,packets,heard:tnc.heard.length,tlog}); cat=[]; evs=[]; aud=[]; }
let fv=null; const f32w=(a,v)=>{ if(!fv||fv.buffer!==E.memory.buffer) fv=new Float32Array(E.memory.buffer); fv[a>>2]=v; };
onmessage=async({data:d})=>{ try {
  if(d.boot){ clearInterval(timer); const m=await WebAssembly.compile(d.wasm),imp={}; for(const i of WebAssembly.Module.imports(m)) (imp[i.module]??={})[i.name]=()=>0; E=(await WebAssembly.instantiate(m,imp)).exports; E._initialize?.();
    tnc=new MODEM.Tnc(b=>{ for(const x of b) E.e_rx(3,x); }); dem=new MODEM.Demod(12000,f=>{ packets++; tnc.frame(f); });
    const load=ee=>{ live=false; mem().set(d.rom,E.e_rom()); if(ee) mem().set(ee,E.e_ee()); else mem().fill(255,E.e_ee(),E.e_ee()+16384); for(const l of d.tables.split('\n')){ if(!l||l[0]==='#') continue; const t=l.trim().split(/\s+/); let a=parseInt(t[0],16); for(const v of t.slice(3)){ E.e_dspw(1,a++,Math.floor(v/65536)); E.e_dspw(1,a++,v&65535); } } E.e_reset(); cat=[]; pan={}; cur=[]; q=[]; panelOn=false; };
    const cal=e=>{ for(const a of [0x3f21,0x3f24,0x3f27,0x3f2a,0x3f52,0x3f54]) if(e[a]===255&&e[a+1]===255){ e[a]=0x10; e[a+1]=0xc0; } return e; };   // FM meters: S1 and full scale
    load(d.ee&&cal(d.ee));
    if(!d.ee){ // new settings chip: let the firmware fill it in, then add made-up S-meter calibration (a real radio is calibrated on the bench)
      run(1.2e6); E.e_pin(1,4,0); run(3e5); E.e_pin(1,4,1); run(1.5e6); E.e_pin(1,4,0); run(1e6); E.e_pin(1,4,1); run(1e6); const e=mem().slice(E.e_ee(),E.e_ee()+16384); for(let i=0;i<5;i++) [[0x3f30,0x120],[0x3f32,0x320],[0x3f34,0x60]].forEach(([a,v])=>{ e[a+6*i]=v>>8; e[a+6*i+1]=v&255; }); load(cal(e)); postMessage({fresh:1}); }
    run(1e6); if(d.power){ E.e_pin(1,4,0); run(3e5); E.e_pin(1,4,1); } live=true; last=performance.now(); debt=0; timer=setInterval(loop,16); postMessage({ready:1}); }
  else if(d.key) q.push(d.key); else if(d.cat) for(const b of d.cat) E.e_rx(2,b); else if(d.pin) E.e_pin(...d.pin); else if(d.adc) E.e_adc(...d.adc); else if(d.dsp) E.e_dspw(...d.dsp); else if('noise' in d) E.e_noise(d.noise);
  else if(d.station){ const s=d.station,p=E.e_station(s.i,s.mode||4,s.f||0,s.dbm??-80,s.tone||0,s.buf?s.buf.length:s.live?s.live:0,s.live?1:0); if(s.buf&&p) f32(p,s.buf.length).set(s.buf); liv['s'+s.i]=s.live?{p,n:s.live,w:0}:null; }
  else if(d.iq){ const s=d.iq; if(s.set) E.e_stream_set(s.i,s.fc,s.gain,s.on?1:0); else { const n=s.buf?s.buf.length/2:s.live||0,p=E.e_stream(s.i,s.rate||0,n,s.live?1:0,s.fc||0,s.gain??1); if(s.buf&&p) f32(p,s.buf.length).set(s.buf); liv['i'+s.i]=s.live?{p,n,w:0,rate:s.rate}:null; } }
  else if(d.live){ const q=liv[d.live],w=d.live[0]==='i'?2:1; if(q&&q.p){ const b=d.buf,k=b.length/w; for(let i=0;i<k;i++){ const o=(q.w+i)%q.n; for(let j=0;j<w;j++) f32w(q.p+4*(o*w+j),b[i*w+j]); } q.w+=k; if(w===1) E.e_station_wr(+d.live.slice(1),q.w); else { const i=+d.live.slice(1),lag=((q.w%q.n)-E.e_stream_pos(i)+q.n)%q.n; if(lag<q.rate*.03||lag>q.rate*.4) E.e_stream_seek(i,(q.w-Math.round(q.rate*.12)+q.n*4)%q.n); } } }
  else if(d.getee){ if(d.off&&panelOn){ E.e_pin(1,4,0); run(1e6); E.e_pin(1,4,1); run(1e6); } postMessage({ee:mem().slice(E.e_ee(),E.e_ee()+16384),tag:d.getee}); }
} catch(e){ postMessage({err:String(e&&e.message||e)}); } };
