#!/usr/bin/env python3
"""Decode the Morse the firmware keys after a KY command.  stdin: emulator stderr with `trace hpi 1` or `trace io 2`.  args: ON-regex OFF-regex"""
import sys,re
M={'.-':'A','-...':'B','-.-.':'C','-..':'D','.':'E','..-.':'F','--.':'G','....':'H','..':'I','.---':'J','-.-':'K','.-..':'L','--':'M','-.':'N','---':'O','.--.':'P','--.-':'Q','.-.':'R','...':'S','-':'T','..-':'U','...-':'V','.--':'W','-..-':'X','-.--':'Y','--..':'Z','-----':'0','.----':'1','..---':'2','...--':'3','....-':'4','.....':'5','-....':'6','--...':'7','---..':'8','----.':'9'}
def decode(ev):
    el=[(a,b) for (a,s),(b,_) in zip(ev,ev[1:]) if s]; d=sorted(b-a for a,b in el); dot=d[0]; out='';c='';prev=None
    for a,b in el:
        if prev is not None and a-prev>2*dot: out+=M.get(c,'?')+(' ' if a-prev>5*dot else ''); c=''
        c+='.' if b-a<2*dot else '-'; prev=b
    return out+M.get(c,'?'),dot,el
if __name__=='__main__':
    ev=[]
    for l in sys.stdin:
        t=re.match(r'\[([\d.]+)\] (.*)',l)
        if t: s=True if re.search(sys.argv[1],t[2]) else False if re.search(sys.argv[2],t[2]) else None
        if t and s is not None and (not ev or ev[-1][1]!=s): ev.append((float(t[1]),s))
    while ev and not ev[0][1]: ev.pop(0)
    x,dot,el=decode(ev); print(repr(x),f'dot {dot*1000:.1f} ms = {1.2/dot:.1f} wpm,',len(el),'elements'); print([round((b-a)*1000) for a,b in el])
