// Boot a firmware image in the browser engine under Node and measure speed.  node tests/wasm_smoke.mjs ROM.bin
import fs from 'node:fs';
const D=new URL('..',import.meta.url).pathname, m=new WebAssembly.Module(fs.readFileSync(D+'engine/engine.wasm'));
const imp={}; for(const i of WebAssembly.Module.imports(m)) (imp[i.module]??={})[i.name]=()=>0;
const E=new WebAssembly.Instance(m,imp).exports; E._initialize?.(); const M=()=>new Uint8Array(E.memory.buffer);
M().set(fs.readFileSync(process.argv[2]),E.e_rom()); M().fill(255,E.e_ee(),E.e_ee()+16384);
for(const l of fs.readFileSync(D+'web/dsp2_tables.txt','utf8').split('\n')){ if(!l||l[0]=='#')continue; const t=l.trim().split(/\s+/); let a=parseInt(t[0],16); for(const v of t.slice(3)){ E.e_dspw(1,a++,Math.floor(v/65536)); E.e_dspw(1,a++,v&65535); } }
E.e_reset(); let cat=''; const run=s=>{ for(let i=0;i<s*100;i++){ E.e_run(10000); const n=E.e_nout(),p=E.e_out(),b=M(); for(let k=0;k<n;k+=2) if(b[p+k]==2) cat+=String.fromCharCode(b[p+k+1]); } };
const t0=performance.now(); run(1); E.e_pin(1,4,0); run(.3); E.e_pin(1,4,1); run(1.5); const x=2800/(performance.now()-t0);
for(const c of 'ID;FA;FC;MD;') E.e_rx(2,c.charCodeAt()); run(.4);
const ok=cat==='ID019;FA00014000000;FC00144000000;MD2;'; console.log(ok?'PASS':'FAIL',cat,'illegal',E.e_bad(),'speed',x.toFixed(1)+'x real time'); process.exit(ok?0:1);
