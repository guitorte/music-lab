# "Ela não tem noção" na direção de "Miracle Man" (Elvis Costello): remix por stem + master.
# Stems (48 kHz): voz já com os S corrigidos (v48n), guitarra (G48), other (O48), resto = instrumental − guitarra − other (bateria+baixo).
# saída = resíduo + voz' + guitarra' + other' + resto'  (resíduo = mix − voz − instrumental, −60 dB, preservado)
import sys; sys.path.insert(0,'/home/claude/music-lab')
import numpy as np, soundfile as sf, soxr, subprocess, json, pyloudnorm as pyln
from scipy import signal
from lib.dsp import peq, shelf, eq, hp, lp, ms, lr, fast_stage, limit
from lib.metrics import codec_peaks, true_peak
fs=48000; meter=pyln.Meter(fs)
mixS,_=sf.read('Ela_nao_tem_nocao_S_corrigido.wav'); N=len(mixS)
V=np.load('v48n.npy')[:N].astype(float); I=np.load('I48.npy')[:N].astype(float); G=np.load('G48.npy')[:N].astype(float); O=np.load('O48.npy')[:N].astype(float)
R=I-G-O; resid=mixS-V-I
fc=np.array([100,125,160,200,250,315,400,500,630,800,1000,1250,1600,2000,2500,3150,4000,5000,6300,8000,10000,12500,16000])
def active(x,f):
    s=x.mean(1); n=len(s)//f; e=10*np.log10((s[:n*f].reshape(n,f)**2).mean(1)+1e-20); k=np.where(e>e.max()-25)[0]
    return np.concatenate([x[t*f:(t+1)*f] for t in k])
def third(x,f):
    fr,P=signal.welch(x.mean(1),f,nperseg=16384); v=10*np.log10(np.array([P[(fr>c/2**(1/6))&(fr<c*2**(1/6))].sum() for c in fc])+1e-30)
    return v-v[list(fc).index(1000)]
def fir(curve_db, f_pts, taps=4095):
    f=np.r_[0,f_pts,fs/2]; g=np.r_[curve_db[0],curve_db,curve_db[-1]]
    return signal.firwin2(taps,f/(fs/2),10**(g/20),window='hann')
def apply_fir(x,h):
    d=(len(h)-1)//2; return signal.fftconvolve(x,h[:,None],axes=0)[d:d+len(x)]
# ---------- 1) guitarra Costello ----------
mmg,fm=sf.read('ref/st/guitar.flac')
d=third(active(mmg,fm),fm)-third(active(G,fs),fs)
w=np.where(fc>=3500,1.0,0.6)                        # acima de 3,5 kHz casa 100% (é onde estava a serralheria); abaixo, 60%
curve=np.clip(d*w,-12,3); curve=np.convolve(np.r_[curve[0],curve,curve[-1]],[0.25,0.5,0.25],'valid')   # suaviza
curve[fc<=125]=curve[fc==160][0]*0.5
curve=np.where(fc>=4000,np.clip(curve-3.0,-14,3),curve)   # 3 dB a mais acima de 4 kHz: compensa a recomposição de volume
Gq=apply_fir(G,fir(curve,fc))
def deharsh(x,lo,hi,maxdb):
    b=signal.sosfiltfilt(signal.butter(4,[lo,hi],'bandpass',fs=fs,output='sos'),x,axis=0)
    body=signal.sosfiltfilt(signal.butter(4,[200,1600],'bandpass',fs=fs,output='sos'),x,axis=0)
    env=lambda y:10*np.log10(np.convolve((y**2).mean(1),np.ones(480)/480,'same')+1e-20)
    eb,eo=env(b),env(body); at=eb>np.percentile(eb[eb>-90],40); rel=eb-eo; ref=np.median(rel[at])
    red=np.clip((rel-(ref+1))*0.9,0,maxdb); red[~at]=0
    r1=red[::48]; g=np.empty_like(r1); s=0.0; a=np.exp(-1/5); rl=np.exp(-1/120)
    for i,v in enumerate(r1): s=v+(s-v)*(a if v>s else rl); g[i]=s
    gs=np.repeat(g,48)[:len(x)]; gs=np.pad(gs,(0,len(x)-len(gs)),mode='edge')
    return x-b+b*10**(-gs/20)[:,None], gs
Gq,gsg=deharsh(Gq,3500,6500,6.0)
Gq=Gq*10**(1.5/20)                                   # guitarra +1,5 dB
Gq[:,0]*=1.12; Gq[:,1]*=0.84                         # puxada para a esquerda (~25%)
# ---------- 2) voz: menos médio-grave, topo −2 dB, ~1 LU mais integrada ----------
Lv=meter.integrated_loudness(V)
Vq=eq(V,[peq(fs,450,-4.0,0.8),peq(fs,220,-1.5,1.0),shelf(fs,9000,-2.0)])
VOZ_ALVO=-3.9   # LU da voz em relação à mix (Miracle Man: −4,0; antes: −2,9)
# ---------- 3) bateria+baixo: menos 160 Hz, mais grave fundo, pratos −2,5 dB ----------
Rq=eq(R,[peq(fs,160,-5.5,1.0),peq(fs,48,3.0,0.9),peq(fs,5000,-2.5,0.9),shelf(fs,8000,-2.5)])
Oq=eq(O,[peq(fs,5000,-2.5,0.9),shelf(fs,8000,-2.0)])
def slap(v,ms_=105,g_db=-13):
    m=(v[:,0]+v[:,1])/2; m=signal.sosfiltfilt(signal.butter(2,[400,3500],'bandpass',fs=fs,output='sos'),m)
    k=int(ms_/1000*fs); dly=np.r_[np.zeros(k),m[:-k]]*10**(g_db/20); return np.stack([dly,dly],1)
# ---------- 4) master ----------
def master(y,target):
    y=y*10**(np.load('ride_db.npy')[:len(y)]/20)[:,None]   # devolve o contraste 1:36–2:06 da versão anterior
    y=hp(y,fs,25); y=eq(y,[peq(fs,4600,-1.2,1.2)]); M,S=ms(y); S=hp(S,fs,110); y=lr(M,S); y=lp(y,fs,16500)
    gg=target-meter.integrated_loudness(y)
    for _ in range(4):
        z,nd=fast_stage(y*10**(gg/20),fs); out,grd=limit(z,fs,-2.9); gg+=target-meter.integrated_loudness(out)
    return out,grd,nd
res={}
rest_=resid+Gq+Oq+Rq
for _ in range(4):
    Vq*=10**((VOZ_ALVO-(meter.integrated_loudness(Vq)-meter.integrated_loudness(rest_+Vq)))/20)
mixA=rest_+Vq; mixB=mixA+slap(Vq)
for tgt in (-12.5,-13.0):
    outA,grd,nd=master(mixA,tgt)
    res[str(tgt)]={'gr_p99':round(float(np.percentile(grd,99)),2),'gr_max':round(float(grd.max()),2),'rapido_p99':round(float(np.percentile(nd,99)),2)}
    if np.percentile(grd,99)<=2.5: break
outB,grdB,_=master(mixB,tgt)
for nm,o in (('Ela_nao_tem_nocao_Costello',outA),('Ela_nao_tem_nocao_Costello_slapback',outB)):
    sf.write(nm+'.wav',o,fs,subtype='PCM_24')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',nm+'.wav','-b:a','320k',nm+'.mp3'],check=True)
res['alvo']=tgt; res['LUFS']=round(meter.integrated_loudness(outA),2); res['TP']=round(float(true_peak(outA)),2)
res['codecs']=codec_peaks('Ela_nao_tem_nocao_Costello.wav')
res['curva_guitarra']={int(f):round(float(c),1) for f,c in zip(fc,curve)}
res['deharsh_guit_medio_max']=(round(float(gsg[gsg>0.05].mean()),1),round(float(gsg.max()),1))
L0=meter.integrated_loudness(mixA)
res['stems_LU_vs_mix']={'voz':round(meter.integrated_loudness(Vq)-L0,1),'guitarra':round(meter.integrated_loudness(Gq)-L0,1)}
forte,_=sf.read('Ela_nao_tem_nocao_S_e_guitarra_forte.wav'); leve,_=sf.read('Ela_nao_tem_nocao_S_e_guitarra.wav')
def idx(x,t0,t1):
    s=x[int(t0*fs):int(t1*fs)].mean(1); f,P=signal.welch(s,fs,nperseg=4096); return round(float(10*np.log10(P[(f>2500)&(f<6000)].sum()/P[(f>300)&(f<2000)].sum())),1)
pts=[(2,5),(9,12),(36,38),(60.5,61.8),(73,75),(80.8,82.8),(132,135),(137,140),(142,147),(151,157.5)]
res['estrid_S_leve_forte_nova']=[(f'{a:.0f}s',idx(mixS,a,b),idx(leve,a,b),idx(forte,a,b),idx(outA,a,b)) for a,b in pts]
# 4-5 kHz absoluto da guitarra (onde morava a serralheria), igualado pelo loudness da mix
def b45(x,mix):
    s=signal.sosfiltfilt(signal.butter(4,[3800,5600],'bandpass',fs=fs,output='sos'),x.mean(1)); return 10*np.log10((s**2).mean())-meter.integrated_loudness(mix)
Gf=sf.read('guitar_tratada_forte.flac')[0]; Gf=soxr.resample(Gf,44100,fs)[:N]
res['guit_4-5k_rel_mix_orig_forte_nova']=[round(b45(G,mixS),1),round(b45(Gf,forte),1),round(b45(Gq,mixA),1)]
# equilíbrio vs Miracle Man (rel 1 kHz)
mm,fmm=sf.read('ref/mm.wav')
res['mix_rel1k_ela_antes_nova_mm']={int(f):(round(float(a),1),round(float(b),1),round(float(c),1)) for f,a,b,c in zip(fc,third(mixS,fs),third(outA,fs),third(mm,fmm)) if f in (100,160,250,400,630,1000,2500,4000,6300,10000,16000)}
sosA=signal.butter(4,[3800,5600],'bandpass',fs=fs,output='sos')
def ab(x,a,b): s_=signal.sosfiltfilt(sosA,x[int(a*fs):int(b*fs)].mean(1)); return round(float(10*np.log10((s_**2).mean())-meter.integrated_loudness(x)),1)
res['serralheria_3.8-5.6k_igual_loudness_S_forte_nova']=[(f'{a:.0f}s',ab(mixS,a,b),ab(forte,a,b),ab(outA,a,b)) for a,b in pts]
M_,S_=ms(outA); res['correlacao_LR']=round(float(np.corrcoef(outA[:,0],outA[:,1])[0,1]),3)
np.save('costello_outA.npy',outA.astype(np.float32))
json.dump(res,open('costello.json','w'),ensure_ascii=False,indent=1); print(json.dumps(res,ensure_ascii=False))
