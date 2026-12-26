import numpy as np,librosa,csv
S='/tmp/claude-0/s/537791819289/scratchpad/'
y,sr=librosa.load(S+'zz/audio/voz.mp3',sr=22050); f=np.load(S+'zz/midi/vocals__f0__vocals.npz'); dt=float(f['dt'])
G=[(float(r['inicio_s']),float(r['fim_s']),float(r['altura'])) for r in csv.DictReader(open(S+'zz/midi/vocals__game-medium__vocals.csv')) if r['voz']=='1']
def H(a,b,p):
    s=y[int(a*sr):int(b*sr)]; X=np.abs(np.fft.rfft(s*np.hanning(len(s)),1<<16)); F=np.fft.rfftfreq(1<<16,1/sr); f0=440*2**((p-69)/12)
    h=[20*np.log10(X[(F>f0*k*.975)&(F<f0*k*1.025)].max()) for k in range(1,7)]; return np.round(np.array(h)-max(h)).astype(int).tolist()
print('trecho 66-78 s (GAME)'); 
for a,b,p in G:
    if 64<a<78: i,j=int(a/dt),int(b/dt); print(round(a,2),round(b-a,2),'GAME',p,'pyin',round(float(np.nanmedian(f['pitch'][i:j])),1),'crepe',round(float(np.nanmedian(f['crepe'][i:j])),1),H(a,b,p))
print('outros Si3..Ré#4 longos da música')
for a,b,p in G:
    if p>58 and not 64<a<78: print(round(a,2),round(b-a,2),p,H(a,b,p))
