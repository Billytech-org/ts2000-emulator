#!/usr/bin/env node
// Extract the firmware from your own Kenwood updater for the command-line tools.   node tools/import.mjs FILE OUTDIR
import {createRequire} from 'node:module'; import fs from 'node:fs'; import path from 'node:path';
const FW=createRequire(import.meta.url)('../web/firmware.js'),[,,f,o]=process.argv; if(!f||!o){ console.error('usage: import.mjs FILE OUTDIR'); process.exit(2); }
const r=FW.extract(new Uint8Array(fs.readFileSync(f))); if(!r){ console.error('No complete TS-2000 firmware found in',f); process.exit(1); }
fs.mkdirSync(o,{recursive:true}); const p=path.join(o,`ts2k_${r.version.replace('.','')}.bin`); fs.writeFileSync(p,r.rom); console.log(`V${r.version}, checksum ${r.sum.toString(16).toUpperCase().padStart(4,'0')} -> ${p}`);
