# Mix de "Devendo": banda SFZ (partes equilibradas de out/devendo_sfz) + voz original a −3 LU, sem automação
import numpy as np, soundfile as sf, glob, os, pyloudnorm as pyln
from scipy import signal
fs=44100; mt=pyln.Meter(fs); D='/home/user/music-lab/out/devendo_sfz/'; rng=np.random.default_rng(3)
VOC="/root/.claude/uploads/22c46421-180c-51e5-8d77-b99f933d31df/2d26e4e8-vocals_2.flac"
P={os.path.basename(f)[:-4]:sf.read(f)[0] for f in glob.glob(D+'*.wav') if not os.path.basename(f).startswith('mix')}
v,sr=sf.read(VOC); assert sr==fs
N=max(max(len(z) for z in P.values()),len(v)); pad=lambda z: np.pad(z,((0,N-len(z)),(0,0)))
P={k:pad(z) for k,z in P.items()}; v=pad(v)
def pan(z,p):  # equal power sobre a soma mono, como em v2_mix
    m=z.mean(1); a=(p+1)*np.pi/4; return np.stack([m*np.cos(a),m*np.sin(a)],1)*np.sqrt(2)
P['triangulo (nova)']=pan(P['triangulo (nova)'],0.35)
# sala curta (mesma receita de v2_mix): ruído com decaimento exponencial, faixa 300 Hz–7 kHz
L=int(1.2*fs); t=np.arange(L)/fs; h=rng.standard_normal((L,2))*np.exp(-6.9*t/1.2)[:,None]
h=signal.sosfilt(signal.butter(2,[300,7000],'bandpass',fs=fs,output='sos'),h,axis=0); h=np.r_[np.zeros((int(0.015*fs),2)),h]; h/=np.sqrt((h**2).sum(0))
send=P['sanfona (stem other)']*0.6+P['piano']+P['triangulo (nova)']*0.3
wet=np.stack([signal.fftconvolve(send[:,i],h[:,i])[:N] for i in range(2)],1)*10**(-16/20)
band=sum(P.values())+wet
v=signal.sosfiltfilt(signal.butter(2,90,'highpass',fs=fs,output='sos'),v,axis=0)
Lb=mt.integrated_loudness(band); g=10**(((Lb-3.0)-mt.integrated_loudness(v))/20); voc=v*g
mix=band+voc; G=10**((-16-mt.integrated_loudness(mix))/20); mix*=G
print(f'banda {Lb:.1f} LUFS, voz −3,0 LU (ganho {20*np.log10(g):+.1f} dB), mix −16 LUFS, pico {20*np.log10(np.abs(mix).max()):.1f} dBFS')
for n,a,b in [('verso 1',14.5,37.8),('refrão 1',37.8,71.7),('verso 2',82.4,105.6),('refrão 2',105.6,128.9)]:
    i,j=int(a*fs),int(b*fs); print(f'  {n:9s} mix {mt.integrated_loudness(mix[i:j]):6.1f}  voz−banda {mt.integrated_loudness(voc[i:j])-mt.integrated_loudness(band[i:j]):+5.1f} LU')
sf.write('/home/user/music-lab/out/devendo_mix.wav',mix,fs,subtype='FLOAT')
# instrumental com o mesmo ganho (para entrega/karaokê)
sf.write('/home/user/music-lab/out/devendo_instrumental_mix.wav',band*G,fs,subtype='FLOAT')
