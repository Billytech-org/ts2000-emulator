"""Make engine/voice.h: the word list of the voice unit, spoken by espeak-ng and squeezed with linear prediction (LPC), as voice chips did it.
   python3 tools/mkvoice.py [espeak-ng path] [data path]      needs numpy, scipy. The words follow the operating manual; the sound is not Kenwood's."""
import sys,subprocess,io,pathlib,wave
import numpy as np
from scipy.signal import resample_poly,lfilter
ES=sys.argv[1] if len(sys.argv)>1 else 'espeak-ng'; DATA=['--path='+sys.argv[2]] if len(sys.argv)>2 else []
FS,HOP,WIN,P=12000,160,360,12   # chosen by letting a speech recogniser listen to 80 random frequencies: 3 % of the words wrong
W={0x06+i:c+'.' for i,c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}
W|={0x70+i:w for i,w in enumerate('zero one two three four five six seven eight nine'.split())}
W|={0x52:'high',0x53:'middle',0x54:'low',0x57:'enter',0x60:'megahertz',0x64:'dee bee',0x65:'dash',0x67:'open',0x68:'channel',0x6a:'menu',0x6b:'on',0x6c:'off',0x7a:'point',0x7b:'V F O',0x7c:'M R',0x7e:'call'}
def say(t):
    b=subprocess.run([ES,*DATA,'-v','en-us','-s','165','-p','40','--stdout',t],capture_output=True,check=True).stdout; i=b.index(b'data')+8; x=np.frombuffer(b[i:len(b)-(len(b)-i)%2],'<i2')/32768; x=resample_poly(x,80,147)
    e=np.convolve(x**2,np.ones(120)/120,'same'); on=np.flatnonzero(e>e.max()*2e-4); return x[max(0,on[0]-60):on[-1]+240]
def lpc(x):
    r=np.correlate(x,x,'full')[len(x)-1:len(x)+P]; r[0]=r[0]*1.0002+1e-9; a=np.zeros(P+1); a[0]=1; e=r[0]; k=np.zeros(P)
    for i in range(1,P+1):
        q=-(r[i]+a[1:i]@r[i-1:0:-1])/e; k[i-1]=q; a[1:i+1]=a[1:i+1]+q*np.r_[a[i-1:0:-1],1]; e*=1-q*q
    return k,np.sqrt(max(e,1e-12)/len(x)*2.5)   # 2.5: what the window takes away
def period(x):
    x=x-x.mean(); y=lfilter([1],[1,-.8],x); n=np.dot(y,y)+1e-9; L=range(90,200); c=[np.dot(y[l:],y[:-l])/np.sqrt(np.dot(y[l:],y[l:])*np.dot(y[:-l],y[:-l])+1e-12) for l in L]; m=max(c)
    if m<.55: return 0
    return next(l for l,v in zip(L,c) if v>.93*m)
out=[]; idx=[]
for code,t in sorted(W.items()):
    x=say(t); x=np.r_[np.zeros(80),x,np.zeros(WIN)]; y=lfilter([1,-.9],[1],x); start=len(out)//(P+2)
    for i in range(0,len(x)-WIN,HOP):
        s=y[i:i+WIN]; k,g=lpc(s*np.hamming(WIN)); p=period(np.r_[x[max(0,i-200):i+WIN+200]]) if np.sqrt(np.mean(x[i:i+WIN]**2))>.004 else 0
        out+=[p,int(np.clip(round(20*np.log10(g+1e-9)*2+200),0,255)),*[int(np.clip(round(np.arcsin(np.clip(v,-.9995,.9995))*254/np.pi),-127,127))&255 for v in k]]
    idx.append((code,start,len(out)//(P+2)-start))
n=len(out)//(P+2); print(len(idx),'words,',n,'frames,',round(n*HOP/FS,1),'s,',len(out),'bytes')
h=f'/* Made by tools/mkvoice.py: words spoken by espeak-ng, squeezed with linear prediction. Do not edit. */\n#define VO_ORD {P}\n#define VO_HOP {HOP}\nstatic const unsigned short voidx[][3]={{'+','.join('{%d,%d,%d}'%i for i in idx)+'};\nstatic const unsigned char vodat[]={'
for i in range(0,len(out),32): h+='\n'+','.join(map(str,out[i:i+32]))+','
(pathlib.Path(__file__).resolve().parent.parent/'engine/voice.h').write_text(h+'\n};\n')
