// node tests/importer.mjs FILE...   each file must import to a known version; prints version, checksum and time
import {createRequire} from 'node:module'; import fs from 'node:fs'; const FW=createRequire(import.meta.url)('../web/firmware.js'); let bad=0;
for(const f of process.argv.slice(2)){ const t=performance.now(),r=FW.extract(new Uint8Array(fs.readFileSync(f))); if(!r) bad++; console.log(r?'PASS':'FAIL',f.split('/').slice(-2).join('/'),r?`V${r.version} ${r.sum.toString(16).toUpperCase()}`:'nothing found',Math.round(performance.now()-t)+' ms'); }
const b=new Uint8Array(300000); for(let i=0;i<b.length;i++) b[i]=i*7919>>3; const n=FW.extract(b); console.log(n?'FAIL':'PASS','random data is refused'); process.exit(bad||n?1:0);
