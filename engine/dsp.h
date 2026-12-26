/* Signal processor stand-in. See dsp.c */
#ifndef DSP_H
#define DSP_H
#include "h8s.h"
void dsp_control(double f_main,double f_sub,int open_main,int open_sub,int tx,int cw_key);
void dsp_run(int n,float*out,float*raw);
void dsp_beep(void); void dsp_noise(float dbm); float dsp_info(int k); float dsp_pitch(void);
float*dsp_stream(int i,int rate,int len,int live,double centre,float gain); void dsp_stream_set(int i,double centre,float gain,int on); u32 dsp_stream_pos(int i); void dsp_stream_seek(int i,u32 pos);
float*dsp_station(int i,int mode,double f,float dbm,float tone,int len,int live); void dsp_station_wr(int i,u32 wr);
#endif
