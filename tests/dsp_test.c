/* Bench test of the signal processor on its own: known signals in, measured audio out.  cc -O2 -Iengine tests/dsp_test.c engine/dsp.c -lm */
#include "dsp.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
u16 dspmem[2][65536], adc_in[4][8]; static int bad,all;
static void reg(int a,int v){ dspmem[0][a]=dspmem[1][a]=v; }
#define OK(c,...) do{ int o_=(c); all++; bad+=!o_; printf(o_?"PASS ":"FAIL "); printf(__VA_ARGS__); puts(""); }while(0)
static float out[24000*2],raw[24000*2];
static double tone(const float*x,int ch,int n,double f,double*tot){ double a=0,b=0,t=0; for(int i=0;i<n;i++){ double w=.5-.5*cos(2*M_PI*i/n),v=x[2*i+ch]; a+=w*v*cos(2*M_PI*f*i/12000); b+=w*v*sin(2*M_PI*f*i/12000); t+=v*v*w*w; } if(tot)*tot=t/n; return 2*sqrt(a*a+b*b)/n*2; }   /* amplitude */
static double peak(const float*x,int ch,int n){ double b=0,bf=0; for(double f=50;f<5500;f+=5){ double t=tone(x,ch,n,f,0); if(t>b){b=t;bf=f;} } return bf; }
static void run(double s){ for(int n=(int)(s*12000);n>0;n-=60) dsp_run(60,out,raw); }
static void cap(int n){ for(int i=0;i<n;i+=60) dsp_run(60,out+2*i,raw+2*i); }
static void sta(int i,int mode,double f,float dbm,float ct,double af,double amp){ float*b=dsp_station(i,mode,f,dbm,ct,24000,0); for(int k=0;k<24000;k++)b[k]=af?amp*sin(2*M_PI*af*k/24000):amp; }
static void off(int i){ dsp_station(i,0,0,0,0,0,0); }
int main(void){ double t,a; reg(0x82,0xe000); reg(0x83,0x223); reg(0x84,0x47); reg(0x86,1); reg(0x87,0xffff); reg(0x88,0xff06); reg(0x8b,0xa842); reg(0x90,0x0540); dspmem[0][0x8f]=0x1dcd;
  dsp_control(14195000,144000000,1,1,0,0); dsp_noise(-121);
  sta(0,2,14195000,-73,0,1000,.7); run(1); cap(6000); t=peak(out,0,6000); a=tone(out,0,6000,1000,0); OK(fabs(t-1000)<=5,"USB: 1000 Hz tone comes out at %.0f Hz",t); OK(fabs(dsp_info(0)+76)<1.5,"USB: S9 carrier level, 0.7 modulation, measures %.1f dBm",dsp_info(0));
  dsp_control(14194700,0,1,1,0,0); run(.6); cap(6000); t=peak(out,0,6000); OK(fabs(t-1300)<=5,"USB: tuned 300 Hz low, tone at %.0f Hz",t);
  dsp_control(14195000,0,1,1,0,0); reg(0x83,0x113); run(1.5); cap(6000); (void)a; OK(dsp_info(0)<-115,"LSB rejects the USB signal: %.0f dBm left",dsp_info(0)); reg(0x83,0x223);
  sta(1,2,14195000,-73,0,2900,.7); off(0); reg(0x84,0x4b); run(1); cap(6000); double p1=tone(out,0,6000,2900,0); reg(0x84,0x43); run(.05); cap(1200); double p2=tone(out,0,1200,2900,0); OK(20*log10(p1/(p2+1e-9))>40,"high cut 3400 to 1800 Hz removes 2900 Hz: %.0f dB",20*log10(p1/(p2+1e-9))); off(1); reg(0x84,0x47);
  sta(0,3,7025000,-93,0,0,1); reg(0x83,0x443); reg(0x84,0x288); dsp_control(7025000,0,1,1,0,0); run(1); cap(6000); t=peak(out,0,6000); OK(fabs(t-800)<=5,"CW: carrier on the dial frequency gives the 800 Hz pitch: %.0f",t); dsp_control(7025000+400,0,1,1,0,0); run(2); OK(dsp_info(0)<-115,"CW 500 Hz filter: 400 Hz off, signal gone (%.0f dBm)",dsp_info(0)); off(0);
  sta(0,5,9600000,-60,0,700,.6); reg(0x83,0x553); reg(0x84,0x114); dsp_control(9600000,0,1,1,0,0); run(1); cap(6000); double tot; a=tone(out,0,6000,700,&tot); t=peak(out,0,6000); OK(t==700,"AM: 700 Hz at %.0f, signal to rest %.0f dB",t,10*log10(a*a*.1875/(fabs(tot-a*a*.1875)+1e-9))); off(0);
  reg(0x82,0xe002); reg(0x83,0x663); reg(0x84,0x47); sta(0,4,146520000,-90,0,1000,.5); dsp_control(146520000,0,1,1,0,0); run(1); cap(6000); a=tone(out,0,6000,1000,&tot); t=peak(out,0,6000); double sn=10*log10(a*a*.1875/(fabs(tot-a*a*.1875)+1e-9)); OK(t==1000&&sn>25,"FM: 1000 Hz at %.0f, %.0f dB over the rest, level %.2f",t,sn,a); int nq=adc_in[2][4]; off(0); run(1); int nn=adc_in[2][4]; OK(nq<150&&nn>680&&nn<830,"FM squelch noise: %d with a signal, %d without",nq,nn);
  sta(0,4,146520000,-90,88.5,1000,.5); reg(0x8c,0x8007); run(1.5); OK(dsp_info(5)==1,"CTCSS 88.5 opens for 88.5 (%.0f Hz deviation)",dsp_info(4)); reg(0x8c,0x8008); run(1.5); OK(dsp_info(5)==0,"CTCSS 91.5 stays shut for 88.5"); reg(0x8c,0x0007); off(0);
  sta(0,4,146520000,-80,0,1000,.5); sta(1,4,435300000,-80,0,1500,.5); dsp_control(146520000,435300000,1,1,0,0); run(1); cap(6000); OK(peak(out,0,6000)==1000&&peak(out,1,6000)==1500,"two receivers at once: left %.0f Hz, right %.0f Hz",peak(out,0,6000),peak(out,1,6000)); dsp_control(0,0,0,1,0,0); run(.3); cap(6000); OK(tone(out,0,6000,1000,0)<1e-3&&tone(out,1,6000,1500,0)>.05,"squelch closes the main receiver only"); dsp_control(0,0,1,1,1,0); run(.3); cap(6000); OK(tone(out,0,6000,1000,0)<1e-3&&tone(out,1,6000,1500,0)>.05,"full duplex: sub still hears while main transmits"); off(0); off(1);
  reg(0x82,0xe000); reg(0x83,0x223); int R[3]={48000,192000,2400000}; for(int k=0;k<3;k++){ int r=R[k],n=r/10; float*b=dsp_stream(0,r,n,0,14200000,1); double g=pow(10,(-73+10)/20.); for(int i=0;i<n;i++){ double ph=2*M_PI*(double)(14210000+1000-14200000)*i/r; b[2*i]=g*cos(ph); b[2*i+1]=g*sin(ph); } dsp_control(14210000,0,1,1,0,0); run(1); cap(6000); t=peak(out,0,6000); OK(t==1000&&fabs(dsp_info(0)+73)<2,"IQ stream at %d samples/s: %.0f Hz, %.1f dBm",r,t,dsp_info(0)); } 
  float*b=dsp_stream(0,48000,4800,0,14200000,1); for(int i=0;i<4800;i++){ double p=2*M_PI*11000*i/48000,g=7e-4; b[2*i]=g*cos(p); b[2*i+1]=g*sin(p); } b=dsp_stream(1,192000,19200,0,435300000,1); for(int i=0;i<19200;i++){ double p=2*M_PI*0*i/192000+3*sin(2*M_PI*1500.*i/192000),g=7e-4; b[2*i]=g*cos(p); b[2*i+1]=g*sin(p); } dsp_control(14210000,435300000,1,1,0,0); run(1); cap(6000); OK(peak(out,0,6000)==1000&&peak(out,1,6000)==1500,"two IQ streams, one per receiver: %.0f and %.0f Hz",peak(out,0,6000),peak(out,1,6000)); dsp_stream(0,0,0,0,0,0); dsp_stream(1,0,0,0,0,0);
  dsp_beep(); reg(0x87,0); cap(600); t=peak(out,0,600); OK(fabs(t-1397)<40,"beep word 1DCD gives %.0f Hz (F6 = 1397)",t); printf("%d of %d\n",all-bad,all); return bad; }
