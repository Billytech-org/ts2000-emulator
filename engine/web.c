/* WebAssembly front end: the page copies firmware and settings in, runs slices of time, and reads back bytes and events. */
#include "machine.h"
#include <string.h>
#define X(name) __attribute__((export_name(#name))) name
static u8 out[65536]; static int no; static u32 ev[4096][3]; static int ne; static u32 bad;
void illegal(u32 pc,u16 op){ (void)op; bad=pc|0x80000000u; machine_stop=1; }
static void tx(int c,u8 b){ if(no<65534){ out[no++]=c; out[no++]=b; } }
static void lt(int n,u8 v){ if(n==4&&ne<4096){ ev[ne][0]=(u32)(cpu.cyc/22); ev[ne][1]=n; ev[ne++][2]=v; } }   /* latch 4: transmit keying. time in ~microseconds */
u8* X(e_rom)(void){return rom;} u8* X(e_ee)(void){return eeprom;} u16* X(e_dsp2)(void){return dspmem[1];} u8* X(e_out)(void){return out;} u32* X(e_ev)(void){return &ev[0][0];}
int X(e_nout)(void){int n=no;no=0;return n;} int X(e_nev)(void){int n=ne;ne=0;return n;} u32 X(e_bad)(void){return bad;} int X(e_dirty)(void){int d=ee_dirty;ee_dirty=0;return d;}
u32 X(e_us)(void){return (u32)(cpu.cyc/22);}
void X(e_reset)(void){ bad=0; no=ne=0; board_defaults(); sci_tx=tx; latch_cb=lt; hw_reset(); }
void X(e_pin)(int p,int b,int v){ set_pin(p,b,v); }
void X(e_adc)(int m,int c,int v){ adc_in[m&3][c&7]=v; }
void X(e_dspw)(int n,int a,int v){ dspmem[n&1][a&0xffff]=v; }
void X(e_rx)(int c,int b){ u8 x=b; sci_rx(c,&x,1); }
int X(e_rxn)(int c){ return sci_rx_pending(c); }
u32 X(e_peek)(u32 a){ return rd8(a); }
void X(e_run)(u32 us){ if(!bad) machine_run(cpu.cyc+(u64)us*CLK/1000000); }
