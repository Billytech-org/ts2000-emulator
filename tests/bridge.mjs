// The firmware's own bridge between packet modem and PC port must carry every byte value.   node tests/bridge.mjs ROM.bin
import fs from 'node:fs'; const D=new URL('..',import.meta.url).pathname,m=new WebAssembly.Module(fs.readFileSync(D+'engine/engine.wasm')),imp={}; for(const i of WebAssembly.Module.imports(m)) (imp[i.module]??={})[i.name]=()=>0;
const E=new WebAssembly.Instance(m,imp).exports; E._initialize?.(); const M=()=>new Uint8Array(E.memory.buffer); M().set(fs.readFileSync(process.argv[2]),E.e_rom()); M().fill(255,E.e_ee(),E.e_ee()+16384);
for(const l of fs.readFileSync(D+'web/dsp2_tables.txt','utf8').split('\n')){ if(!l||l[0]=='#')continue; const t=l.trim().split(/\s+/); let a=parseInt(t[0],16); for(const v of t.slice(3)){ E.e_dspw(1,a++,Math.floor(v/65536)); E.e_dspw(1,a++,v&65535); } }
E.e_reset(); let o=[[],[],[],[]]; const run=s=>{ for(let i=0;i<s*200;i++){ E.e_run(5000); const n=E.e_nout(),p=E.e_out(),b=M(); for(let k=0;k<n;k+=2) o[b[p+k]].push(b[p+k+1]); } }, put=(c,b)=>{ for(const x of b) E.e_rx(c,x); };
run(1); E.e_pin(1,4,0); run(.3); E.e_pin(1,4,1); run(1.5); put(2,Buffer.from('TC 0;')); run(.5); const A=[...Array(256).keys()]; let bad=0;
const chk=(n,g,w)=>{ const miss=w.filter(x=>!g.includes(x)),ok=!miss.length&&g.length===w.length; if(!ok) bad++; console.log(ok?'PASS':'FAIL',n,g.length,'of',w.length,ok?'':'missing '+miss.map(x=>x.toString(16)).join(' ')); };
o[2]=[]; put(3,A); run(1); chk('modem to PC',o[2],A); o[3]=[]; put(2,A); run(1); chk('PC to modem',o[3],A); process.exit(bad?1:0);
