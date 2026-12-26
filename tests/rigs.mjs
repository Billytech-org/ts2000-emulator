// Several complete emulated radios (the page's own worker) in one process, on one air, with a made-up clock. Used by tests/sky.mjs.
// Set TS2000_ROM to a firmware image made by tools/import.mjs.
import fs from 'node:fs'; import vm from 'node:vm'; const D=new URL('..',import.meta.url).pathname; let clock=0; const air=[];
const src=fs.readFileSync(D+'web/worker.js','utf8').replace('/*MODEM*/',()=>fs.readFileSync(D+'web/modem.js','utf8')+';{const f=MODEM.Tnc.prototype.frame;MODEM.Tnc.prototype.frame=function(x){__rx(MODEM.parse(x));return f.call(this,x)};const g=MODEM.Tnc.prototype.input;MODEM.Tnc.prototype.input=function(b){__say(b);return g.call(this,b)}};')+';globalThis.__go=()=>loop();globalThis.__tick=()=>tnc.tick();globalThis.__E=()=>E;globalThis.__do=s=>eval(s);';
export const now=()=>clock;
export class Rig{ constructor(name){ this.name=name; this.cat=''; this.log=[]; this.pan={}; this.aud=null; this.latch=[]; const s=this; let ln='';
  this.c=vm.createContext({console,WebAssembly,setInterval:()=>1,clearInterval(){},setTimeout,performance:{now:()=>clock},postMessage:m=>s.msg(m),BroadcastChannel:class{ constructor(){ this.n=s; air.push(this); } postMessage(d){ for(const a of air) if(a!==this) a.onmessage?.({data:d}); } },__rx:p=>p&&s.note(`hears ${p.src}>${p.dst}: ${p.text.trim()}`),__say:b=>{ for(const x of b){ if(x===13){ if(ln.trim()) s.note('-> modem: '+ln); ln=''; } else ln+=x===3?'':String.fromCharCode(x); } }}); vm.runInContext(src,this.c); }
  note(t){ this.log.push(`${(clock/1000).toFixed(2)} ${this.name} ${t}`); }
  msg(m){ if(m.err) throw Error(m.err); if(m.pan){ this.pan=m.pan; this.m=m; if(m.cat) this.cat+=Buffer.from(m.cat).toString('latin1'); if(m.ev) for(const e of m.ev){ if(this.lv!==e[1]) this.note('latch4 '+e[1].toString(16)); this.lv=e[1]; } if(this.aud) this.aud.push(m.aud); } if(m.ee) this.ee=m.ee; }
  W(m){ return this.c.onmessage({data:m}); }
  async boot(ee=null){ this.W({boot:1,wasm:fs.readFileSync(D+'engine/engine.wasm'),rom:fs.readFileSync(process.env.TS2000_ROM),ee,tables:fs.readFileSync(D+'web/dsp2_tables.txt','utf8'),power:true}); await new Promise(r=>setTimeout(r,1)); while(!this.c.__E()||!this.c.__do('live')) await new Promise(r=>setTimeout(r,5)); rigs.push(this); }
  knobs(o={}){ for(const [k,v] of Object.entries({m:190,n:0,o:190,p:0,q:255,r:128,...o})) this.W({key:[k.charCodeAt(0),v,13]}); }
  key(k,ms=350){ this.W({key:[k.charCodeAt(0),0x20,13]}); run(80); this.W({key:[k.charCodeAt(0),0x21,13]}); run(ms); }
  ask(q,ms=350){ this.cat=''; this.W({cat:[...Buffer.from(q)]}); run(ms); return this.cat; }
  hz(k){ const p=this.pan[k]; return p?((p[0]<<24|p[1]<<16|p[2]<<8|p[3])>>>0):0; } info(k){ return this.c.__E().e_info(k); }
  show(){ return `${this.name}: main ${this.hz(0x3f)/1e6} sub ${this.hz(0x8f)/1e6} mode ${this.pan[0x6c]?.[0]} busy/tx ${(this.pan[0x51]?.[0]||0).toString(16)} hears ${this.m?.lv.map(x=>x.toFixed(0))}`; } }
export const rigs=[]; let sec=0; export function run(ms){ for(let t=0;t<ms;t+=20){ clock+=20; for(const r of rigs) r.c.__go(); if(++sec%50===0) for(const r of rigs) r.c.__tick(); } }
export const flush=()=>{ const a=rigs.flatMap(r=>r.log.splice(0)).sort((x,y)=>parseFloat(x)-parseFloat(y)); for(const l of a) console.log(l.slice(0,190)); };
export const sky=(r,mode,uhf=446500000,vhf=145500000,hf=14195000)=>{ const f=x=>String(x).padStart(11,'0'); r.knobs(); run(300); for(const q of [`FA${f(hf)};MD2;`,'EX0620100N0AAA;','EX0620200N0AAA-1;','SB1;',`FC${f(uhf)};`,`FA${f(vhf)};MD4;`]) r.ask(q); r.ask(`EX0620500${mode};`,2500); };
// level, strongest tone and how much of the sound it is, for the left (main) and right (sub) channel
export const listen=(r,ms)=>{ r.aud=[]; run(ms); const a=r.aud; r.aud=null; const x=Float64Array.from(a.flatMap(c=>[...c]).filter((_,i)=>i%2===0)); let e=0; for(const v of x) e+=v*v; const rms=Math.sqrt(e/x.length); let hz=0,bp=0; for(let h=100;h<3200;h+=20){ let c=0,s=0; const w=2*Math.PI*h/12000; for(let i=0;i<x.length;i++){ c+=x[i]*Math.cos(w*i); s+=x[i]*Math.sin(w*i); } const p=Math.hypot(c,s)/x.length; if(p>bp){ bp=p; hz=h; } } return {rms,hz,pure:rms?2*bp/rms/Math.SQRT2:0,toString(){ return `${rms.toFixed(3)} at ${hz} Hz`; }}; };
