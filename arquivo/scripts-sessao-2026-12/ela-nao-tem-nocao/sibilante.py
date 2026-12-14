# "Ela não tem noção": o S de "desconfiou" e de "explana" sai chiado (puxado para "x", centróide ~5,5 kHz;
# os S limpos da própria música ficam em ~7,5 kHz). Corrige só a fricativa: a curva espectral dela vira a média dos S limpos.
# Funciona no vocal separado e passa a diferença para a mix: mix + (voz_nova − voz), zero fora das janelas.
import numpy as np, soundfile as sf, soxr, json, subprocess
from scipy import signal

ALVOS=[(28.575,28.795),(69.725,69.950),(111.055,111.295),(138.190,138.440),(31.585,31.730),(35.440,35.600),(72.755,72.860),(76.630,76.785),(114.000,114.090),(117.880,118.010),(141.195,141.315),(145.060,145.220)]
ROTULOS=['noção 1','noção 2','noção 3','noção 4','desconfiou 1','explana 1','desconfiou 2','explana 2','desconfiou 3','explana 3','desconfiou 4','explana 4']
REFS=[(38.535,38.63),(79.71,79.81),(120.905,121.005),(45.6,45.715),(44.705,44.835),(92.64,92.70),(60.615,60.72)]
NF,HOP=1024,128

def espectro(y,fs,t0,t1):
    f,P=signal.welch(y[int(t0*fs):int(t1*fs)],fs,nperseg=NF); return f,P

def corrigir(voz,fs):
    y=voz.mean(1); f,_=espectro(y,fs,*REFS[0])
    # S de referência: média normalizada pela energia em 4,5–11 kHz
    band=(f>=4500)&(f<11000); Pr=np.zeros_like(f)
    for r in REFS:
        _,P=espectro(y,fs,*r); Pr+=P/P[band].sum()
    Pr/=len(REFS)
    out=voz.copy(); info=[]
    for (c0,c1),rot in zip(ALVOS,ROTULOS):
        _,Pf=espectro(y,fs,c0,c1); Pfn=Pf/Pf[band].sum()
        G=10*np.log10((Pr+1e-20)/(Pfn+1e-20))                # ganho em dB (razão de potência em dB = ganho em dB)
        oct3=np.exp(np.convolve(np.log(np.maximum(f,1)),np.ones(1),'same'))
        # suaviza em ~1/3 de oitava
        Gs=np.array([G[(f>=fi/2**(1/6))&(f<=fi*2**(1/6))].mean() if fi>0 else 0 for fi in f])
        Gs=np.clip(Gs,-15,6); Gs[f<1000]=0; tr=(f>=1000)&(f<1500); Gs[tr]*=(f[tr]-1000)/500
        g=10**(Gs/20)
        a=int((c0-0.03)*fs); b=int((c1+0.03)*fs); pad=NF
        seg=voz[a-pad:b+pad]
        fr,tt,Z=signal.stft(seg,fs,nperseg=NF,noverlap=NF-HOP,axis=0)   # Z: (freq, canal, tempo)
        t_abs=tt+(a-pad)/fs
        w=np.clip(np.minimum((t_abs-(c0-0.015))/0.02,((c1+0.015)-t_abs)/0.02),0,1)   # rampa de 20 ms nas bordas
        w=np.sin(w*np.pi/2)**2
        mask=1+w[None,None,:]*(g[:,None,None]-1)
        _,zr=signal.istft(Z*mask,fs,nperseg=NF,noverlap=NF-HOP,time_axis=-1,freq_axis=0)
        zr=zr.T[:len(seg)] if zr.shape[0]==2 else zr[:len(seg)]
        if zr.shape[1]!=2: zr=zr.T
        novo=zr[pad:pad+(b-a)]
        # costura: fora de [a,b] nada muda; dentro, cruzamento de 10 ms nas pontas
        k=int(0.01*fs); x=np.ones(b-a); x[:k]=np.linspace(0,1,k); x[-k:]=np.linspace(1,0,k)
        out[a:b]=voz[a:b]+(novo-voz[a:b])*x[:,None]
        info.append((rot,c0,c1,np.round(Gs[(f>2000)&(f<4500)].mean(),1),np.round(Gs[(f>6500)&(f<10000)].mean(),1)))
    return out,info

if __name__=='__main__':
    mix,fs=sf.read('mix.wav'); v44,fv=sf.read('voz.flac')
    v48=soxr.resample(v44,fv,fs)[:len(mix)]
    if len(v48)<len(mix): v48=np.vstack([v48,np.zeros((len(mix)-len(v48),2))])
    v48n,info=corrigir(v48,fs)
    nova=mix+(v48n-v48)
    print('ajustes (dB médio em 2–4,5 kHz | 6,5–10 kHz):'); [print(' ',i) for i in info]
    # prova de identidade fora das janelas
    d=np.abs(nova-mix).max(1)>0; t=np.where(d)[0]/fs
    fora=[x for x in t if not any(c0-0.031<=x<=c1+0.031 for c0,c1 in ALVOS)]
    print('amostras alteradas fora das janelas:',len(fora),'| tempo alterado total %.2f s'%(d.sum()/fs))
    pk=np.abs(nova).max(); print('pico %.2f dBFS (original %.2f)'%(20*np.log10(pk),20*np.log10(np.abs(mix).max())))
    sf.write('Ela_nao_tem_nocao_S_corrigido.wav',nova,fs,subtype='PCM_24')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i','Ela_nao_tem_nocao_S_corrigido.wav','-b:a','320k','Ela_nao_tem_nocao_S_corrigido.mp3'],check=True)
    # vocal separado corrigido, na taxa dele (44,1 kHz)
    v44n,_=corrigir(v44,fv); sf.write('vocals_S_corrigido.flac',v44n,fv,subtype='PCM_24')
    np.save('v48n.npy',v48n.astype(np.float32))
    # A/B: cada frase original e depois corrigida
    parts=[]; gap=np.zeros((int(0.6*fs),2))
    for (c0,c1) in [ALVOS[0],ALVOS[1],ALVOS[2],ALVOS[3]]:
        s0,s1=int((c0-1.2)*fs),int((c1+1.0)*fs); f_=np.linspace(0,1,int(0.02*fs))[:,None]
        for z in (mix[s0:s1].copy(),nova[s0:s1].copy()):
            z[:len(f_)]*=f_; z[-len(f_):]*=f_[::-1]; parts+=[z,gap]
    sf.write('/tmp/ab.wav',np.concatenate(parts),fs,subtype='PCM_24')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/tmp/ab.wav','-b:a','320k','AB_nocao_original_vs_corrigido.mp3'],check=True)
