# Demo de 8 compassos para testar o render SFZ: Lá maior, 91 BPM, I–vi–IV–V, regras de pagode de docs/05
import numpy as np, mido
rng=np.random.default_rng(7); BPM=91; PPQ=480; sp=60/BPM/4  # segundos por semicolcheia
TMPL=[1.00,0.23,0.99,0.59]; MICRO=[0,0.006,0,0.003]
CH=['A','F#m','D','E7']*2
names='C C# D D# E F F# G G# A A# B'.split()
def chord(s):
    r=names.index(s[:2]) if s[:2] in names else names.index(s[0]); q=s[len(names[r]):]
    return r,{'':[0,4,7],'m':[0,3,7],'7':[0,4,7,10]}[q]
def voicing(s,prev):
    r,iv=chord(s); pcs={(r+i)%12 for i in iv}; opts=[]
    for b in range(55,67):
        if b%12 not in pcs: continue
        v=[b];x=b
        while len(v)<4:
            x+=1
            if x%12 in pcs: v.append(x)
        opts.append(v)
    return opts[len(opts)//2] if prev is None else min(opts,key=lambda v:sum(min(abs(a-b) for b in prev) for a in v))
ev={'epiano':[],'baixo':[],'shaker':[]}
def add(p,pitch,step,dur_steps,vel,micro=0.0,jit=0.004):
    t=step*sp+micro+rng.normal(0,jit); ev[p].append((int(pitch),max(0,t),dur_steps*sp,int(np.clip(vel+rng.normal(0,5),10,127))))
prev=None
for bar,c in enumerate(CH+['A']):
    b0=bar*16; last=bar==len(CH)
    v=voicing(c,prev); prev=v; r,_=chord(c); root=33+((r-9)%12)  # A1=33
    if last:
        for p in v: add('epiano',p,b0,12,78)
        add('baixo',root,b0,12,92); add('shaker',82,b0,1,95); break
    nxt=CH[bar+1] if bar+1<len(CH) else 'A'; vn=voicing(nxt,v)
    for st,d,vel in [(0,5,82),(6,3,70),(10,3,66)]:
        for p in v: add('epiano',p,b0+st,d,vel)
    for p in vn: add('epiano',p,b0+14,2,74)        # antecipa o próximo acorde
    add('baixo',root,b0,6,96); add('baixo',root+7,b0+7,1,78); add('baixo',root,b0+8,5,88)
    rn=33+((chord(nxt)[0]-9)%12); add('baixo',rn-1 if rn-1!=root else rn+1,b0+15,1,72)   # aproximação cromática
    for s in range(16):
        add('shaker',82 if s%2==0 else 70,b0+s,1,105*TMPL[s%4]+12,MICRO[s%4])
mf=mido.MidiFile(ticks_per_beat=PPQ); t0=mido.MidiTrack()
t0+= [mido.MetaMessage('set_tempo',tempo=mido.bpm2tempo(BPM),time=0),mido.MetaMessage('time_signature',numerator=4,denominator=4,time=0)]
mf.tracks.append(t0)
for name,(chn,prog) in {'epiano':(0,4),'baixo':(1,33),'shaker':(9,0)}.items():
    tr=mido.MidiTrack(); tr.append(mido.MetaMessage('track_name',name=name,time=0)); tr.append(mido.Message('program_change',channel=chn,program=prog,time=0))
    E=[]
    for p,t,d,v in ev[name]:
        tk=lambda s:int(round(s/(60/BPM)*PPQ)); E+=[(tk(t),1,mido.Message('note_on',channel=chn,note=p,velocity=v)),(tk(t+d),0,mido.Message('note_off',channel=chn,note=p,velocity=0))]
    E.sort(key=lambda e:(e[0],e[1])); lt=0
    for tk_,_,m in E: m.time=tk_-lt; tr.append(m); lt=tk_
    mf.tracks.append(tr)
mf.save('demo_pagode.mid'); print({k:len(v) for k,v in ev.items()}, 'dur', round(len(CH)*16*sp+12*sp,1),'s')
