import sys,json,csv,numpy as np,librosa,pretty_midi
from pathlib import Path
from scipy.signal import butter,sosfiltfilt
Z=Path('/tmp/claude-0/s/537791819289/scratchpad/zz'); f=json.load(open(Z/'ficha.json')); b=np.array(f['ritmo']['beats'])
sr=22050; A={k:librosa.load(str(Z/f'audio/{k}.mp3'),sr=sr)[0] for k in('bateria','baixo','harmonia','voz')}
d=[n for i in pretty_midi.PrettyMIDI(str(next(Z.glob('midi/drums*.mid')))).instruments for n in i.notes]
v=np.array([float(r['inicio_s']) for r in csv.DictReader(open(next(Z.glob('midi/*fusion*.csv'))))])
# ataque real: subida da energia em janelas de 1 ms
y=A['bateria']; h=22; e=np.sqrt(np.convolve(y**2,np.ones(66)/66,'same'))[::h]; tt=np.arange(len(e))*h/sr
def attack(t):
    k=(tt>t-.07)&(tt<t+.07); s=e[k]; p=s.argmax(); base=s[:p+1].min(); i=np.flatnonzero(s[:p+1]>base+.3*(s[p]-base)); return tt[k][i[0]]
sn=[n.start for n in d if n.pitch in(38,40)]; at=np.array([attack(t) for t in sn]); print('caixa: MIDI - ataque real (ms)',np.round(1000*np.percentile(np.array(sn)-at,[10,50,90]),1))
# ajuste de grade fixa sobre os ataques
B=np.arange(171.5,172.5,.002); c=[abs(np.exp(2j*np.pi*at*x/60).mean()) for x in B]; bp=B[np.argmax(c)]; T=60/bp; ph=np.angle(np.exp(2j*np.pi*at/T).mean())/2/np.pi*T%T
print('grade fixa',round(bp,3),'fase',round(ph,4),'coerência',round(max(c),4)); r=(at-ph)/T; print('desvio dos ataques da caixa (ms) p95',np.round(1000*T*np.percentile(np.abs(r-np.round(r)),95),1))
g=(b-ph)/T; k=np.round(g); print('batidas do notebook - grade (ms) p10/50/90',np.round(1000*T*np.percentile(g-k,[10,50,90]),1),'saltos',set(np.diff(k)))
g=(v-ph)/(T/1); print('voz - grade (ms) mediana',np.round(1000*T*np.median(g-np.round(g)),1))
idx=np.round((at-ph)/T).astype(int); print('caixa em pulsos mod 4',np.bincount(idx%4,minlength=4),'mod 8',np.bincount(idx%8,minlength=8)); print(idx.tolist())
kick=np.array([n.start for n in d if n.pitch==36]); ki=np.round((kick-ph)/T).astype(int); print('bumbo mod 8',np.bincount(ki%8,minlength=8))
# acordes: mudança de harmonia por pulso, mod 8 e 16
n=int(len(y)/sr/T); G=ph+T*np.arange(-1,n); C=librosa.feature.chroma_cqt(y=A['harmonia']+A['baixo'],sr=sr,hop_length=512); ct=librosa.frames_to_time(np.arange(C.shape[1]),sr=sr)
M=np.array([C[:,(ct>=a)&(ct<a+4*T)].mean(1) if a+4*T<ct[-1] else np.zeros(12) for a in G]); M/=np.linalg.norm(M,axis=1,keepdims=True)+1e-9
nov=np.array([1-M[i]@M[i-4] if i>=4 else 0 for i in range(len(M))])
for m in(4,8,16): print('mudança de acorde mod',m,'(pulso 0 = fase)',[round(float(nov[4:][(np.arange(4,len(nov))-1)%m==q].mean()),3) for q in range(m)])
low=sosfiltfilt(butter(4,150,fs=sr,output='sos'),A['baixo']); 
V=np.round((v-ph)/T).astype(int); print('voz mod 8',np.bincount(V%8,minlength=8)); 
s=[0]+[i for i in range(1,len(v)) if v[i]-v[i-1]>1.2]; print('início de frase (pulso, mod 8)',[(int(V[i]),int(V[i]%8)) for i in s])
json.dump(dict(T=T,ph=ph),open(Z.parent/'zgrid.json','w'))
