import numpy as np, soundfile as sf, librosa
from scipy import signal
sr=22050; H=128
def load(f):
    x,fs=sf.read(f+'.flac'); return librosa.resample(x.mean(1),orig_sr=fs,target_sr=sr)
def period(y,t0,t1,guess=0.3715):
    o=librosa.onset.onset_strength(y=y,sr=sr,hop_length=H); o=o[int(t0*sr/H):int(t1*sr/H)]; o=o-o.mean()
    ac=np.correlate(o,o,'full')[len(o)-1:]
    best=None
    for mult in (4,8,16,32,64):                    # período a partir de lag longo = mais preciso
        if guess*mult*sr/H>len(o)*0.6: break
        L=guess*mult*sr/H; k=int(round(L)); w=ac[k-6:k+7]; i=np.argmax(w)+k-6
        d=0.5*(ac[i-1]-ac[i+1])/(ac[i-1]-2*ac[i]+ac[i+1]); best=(i+d)*H/sr/mult
    return best,o
def phase(y,P,t0,t1):
    o=librosa.onset.onset_strength(y=y,sr=sr,hop_length=H); t=np.arange(len(o))*H/sr
    m=(t>=t0)&(t<t1); ph=np.linspace(0,P,200,endpoint=False)
    sc=[np.sum(o[m]*np.cos(2*np.pi*(t[m]-p)/P)) for p in ph]; return ph[int(np.argmax(sc))]
