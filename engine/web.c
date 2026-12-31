/* WebAssembly front end: the page copies firmware and settings in, runs slices of time, and reads back bytes and events. */
#include "machine.h"
#include "dsp.h"
#include <string.h>
#define X(name) __attribute__((export_name(#name))) name
static u8 out[65536]; static int no; static u32 ev[4096][3]; static int ne; static u32 bad; static int key; static float au[2400],rw[2400];
void illegal(u32 pc,u16 op){ (void)op; bad=pc|0x80000000u; machine_stop=1; }
static void tx(int c,u8 b){ if(no<65534){ out[no++]=c; out[no++]=b; } }
static void lt(int n,u8 v){ if(n==4)key=v&0x55?v&0xaa?2:1:0;   /* transmit bits: 01 HF and 50, 04 144, 10 430 MHz, 40 1.2 GHz; receive bits 02, 08, 20, 80. Main still receiving = the sub band sends */
  if(n==4&&ne<4096){ ev[ne][0]=(u32)(cpu.cyc/22); ev[ne][1]=n; ev[ne++][2]=v; } }   /* latch 4: transmit keying. time in ~microseconds */
u8* X(e_rom)(void){return rom;} u8* X(e_ee)(void){return eeprom;} u16* X(e_dsp2)(void){return dspmem[1];} u8* X(e_out)(void){return out;} u32* X(e_ev)(void){return &ev[0][0];}
int X(e_nout)(void){int n=no;no=0;return n;} int X(e_nev)(void){int n=ne;ne=0;return n;} u32 X(e_bad)(void){return bad;} int X(e_dirty)(void){int d=ee_dirty;ee_dirty=0;return d;}
u32 X(e_us)(void){return (u32)(cpu.cyc/22);}
static void vs3(int c){ tx(4,c); dsp_say(c); }
u32 X(e_subpll)(void){ return sub_pll; } int X(e_subpll_n)(void){ return sub_pll_n; }
void X(e_vs3_fit)(int on){ vs3_fit=on; }
void X(e_reset)(void){ bad=0; no=ne=0; board_defaults(); sci_tx=tx; latch_cb=lt; beep_cb=dsp_beep; dru_cb=dsp_dru; vs3_cb=vs3; vs3_left=dsp_say_left; key=0; hw_reset(); }
void X(e_pin)(int p,int b,int v){ set_pin(p,b,v); }
s16* X(e_dru)(void){ return dsp_dru_mem(); } int* X(e_dru_end)(void){ return dsp_dru_ends(); } int X(e_dru_state)(void){ return dsp_dru_state(); }   /* the board's memory: 60 s at 12 kHz; where each message ends; 0 idle, 1 recording, 2 playing, 3 played to the end */
void X(e_dru_fit)(int on){ dsp_dru_fit(on); }
void X(e_adc)(int m,int c,int v){ adc_in[m&3][c&7]=v; }
void X(e_dspw)(int n,int a,int v){ dspmem[n&1][a&0xffff]=v; }
void X(e_rx)(int c,int b){ u8 x=b; sci_rx(c,&x,1); }
int X(e_rxn)(int c){ return sci_rx_pending(c); }
u32 X(e_peek)(u32 a){ return rd8(a); }
void X(e_run)(u32 us){ if(!bad) machine_run(cpu.cyc+(u64)us*CLK/1000000); }
/* signals: run the radio and its signal processor side by side in 5 ms steps. fm, fs: receive frequencies in Hz (0 = unchanged). flags: 1 main open, 2 sub open, 8 the sub band has the transmitter, 16 CW, 32 radio is off */
int X(e_txon)(void){ return key; }
static double txf; void X(e_txf)(double f){ txf=f; } float* X(e_txiq)(void){ return dsp_txiq; } float* X(e_voice)(void){ return dsp_voice(); } void X(e_voice_wr)(u32 w){ dsp_voice_wr(w); } float* X(e_packet)(void){ return dsp_packet(); } void X(e_packet_wr)(u32 w){ dsp_packet_wr(w); } u32 X(e_packet_left)(void){ return dsp_packet_left(); }
void X(e_latch)(int n,int bit,int v){ if(v)latch_in[n&1]|=1<<bit; else latch_in[n&1]&=~(1<<bit); }
void X(e_packet_fsk)(int on){ dsp_packet_fsk(on); } float* X(e_raw24)(void){return dsp_raw24;} float* X(e_audio)(void){return au;} float* X(e_raw)(void){return rw;}
void X(e_step)(double fm,double fs,int fl){ if(!bad) machine_run(cpu.cyc+CLK/200); int on=key&&!(fl&32), t=on?key==2||(fl&8)?2:1:0; dsp_tx(txf,t); dsp_control(fm,fs,fl&1,fl>>1&1,t,(fl&16)&&!(fl&32)&&morse_key()); dsp_run(60,au,rw); }
void X(e_noise)(float d){ dsp_noise(d); } float X(e_info)(int k){ return dsp_info(k); }
float* X(e_stream)(int i,int rate,int len,int live,double fc,float g){ return dsp_stream(i,rate,len,live,fc,g); } void X(e_stream_set)(int i,double fc,float g,int on){ dsp_stream_set(i,fc,g,on); } void X(e_stream_seek)(int i,u32 p){ dsp_stream_seek(i,p); } u32 X(e_stream_pos)(int i){ return dsp_stream_pos(i); }
float* X(e_station)(int i,int mode,double f,float dbm,float tone,int len,int live){ return dsp_station(i,mode,f,dbm,tone,len,live); } void X(e_station_wr)(int i,u32 w){ dsp_station_wr(i,w); }
