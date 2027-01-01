// ---- an RTL-SDR stick on this computer's USB port, over WebUSB (Chrome and Edge). It only receives. The stick driver is webrtlsdr (Apache-2.0), in web/vendor.
const SDR=(()=>{ const RATE=240000, BLOCK=8192, EDGE=90000, DC=25000;   // 240 kHz wide is ten times the engine's own rate; a block is 34 ms
  let dev=null, x=null, want=0, fc=0, sent=0, busy=false, stop=false, opening=null, which='main', hf='off', seen=0, out=0;
  const low=()=>dev.tuner.getMinimumFrequency();
  // where to put the stick: beside the dial, because every stick makes a false carrier in the middle of its range
  const place=f=>Math.max(100000,f-50000), fits=f=>fc&&Math.abs(f-fc)<=EDGE&&Math.abs(f-fc)>=DC;
  const reach=f=>f>=low()||hf!=='off';
  async function follow(){ if(busy||!dev||stop||!want||fits(want)) return; busy=true; try { const f=want; if(!reach(f)){ if(fc){ fc=0; post({iq:{i:x.i,set:1,fc:0,gain:0,on:0}}); } if(out!==f) say(`The stick can’t tune ${(f/1e6).toFixed(3)} MHz. It starts at ${(low()/1e6).toFixed(1)} MHz, unless you choose direct sampling.`,'bad'); out=f; } else { const c=place(f); await dev.setCenterFrequency(c); fc=c; if(out){ out=0; say('The stick follows the dial again.','ok'); } } } catch(e){ fail(e); } busy=false; }
  const post=(m,t)=>W?.postMessage(m,t||[]);
  function got(b){ if(stop||!x) return; const u=new Uint8Array(b.data),n=u.length,o=new Float32Array(n); for(let i=0;i<n;i++) o[i]=(u[i]-127.5)/127.5; seen+=n/2;
    if(b.frequency!==sent&&fc){ sent=b.frequency; x.f=sent; post({iq:{i:x.i,set:1,fc:sent,gain:x.g,on:1}}); } if(fc) post({live:'i'+x.i,buf:o},[o.buffer]); }
  async function pump(){ while(!stop&&dev){ try { got(await dev.readSamples(BLOCK)); } catch(e){ if(!stop) fail(e); return; } } }
  function fail(e){ const m=e?.message||String(e); off(); say('SDR stick: '+m,'bad'); }
  async function off(){ if(!dev) return; stop=true; const d=dev; dev=null; if(x){ const i=SIG.L.indexOf(x); if(i>=0) SIG.drop(x); x=null; } fc=sent=0; $('#sdr').textContent='Connect an RTL-SDR stick'; $('#sdro').hidden=true; for(let i=0;i<20&&busy;i++) await new Promise(r=>setTimeout(r,50)); try { await d.close(); } catch {} }
  async function on(){ if(opening) return; if(!navigator.usb) return say('This browser can’t talk to USB sticks. Use Chrome or Edge on a computer.','bad'); if(!W) return say('Switch the radio on first.','bad'); try { const p=new RTL.RTL2832U_Provider(); say('Choose the stick in the browser’s list.'); const d=await p.get(); opening=d; await d.setSampleRate(RATE); await d.setDirectSamplingMethod({off:0,i:1,q:2}[hf]); await gain(d); await d.setFrequencyCorrection(ppm()); want=0; fc=sent=0; stop=false;
      x={k:'iq',name:'RTL-SDR stick',f:0,rate:RATE,gain:-10,g:level(),live:RATE,sdr:1,stop(){ if(dev) off(); }}; SIG.add(x); if(x.i<0){ x=null; await d.close(); return; } dev=d; opening=null; if($('#demo').checked) $('#demo').click(); $('#sdr').textContent='Disconnect the stick'; $('#sdro').hidden=false; tune(); await follow(); await dev.resetBuffer(); pump(); pump(); pump(); say('The stick is running and follows the dial. The practice stations are off.','ok'); } catch(e){ if(opening){ const o=opening; opening=null; o.close().catch(()=>{}); } if(e?.name==='NotFoundError'||e?.cause?.name==='NotFoundError'){ dev=null; say('No stick chosen.'); } else if(e?.name==='SecurityError'||e?.name==='NetworkError'){ dev=null; say('The browser could not open the stick. Close other SDR programs. On Windows the stick needs the WinUSB driver (Zadig installs it).','bad'); } else if(dev) fail(e); else say('SDR stick: '+(e?.message||e),'bad'); } }
  // the level: measured with one stick, its own noise then sits near the bottom of the S-meter at any gain. Not a calibration
  const level=()=>10**((-11-($('#sdrg').value===''?49:+$('#sdrg').value))/20);
  async function gain(d=dev){ const v=$('#sdrg').value; await d.setGain(v===''?null:+v); if(x){ x.g=level(); sent=0; } }
  const ppm=()=>Math.max(-200,Math.min(200,parseFloat($('#sdrp').value.replace(',','.'))||0));
  const quiet=async f=>{ if(!dev) return; while(busy) await new Promise(r=>setTimeout(r,20)); if(!dev) return; busy=true; try { await f(dev); } catch(e){ fail(e); } busy=false; follow(); };   // one conversation with the stick at a time
  const last={m:0,s:0}; function tune(){ const f=which==='sub'?last.s:last.m; if(f) want=f; }
  return { get state(){ return { on:!!dev, want, fc, seen, slot:x?.i }; }, off,
    status(d){ last.m=d.fm; last.s=d.fs; if(!dev||stop) return; tune(); follow(); },
    init(){ $('#sdr').onclick=()=>{ audio(); dev?off():on(); }; $('#sdrw').onchange=e=>{ which=e.target.value; tune(); follow(); }; $('#sdrg').onchange=()=>quiet(()=>gain()); $('#sdrp').onchange=()=>{ $('#sdrp').value=String(ppm()); quiet(d=>d.setFrequencyCorrection(ppm())); }; $('#sdrh').onchange=e=>{ hf=e.target.value; quiet(async d=>{ await d.setDirectSamplingMethod({off:0,i:1,q:2}[hf]); fc=0; }); }; } }; })();
