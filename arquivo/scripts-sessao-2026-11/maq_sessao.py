# Sessão da "Máquina de Café" para a mesa: estado de partida = mix v3 (antes do master).
import numpy as np, soundfile as sf, soxr, sys
from scipy import signal
sys.path.insert(0,'/home/claude/scripts'); sys.path.insert(0,'/home/claude/music-lab/tools')
from maq_drums import tratar, casar_timbre
from preparar_mesa import preparar
W='/home/claude/maq'; FS=48000; D=1.648
def ld(f):
    x,f0=sf.read(f,dtype='float64'); return soxr.resample(x,f0,FS) if f0!=FS else x
Z={k:ld(f'{W}/st/{f}.flac') for k,f in [('voz','vocals (4)'),('bat','drums'),('baixo','bass'),('guit','guitar'),('piano','piano'),('outros','other (2)')]}
nd=ld(f'{W}/main.wav'); N=len(nd); nd,_=tratar(nd); n0=int(round(D*FS))
bat=np.zeros((N,2)); m=min(len(Z['bat']),N-n0); bat[n0:n0+m]=Z['bat'][:m]
# pausas da bateria original (mesma regra da v3)
w=int(0.01*FS); e=20*np.log10(np.sqrt(np.convolve(bat.mean(1)**2,np.ones(w)/w,'same'))+1e-9)[::480]; q=e<-50; P=[]; i=0
while i<len(q):
    if q[i]:
        j=i
        while j<len(q) and q[j]: j+=1
        t0,t1=i*0.01,j*0.01
        if t1-t0>=0.8 and t0>D+0.5 and t1<N/FS-3.5: P.append((t0,t1))
        i=j
    else: i+=1
gate=np.ones(N)
for t0,t1 in P:
    a0=int((t0+0.05)*FS); a1=int((t1-0.03)*FS); fo=int(0.06*FS); fi=int(0.01*FS)
    gate[a0:a0+fo]=np.minimum(gate[a0:a0+fo],np.linspace(1,0,fo)); gate[a0+fo:a1-fi]=0; gate[a1-fi:a1]=np.minimum(gate[a1-fi:a1],np.linspace(0,1,fi))
ndA=nd*gate[:,None]; ndA,_=casar_timbre(ndA,bat,max_boost=6.0)
bp=lambda x:signal.sosfiltfilt(signal.butter(4,[1000,4000],'bandpass',fs=FS,output='sos'),x,axis=0)
r=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-12)
ndA*=10**((r(bp(bat))+1.0-r(bp(ndA)))/20)
v3,_=sf.read(f'{W}/Maquina_de_Cafe_da_Firma_v3_24bit.wav')
F=[dict(id='voz',nome='Voz',audio=Z['voz'],deslocamento_s=D,cor='voz'),
   dict(id='bateria',nome='Bateria nova (tratada)',audio=ndA,cor='bateria'),
   dict(id='baixo',nome='Baixo',audio=Z['baixo'],deslocamento_s=D,cor='grave'),
   dict(id='piano',nome='Piano',audio=Z['piano'],deslocamento_s=D,cor='harmonia'),
   dict(id='outros',nome='Cordas e outros',audio=Z['outros'],deslocamento_s=D,cor='harmonia'),
   dict(id='guitarra',nome='Guitarra',audio=Z['guit'],deslocamento_s=D,cor='harmonia'),
   dict(id='bateria_original',nome='Bateria original',audio=Z['bat'],deslocamento_s=D,mudo=True,cor='bateria'),
   dict(id='ref_instrumental',nome='Instrumental original',arquivo=f'{W}/instr.flac',deslocamento_s=D,tipo='referencia'),
   dict(id='ref_v3',nome='Minha v3 (master)',audio=v3,tipo='referencia')]
m=preparar('Máquina de Café da Firma',F,f'{W}/sessao')
print(m['duracao_s'],[(f['id'],f['compensacao_db'],f['rms_db']) for f in m['faixas']])
