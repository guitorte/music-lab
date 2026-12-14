# Guitarra v2 ("forte"): curva fixa tipo caixa de amplificador (a guitarra é plana até 5 kHz, com calombo em 4 kHz)
# + de-harsh dinâmico por cima. Só o stem da guitarra muda; aplicado por diferença sobre a música com os S corrigidos.
import numpy as np, soundfile as sf, soxr, subprocess, json, pyloudnorm as pyln
from scipy import signal
fs=48000
mixS,_=sf.read('Ela_nao_tem_nocao_S_corrigido.wav'); N=len(mixS)
G=np.load('G48.npy').astype(np.float64)[:N]
# 1) curva fixa, fase linear (atraso compensado)
fpts=[0,1800,2500,3150,3600,4000,4500,5000,6300,8000,12000,24000]
gdb =[0,0,  -2.0,-4.0,-5.0,-6.0,-5.5,-5.0,-3.5,-2.5,-2.0,-2.0]
taps=2047
h=signal.firwin2(taps,np.array(fpts)/(fs/2),10**(np.array(gdb)/20),window='hann')
d=(taps-1)//2
Gs=signal.fftconvolve(G,h[:,None],axes=0)[d:d+N]
# 2) dinâmico por cima (mesma lógica da v1, limiar mais baixo, até 6 dB)
def lp(x,f): return signal.sosfiltfilt(signal.butter(4,f,'lowpass',fs=fs,output='sos'),x,axis=0)
low=lp(Gs,1600); mid=lp(Gs,5500)-low; top=Gs-low-mid
body=signal.sosfiltfilt(signal.butter(4,[200,1600],'bandpass',fs=fs,output='sos'),Gs,axis=0)
def env(x,ms=10):
    m=(x**2).mean(1); w=int(ms/1000*fs); return 10*np.log10(np.convolve(m,np.ones(w)/w,'same')+1e-20)
eM=env(mid); eB=env(body); ativo=eM>np.percentile(eM[eM>-90],40)
rel=eM-eB; ref=np.median(rel[ativo])
red=np.clip((rel-(ref+0.5))*0.9,0,6.0); red[~ativo]=0
r1=red[::48]; g=np.empty_like(r1); s=0.0; a=np.exp(-1/5); rl=np.exp(-1/120)
for i,v in enumerate(r1): s=v+(s-v)*(a if v>s else rl); g[i]=s
gs=np.repeat(g,48)[:N]; gs=np.pad(gs,(0,N-len(gs)),mode='edge')
Gn=low+mid*10**(-gs/20)[:,None]+top
nova=mixS+(Gn-G)
v1,_=sf.read('Ela_nao_tem_nocao_S_e_guitarra.wav')
def idx(x,t0,t1):
    s=x[int(t0*fs):int(t1*fs)].mean(1); f,P=signal.welch(s,fs,nperseg=4096)
    return 10*np.log10(P[(f>2500)&(f<6000)].sum()/P[(f>300)&(f<2000)].sum())
pts=[(2,5),(9,12),(36,38),(40,42),(60.5,61.8),(73,75),(80.8,82.8),(85.5,86.8),(132,135),(137,140),(142,147),(151,157.5)]
meter=pyln.Meter(fs)
info={'dinamico_medio_dB':round(float(gs[gs>0.05].mean()),1),'dinamico_max_dB':round(float(gs.max()),1),
      'pico_dbfs':round(float(20*np.log10(np.abs(nova).max())),2),
      'LUFS_antes_v1_v2':[round(meter.integrated_loudness(x),2) for x in (mixS,v1,nova)],
      'estridencia_antes_v1_v2':[(f'{a:.0f}-{b:.0f}s',round(idx(mixS,a,b),1),round(idx(v1,a,b),1),round(idx(nova,a,b),1)) for a,b in pts]}
# identidade: onde a guitarra está em silêncio, nada muda
dif=np.abs(nova-mixS).max(1); sil=np.abs(G).max(1)<1e-6
info['amostras_mudadas_onde_guitarra_muda_pct']=round(float((dif[sil]>1e-7).mean()*100),3)
sf.write('Ela_nao_tem_nocao_S_e_guitarra_forte.wav',nova,fs,subtype='PCM_24')
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','Ela_nao_tem_nocao_S_e_guitarra_forte.wav','-b:a','320k','Ela_nao_tem_nocao_S_e_guitarra_forte.mp3'],check=True)
sf.write('guitar_tratada_forte.flac',soxr.resample(Gn,fs,44100),44100,subtype='PCM_24')
# A/B/C com volume igualado por trecho: original, leve (v1), forte (v2)
tre=[3,41,61,82,137,151]; parts=[]; gap=np.zeros((int(0.5*fs),2)); f_=np.linspace(0,1,int(0.02*fs))[:,None]
for t in tre:
    seg=[x[int((t-0.5)*fs):int((t+3.5)*fs)].copy() for x in (mixS,v1,nova)]
    L0=meter.integrated_loudness(seg[0])
    for z in seg:
        z*=10**((L0-meter.integrated_loudness(z))/20); z[:len(f_)]*=f_; z[-len(f_):]*=f_[::-1]; parts+=[z,gap]
    parts.append(np.zeros((int(0.8*fs),2)))
sf.write('/tmp/abc.wav',np.concatenate(parts),fs,subtype='PCM_24')
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/tmp/abc.wav','-b:a','320k','ABC_guitarra_original_leve_forte.mp3'],check=True)
r=subprocess.run(['ffmpeg','-hide_banner','-i','Ela_nao_tem_nocao_S_e_guitarra_forte.mp3','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
info['mp3_true_peak']=[l.strip() for l in r.splitlines() if 'Peak:' in l][-1:]
print(json.dumps(info,ensure_ascii=False))
