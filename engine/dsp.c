/* Our own signal processor for the emulated radio. Kenwood's DSP programs are not in the updater, so this is written from scratch.
   It takes its orders from the words the real firmware writes to the two DSPs (table in docs/HOW_IT_WORKS.md) and gives back
   what the firmware reads: signal strength, squelch noise. Radio in: up to 4 IQ streams and 20 single stations at once. Radio out: one transmitter, 24 kHz IQ. */
#include "machine.h"
#include "dsp.h"
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define IFR 24000            /* receiver IF rate, complex */
#define AFR 12000            /* audio rate; the firmware's beep pitches show that Kenwood's DSP1 uses 12 kHz too */
#define PI2 6.283185307179586
typedef struct { float r,i; } cf;
#define W1(a) dspmem[0][a]
#define W2(a) dspmem[1][a]
static inline float db2a(float db){ return powf(10.f,db/20.f); }
#define DBM0 -10.f           /* amplitude 1.0 */
static u32 rs=0x1234567; static inline float rnd(void){ rs^=rs<<13; rs^=rs>>17; rs^=rs<<5; return (s32)rs*4.656612873e-10f; }
static inline float gauss(void){ return (rnd()+rnd()+rnd())*1.0f; }   /* variance 1 */
/* ---- radio in ---- */
#define NS 21                /* stations: 0-15 the page's, 16-19 other emulators, 20 our own transmitter */
typedef struct { int on,rate,len,live; u32 pos,wr; double fc; float gain; float*buf; } Stream;
typedef struct { int on,mode,len,live; u32 pos,wr; double f,ph; float amp,tone; double tph; float*buf; float hb[63]; int hp; float pe,z1; cf bb; } Station;
static Stream st[4]; static Station sn[NS];
typedef struct { double df; int rate,n; cf*h; double ph; } Tune;
/* ---- receivers ---- */
typedef struct { double f; Tune t[4]; double sp[NS]; cf h24[64]; int hp; cf x12[1024]; int xp; cf flt[1024]; int nf; u32 fk;
  float agc,env,pwr,noise,s_dbm; cf last; float fmlp[64]; float de,hpz,hpz2; float fhist[64]; int fhp; float ahist[256]; int ap; float af[256]; u32 ak; float dc;
  float lms[64],lx[256]; int lp; float bl[64],bx[256]; int bp; float nz1,nz2;
  double gt[3][2]; float tlp[3]; int gn; float gp; int tone_ok,hold; float tl; float dlp[2],ddc,dph; int db,dgo,dage,dcs_ok; u32 dsh; float pkt,d2[2]; float mute; } Rx;
static Rx rx[2]; static struct { int open[2],tx,cwkey,cwmode; float floor; } ct;
static float half[33], fmw[65], fmn[65]; static int ready;
static void lowpass(float*h,int n,float fc){ float s=0; for(int k=0;k<n;k++){ float x=k-(n-1)/2.f,w=.42f-.5f*cosf(PI2*k/(n-1))+.08f*cosf(2*PI2*k/(n-1)); h[k]=(x==0?2*fc:sinf(PI2*fc*x)/(3.14159265f*x))*w; s+=h[k]; } for(int k=0;k<n;k++)h[k]/=s; }
static void init(void){ if(ready)return; ready=1; lowpass(half,33,5200.f/IFR); lowpass(fmw,65,7000.f/IFR); lowpass(fmn,65,4000.f/IFR); ct.floor=-121; for(int r=0;r<2;r++){ rx[r].agc=1; rx[r].mute=0; } }
/* one IF sample from an IQ stream: a filter tuned to the wanted frequency, evaluated only at the output rate */
static cf pick(Stream*s,Tune*t,double f){ int D=s->rate/IFR; double df=f-s->fc; if(fabs(df)>s->rate*.5-1000||!s->len)return (cf){0,0};
  if(t->df!=df||t->rate!=s->rate){ if(t->rate!=s->rate){ free(t->h); t->n=20*D+1; t->h=malloc(t->n*sizeof(cf)); t->rate=s->rate; } t->df=df; float*l=malloc(t->n*4); if(D==1){ memset(l,0,t->n*4); l[t->n/2]=1; } else lowpass(l,t->n,9500.f/s->rate); double w=PI2*df/s->rate; for(int k=0;k<t->n;k++)t->h[k]=(cf){l[k]*cosf(fmod(w*k,PI2)),l[k]*sinf(fmod(w*k,PI2))}; free(l); }
  float a=0,b=0; int p=(int)((s->pos)%s->len); const float*x=s->buf; const cf*h=t->h; int n=t->n,k=0; while(k<n){ int m=p+1<n-k?p+1:n-k; const float*q=x+2*p; for(int j=0;j<m;j++,q-=2){ a+=h[k+j].r*q[0]-h[k+j].i*q[1]; b+=h[k+j].r*q[1]+h[k+j].i*q[0]; } k+=m; p=s->len-1; }
  t->ph=fmod(t->ph+PI2*df*D/s->rate,PI2); float c=cosf(t->ph),d=-sinf(t->ph); return (cf){(a*c-b*d)*s->gain,(a*d+b*c)*s->gain}; }
/* one baseband sample of a single station */
static void station(Station*s){ float a=0; if(s->mode==20)return; if(s->mode==21){ s32 have=s->wr-s->pos; if(have<=0)s->live=2; else if(have>=5000)s->live=1;   /* ran dry: wait for a fifth of a second before going on */
    if(have>0&&s->live==1){ u32 p=s->pos++%s->len; s->bb=(cf){s->buf[2*p],s->buf[2*p+1]}; } else s->bb=(cf){0,0}; return; }   /* 20: our own signal, 21: ready-made IQ */ if(s->live){ if((s32)(s->wr-s->pos)>0){ a=s->buf[s->pos%s->len]; s->pos++; } } else if(s->len){ a=s->buf[s->pos]; if(++s->pos>=(u32)s->len)s->pos=0; }
  float tn=0; if(s->tone>0){ s->tph=fmod(s->tph+PI2*s->tone/IFR,PI2); tn=sinf(s->tph); }
  switch(s->mode){ case 4: case 0: { if(a>9){ s->bb=(cf){0,0}; s->pe=0; break; }   /* 99 in the sound buffer = carrier off */ float e=(a-.94f*s->pe)*3.2f; s->pe=a; if(e>1)e=1; if(e<-1)e=-1; s->z1+=.55f*(e-s->z1); s->ph=fmod(s->ph+PI2*((s->mode?4200:2100)*s->z1+(s->mode?600:350)*tn)/IFR,PI2); s->bb=(cf){cosf(s->ph),sinf(s->ph)}; break; }
    case 5: s->bb=(cf){.5f*(1+.8f*a),0}; break; case 3: case 7: s->z1+=.03f*(a-s->z1); s->bb=(cf){s->z1,0}; break;
    default: { s->hb[s->hp]=a; float q=0; for(int k=1;k<=31;k+=2){ q+=(s->hb[(s->hp-31+k+126)%63]-s->hb[(s->hp-31-k+126)%63])*(.6366f/k)*(.54f+.46f*cosf(3.14159f*k/32)); } float i=s->hb[(s->hp-31+63)%63]; s->hp=(s->hp+1)%63; s->bb=(cf){i,s->mode==1?q:-q}; } } }
/* FSK: word 8B bit 1 high tone, bits 2-3 shift (menus 38 and 40) */
static float fsk_mark(void){ return W1(0x8b)&2?2125:1275; } static float fsk_shift(void){ static const short S[4]={170,200,425,850}; return S[W1(0x8b)>>2&3]; }
/* ---- filters set by DSP word 84 ---- */
static const float SH[13]={1400,1400,1600,1800,2000,2200,2400,2600,2800,3000,3400,4000,5000},SL[12]={10,50,100,200,300,400,500,600,700,800,900,1000},CWW[12]={80,50,80,100,150,200,300,400,500,600,1000,2000},FSW[5]={500,250,500,1000,1500},AH[5]={2500,2500,3000,4000,5000},AL[4]={10,100,200,500};
float dsp_pitch(void){ return 400+50*(W1(0x8b)>>8&15); }
/* packet filter (menu 50A): four centres, narrow and wide. The centres are in the manual, the widths are our guess */
static void band(int mode,float*lo,float*hi){ u16 v=W1(0x84); int a=v&15,b=v>>4&15; if(v&0x1000){ static const float C[4]={1000,1700,2210,1000},W[4][2]={{200,500},{1100,1500},{400,800},{100,200}}; int k=(a-1)>>1&3; *lo=C[k]-W[k][!(a&1)]/2; *hi=C[k]+W[k][!(a&1)]/2; } else if(mode==3||mode==7){ float c=(v>>8)==2?400+50*b:dsp_pitch(),w=(v>>8)==2?CWW[a>11?11:a]:600; *lo=c-w/2; *hi=c+w/2; } else if(mode==6||mode==9||mode==8){ float w=(v>>8)==4?FSW[a>4?4:a]:500,c=fsk_mark()+fsk_shift()/2; *lo=c-w/2; *hi=c+w/2; } else if(mode==5){ *lo=(v>>8)==1?AL[b>3?3:b]:100; *hi=(v>>8)==1?AH[a>4?4:a]:3000; } else { *lo=SL[b>11?11:b]; *hi=SH[a>12?12:a]; } if(*lo<10)*lo=10; }
static void design(Rx*r,int mode,int lower){ float lo,hi; band(mode,&lo,&hi); int am=mode==5; float a=am?-hi:lower?-hi:lo,b=am?hi:lower?-lo:hi; int n=(b-a)<350?801:401; float l[1024]; lowpass(l,n,(b-a)/2/AFR); float w=PI2*(a+b)/2/AFR; for(int k=0;k<n;k++){ float p=fmodf(w*k,PI2); r->flt[k]=(cf){l[k]*cosf(p),l[k]*sinf(p)}; } r->nf=n; }
static void adesign(Rx*r,int mode){ float lo,hi,a[256],b[256]; band(mode,&lo,&hi); if(hi>5400)hi=5400; if(lo<250&&mode==4)lo=250; lowpass(a,201,hi/AFR); lowpass(b,201,lo/AFR); for(int k=0;k<201;k++)r->af[k]=a[k]-b[k]; }
/* least-mean-square predictor: what can be predicted is tone, what cannot is noise */
static float predict(float*w,float*h,int*p,float x,int n,int delay,float mu){ h[*p]=x; float y=0,e2=1e-9f; for(int k=0;k<n;k++){ float v=h[(*p-delay-k+512)&255]; y+=w[k]*v; e2+=v*v; } float e=(x-y)*mu/e2; for(int k=0;k<n;k++)w[k]=w[k]*.99995f+e*h[(*p-delay-k+512)&255]; *p=(*p+1)&255; return y; }
static float notch(Rx*r,float x,float f){ float w=PI2*f/AFR,R=.96f,c=2*cosf(w),y=x+r->nz1; r->nz1=-c*x+c*R*y+r->nz2; r->nz2=x-R*R*y; return y; }
static const float CTC[39]={67.0,71.9,74.4,77.0,79.7,82.5,85.4,88.5,91.5,94.8,97.4,100.0,103.5,107.2,110.9,114.8,118.8,123.0,127.3,131.8,136.5,141.3,146.2,151.4,156.7,162.2,167.9,173.8,179.9,186.2,192.8,203.5,210.7,218.1,225.7,233.6,241.8,250.3,1750};
/* DCS: 23-bit Golay word, 134.4 bits a second, lowest bit first */
u32 dcs_word(int code){ u32 d=0x800|(code&0x1ff),c=d; for(int i=0;i<12;i++)c=c&1?(c>>1)^(0xC75>>1):c>>1; return c<<12|d; }
static const short DCS[104]={023,025,026,031,032,036,043,047,051,053,054,065,071,072,073,074,0114,0115,0116,0122,0125,0131,0132,0134,0143,0145,0152,0155,0156,0162,0165,0172,0174,0205,0212,0223,0225,0226,0243,0244,0245,0246,0251,0252,0255,0261,0263,0265,0266,0271,0274,0306,0311,0315,0325,0331,0332,0343,0346,0351,0356,0364,0365,0371,0411,0412,0413,0423,0431,0432,0445,0446,0452,0454,0455,0462,0464,0465,0466,0503,0506,0516,0523,0526,0532,0546,0565,0606,0612,0624,0627,0631,0632,0654,0662,0664,0703,0712,0723,0731,0732,0734,0743,0754};
static void dcsdet(Rx*r,float hz,int idx){ for(int j=0;j<2;j++){ r->dlp[j]+=.09f*(hz-r->dlp[j]); hz=r->dlp[j]; } r->ddc+=.0004f*(hz-r->ddc); int b=hz>r->ddc; r->dph+=134.4f/AFR; if(b!=r->db){ r->db=b; float e=r->dph-(int)(r->dph); if(e>.5f)e-=1; r->dph-=e*.25f; } if(r->dph>=1)r->dph-=1,r->dgo=0; if(r->dph>=.5f&&!r->dgo){ r->dgo=1; r->dsh=(r->dsh>>1|(u32)b<<22)&0x7fffff; if(__builtin_popcount(r->dsh^dcs_word(DCS[idx>103?103:idx]))<=1)r->dage=4100; }   /* good for two words, then it must be heard again */
  if(r->dage>0)r->dage--; r->dcs_ok=r->dage>0; }
static void tonedet(Rx*r,float hz,int idx){ static const int N=4800; double c; for(int j=0;j<3;j++){ r->tlp[j]+=.14f*(hz-r->tlp[j]); hz=r->tlp[j]; }   /* keep speech out */ r->gp+=hz*hz; for(int j=0;j<3;j++){ int i=idx-1+j; if(i<0||i>37)continue; c=2*cos(PI2*CTC[i]/AFR); double s=hz+c*r->gt[j][0]-r->gt[j][1]; r->gt[j][1]=r->gt[j][0]; r->gt[j][0]=s; }
  if(++r->gn>=N){ double p[3]={0,0,0}; for(int j=0;j<3;j++){ int i=idx-1+j; if(i>=0&&i<=37){ c=2*cos(PI2*CTC[i]/AFR); p[j]=r->gt[j][0]*r->gt[j][0]+r->gt[j][1]*r->gt[j][1]-c*r->gt[j][0]*r->gt[j][1]; } r->gt[j][0]=r->gt[j][1]=0; } float a=2*sqrt(p[1]>0?p[1]:0)/N; int ok=a>100&&p[1]>p[0]&&p[1]>p[2]&&p[1]*2/(r->gp*N+1)>.35; r->tl=a; if(ok){r->tone_ok=1;r->hold=1;} else if(r->hold)r->hold=0; else r->tone_ok=0; r->gn=0; r->gp=0; } }
/* DSP mode digit to CAT mode number. The 430 MHz and 1.2 GHz sections turn the spectrum over, so the firmware swaps the sidebands there and calls FM 9 */
static int catmode(int d,double f){ static const u8 N[16]={2,1,2,7,3,5,4,9,6,4,2,2,2,2,2,2},I[16]={2,2,1,3,7,5,4,6,9,4,2,2,2,2,2,2}; return (f>3e8?I:N)[d&15]; }
static int is_fm(int m){ return m==4||m==0; }
static int is_lower(int m){ return m==1||m==7||m==6; }
/* where the filter sits: a CW or FSK signal on the displayed frequency must come out at the pitch */
static double bfo(int m){ return m==3?dsp_pitch():m==7?-dsp_pitch():m==6?-fsk_mark():(m==8||m==9)?fsk_mark():0; }
/* everything the aerial brings to one receiver, one IF sample */
static cf front(Rx*r,double rf){ cf x={0,0}; for(int i=0;i<4;i++)if(st[i].on){ cf a=pick(&st[i],&r->t[i],rf); x.r+=a.r; x.i+=a.i; }
  int own=r==&rx[0]?ct.tx&1:ct.tx&2;   /* a receiver is deaf while its own band sends */
  for(int i=0;i<NS;i++)if(sn[i].on&&!(i==20&&own)){ double d=sn[i].f-rf; if(fabs(d)>11500)continue; r->sp[i]=fmod(r->sp[i]+PI2*d/IFR,PI2); float c=cosf(r->sp[i])*sn[i].amp,q=sinf(r->sp[i])*sn[i].amp; cf b=sn[i].bb; x.r+=b.r*c-b.i*q; x.i+=b.r*q+b.i*c; }
  float n=db2a(ct.floor+10-DBM0)*.7071f; x.r+=n*gauss(); x.i+=n*gauss(); return x; }
static void advance(void){ for(int i=0;i<4;i++)if(st[i].on)st[i].pos=(st[i].pos+st[i].rate/IFR)%st[i].len; for(int i=0;i<NS;i++)if(sn[i].on)station(&sn[i]); }
/* one 12 kHz audio sample from two IF samples */
static float receive(Rx*r,int sub,int mode,const cf*in){ int fm=is_fm(mode); float out=0,raw=0; cf y={0,0};
  for(int h=0;h<2;h++){ int p=r->hp; r->h24[p]=in[h]; r->hp=(p+1)&63;
    if(fm){ const float*g=(W1(0x82)&0x4000)||sub?fmw:fmn; cf z={0,0}; for(int k=0;k<63;k++){ cf q=r->h24[(p-k)&63]; z.r+=g[k+1]*q.r; z.i+=g[k+1]*q.i; } float m=z.r*r->last.r+z.i*r->last.i,q=z.i*r->last.r-z.r*r->last.i,d=(m||q)?atan2f(q,m)*(IFR/6.2831853f):0; r->last=z; r->pwr+=.004f*(z.r*z.r+z.i*z.i-r->pwr);
      float hf=d-2*r->hpz+r->hpz2; r->hpz2=r->hpz; r->hpz=d; r->d2[h]=d; r->noise+=.002f*(hf*hf-r->noise); raw+=d*.5f; }
    else if(h==1) for(int k=0;k<33;k++){ cf q=r->h24[(p-k)&63]; y.r+=half[k]*q.r; y.i+=half[k]*q.i; } }
  if(fm){ int cti=W1(0x8c+sub),dc=W1(0x94+sub); if(cti&0x8000)tonedet(r,raw,cti&63); else if(dc&0x8000){ dcsdet(r,raw,dc&127); r->tone_ok=r->dcs_ok; } else r->tone_ok=1; r->de+=.105f*(raw-r->de); out=r->de/700.f; u32 k=W1(0x84)|mode<<16; if(k!=r->ak){ r->ak=k; adesign(r,4); } r->ahist[r->ap]=out; float a=0; for(int j=0;j<201;j++)a+=r->af[j]*r->ahist[(r->ap-j)&255]; r->ap=(r->ap+1)&255; out=a; r->s_dbm=10*log10f(r->pwr+1e-20f)+DBM0; r->pkt=raw; return out; }
  u32 key=W1(0x84)|(u32)mode<<16|(u32)(W1(0x8b)>>8&15)<<24|(u32)(W1(0x8b)>>1&7)<<28; if(key!=r->fk){ r->fk=key; design(r,mode,is_lower(mode)); } r->x12[r->xp]=y; cf z={0,0}; const cf*h=r->flt; for(int k=0;k<r->nf;k++){ cf q=r->x12[(r->xp-k)&1023]; z.r+=h[k].r*q.r-h[k].i*q.i; z.i+=h[k].r*q.i+h[k].i*q.r; } r->xp=(r->xp+1)&1023;
  float m=sqrtf(z.r*z.r+z.i*z.i); r->pwr+=(m*m>r->pwr?.02f:.0006f)*(m*m-r->pwr); r->s_dbm=10*log10f(r->pwr+1e-20f)+DBM0;
  int a=W2(0x88)&255; float rg=sub?1:(W2(0x88)>>8)/255.f, maxg=db2a(100-90*(1-rg)); if(W1(0x82)&2&&!sub)out=maxg*.02f; else { float dc=expf(-1.f/(AFR*.02f*powf(1.3f,a>20?20:a))); r->env=m>r->env?r->env+.05f*(m-r->env):r->env*dc; float g=.25f/(r->env+1e-9f); out=g>maxg?maxg:g; }
  if(mode==5){ r->dc+=.002f*(m-r->dc); float s=(m-r->dc)*out*1.3f; float lo,hi; band(5,&lo,&hi); r->de+=(PI2*lo/AFR)*(s-r->de); return s-r->de; } return z.r*out*1.4f; }
static float process(Rx*r,float x,int sub){ u16 v=W1(0x89); if(sub){ if(v&0x100)x=predict(r->lms,r->lx,&r->lp,x,48,1,.01f)*1.4f; return x; }
  if(v&0x1000)x-=predict(r->bl,r->bx,&r->bp,x,48,24,.012f); else if(v&0x400)x-=predict(r->bl,r->bx,&r->bp,x,48,24,.004f+.004f*(W1(0x8a)>>8&15));
  if(v&0x800)x=notch(r,x,300+(W1(0x8a)&63)*50.f);   /* 64 steps, assumed 50 Hz apart */
  if(v&0x4000){ float m=.45f+.05f*(v>>4&15); if(m>1)m=1; float y=predict(r->lms,r->lx,&r->lp,x,48,1,.008f); x=x*(1-m)+y*m*1.3f; } else if(v&0x2000)x=predict(r->lms,r->lx,&r->lp,x,64,12,.01f)*1.5f; return x; }
/* equaliser (menus 20 and 21). The shapes follow the drawing and the words in the manual; the exact curves are ours. Set: 1 high boost, 2 formant pass, 3 bass boost, 4 conventional. 5 is the user's own curve, flat until a PC loads one */
typedef struct { int set,p; float h[101],x[128]; } Eq; static Eq eqr,eqt;
static float eqdb(int set,float f){ float t=(f-700)/1500; t=t<0?0:t>1?1:t; switch(set){ case 1: return -3+9*t; case 2: return f<300?-15*(300-f)/300:f>2700?-15*(f-2700>600?1:(f-2700)/600):0; case 3: return 6-9*t; case 4: return f>=600?3:f>400?3*(f-400)/200:0; } return 0; }
static float equalise(Eq*e,int set,float x){ e->x[e->p]=x; float y=0; if(set<1||set>4)y=x; else { if(e->set!=set){ e->set=set; for(int k=0;k<101;k++){ double s=0; for(int j=0;j<240;j++){ float f=(j+.5f)*25; s+=db2a(eqdb(set,f))*cos(PI2*f/AFR*(k-50)); } e->h[k]=s/240*(.54+.46*cos(PI2*(k-50)/100.)); } } for(int k=0;k<101;k++)y+=e->h[k]*e->x[(e->p-k)&127]; } e->p=(e->p+1)&127; return y; }
static float volume(int v){ return v?db2a((v-255)*.2f):0; }
/* ---- transmitter ---- */
static struct { double f; int radio,pre; float voice[TXRING],pkt[TXRING]; u32 vr,vw,pr,pw; cf x[512],h[401]; int xp,nh; u32 key; double ph,tph; float pe,z,env,lvl,pk,comp,mon,pw_in; float dph; u32 dw; int fsk; } tx;
float dsp_raw24[240]; float dsp_txiq[240]; static float relay[2];   /* what each receiver hears, for the repeater and Sky Command */
void dsp_tx(double f,int radio){ if(f>0)tx.f=f; tx.radio=radio; } float*dsp_voice(void){ return tx.voice; } void dsp_voice_wr(u32 w){ tx.vw=w; if((s32)(w-tx.vr)>TXRING/2)tx.vr=w-1200; }
float*dsp_packet(void){ return tx.pkt; } void dsp_packet_wr(u32 w){ tx.pw=w; } u32 dsp_packet_left(void){ return tx.pw-tx.pr; } void dsp_packet_fsk(int on){ tx.fsk=on; }
/* the firmware sets power with a voltage; these are its own steps from the settings memory (HF) and its 144/430 MHz ones */
float dsp_watts(void){ int v=dac[8]; static const short T[4][6][2]={{{0,0},{0x23,5},{0x2d,10},{0x46,25},{0x64,50},{0x7f,100}},{{0,0},{0x1f,5},{0x2f,10},{0x3f,25},{0x5f,50},{0x7f,100}},{{0,0},{0x2f,5},{0x39,10},{0x5f,25},{0x7f,50},{0xff,50}},{{0,0},{0x2f,1},{0x45,3},{0x5f,5},{0x72,8},{0x7f,10}}}; const short(*t)[2]=T[tx.f<1e8?0:tx.f<3e8?1:tx.f<1e9?2:3]; for(int i=1;i<6;i++)if(v<=t[i][0])return t[i-1][1]+(float)(v-t[i-1][0])*(t[i][1]-t[i-1][1])/(t[i][0]-t[i-1][0]); return t[5][1]; }
static cf txsample(int mode,float a,float dt){ int wide=W1(0x82)>>14&1; float tone=0; int sub=tx.radio==2,ct=W1(0x92+sub),dc=W1(0x94+sub); if(W1(0x82)&0x1000&&ct&0x8000){ tx.tph=fmod(tx.tph+PI2*CTC[(ct&63)>38?38:ct&63]*dt,PI2); tone=sinf(tx.tph); }
  if(dc&0x8000&&mode==4){ tx.dph+=134.4f*dt; int k=(int)tx.dph; if(k>=23){ tx.dph-=23; k=0; } tx.dw=dcs_word(DCS[(dc&127)>103?103:dc&127]); tx.z+=.045f*(((tx.dw>>k&1)?1.f:-1.f)-tx.z); tone=tx.z; }
  if(mode==4||mode==0){ if(a>1)a=1; if(a<-1)a=-1; tx.ph=fmod(tx.ph+PI2*((wide?4200:2100)*a+(wide?600:350)*tone)*dt,PI2); return (cf){cosf(tx.ph),sinf(tx.ph)}; }
  if(mode==5)return (cf){.5f*(1+.85f*(a>1?1:a<-1?-1:a)),0}; return (cf){a,0}; }
/* rise time of Morse, menu 32: 1, 2, 4 or 6 ms */
static float cwedge(void){ static const float K[5]={.0306f,.183f,.0917f,.0458f,.0306f}; int q=W1(0x8b)>>4&15; return K[q>4?0:q]; }
/* ---- voice unit: a list of words, each a row of 13 ms frames (pitch, loudness, 12 reflection coefficients) that drive a lattice filter ---- */
#include "voice.h"
static struct { int q[8],n,f,end,s,pause; float k[VO_ORD],b[VO_ORD+1],g,de,ph; } vo;
int dsp_say_left(void){ return vo.n; }
static void vostart(void){ vo.f=-1; vo.pause=0; int c=vo.q[0]; if(c==0x51)vo.pause=AFR/5; else if(c==0x50)vo.pause=AFR/10; else for(unsigned i=0;i<sizeof voidx/sizeof*voidx;i++)if(voidx[i][0]==c){ vo.f=voidx[i][1]; vo.end=vo.f+voidx[i][2]; } vo.s=0; if(vo.f<0&&!vo.pause)vo.pause=1; }
void dsp_say(int c){ if(c==0x80){ vo.n=0; return; } if(c==0x20||vo.n>7)return; vo.q[vo.n++]=c; if(vo.n==1)vostart(); }
static float speak(void){ if(!vo.n)return 0; int done=0; float y=0; if(vo.f<0)done=--vo.pause<=0; else { const unsigned char*a=vodat+vo.f*(VO_ORD+2),*z=vo.f+1<vo.end?a+VO_ORD+2:a; float t=(float)vo.s/VO_HOP;
    if(vo.s%40==0){ for(int i=0;i<VO_ORD;i++)vo.k[i]=sinf(((signed char)a[i+2]*(1-t)+(signed char)z[i+2]*t)*(3.14159265f/254)); vo.g=powf(10,((a[1]*(1-t)+z[1]*t)-200)/40); }
    float e; if(a[0]){ float p=z[0]?a[0]*(1-t)+z[0]*t:a[0]; vo.ph+=1; e=.18f*gauss(); if(vo.ph>=p){ vo.ph-=p; if(vo.ph>1)vo.ph=0; e+=sqrtf(p)*.97f; } } else e=gauss();
    float f=e*vo.g; for(int i=VO_ORD-1;i>=0;i--){ f-=vo.k[i]*vo.b[i]; vo.b[i+1]=vo.b[i]+vo.k[i]*f; } vo.b[0]=f; vo.de=f+.9f*vo.de; y=vo.de; if(++vo.s>=VO_HOP){ vo.s=0; if(++vo.f>=vo.end){ vo.f=-1; vo.pause=AFR*8/100; } } }   /* the gap between words matters: without it a third of them are misheard */
  if(done){ for(int i=1;i<vo.n;i++)vo.q[i-1]=vo.q[i]; if(--vo.n)vostart(); vs3_ready(vo.n); } return y; }
/* ---- voice recorder board: one memory of 600 rows of 0.1 s. The firmware starts channel 1 at row 0, 2 at 300, 3 at 450 ---- */
static s16 dm[720000]; static int dend[3],dst,dpos,dch; static float dlp[4]; s16*dsp_dru_mem(void){ return dm; } int*dsp_dru_ends(void){ return dend; } int dsp_dru_state(void){ return dst; }
static void eom(int v){ set_pin(P9,2,v); }
/* 9 and 11 set the address, 1 records and 3 plays from there: for channel 2 the firmware sends a wrong address with the record command itself */
void dsp_dru(int op,int addr){ static int set; if(op==9||op==11){ set=addr; return; } addr=set>599?0:set; int c=addr<300?0:addr<450?1:2; if(op==1){ dst=1; dch=c; dpos=addr*1200; dend[c]=dpos; eom(0); } else if(op==3&&dst!=1){ dst=2; dch=c; dpos=addr*1200; eom(0); } else if(op==8||op==10||op==15){ dst=0; eom(0); } }
/* one sample at 12 kHz: record the microphone, or give the message */
static float dru(float mic){ static const int TOP[3]={360000,540000,720000}; if(dst==1){ if(dpos<TOP[dch]){ float x=mic; for(int k=0;k<4;k++){ dlp[k]+=.75f*(x-dlp[k]); x=dlp[k]; } dm[dpos++]=(s16)(x>1?32767:x<-1?-32767:x*32767); dend[dch]=dpos; } return 0; }
  if(dst==2){ if(dpos<dend[dch])return dm[dpos++]/32768.f; dst=3; eom(1); } return 0; }
void dsp_dru_fit(int on){ set_pin(PE,5,!on); dst=0; eom(0); }
/* voice-operated transmit: word 82 bit 8 on, word 8E gain 0-9. The answer is bit 0 of word A2. The firmware does the delay (VD) */
static float vlev; static int vhold; static float msg;
static void vox(float x){ float a=fabsf(x); vlev+=(a>vlev?.05f:.002f)*(a-vlev); if(W1(0x82)&0x100&&vlev>.3f*powf(.62f,W1(0x8e)&15))vhold=600; else if(vhold)vhold--; }
static void transmit(cf*o){ float mic=0; if((s32)(tx.vw-tx.vr)>0)mic=tx.voice[tx.vr++%TXRING]; msg=dru(mic); if(W1(0x82)&0x800)mic=msg; /* a message plays instead of the microphone */ vox(mic); int mode=tx.radio==2?((W1(0x83)&15)==2?5:4):catmode(W1(0x83)>>8,tx.f); if(!tx.radio){ tx.pr=tx.pw; tx.lvl*=.99f; tx.env-=cwedge()*tx.env; if(tx.env<.001f)tx.env=0; o[0]=o[1]=(cf){tx.env,0}; tx.mon=0; return; }   /* the firmware ends the transmission with the dot: let it fade as it came */
  if(tx.fsk&&mode==4&&(s32)(tx.pw-tx.pr)>0){ for(int h=0;h<2;h++){ float v=(s32)(tx.pw-tx.pr)>0?tx.pkt[tx.pr++%TXRING]:0; tx.ph=fmod(tx.ph+PI2*3000*v/IFR,PI2); o[h]=(cf){cosf(tx.ph),sinf(tx.ph)}; } tx.lvl+=.05f*(1-tx.lvl); tx.mon=0; return; }   /* past the audio filters, as on the real radio */
  float a=mic; int gn=W1(0x9a); a*=gn&0x200?1+.5f*(gn&3):((gn&255)>100?100:gn&255)/50.f;   /* FM has three steps (menu 41), the others 0-100 */ if(W1(0x83)>>12&3)a=relay[tx.radio==2?0:1]*1.8f;   /* top digit of word 83: send the other receiver's audio, not the microphone */ int packet=(s32)(tx.pw-tx.pr)>0; if(packet)a=tx.pkt[tx.pr++%TXRING]; else if(mode==1||mode==2||mode==4||mode==5)a=equalise(&eqt,W1(0x86)>>12&15,a);
  static const short LO[6]={500,400,300,200,100,10},HI[6]={2500,2600,2700,2800,2900,3000}; int fw=W1(0x85)>5?2:W1(0x85),flo=mode==4?200:LO[fw]; if(W1(0x82)&0x200&&mode!=4&&flo<200)flo=200; int hi=mode==4?3000:HI[fw]; u32 key=hi|mode<<16|(u32)(flo/10)<<20|1u<<31; if(key!=tx.key){ tx.key=key; tx.nh=201; float l[201]; int lo=flo; lowpass(l,201,(hi-lo)/2.f/AFR); float w=PI2*(hi+lo)/2/AFR; for(int k=0;k<201;k++){ float p=fmodf(w*k,PI2); tx.h[k]=(cf){2*l[k]*cosf(p),2*l[k]*sinf(p)}; } }
  tx.x[tx.xp]=(cf){a,0}; cf z={0,0}; for(int k=0;k<tx.nh;k++){ float q=tx.x[(tx.xp-k)&511].r; z.r+=tx.h[k].r*q; z.i+=tx.h[k].i*q; } tx.xp=(tx.xp+1)&511; float m=sqrtf(z.r*z.r+z.i*z.i);
  if(W1(0x82)&0x200&&mode!=4){ tx.comp+=(m>tx.comp?.02f:.0004f)*(m-tx.comp); float g=1/(tx.comp+.12f); if(g>6)g=6; z.r*=g*.8f; z.i*=g*.8f; m*=g*.8f; } if(m>1){ z.r/=m; z.i/=m; }   /* transmit level control: never above full power */
  tx.mon=z.r; cf p; if(mode==3||mode==7){ tx.env+=cwedge()*(ct.cwkey-tx.env); p=(cf){tx.env,0}; o[0]=o[1]=p; } else if(mode==1||mode==2){ p=(cf){z.r,mode==2?z.i:-z.i}; static cf l; o[0]=(cf){(l.r+p.r)/2,(l.i+p.i)/2}; o[1]=p; l=p; } else if(mode>=6){ o[0]=o[1]=(cf){1,0}; } else { float v=z.r; if(mode==4&&!packet){ float e=(v-.88f*tx.pe)*1.9f; tx.pe=v; v=e; } static float lv; o[0]=txsample(mode,(lv+v)/2,1.f/IFR); o[1]=txsample(mode,v,1.f/IFR); lv=v; }
  float e=o[1].r*o[1].r+o[1].i*o[1].i; tx.lvl+=(e>tx.lvl?.05f:.0008f)*(e-tx.lvl); }
static double txfreq(void){ return tx.f; }
static double beep_ph,side_ph; static int beep_n; static float side;
void dsp_beep(void){ beep_n=AFR*6/100; }
static int bandno(double f){ return f<1e8?0:f<3e8?1:f<1e9?2:3; }
void dsp_control(double fmain,double fsub,int open_main,int open_sub,int tx,int cwkey){ init(); if(fmain>0)rx[0].f=fmain; if(fsub>0)rx[1].f=fsub; ct.open[0]=open_main; ct.open[1]=open_sub; if(tx==2&&bandno(txfreq())!=bandno(rx[1].f))tx=0;   /* Sky Command sends HF sound on 144 while the sub receiver listens for commands on 430: it is not deaf then */ ct.tx=tx; ct.cwkey=cwkey; }
void dsp_noise(float dbm){ init(); ct.floor=dbm; }
/* n stereo samples at 12 kHz into out, and unprocessed audio of each receiver into raw (for the packet modem and recordings) */
void dsp_run(int n,float*out,float*raw){ init(); u16 m=W1(0x83); int mm=catmode(m>>4,rx[0].f),sm=(m&15)==2?5:4;   /* DSP mode numbers to CAT mode numbers */
  float g0=volume(W1(0x87)>>8),g1=volume(W1(0x87)&255); int spk=W1(0x86)&3,swap=W1(0x86)>>3&1;
  for(int i=0;i<n;i++){ cf x0[2],x1[2],to[2]; transmit(to); for(int h=0;h<2;h++)if(i<60){ dsp_txiq[4*i+2*h]=to[h].r; dsp_txiq[4*i+2*h+1]=to[h].i; } sn[20].on=tx.radio!=0; sn[20].mode=20; sn[20].f=tx.f; sn[20].amp=db2a(-45-DBM0); double f0=rx[0].f-bfo(mm),f1=rx[1].f; for(int h=0;h<2;h++){ sn[20].bb=to[h]; x0[h]=front(&rx[0],f0); x1[h]=front(&rx[1],f1); advance(); } float a=receive(&rx[0],0,mm,x0),b=receive(&rx[1],1,sm,x1); float am=rx[0].mute,bm=rx[1].mute; int o0=ct.open[0]&&!(ct.tx&1)&&(!(mm==4||mm==0)||rx[0].tone_ok); am+=.02f*(o0-am); bm+=.02f*((ct.open[1]&&!(ct.tx&2)&&(sm!=4||rx[1].tone_ok))-bm); rx[0].mute=am; rx[1].mute=bm;
    if(i<60)for(int h=0;h<2;h++){ dsp_raw24[4*i+2*h]=is_fm(mm)?rx[0].d2[h]/5000.f:0; dsp_raw24[4*i+2*h+1]=sm==4?rx[1].d2[h]/5000.f:0; }
    raw[2*i]=(mm==4||mm==0)?rx[0].pkt/5000.f:a; raw[2*i+1]=sm==4?rx[1].pkt/5000.f:b;
    if(mm==1||mm==2||is_fm(mm)||mm==5)a=equalise(&eqr,W1(0x86)>>8&15,a); a=process(&rx[0],a,0)*am; if(dst==2&&!tx.radio)a=0; b=process(&rx[1],b,1)*bm; relay[0]=a; relay[1]=b; float t=0; if(beep_n>0){ beep_n--; beep_ph=fmod(beep_ph+PI2*W1(0x8f)/65536.,PI2); int v=W1(0x90)>>4&15; if(v)t+=sinf(beep_ph)*.03f*v; }
    side+=.02f*(ct.cwkey-side); if(side>.001f){ side_ph=fmod(side_ph+PI2*dsp_pitch()/AFR,PI2); t+=sinf(side_ph)*side*.03f*(W1(0x90)>>8&15); }
    t+=speak()*.09f*(W1(0x91)>>4&15); if(dst==2&&!tx.radio)t+=msg*.11f*(W1(0x90)>>12); if(W1(0x82)&4&&tx.radio)t+=tx.mon*.09f*(W1(0x90)&15); a*=g0; b*=g1; float L=spk==1?a:spk==2?a+b*.25f:a+b,R=spk==1?b:spk==2?b+a*.25f:a+b; if(swap){ float q=L; L=R; R=q; } L=(L+t)*.9f; R=(R+t)*.9f; out[2*i]=L/(1+fabsf(L)*.35f); out[2*i+1]=R/(1+fabsf(R)*.35f); }
  /* what the firmware reads back */
  W1(0xa2)=(vhold?1:0)|(!is_fm(mm)||rx[0].tone_ok?4:0)|(sm!=4||rx[1].tone_ok?2:0);   /* bit 2 main, bit 1 sub: the tone or code fits, or none is asked for. The repeater and Sky Command need it */
  { float w=tx.radio?dsp_watts()*tx.lvl:0; int v=(int)(900*sqrtf(w/(tx.f>1e9?10:tx.f>3e8?50:100))); for(int k=0;k<4;k++)adc_in[k][2]=v>1023?1023:v; }
  for(int r=0;r<2;r++){ float s=rx[r].s_dbm; if(rx[r].f>30e6)s+=20; /* S9 is 20 dB lower above 30 MHz */ float q=s<-121?90*(s+135)/14:s<-73?90+(s+121)*7.6f:456+(s+73)*6.f;   /* S1, S9 and S9+60 on the meter the firmware draws */ int w=q<0?0:q>0x3ff?0x3ff:(int)q; int f=(int)(s<-121?96*(s+135)/14:s<-73?96+(s+121)*6.5f:408+(s+73)*6.f); if(f<0)f=0; if(f>0x3ff)f=0x3ff;
    float ns=sqrtf(rx[r].noise)/10000.f; int nz=(int)(740*ns); if(nz>1000)nz=1000; int fm=r?sm==4:(mm==4||mm==0); if(!fm)nz=r?(s<-118?740:s>-100?0:(int)((-100-s)*41)):0;
    if(r==0){ W2(0x9f)=(ct.tx&1)?0:w<<6; for(int k=0;k<4;k++)adc_in[k][0]=(ct.tx&1)?0:fm?f:0; adc_in[2][4]=adc_in[3][4]=nz; } else { for(int k=0;k<4;k++)adc_in[k][1]=(ct.tx&2)?0:f; adc_in[0][4]=adc_in[1][4]=nz; } } }
float dsp_info(int k){ switch(k){ case 0: return rx[0].s_dbm; case 1: return rx[1].s_dbm; case 2: return sqrtf(rx[0].noise); case 3: return sqrtf(rx[1].noise); case 4: return rx[0].tl; case 5: return rx[0].tone_ok; case 6: return dsp_watts(); case 7: return tx.lvl; } return 0; }
/* ---- inputs ---- */
float*dsp_stream(int i,int rate,int len,int live,double fc,float gain){ Stream*s=&st[i&3]; free(s->buf); memset(s,0,sizeof*s); if(rate<=0||len<=0)return 0; s->buf=calloc(len,8); if(!s->buf)return 0; s->rate=rate; s->len=len; s->live=live; s->fc=fc; s->gain=gain; s->on=1; return s->buf; }
void dsp_stream_set(int i,double fc,float gain,int on){ st[i&3].fc=fc; st[i&3].gain=gain; st[i&3].on=on&&st[i&3].len; }
void dsp_stream_seek(int i,u32 p){ if(st[i&3].len)st[i&3].pos=p%st[i&3].len; }
u32 dsp_stream_pos(int i){ return st[i&3].pos; }
float*dsp_station(int i,int mode,double f,float dbm,float tone,int len,int live){ if(i<0||i>=NS)return 0; Station*s=&sn[i]; free(s->buf); memset(s,0,sizeof*s); if(len<=0)return 0; s->buf=calloc(len,mode==21?8:4); if(!s->buf)return 0; s->mode=mode; s->f=f; s->amp=db2a(dbm-DBM0); s->tone=tone; s->len=len; s->live=mode==21?2:live;   /* 2: fill the buffer before playing */ s->on=1; return s->buf; }
void dsp_station_wr(int i,u32 wr){ if(i>=0&&i<NS)sn[i].wr=wr; }
