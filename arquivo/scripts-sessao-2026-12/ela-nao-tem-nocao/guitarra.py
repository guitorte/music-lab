# Guitarra estridente ("serralheria"): de-harsh dinâmico só no stem da guitarra.
# Banda 1,6–5,5 kHz desce quando passa da relação normal com o corpo (200–1,6 kHz) da própria guitarra; o resto não muda.
# Aplica a diferença na música que já tem os S corrigidos: musica_nova = musica_S + (guitarra_tratada − guitarra).
import numpy as np, soundfile as sf, soxr, subprocess, json
from scipy import signal
fs=48000
mixS,_=sf.read('Ela_nao_tem_nocao_S_corrigido.wav'); N=len(mixS)
G=np.load('G48.npy').astype(np.float64)[:N]
def lp(x,f): return signal.sosfiltfilt(signal.butter(4,f,'lowpass',fs=fs,output='sos'),x,axis=0)
low=lp(G,1600); mid=lp(G,5500)-low; top=G-low-mid          # soma exata
body=signal.sosfiltfilt(signal.butter(4,[200,1600],'bandpass',fs=fs,output='sos'),G,axis=0)
def env(x,ms=10):
    m=(x**2).mean(1); w=int(ms/1000*fs); return 10*np.log10(np.convolve(m,np.ones(w)/w,'same')+1e-20)
eM=env(mid); eB=env(body)
ativo=eM>np.percentile(eM[eM>-90],40)                        # só quando a guitarra toca de verdade
rel=eM-eB; ref=np.median(rel[ativo])
excesso=np.clip(rel-(ref+1.0),0,None)*0.9                     # acima da relação típica + 1 dB
red=np.clip(excesso,0,8.0); red[~ativo]=0
# suaviza: ataque 5 ms, liberação 120 ms (calculado a cada 1 ms)
r1=red[::48]; g=np.empty_like(r1); s=0.0; a=np.exp(-1/5); rl=np.exp(-1/120)
for i,v in enumerate(r1): s=v+(s-v)*(a if v>s else rl); g[i]=s
gs=np.repeat(g,48)[:N]; gs=np.pad(gs,(0,N-len(gs)),mode='edge')
Gn=low+mid*10**(-gs/20)[:,None]+top
nova=mixS+(Gn-G)
info={'relacao_tipica_dB':round(float(ref),1),'reducao_media_quando_ativa_dB':round(float(gs[gs>0.05].mean()),1) if (gs>0.05).any() else 0,
      'reducao_max_dB':round(float(gs.max()),1),'tempo_com_reducao_s':round(float((gs>0.5).sum()/fs),1),
      'pico_dbfs':round(float(20*np.log10(np.abs(nova).max())),2)}
# medida: estridência da música (2,5–6 kHz − 300–2 kHz) nos momentos mais brilhantes da guitarra
def idx(x,t0,t1):
    s=x[int(t0*fs):int(t1*fs)].mean(1); f,P=signal.welch(s,fs,nperseg=4096)
    return 10*np.log10(P[(f>2500)&(f<6000)].sum()/P[(f>300)&(f<2000)].sum())
pts=[(30.5,31.8),(43,45),(60.5,61.8),(74,76),(80.8,82.8),(85.5,86.8),(132,135),(137,140),(142,147),(151,157.5)]
info['estridencia_antes_depois']=[(f'{a:.0f}-{b:.0f}s',round(idx(mixS,a,b),1),round(idx(nova,a,b),1)) for a,b in pts]
sf.write('Ela_nao_tem_nocao_S_e_guitarra.wav',nova,fs,subtype='PCM_24')
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','Ela_nao_tem_nocao_S_e_guitarra.wav','-b:a','320k','Ela_nao_tem_nocao_S_e_guitarra.mp3'],check=True)
Gn44=soxr.resample(Gn,fs,44100); sf.write('guitar_tratada.flac',Gn44,44100,subtype='PCM_24')
np.save('gs.npy',gs[::48].astype(np.float32))
# A/B: 4 trechos onde a redução mais age
g1=gs[::48]; cand=[]
for t in range(2,int(N/fs)-4):
    cand.append((g1[t*1000:(t+3)*1000].mean(),t))
cand.sort(reverse=True); escolhidos=[]
for v,t in cand:
    if all(abs(t-e)>8 for e in escolhidos): escolhidos.append(t)
    if len(escolhidos)==4: break
escolhidos.sort(); info['trechos_AB_s']=escolhidos
parts=[]; gap=np.zeros((int(0.6*fs),2)); f_=np.linspace(0,1,int(0.02*fs))[:,None]
for t in escolhidos:
    for z in (mixS[int((t-0.5)*fs):int((t+3.5)*fs)].copy(),nova[int((t-0.5)*fs):int((t+3.5)*fs)].copy()):
        z[:len(f_)]*=f_; z[-len(f_):]*=f_[::-1]; parts+=[z,gap]
sf.write('/tmp/abg.wav',np.concatenate(parts),fs,subtype='PCM_24')
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/tmp/abg.wav','-b:a','320k','AB_guitarra_antes_depois.mp3'],check=True)
print(json.dumps(info,ensure_ascii=False))
