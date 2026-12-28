/* Signal processor stand-in. See dsp.c */
#ifndef DSP_H
#define DSP_H
#include "h8s.h"
void dsp_control(double f_main,double f_sub,int open_main,int open_sub,int tx,int cw_key);
void dsp_run(int n,float*out,float*raw);
/* transmitter: f = frequency, radio = 0 off, 1 main, 2 sub. Voice and packet sound go in through 12 kHz rings; the signal comes out of dsp_txiq */
void dsp_tx(double f,int radio); float*dsp_voice(void); void dsp_voice_wr(u32 wr); float*dsp_packet(void); void dsp_packet_wr(u32 wr); u32 dsp_packet_left(void);
void dsp_packet_fsk(int on);   /* 9600 baud: the packet ring then holds 24 kHz samples that move the carrier directly, +-1 = 3 kHz */
extern float dsp_raw24[];      /* what each receiver's FM detector delivers, 24 kHz, in units of 5 kHz: 120 pairs a step */
extern float dsp_txiq[]; float dsp_watts(void); u32 dcs_word(int code);
#define TXRING 24000
void dsp_say(int code); int dsp_say_left(void); void dsp_beep(void); void dsp_dru(int op,int addr); s16*dsp_dru_mem(void); int*dsp_dru_ends(void); int dsp_dru_state(void); void dsp_dru_fit(int on); void dsp_noise(float dbm); float dsp_info(int k); float dsp_pitch(void);
float*dsp_stream(int i,int rate,int len,int live,double centre,float gain); void dsp_stream_set(int i,double centre,float gain,int on); u32 dsp_stream_pos(int i); void dsp_stream_seek(int i,u32 pos);
float*dsp_station(int i,int mode,double f,float dbm,float tone,int len,int live); void dsp_station_wr(int i,u32 wr);
#endif
