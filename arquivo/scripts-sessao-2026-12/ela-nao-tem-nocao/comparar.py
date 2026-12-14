# Compara "Ela não tem noção" (versão forte) com "Miracle Man" (Elvis Costello): mix e stems.
import numpy as np, soundfile as sf, soxr, subprocess, json, librosa, pyloudnorm as pyln
from scipy import signal
R={}
def load(p,fs=44100):
    x,f=sf.read(p)
    if x.ndim==1: x=np.stack([x,x],1)
    return soxr.resample(x,f,fs) if f!=fs else x
fs=44100
A={'mix':load('/home/claude/ela/Ela_nao_tem_nocao_S_e_guitarra_forte.wav'),
   'voz':load('/home/claude/ela/voz.flac'),'lead':load('/home/claude/ela/sep/lead.flac'),'backing':load('/home/claude/ela/sep/backing.flac'),
   'guitarra':load('/home/claude/ela/guitar_tratada_forte.flac'),'guit_orig':load('/home/claude/ela/guit.flac'),
   'other':load('/home/claude/ela/sep/other.flac'),'instr':load('/home/claude/ela/instr.flac')}
A['bat+baixo']=A['instr']-A['guit_orig']-A['other']
B={'mix':load('mm.wav')}
for n in ['vocals','drums','bass','guitar','piano','other','instrumental']: B[n]=load(f'st/{n}.flac')
B['voz']=B.pop('vocals'); B['guitarra']=B.pop('guitar'); B['bat+baixo']=B['drums']+B['bass']
m=pyln.Meter(fs)
def ebu(path):
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',path,'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr.splitlines()
    g=lambda k:[l for l in r if l.strip().startswith(k)][-1].split(':')[1].split()[0]
    return dict(I=float(g('I')),LRA=float(g('LRA')),TP=float(g('Peak')))
R['ebu']={'ela':ebu('/home/claude/ela/Ela_nao_tem_nocao_S_e_guitarra_forte.wav'),'mm':ebu('mm.wav')}
def crest(x):
    s=x.mean(1); w=int(0.1*fs); n=len(s)//w; fr=s[:n*w].reshape(n,w)
    rms=np.sqrt((fr**2).mean(1)); pk=np.abs(fr).max(1); a=rms>np.percentile(rms,30)
    return round(float(np.median(20*np.log10(pk[a]/rms[a]))),1)
def st_profile(x):
    w=3*fs; h=fs; out=[]
    for i in range(0,len(x)-w,h): out.append(m.integrated_loudness(x[i:i+w]) if np.abs(x[i:i+w]).max()>1e-4 else -70)
    o=np.array(out); o=o[o>-40]; return dict(p10=round(float(np.percentile(o,10)),1),p50=round(float(np.median(o)),1),p95=round(float(np.percentile(o,95)),1))
R['crest_mix']={'ela':crest(A['mix']),'mm':crest(B['mix'])}
R['curto_prazo']={'ela':st_profile(A['mix']),'mm':st_profile(B['mix'])}
# tempo e tom
def tk(x):
    y=x.mean(1)[:fs*120].astype(np.float32); t,_=librosa.beat.beat_track(y=y,sr=fs)
    ch=librosa.feature.chroma_cqt(y=y[::2],sr=fs//2).mean(1)
    maj=np.array([6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88]); mi=np.array([6.33,2.68,3.52,5.38,2.6,3.53,2.54,4.75,3.98,2.69,3.34,3.17])
    nm=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']; best=max([(np.corrcoef(np.roll(p,k),ch)[0,1],nm[k]+s) for p,s in ((maj,' maior'),(mi,' menor')) for k in range(12)])
    return round(float(np.atleast_1d(t)[0]),1),best[1]
R['tempo_tom']={'ela':tk(A['mix']),'mm':tk(B['mix'])}
# espectro em bandas largas, relativo ao total
BAND=[('sub <60',20,60),('graves 60-250',60,250),('médio-grave 250-500',250,500),('médios 500-2k',500,2000),('presença 2-5k',2000,5000),('brilho 5-10k',5000,10000),('ar 10-16k',10000,16000)]
def bands(x,ref=None):
    f,P=signal.welch(x.mean(1),fs,nperseg=8192); tot=P[(f>20)&(f<16000)].sum() if ref is None else ref
    return [round(float(10*np.log10(P[(f>=a)&(f<b)].sum()/tot)),1) for _,a,b in BAND]
R['bandas_mix']={'nomes':[b[0] for b in BAND],'ela':bands(A['mix']),'mm':bands(B['mix'])}
# estéreo: lado/meio por banda e correlação
def width(x):
    M=(x[:,0]+x[:,1])/2; S=(x[:,0]-x[:,1])/2; out=[]
    for _,a,b in BAND[1:6]:
        sos=signal.butter(4,[a,b],'bandpass',fs=fs,output='sos'); out.append(round(float(10*np.log10((signal.sosfilt(sos,S)**2).sum()/(signal.sosfilt(sos,M)**2).sum())),1))
    c=np.corrcoef(x[:,0],x[:,1])[0,1]; return out,round(float(c),2)
R['lado_menos_meio_dB']={'ela':width(A['mix']),'mm':width(B['mix'])}
# nível de cada stem relativo à mix (LUFS)
def rel(D):
    L0=m.integrated_loudness(D['mix']); return {k:round(m.integrated_loudness(D[k])-L0,1) for k in ['voz','guitarra','bat+baixo','other']}
R['stems_vs_mix_LU']={'ela':rel(A),'mm':rel(B)}
R['mm_extra_LU']={k:round(m.integrated_loudness(B[k])-m.integrated_loudness(B['mix']),1) for k in ['drums','bass','piano']}
# timbre por stem: bandas relativas ao próprio total, só onde o stem toca
def active(x):
    s=x.mean(1); n=len(s)//fs; e=(s[:n*fs].reshape(n,fs)**2).mean(1); e=10*np.log10(e+1e-20)
    k=np.where(e>e.max()-25)[0]; return np.concatenate([x[t*fs:(t+1)*fs] for t in k])
R['timbre']={}
for k in ['voz','guitarra','bat+baixo']:
    R['timbre'][k]={'ela':bands(active(A[k])),'mm':bands(active(B[k]))}
# largura da voz e da guitarra
R['largura_stem']={k:{'ela':width(active(A[k]))[1],'mm':width(active(B[k]))[1]} for k in ['voz','guitarra']}
# punch da bateria: p95-mediana de quadros de 10 ms (45-120 Hz e 2-12k)
def punch(x,a,b):
    s=signal.sosfilt(signal.butter(4,[a,b],'bandpass',fs=fs,output='sos'),x.mean(1)); w=int(0.01*fs); n=len(s)//w
    e=10*np.log10((s[:n*w].reshape(n,w)**2).mean(1)+1e-20); e=e[e>e.max()-50]; return round(float(np.percentile(e,95)-np.median(e)),1)
R['punch_bat']={'ela_bat+baixo':(punch(A['bat+baixo'],45,120),punch(A['bat+baixo'],2000,12000)),'mm_drums':(punch(B['drums'],45,120),punch(B['drums'],2000,12000))}
json.dump(R,open('comparacao.json','w'),ensure_ascii=False,indent=1)
print(json.dumps(R,ensure_ascii=False))
