#!/usr/bin/env python3
"""The radio without a screen: PC commands on a local TCP port, for logging programs and rigctld.
  tools/cat_server.py [-v 112] [-p 4532] [-e settings.bin]      Ctrl-C switches the radio off properly and saves the settings."""
import argparse,pathlib,queue,signal,socket,threading,time
from radio import Radio
a=argparse.ArgumentParser(description=__doc__); a.add_argument('-v',default='112'); a.add_argument('-p',type=int,default=4532); a.add_argument('-e',default='local/settings.bin'); a=a.parse_args()
ee=pathlib.Path(a.e); r=Radio(a.v,eeprom=ee if ee.exists() else None); Q=queue.Queue(); C=set(); srv=socket.create_server(('127.0.0.1',a.p)); stop=threading.Event(); signal.signal(signal.SIGTERM,lambda *_:stop.set()); signal.signal(signal.SIGINT,lambda *_:stop.set())
def client(c):
    C.add(c)
    try:
        while d:=c.recv(4096): Q.put(d)
    except OSError: pass
    C.discard(c); c.close()
def accept():
    while True: threading.Thread(target=client,args=(srv.accept()[0],),daemon=True).start()
threading.Thread(target=accept,daemon=True).start(); print(f'TS-2000 V{a.v[0]}.{a.v[1:]} on 127.0.0.1:{a.p}',flush=True); n=time.monotonic()
while not stop.is_set():
    while not Q.empty(): r.cmd('txh 2 '+Q.get().hex(' '))
    r.cat_out=''; r.run(.02); r.log.clear(); r.other.clear()
    for c in list(C) if r.cat_out else ():
        try: c.sendall(r.cat_out.encode('latin1'))
        except OSError: C.discard(c)
    n+=.02; d=n-time.monotonic(); time.sleep(d) if d>0 else None
    if d<-1: n=time.monotonic()
r.power_off(); ee.parent.mkdir(parents=True,exist_ok=True); r.cmd(f'save {ee}'); print('switched off, settings saved',flush=True)
