// Finds the TS-2000 main-CPU firmware inside a file the user picks. Everything happens on the user's own machine.
// Accepts: Kenwood updater .zip, the self-extracting .exe, data1.cab, the updater program, or a plain 256 KB image.
const FW=(()=>{
// 16-bit byte sums from Kenwood's public revision history. A match proves the image is complete and unmodified.
const KNOWN={0xF095:'1.00',0xBB7D:'1.02',0x4611:'1.03',0xBDEF:'1.04',0x1D3F:'1.05',0xAF27:'1.06',0x89F6:'1.07',0x8119:'1.08',0x8BC9:'1.09',0x5355:'1.10',0x2BF7:'1.11',0xEFBA:'1.12'};
const SIZE=0x40000, u16=(b,o)=>b[o]|b[o+1]<<8, u32=(b,o)=>(b[o]|b[o+1]<<8|b[o+2]<<16|b[o+3]<<24)>>>0;
const find=(b,s,o=0)=>{ const t=[...s].map(c=>c.charCodeAt(0)); outer: for(let i=o;i<=b.length-t.length;i++){ for(let j=0;j<t.length;j++) if(b[i+j]!==t[j]) continue outer; return i; } return -1; };
const sum=b=>{ let s=0; for(let i=0;i<b.length;i++) s+=b[i]; return s&0xffff; };
// raw deflate decoder (RFC 1951). Throws on bad data. Returns {data, used}
function inflate(b,p=0,end=b.length){ let bit=0,n=0,out=new Uint8Array(65536),o=0; const need=k=>{ while(n<k){ if(p>=end+4) throw Error('deflate: out of data'); bit|=(p<end?b[p]:0)<<n; p++; n+=8; } }, get=k=>{ if(!k) return 0; need(k); const v=bit&((1<<k)-1); bit>>>=k; n-=k; return v; };
  const put=v=>{ if(o===out.length){ const q=new Uint8Array(o*2); q.set(out); out=q; } out[o++]=v; };
  const tree=l=>{ const c=new Uint16Array(16),f=new Uint16Array(16),s=new Uint16Array(l.length); for(const x of l) c[x]++; c[0]=0; for(let i=1;i<16;i++) f[i]=f[i-1]+c[i-1]; l.forEach((x,i)=>{ if(x) s[f[x]++]=i; }); return {c,s}; };
  const sym=t=>{ let code=0,first=0,idx=0; for(let l=1;l<16;l++){ code|=get(1); const c=t.c[l]; if(code-c<first) return t.s[idx+code-first]; idx+=c; first=(first+c)<<1; code<<=1; } throw Error('deflate: bad code'); };
  const LB=[3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258],LE=[0,0,0,0,0,0,0,0,1,1,1,1,2,2,2,2,3,3,3,3,4,4,4,4,5,5,5,5,0],DB=[1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577],DE=[0,0,0,0,1,1,2,2,3,3,4,4,5,5,6,6,7,7,8,8,9,9,10,10,11,11,12,12,13,13];
  let last; do { last=get(1); const type=get(2);
    if(type===0){ p-=n>>3; bit=n=0; const l=u16(b,p); if((l^u16(b,p+2))!==0xffff) throw Error('deflate: stored block'); p+=4; if(p+l>end) throw Error('deflate: out of data'); for(let i=0;i<l;i++) put(b[p++]); continue; }
    if(type===3) throw Error('deflate: block type'); let lt,dt;
    if(type===1){ lt=tree([...Array(288).keys()].map(i=>i<144?8:i<256?9:i<280?7:8)); dt=tree(Array(30).fill(5)); }
    else { const hl=get(5)+257,hd=get(5)+1,hc=get(4)+4,cl=Array(19).fill(0); [16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15].slice(0,hc).forEach(i=>cl[i]=get(3)); const ct=tree(cl),l=[]; while(l.length<hl+hd){ const s=sym(ct); if(s<16) l.push(s); else { const v=s===16?l[l.length-1]:0; if(v===undefined) throw Error('deflate: lengths'); let r=s===16?3+get(2):s===17?3+get(3):11+get(7); while(r--) l.push(v); } } lt=tree(l.slice(0,hl)); dt=tree(l.slice(hl,hl+hd)); }
    for(;;){ const s=sym(lt); if(s<256) put(s); else if(s===256) break; else { if(s>285) throw Error('deflate: length'); const len=LB[s-257]+get(LE[s-257]),d=sym(dt); if(d>29) throw Error('deflate: distance'); const dist=DB[d]+get(DE[d]); if(dist>o) throw Error('deflate: distance'); for(let i=0;i<len;i++) put(out[o-dist]); } }
  } while(!last); return {data:out.slice(0,o),used:p-(n>>3)}; }
const cat=a=>{ const r=new Uint8Array(a.reduce((n,x)=>n+x.length,0)); let o=0; for(const x of a){ r.set(x,o); o+=x.length; } return r; };
// plain image: reset vector 0000xxxx..0003xxxx, then reserved vectors filled with FF
function plain(b){ for(let i=0;i+SIZE<=b.length;i++){ if(b[i]||b[i+1]>3||b[i+4]!==255||b[i+5]!==255) continue; let k=4; while(k<64&&b[i+k]===255) k++; if(k<64) continue; const r=b.slice(i,i+SIZE),v=KNOWN[sum(r)]; if(v) return {rom:r,version:v,sum:sum(r)}; } return null; }
// InstallShield 5 cabinet: 512-byte header, then 16-bit length + raw deflate, repeated
function cabinet(b,o){ let q=o+512; const out=[]; while(q+2<b.length){ const k=u16(b,q); if(k<4||q+2+k>b.length) break; try { out.push(inflate(b,q+2,q+2+k).data); } catch { break; } q+=2+k; } return out.length?cat(out):null; }
function* zip(b){ let e=b.length-22; while(e>=0&&u32(b,e)!==0x06054b50) e--; if(e<0) return; let p=u32(b,e+16); for(let i=u16(b,e+10);i--&&u32(b,p)===0x02014b50;){ const m=u16(b,p+10),cs=u32(b,p+20),us=u32(b,p+24),nl=u16(b,p+28),h=u32(b,p+42),name=String.fromCharCode(...b.subarray(p+46,p+46+nl)); p+=46+nl+u16(b,p+30)+u16(b,p+32); if(us>64e6) continue; const s=h+30+u16(b,h+26)+u16(b,h+28); if(m===0) yield [name,b.slice(s,s+cs)]; else if(m===8) yield [name,inflate(b,s,s+cs).data]; } }
function extract(b,depth=0){ if(b.length>64e6) throw Error('That file is too big to be a TS-2000 updater.');
  let r=plain(b); if(r) return r;
  if(u32(b,0)===0x04034b50&&depth<2){ const f=[...zip(b)].sort((x,y)=>/data1\.cab$|\.exe$/i.test(y[0])-/data1\.cab$|\.exe$/i.test(x[0])); for(const [,d] of f) if((r=extract(d,depth+1))) return r; return null; }
  for(let o=find(b,'ISc(');o>=0;o=find(b,'ISc(',o+4)){ const c=cabinet(b,o); if(c&&(r=plain(c))) return r; }
  return null; }
return {extract,sum,KNOWN,inflate}; })();
if(typeof module!=='undefined') module.exports=FW;
