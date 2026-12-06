# Máquina de Café da Firma: stems do zip (44,1 kHz) + sax e bateria novos do Suno (48 kHz, 130,72 s).
# Linha do tempo de saída = a do Suno (zip atrasado 1,648 s; medido nas viradas e no break 57,79–62,01 s).
# A: bateria nova no lugar da antiga, calada nas pausas da bateria original (≥0,8 s).  B: as duas baterias juntas.
import numpy as np, soundfile as sf, soxr, pyloudnorm as pyln, json, sys
from scipy import signal
W='/home/claude/maq'; FS=48000; D=1.648; M=pyln.Meter(FS)
def ld(f):
    x,f0=sf.read(f,dtype='float32'); x=x.astype(np.float64)
    return soxr.resample(x,f0,FS) if f0!=FS else x
sax=ld(f'{W}/sax.wav'); nd=ld(f'{W}/main.wav'); N=len(sax)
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
# ---- sax: passa-altas 100 Hz (o grave é do baixo), leve recuo em 2,5 kHz (presença da voz), ducking suave sob a voz
sos=signal.butter(2,100,'highpass',fs=FS,output='sos'); sx=signal.sosfiltfilt(sos,sax,axis=0)
def peak(f0,g,q):
    A=10**(g/40); w=2*np.pi*f0/FS; al=np.sin(w)/(2*q); b=[1+al*A,-2*np.cos(w),1-al*A]; a=[1+al/A,-2*np.cos(w),1-al/A]
    return np.array(b)/a[0],np.array(a)/a[0]
b,a=peak(2500,-1.5,1.0); sx=signal.lfilter(b,a,sx,axis=0)
ev=env_db(Z['voz'],0.05); ev=ev[::48]; act=np.clip((ev+42)/10,0,1)               # 0 = sem voz, 1 = voz plena
gd=-3.5*act; gd=smooth(gd,0.04,0.35); gd=np.repeat(gd,48)[:N]; gd=np.pad(gd,(0,N-len(gd)),mode='edge')
sx=sx*10**(gd/20)[:,None]
L_voz=lufs(Z['voz']); L_sx=lufs(sx); g_sax=(L_voz-8.0)-L_sx; sx*=10**(g_sax/20)     # sax ~8 LU abaixo da voz no total
info['sax']={'ganho_db':round(g_sax,1),'ducking_db':-3.5}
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
# ---- nível da bateria nova: mesma relação com a voz que a bateria original tinha
g_nd=lufs(Z['bat'])-lufs(nd); info['bateria_nova_ganho_db']=round(g_nd,1)
base=Z['voz']+Z['baixo']+Z['guit']+Z['piano']+Z['outros']
A=base+ndA*10**(g_nd/20)+sx
B=base+Z['bat']+nd*10**((g_nd-4)/20)+sx            # B: nova 4 dB abaixo, por cima da original
for nm,x in [('A',A),('B',B)]:
    pk=np.abs(x).max(); x=x/pk*0.5; sf.write(f'{W}/mix_{nm}.wav',x.astype(np.float32),FS,subtype='FLOAT')
    info[nm]={'LUFS_pre':round(lufs(x),1)}
# conferência: a voz em relação ao resto (antes do master), para A e B e para a mistura original do zip
def rel(x,v): return round(lufs(v)-lufs(x-v),1)
orig=base+Z['bat']; info['voz_menos_banda_dB']={'original_zip':rel(orig,Z['voz']),'A':rel(A,Z['voz']),'B':rel(B,Z['voz'])}
json.dump(info,open(f'{W}/mix_info.json','w'),indent=1); print(json.dumps(info,indent=1))
