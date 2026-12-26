import sys; sys.path.insert(0,'/home/user/audio/music-to-midi')
import numpy as np, soundfile as sf, time
from modules import rhythm as H
S='/tmp/claude-0/s/537791819289/scratchpad/rt/'; import os; os.makedirs(S,exist_ok=True)
sr=22050
def song(n,bpm,first,bars=32,seed=0,off=.6):
    """bumbo+baixo no 1, acorde novo a cada compasso, caixa alta no(s) contratempo(s); `first` batidas de anacruse"""
    rng=np.random.default_rng(seed); P=60/bpm; tot=first+n*bars; y=np.zeros(int((off+tot*P+2)*sr)); 
    prog=[0,5,7,9]; t0=np.arange(int(P*sr))/sr
    for b in range(tot):
        k=(b-first)%n; bar=(b-first)//n; o=int((off+b*P+rng.normal(0,.008))*sr); root=48+prog[bar%4]
        seg=sum(np.sin(2*np.pi*440*2**((root+12+i-69)/12)*t0) for i in(0,4,7))*np.exp(-t0*2)*.12
        seg+=np.sin(2*np.pi*440*2**((root-12-69)/12)*t0)*np.exp(-t0*3)*(.35 if k==0 else .12)
        d=rng.normal(size=len(t0))*np.exp(-t0*40); seg+=d*(.35 if k in((1,3) if n==4 else (1,2)) else .06)
        y[o:o+len(seg)]+=seg
    f=S+f'{n}_{int(bpm)}_{first}.wav'; sf.write(f,y/np.abs(y).max()*.8,sr); return f
for n,bpm,first in((4,100,0),(4,100,1),(4,128,3),(3,146,0),(3,146,2),(3,96,1),(4,82,2),(3,120,1)):
    r=H.analyze(song(n,bpm,first)); b=np.array(r['beats']); one=b[r['first']]; true=.6+first*60/bpm; e=(one-true)/(60/bpm)
    print(f'{n}/4 {bpm} anacruse {first} -> {r["meter"]} {r["bpm"]} conf {r["confidence"]} | desvio do um (batidas mod compasso): {e%n:.2f}')
t=time.time(); r=H.analyze('/home/user/audio/Emi Grace - Know Better.mp3'); print('real',{k:v for k,v in r.items() if k!='beats'},len(r['beats']),round(time.time()-t,1),'s')
