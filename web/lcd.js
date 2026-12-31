// The TS-2000 display, drawn from the messages the firmware sends to its panel CPU. Our own drawing of the segment layout.
// Coordinates: 1197 x 157. Segments are created once and switched on and off.
const LCD=(()=>{
const MODE={1:'LSB',2:'USB',3:'CW',4:'FM',5:'AM',6:'FSK',7:'CWR',9:'FSR',0:'FMN'};
// 5x7 characters, one byte per column, bit 0 at the top
const F5={' ':'0000000000','!':'00005f0000','"':'0007000700','#':'147f147f14','$':'242a7f2a12','%':'2313086462','&':'3649552250',"'":'0005030000','(':'001c224100',')':'0041221c00','*':'14083e0814','+':'08083e0808',',':'0050300000','-':'0808080808','.':'0060600000','/':'2010080402',
0:'3e5149453e',1:'00427f4000',2:'4261514946',3:'2141454b31',4:'1814127f10',5:'2745454539',6:'3c4a494930',7:'0171090503',8:'3649494936',9:'064949291e',':':'0036360000','<':'0814224100','=':'1414141414','>':'0041221408','?':'0201510906',
A:'7e1111117e',B:'7f49494936',C:'3e41414122',D:'7f4141221c',E:'7f49494941',F:'7f09090901',G:'3e4149497a',H:'7f0808087f',I:'00417f4100',J:'2040413f01',K:'7f08142241',L:'7f40404040',M:'7f020c027f',N:'7f0408107f',O:'3e4141413e',P:'7f09090906',Q:'3e4151215e',R:'7f09192946',S:'4649494931',T:'01017f0101',U:'3f4040403f',V:'1f2040201f',W:'3f4038403f',X:'6314081463',Y:'0708700807',Z:'6151494543','_':'4040404040','[':'007f414100',']':'0041417f00'};
// short names in our own words, for the scrolling explanation
const MENU={0:'DISPLAY BRIGHTNESS',1:'KEY LIGHTS',2:'DIAL STEPS PER TURN',3:'TUNE WITH MULTI',4:'ROUND OFF VFO',5:'9 KHZ AM STEP',6:'MEMORY CHANNEL',7:'SLOW PROGRAM SCAN',8:'SLOW SCAN RANGE',9:'PROGRAM SCAN HOLD',10:'SCAN RESUME',11:'VISUAL SCAN RANGE',12:'BEEP VOLUME',13:'SIDETONE VOLUME',14:'RECORDER VOLUME',15:'VOICE UNIT VOLUME',16:'SPEAKER LAYOUT',17:'SWAP SPEAKERS',18:'HF RX ANTENNA',19:'S-METER SQUELCH',20:'RX EQUALISER',21:'TX EQUALISER',22:'TX FILTER WIDTH',23:'FINE TX POWER',24:'TIME-OUT TIMER',25:'TRANSVERTER DISPLAY',26:'TX HOLD AFTER TUNE',27:'TUNER IN LINE ON RX',28:'LINEAR AMP CONTROL',29:'MESSAGE PLAYBACK',30:'KEYING PRIORITY',31:'CW PITCH',32:'CW RISE TIME',33:'DOT DASH WEIGHT',34:'REVERSE WEIGHTING',35:'BUG KEY MODE',36:'AUTO CW IN SSB',37:'SSB TO CW SHIFT',38:'FSK SHIFT',39:'FSK POLARITY',40:'FSK TONE',41:'FM MIC GAIN',42:'SUB-TONE MODE',43:'AUTO REPEATER OFFSET',44:'1750 HZ TX HOLD',45:'DTMF',46:'TNC BAND',47:'TNC SPEED',48:'DCD SENSE BAND',49:'PACKET CLUSTER TUNE',50:'PACKET SETUP',51:'PF KEYS',52:'SPLIT TRANSFER',53:'ALLOW TRANSFER WRITE',54:'TX INHIBIT',55:'PACKET MODE',56:'COM PORT SPEED',57:'AUTO POWER OFF',58:'REMOTE HEAD FONT',59:'REMOTE HEAD CONTRAST',60:'REMOTE HEAD DISPLAY',61:'REPEATER FUNCTIONS',62:'SKY COMMAND'};
// sub-menus, by menu number and letter
const SUBN={'6A':'MEMORY VFO SPLIT','6B':'TUNE MEMORY CHANNEL','19A':'S-METER SQUELCH','19B':'SQUELCH HANG TIME','28A':'AMP DELAY HF','28B':'AMP DELAY 50 MHZ','28C':'AMP DELAY 144 MHZ','28D':'AMP DELAY 430 MHZ','28E':'AMP DELAY 1.2 GHZ','29A':'REPEAT PLAYBACK','29B':'REPEAT INTERVAL','45A':'DTMF MEMORY','45B':'DTMF SPEED','45C':'DTMF PAUSE','45D':'MIC REMOTE CONTROL','49A':'CLUSTER TUNE MODE','49B':'CLUSTER TUNE TONE','50A':'PACKET FILTER','50B':'PACKET INPUT LEVEL','50C':'PACKET OUTPUT MAIN','50D':'PACKET OUTPUT SUB','50E':'EXTERNAL TNC BAND','50F':'EXTERNAL TNC SPEED','51A':'FRONT PF KEY','51B':'MIC PF1 KEY','51C':'MIC PF2 KEY','51D':'MIC PF3 KEY','51E':'MIC PF4 KEY','61A':'REPEATER MODE','61B':'REPEATER TX HOLD','61C':'REMOTE CONTROL CODE','61D':'REMOTE CONTROL ANSWER','61E':'EXTERNAL REMOTE CONTROL','62A':'COMMANDER CALL SIGN','62B':'TRANSPORTER CALL SIGN','62C':'SKY COMMAND TONE','62D':'SKY COMMAND SPEED','62E':'SKY COMMAND MODE'};
const PFK=['VOICE1','VOICE2','RX MONI','DSP MONI','QUICK MR','QUICK MI','SPLIT','TF-SET','A/B','VFO/M','A=B','SCAN','M>VFO','M.IN','CW TUNE','CH1','CH2','CH3','FINE','CLR','CALL','CTRL','1MHZ','ANT 1/2','NB','N.R.','B.C.','A.N.'], TONES='67.0 71.9 74.4 77.0 79.7 82.5 85.4 88.5 91.5 94.8 97.4 100.0 103.5 107.2 110.9 114.8 118.8 123.0 127.3 131.8 136.5 141.3 146.2 151.4 156.7 162.2 167.9 173.8 179.9 186.2 192.8 203.5 210.7 218.1 225.7 233.6 241.8 250.3'.split(' ');
// what a setting means: a list to pick from, or a function
const LV=v=>v?v:'OFF', EQL=['OFF','HI BOOST','FORMANT','LO BOOST','CONVENT','USER'], BD=['1200 BPS','9600 BPS'], AMP=['OFF','1 FAST','2 SLOW'], PF=v=>v<63?'MENU '+String(v).padStart(2,'0'):PFK[v-63]||'OFF';
const VAL={0:LV,2:['500','1000'],8:v=>100*(v+1)+' HZ',10:['TIME','CARRIER'],11:['31 CH','61 CH','91 CH','181 CH'],12:LV,13:LV,14:LV,15:LV,'19B':['OFF','125 MS','250 MS','500 MS'],20:EQL,21:EQL,22:v=>(2+.2*v).toFixed(1)+' KHZ',24:['OFF','3 MIN','5 MIN','10 MIN','20 MIN','30 MIN'],'28A':AMP,'28B':AMP,'28C':AMP,'28D':AMP,'28E':AMP,'29B':v=>v+' SEC',31:v=>400+50*v+' HZ',32:['1 MS','2 MS','4 MS','6 MS'],33:v=>v?(2.4+v/10).toFixed(1):'AUTO',38:['170 HZ','200 HZ','425 HZ','850 HZ'],39:['NORMAL','INVERSE'],40:['1275 HZ','2125 HZ'],41:['LOW','MID','HIGH'],42:['BURST','CONTINU'],'45B':['SLOW','FAST'],'45C':v=>[100,250,500,750,1000,1500,2000][v]+' MS',46:['MAIN','SUB'],47:BD,48:['TNC BAND','MAIN+SUB'],'49A':['MANUAL','AUTO'],'49B':['OFF','MORSE','VOICE'],'50E':['MAIN','SUB'],'50F':BD,'51A':PF,'51B':PF,'51C':PF,'51D':PF,'51E':PF,56:v=>[4800,9600,19200,38400,57600][v]+(v>1?'':' BPS'),57:['OFF','60 MIN','120 MIN','180 MIN'],58:['FONT1','FONT2'],59:v=>v+1,60:['NEGATIVE','POSITIVE'],'61A':['OFF','LOCKED','CROSS'],'62C':v=>TONES[v],'62D':BD,'62E':['OFF','CLIENT','COMMANDR','T-PORTER']};
for(const k of ['6A','6B','19A','29A','45D','50A','61B','61D','61E']) VAL[k]=['OFF','ON'];
const value=(id,v)=>{ const t=VAL[id]; return String((typeof t==='function'?t(v):t?t[v]:v)??v); };
// the filter in use, from its position on the LO/WIDTH and HI/SHIFT knobs: message 65 says which kind, 6D the two positions
const HC=[1400,1600,1800,2000,2200,2400,2600,2800,3000,3400,4000,5000],LC=[10,50,100,200,300,400,500,600,700,800,900,1000];
const filt=(k,v)=>{ const h=v>>4,l=v&15; return k===2?`${[10,100,200,500][l]}-${[2500,3000,4000,5000][h]} HZ`:k===4?`${400+50*l} W${[50,80,100,150,200,300,400,500,600,1000,2000][h]}`:k===5?`WIDTH ${[250,500,1000,1500][v&15]}`:k===6?`${['1000','1700','2210','PSK'][h]} ${l?'WIDE':'NARROW'}`:`${LC[l]}-${HC[h]} HZ`; };
const ONOFF=new Set([1,3,4,5,7,9,17,18,23,25,26,27,30,34,35,36,37,43,44,52,53,54,55]), SUBS=new Set([6,19,28,29,45,49,50,51,61,62]);
const LEVEL={1:'VOX GAIN',3:'PROC LVL',4:'NB LEVEL',5:'AGC',6:'MIC GAIN',7:'CARRIER',8:'KEY SPEED',9:'TX POWER',10:'VOX DLY',11:'CW DLY',12:'TX MONI'}, SEL={1:'TONE FREQ',2:'CTCSS FREQ',3:'DCS CODE',4:'FINE STEP',5:'MHZ STEP',6:'OFFSET',11:'NOTCH LVL',18:'MEM GROUP',20:'SCAN GROUP'};
const INK=THEME.v('lcdink','#2a120c'), SEG={0:'abcdef',1:'bc',2:'abged',3:'abgcd',4:'fgbc',5:'afgcd',6:'afgedc',7:'abc',8:'abcdefg',9:'abcdfg','-':'g','_':'d',A:'abcefg',C:'adef',P:'abefg'};
let H=''; const seg=(id,s)=>{ H+=`<g id="L_${id}" class="sg">${s}</g>`; };
const tx=(x,y,s,z=15,o='')=>`<text x="${x}" y="${y}" font-size="${z}" font-weight="700" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" fill="${INK}" ${o}>${s}</text>`;
const inv=(x,y,s,w,h=17,z=14)=>`<rect x="${x-w/2}" y="${y-h+3}" width="${w}" height="${h}" rx="3" fill="${INK}"/><text x="${x}" y="${y}" font-size="${z}" font-weight="700" text-anchor="middle" font-family="Arial,Helvetica,sans-serif" fill="${THEME.v('lcd','#f6a551')}">${s}</text>`;
function digit(id,x,y,w,h,t){ const g=t*.16,m=y+h/2,K=(X,Y)=>`${(X+(y+h-Y)*.13).toFixed(1)},${Y.toFixed(1)}`,poly=(k,p)=>seg(id+k,`<polygon points="${p.map(q=>K(...q)).join(' ')}" fill="${INK}"/>`);
  const Hz=(Y,u)=>u===0?[[x+g,Y],[x+w-g,Y],[x+w-g-t,Y+t],[x+g+t,Y+t]]:u===2?[[x+g,Y],[x+w-g,Y],[x+w-g-t,Y-t],[x+g+t,Y-t]]:[[x+t*.6,Y],[x+t*1.2,Y-t/2],[x+w-t*1.2,Y-t/2],[x+w-t*.6,Y],[x+w-t*1.2,Y+t/2],[x+t*1.2,Y+t/2]];
  const V=(X,a,b,d,top)=>top?[[X,a+g],[X+d*t,a+g+t],[X+d*t,b-g-t*.5],[X+d*t*.5,b-g],[X,b-g-t*.3]]:[[X,b-g],[X+d*t,b-g-t],[X+d*t,a+g+t*.5],[X+d*t*.5,a+g],[X,a+g+t*.3]];
  poly('a',Hz(y,0)); poly('d',Hz(y+h,2)); poly('g',Hz(m,1)); poly('f',V(x,y,m,1,1)); poly('b',V(x+w,y,m,-1,1)); poly('e',V(x,m,y+h,1,0)); poly('c',V(x+w,m,y+h,-1,0)); }
const NM=13;
function build(){ H='';
  // main meter: two arched bars. y follows a shallow arc
  const arc=(x,y0)=>y0+((x-150)/118)**2*13;
  [['S',22],['1',46],['3',71],['5',95],['7',119],['9',143],['20',183],['40',222],['60dB',262]].forEach(([s,x])=>seg('scale',tx(x,arc(x,20),s,12,`transform="rotate(${((x-150)*.11).toFixed(1)} ${x} ${arc(x,20)})"`)));
  for(let i=0;i<30;i++){ const x=34+i*7.8,y=arc(x,i<15?33:29),a=((x-150)*.11).toFixed(1); seg('m'+i,`<rect x="${x}" y="${y}" width="6.2" height="${i<15?9:13}" fill="${INK}" transform="rotate(${a} ${x} ${y})"/>`); }
  [['PWR',20],['10',74],['25',119],['50',163],['100W',240]].forEach(([s,x])=>seg('scale',tx(x,arc(x,58),s,11,`transform="rotate(${((x-150)*.11).toFixed(1)} ${x} ${arc(x,58)})"`)));
  for(let i=0;i<30;i++){ const x=42+i*7.4,y=arc(x,74),a=((x-150)*.11).toFixed(1); seg('n'+i,`<rect x="${x}" y="${y}" width="5.8" height="9" fill="${INK}" transform="rotate(${a} ${x} ${y})"/>`); }
  seg('alc',tx(22,arc(22,72),'ALC',11)); seg('swr',tx(20,arc(20,86),'SWR',11)); seg('comp',tx(24,arc(24,100),'COMP',11));
  seg('filt',`<path d="M78,110 Q100,105 122,104 M178,104 Q200,105 222,110" stroke="${INK}" stroke-width="1.6" fill="none"/>`+tx(150,109,'FILTER',13));
  seg('atrx',inv(42,144,'RX',26)); seg('at',tx(68,144,'AT',17)); seg('attx',inv(94,144,'TX',26)); seg('ext',inv(138,144,'EXT',36)); seg('ant',tx(180,144,'ANT',17)); seg('ant1',inv(206,144,'1',15)); seg('ant2',inv(223,144,'2',15)); seg('auto',tx(272,135,'AUTO',16));
  seg('mhz',tx(311,23,'MHz',16)); seg('alt',tx(309,43,'ALT',16)); seg('mch',tx(314,64,'M.CH',16,'font-style="italic"'));
  seg('mc2',tx(277,90,'2',15,'font-style="italic"')); seg('mc1',tx(274,108,'1',15,'font-style="italic"')); digit('mca',284,78,17,30,4.2); digit('mcb',310,78,17,30,4.2);
  for(const [p,x] of [['',0],['s',540]]){ seg(p+'ptt',inv(358+x,23,'PTT',36,18,15)); seg(p+'ctrl',`<rect x="${340+x}" y="29" width="36" height="16" rx="3" fill="none" stroke="${INK}" stroke-width="2"/>`+tx(358+x,42,'CTRL',12)); seg(p+'att',tx(400+x,23,'ATT',16)); seg(p+'tnc',tx(401+x,42,'TNC',16)); seg(p+'pre',tx((p?443:439)+x,23,'PRE',16)); seg(p+'plus',tx((p?437:434)+x,43,'+',20)); seg(p+'minus',`<rect x="${(p?442:440)+x}" y="37" width="10" height="2.6" fill="${INK}"/>`); seg(p+'dcs',tx((p?485:480)+x,23,'DCS',16)); seg(p+'rev',tx((p?481:480)+x,42,'(R)',15)); seg(p+'ct',tx((p?522:509)+x,23,'C',16)); seg(p+'t',tx((p?536:523)+x,23,'T',16)); seg(p+'nr',tx((p?569:682)+x,23,'N.R.',16)); seg(p+'nr1',inv((p?593:704)+x,23,'1',14)); }
  seg('nr2',inv(720,23,'2',14)); seg('agc',tx(518,42,'AGC',16)); seg('mbc',tx(545,23,'M.',16)); seg('bc',tx(570,23,'B.C.',16)); seg('nb',tx(559,42,'NB',16)); seg('an',tx(622,23,'A.NOTCH',15)); seg('fine',tx(601,42,'FINE',16)); seg('eq',tx(660,42,'EQ',16)); seg('eqt',inv(681,42,'T',14)); seg('eqr',inv(697,42,'R',14)); seg('star',tx(720,42,'★',15));
  seg('trace',tx(773,23,'TRACE',16)); seg('trr',inv(810,23,'R',14)); seg('pct',tx(772,42,'P.C.T.',16)); seg('split',tx(773,60,'SPLIT',17));
  ['A','B','M'].forEach((c,i)=>{ const y=78+i*17; seg('v'+c,tx(771,y,c,16)); seg('l'+c,`<path d="M749,${y-6} l12,-6 v12 z" fill="${INK}"/>`); seg('r'+c,`<path d="M793,${y-6} l-12,-6 v12 z" fill="${INK}"/>`); });
  digit('d0',338,50,22,58,6.6); for(let i=1;i<9;i++) digit('d'+i,374+(i-1)*46.4,50,32,58,6.8);
  for(const [i,x] of [[0,367],[3,504],[6,643]]) seg('p'+i,`<circle cx="${x}" cy="106" r="4" fill="${INK}"/>`);
  seg('satl',`<g transform="rotate(-20 850 27)"><ellipse cx="850" cy="27" rx="20" ry="11" fill="${INK}"/><text x="850" y="31.5" font-size="12" font-weight="700" text-anchor="middle" font-family="Arial" fill="${THEME.v('lcd','#f6a551')}">SATL</text></g><circle cx="832" cy="42" r="3" fill="${INK}"/><circle cx="868" cy="11" r="3" fill="${INK}"/>`);
  seg('smch',tx(851,64,'M.CH',16,'font-style="italic"')); seg('smc2',tx(812,90,'2',15)); seg('smc1',tx(810,108,'1',15)); digit('sma',820,78,15,30,4); digit('smb',844,78,15,30,4);
  seg('xit',tx(942,60,'XIT',17)); seg('rit',tx(985,60,'RIT',17)); seg('pkt',tx(1165,23,'PKT',16)); seg('pc',tx(1168,42,'PC',16));
  seg('ss',tx(1027,54,'S',11)); for(let i=0;i<16;i++){ const x=1034+i*6.6,h=5+i*1.25; seg('t'+i,`<path d="M${x},${59-i*.35} l3,${-h} h4.6 l-3,${h} z" fill="${INK}"/>`); }
  digit('e0',868,68,14,40,4.8); for(let i=1;i<9;i++) digit('e'+i,898+(i-1)*36,68,24,40,5);
  for(const [i,x] of [[0,891],[3,998],[6,1106]]) seg('q'+i,`<circle cx="${x}" cy="107" r="3.2" fill="${INK}"/>`);
  seg('flk',inv(731,145,'F',15)); seg('lock',tx(762,145,'LOCK',17)); seg('alk',inv(793,145,'A',15));
  for(const [k,x0,n] of [['x',306,NM],['y',831,NM]]) for(let c=0;c<n;c++) for(let i=0;i<5;i++) for(let j=0;j<7;j++) H+=`<rect id="L_${k}${c*5+i}_${j}" class="sg dt" x="${(x0+c*24.4+i*4.25).toFixed(2)}" y="${(119+j*4.45).toFixed(2)}" width="3.8" height="4.05" fill="${INK}"/>`;
  return THEME.attr(`<svg class="lcd" viewBox="0 0 1197 157" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg">${H}</svg>`); }
// big characters use a double-width cell so that mode names look right
let el=null,on=new Map(),tick=0;
function bind(root){ el=root; on.clear(); }
const set=(id,v)=>{ v=!!v; if(on.get(id)===v) return; on.set(id,v); for(const e of el.querySelectorAll(`#L_${id}`)) e.classList.toggle('on',v); };
const num=(p,i,c)=>{ const s=SEG[c]||''; for(const k of 'abcdefg') set(p+i+k,s.includes(k)); };
const dots=(k,s,n)=>{ s=s.toUpperCase(); for(let c=0;c<n;c++){ const g=F5[s[c]]||F5[' ']; for(let i=0;i<5;i++){ const v=parseInt(g.substr(i*2,2),16); for(let j=0;j<7;j++) set(`${k}${c*5+i}_${j}`,v>>j&1); } } };
// shop-window demonstration: the firmware only sets a bit, the panel does the show. Our own whale, on both dot displays at once
const WHALE=['#.#......#........','.##.....##........','..##..########....','...#########.###..','....###########...','.....#...###......'];
function show(ms){ const W=2*NM*5,p=ms%5200/5200,x=Math.round(-20+p*(W+24)),y=Math.round(7-7*Math.abs(Math.sin(p*Math.PI*3))); for(let c=0;c<W;c++) for(let j=0;j<7;j++){ const u=c-x,v=j-y,sea=j===6&&(c+Math.floor(ms/160))%4<2; set(`${c<NM*5?'x':'y'}${c%(NM*5)}_${j}`,sea||(WHALE[v]?.[u]==='#')); } }
function freq(p,dot,f,raw){ let d=Array(9).fill(' '); if(raw) d=[...raw.padEnd(9)].slice(0,9); else if(f){ const s=String(Math.floor(f/10)).padStart(9,'0'); let lead=true; for(let i=0;i<9;i++){ if(s[i]!=='0'||i>=3) lead=false; d[i]=lead?' ':s[i]; } }
  d.forEach((c,i)=>num(p,i,c)); const any=!!f||!!raw; set(dot+'0',!raw&&f>=1e9); set(dot+'3',any); set(dot+'6',any); }
let was='',t0=0; const scroll=(s,n)=>{ if(s!==was){ was=s; t0=tick; } if(s.length<=n) return s; const t=s+'   ',o=Math.max(0,Math.floor((tick-t0)/8)%(t.length+12)-12); return (t+t).substr(o,n); };
// P: {code: Uint8Array}, st: {on, func}
function draw(P,st){ tick++; const b=(k,i=0)=>P[k]&&P[k].length>i?P[k][i]:0, w=k=>P[k]&&P[k].length>3?((P[k][0]<<24|P[k][1]<<16|P[k][2]<<8|P[k][3])>>>0):0, s=(k,o=0)=>P[k]?String.fromCharCode(...P[k].subarray(o)).replace(/[^\x20-\x7e]/g,' '):'';
  const A=st.on; const S=(i,v)=>set(i,A&&v);
  const f=w(0x3f),g=w(0x8f),sat=b(0x35)===3,menu=A&&b(0x66)===12,mem=b(0x35)===4,x51=b(0x51),x52=b(0x52),x30=b(0x30),x31=b(0x31),x32=b(0x32),x33=b(0x33),x34=b(0x34),x37=b(0x37),x38=b(0x38),x39=b(0x39),x80=b(0x80),x81=b(0x81),tx=x51&12,ent=P[0x3d]&&st.entry;
  S('scale',1); const mv=Math.round(b(0x53)*30/16),nv=Math.round(b(0x53,1)*30/16),pk=x39&3; for(let i=0;i<30;i++){ S('m'+i,i<mv); S('n'+i,tx&&i<nv); } S('alc',tx&&pk===1); S('swr',tx&&pk===3); S('comp',tx&&pk===2); S('filt',b(0x65));
  S('at',b(0x48)?tick>>4&1:x38&8); S('attx',x38&8); S('atrx',x38&32); S('ant',x38&3); S('ant1',x38&1); S('ant2',x38&2); S('auto',x38&128); S('ext',x38&4);
  S('mhz',x37&1); S('alt',x32&16); S('fine',x37&2); S('pc',st.pc); const dx=b(0x67)===13; S('pct',dx); S('pkt',x37&16);
  const ch=s(0x3c),cn=x30&4||b(0x64)===2?b(0x3e)<<8|b(0x3e,1):-1; S('mch',cn>=0||ch.trim()); S('mc1',cn>=100&&cn<200); S('mc2',cn>=200); let m2=cn>=0?String(cn%100).padStart(2,'0'):ch; num('mc','a',A?m2[0]:' '); num('mc','b',A?m2[1]:' ');
  S('ptt',x32&1); S('ctrl',x32&2); S('sptt',x32&4); S('sctrl',x32&8); S('att',x30&2); S('pre',x30&1); S('satt',x80&2); S('spre',x80&1); S('tnc',!(x80&8)&&P[0x80]); S('stnc',x80&8);
  for(const [p,v] of [['',x31],['s',x81]]){ S(p+'t',v&1); S(p+'ct',(v&3)===3); S(p+'dcs',v&4); S(p+'plus',v&16); S(p+'minus',v&32); S(p+'rev',b(p?0x90:0x40)&16); }
  S('nr',x33&3); S('nr1',x33&1); S('nr2',x33&2); S('snr',x33&4); S('snr1',x33&4); S('bc',x33&8); S('mbc',x33&16); S('an',x33&128); S('agc',x34&1); S('rit',x34&4); S('xit',x34&8); S('flk',x34&16); S('alk',x34&32); S('lock',x34&48); S('trace',sat&&x34&64); S('trr',sat&&x34&128);
  S('nb',x38&64); S('eq',x33&96); S('eqt',x33&32); S('eqr',x33&64); S('star',0); S('satl',sat);
  const rv=b(0x35),spl=rv===0x13||rv===0x12||b(0x36)===0x12&&!sat; S('split',spl); const rx=spl?(b(0x36)===0x12?2:1):rv; 
  S('vA',menu?(rv&3)===1:rx===1||spl); S('vB',menu?(rv&3)===2:rx===2||spl);   /* in menu mode 35 carries the menu set */ S('vM',mem&&!menu); S('lA',!menu&&rx===1); S('rA',!menu&&(spl?rx===2:rx===1)); S('lB',!menu&&rx===2); S('rB',!menu&&(spl?rx===1:rx===2)); S('lM',mem&&!menu); S('rM',mem&&!menu);
  freq('d','p',A?f:0,A&&ent?s(0x3d).replace(/-/g,'-'):null);
  const offs=x34&12?s(0x8d):''; if(offs.trim()&&A){ const o=offs.trim(); freq('e','q',0,((o[0]==='-'?'-':'')+o.replace(/\D/g,'').slice(0,4)).padStart(9)); S('q0',0); S('q3',0); S('q6',1); } else freq('e','q',A?g:0);
  const sc=s(0x8c); S('smch',sc.trim()); num('sm','a',A?sc[0]:' '); num('sm','b',A?sc[1]:' '); S('smc1',0); S('smc2',0); S('ss',g); for(let i=0;i<16;i++) S('t'+i,i<b(0x56));
  let L='',R=''; if(A){ const md=P[0x6c]?MODE[b(0x6c)]||'':'',sm=P[0xbc]?MODE[b(0xbc)]||'':'',nm=P[0x62]&&P[0x62].length>4?s(0x62,1).trim():''; L=f?md.padEnd(4)+(nm?' '+nm:''):''; R=g?sm:'';
    if(b(0x6f)) R='SCAN'; const sel=b(0x66),lv=b(0x67),v=b(0x6e);
    if(menu){ const n=b(0xc0),u=b(0xc0,1),c=b(0xc1); const id=n+(u?String.fromCharCode(64+u):''),t=id==='62A'||id==='62B'?s(0x78).trim():id==='61C'?[...(P[0x79]||[])].join(''):ONOFF.has(n)&&!u?(c?'ON':'OFF'):value(id,c); L=`${String(n).padStart(2,'0')}${u?String.fromCharCode(64+u):' '} ${SUBS.has(n)&&!u?'PUSH SUB':t}`; R=scroll(SUBN[id]||MENU[n]||'MENU',NM); }
    else if(dx) R=P[0x76]?scroll((s(0x76).trim()+'  '+s(0x77).replace(/\s+/g,' ').trim()),NM):'';
    else if(lv&&LEVEL[lv]){ R=LEVEL[lv]+' '+(lv===9?v/2:lv===8?v+10:lv===10||lv===11?(v?v*(lv===10?150:50):'FULL'):v); } else if(sel===6){ R='OFFSET '+((b(0x71)<<8|b(0x71,1))*.05).toFixed(2); } else if(sel===7) R='MEMORY IN'; else if(SEL[sel]) R=SEL[sel]+' '+v; else if(b(0x65)) R=filt(b(0x65),b(0x6d)); }
  if(A&&st.msg){ L=st.msg; R=''; }
  // held keys at power-on: 1 checksum, 2 auto-mode editor, 3 full reset, 4 partial reset. Wording is ours
  const ask=A?b(0x64):0; if(ask===1){ L='CHECKSUM'; R=s(0x3d).trim(); } else if(ask===2) R='AUTO MODE '+(cn>0?cn:''); else if(ask===3){ L='FULL RESET?'; R='YES: A=B'; } else if(ask===4){ L='PART RESET?'; R='YES: A/B'; }
  // the message recorder. 1-3 a voice channel, 5-7 a Morse channel ready to record, 8 Morse being recorded, 4 and 9 playing
  const rec=A&&!ask?b(0x69):0,left=b(0x6b); if(rec===4||rec===9){ L='PLAYING'; R=[...P[0x6a]||[]].filter(x=>x).map(x=>'CH'+x).join('>'); } else if(rec===8){ L='RECORDING'; R='CLR = DONE'; } else if(rec>4){ L='REC CH'+(rec-4); R='USE PADDLE'; } else if(rec){ L=(left?'RECORDING':'REC')+' CH'+rec; R=left?left+' SEC LEFT':'HOLD '+rec; }
  if(A&&st.demo) return show(performance.now()); dots('x',L,NM); dots('y',R,NM); }
return {build,bind,draw,MODE,value,filt}; })();
