# Máquina de Café da Firma: stems do zip (44,1 kHz) + sax e bateria novos do Suno (48 kHz, 130,72 s).
# Linha do tempo de saída = a do Suno (zip atrasado 1,648 s; medido nas viradas e no break 57,79–62,01 s).
# v3: bateria nova com timbre casado à bateria original (EQ de fase linear) e nível = original +1 dB (pedido: 'levemente mais alta').
# v2 (pedido do autor): sem sax; só a bateria nova, tratada (maq_drums: cauda dos pratos −5 dB, agudos mais estreitos) e calada nas pausas da original.
import numpy as np, soundfile as sf, soxr, pyloudnorm as pyln, json, sys
sys.path.insert(0,'/home/claude/scripts'); from maq_drums import tratar, casar_timbre
from scipy import signal
W='/home/claude/maq'; FS=48000; D=1.648; M=pyln.Meter(FS)
def ld(f):
    x,f0=sf.read(f,dtype='float32'); x=x.astype(np.float64)
    return soxr.resample(x,f0,FS) if f0!=FS else x
nd=ld(f'{W}/main.wav'); N=len(nd); nd,_=tratar(nd)
Z={k:ld(f'{W}/st/{f}.flac') for k,f in [('voz','vocals (4)'),('bat','drums'),('baixo','bass'),('guit','guitar'),('piano','piano'),('outros','other (2)')]}
n0=int(round(D*FS))
def place(x): y=np.zeros((N,2)); m=min(len(x),N-n0); y[n0:n0+m]=x[:m]; return y
Z={k:place(v) for k,v in Z.items()}
def lufs(x): return M.integrated_loudness(x)
def env_db(x,win=0.03):
    w=int(win*FS); e=np.sqrt(np.convolve(x.mean(1)**2,np.ones(w)/w,'same')); return 20*np.log10(e+1e-9)
def smooth(g,att,rel):
    a=np.exp(-1/(att*FS)); r=np.exp(-1/(rel*FS)); out=np.empty_like(g); s=g[0]
    for i,v in enumerate(g): c=a if v<s else r; s=v+(s-v)*c; out[i]=s
    return out
info={}
# ---- pausas da bateria original (≥0,8 s, no tempo do Suno)
eb=env_db(Z['bat'],0.01)[::480]; q=eb<-50; P=[]; i=0
while i<len(q):
    if q[i]:
        j=i
        while j<len(q) and q[j]: j+=1
        t0,t1=i*0.01,j*0.01
        if t1-t0>=0.8 and t0>D+0.5 and t1<N/FS-3.5: P.append((t0,t1))
        i=j
    else: i+=1
info['pausas']=[(round(a,2),round(b,2)) for a,b in P]
gate=np.ones(N)
for t0,t1 in P:
    a0=int((t0+0.05)*FS); a1=int((t1-0.03)*FS); fo=int(0.06*FS); fi=int(0.01*FS)
    gate[a0:a0+fo]=np.minimum(gate[a0:a0+fo],np.linspace(1,0,fo)); gate[a0+fo:a1-fi]=0; gate[a1-fi:a1]=np.minimum(gate[a1-fi:a1],np.linspace(0,1,fi))
ndA=nd*gate[:,None]
ndA,curva=casar_timbre(ndA,Z['bat'],max_boost=6.0); info['eq_bateria_nova']={int(k):float(v) for k,v in curva.items()}
# ---- nível da bateria nova: mesma relação com a voz que a bateria original tinha
def _bp(x,lo,hi): return signal.sosfiltfilt(signal.butter(4,[lo,hi],'bandpass',fs=FS,output='sos'),x,axis=0)
def _r(x): return 20*np.log10(np.sqrt((x**2).mean())+1e-12)
# nível pela região da voz (1–4 kHz), onde a bateria brigava com ela: original +1 dB
g_nd=_r(_bp(Z['bat'],1000,4000))+1.0-_r(_bp(ndA,1000,4000)); info['bateria_nova_ganho_db']=round(g_nd,1)
base=Z['voz']+Z['baixo']+Z['guit']+Z['piano']+Z['outros']
A=base+ndA*10**(g_nd/20)
for nm,x in [('v3',A)]:
    pk=np.abs(x).max(); x=x/pk*0.5; sf.write(f'{W}/mix_{nm}.wav',x.astype(np.float32),FS,subtype='FLOAT')
    info[nm]={'LUFS_pre':round(lufs(x),1)}
# conferência: a voz em relação ao resto (antes do master), para A e B e para a mistura original do zip
def rel(x,v): return round(lufs(v)-lufs(x-v),1)
orig=base+Z['bat']; info['voz_menos_banda_dB']={'original_zip':rel(orig,Z['voz']),'v3':rel(A,Z['voz'])}
json.dump(info,open(f'{W}/mix_info_v3.json','w'),indent=1); print(json.dumps(info,indent=1))
def bp(x,lo,hi): return signal.sosfiltfilt(signal.butter(4,[lo,hi],'bandpass',fs=FS,output='sos'),x,axis=0)
def r(x): return 20*np.log10(np.sqrt((x**2).mean())+1e-12)
dr=ndA*10**(g_nd/20)
print('bateria v3 menos original: 1–4 kHz %+.1f dB | graves 40–150 %+.1f | 5–12 kHz %+.1f | LUFS %+.1f'%(r(bp(dr,1000,4000))-r(bp(Z['bat'],1000,4000)),r(bp(dr,40,150))-r(bp(Z['bat'],40,150)),r(bp(dr,5000,12000))-r(bp(Z['bat'],5000,12000)),lufs(dr)-lufs(Z['bat'])))
print('voz menos bateria, 1–4 kHz: original %.1f | v3 %.1f dB'%(r(bp(Z['voz'],1000,4000))-r(bp(Z['bat'],1000,4000)),r(bp(Z['voz'],1000,4000))-r(bp(dr,1000,4000))))
