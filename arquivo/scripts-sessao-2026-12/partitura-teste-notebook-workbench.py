"""Roda as células do notebook com motores falsos; a voz é o stem real, o acompanhamento é sintético em 3/4."""
import sys,json,types,os,shutil,numpy as np,soundfile as sf,zipfile
from pathlib import Path
X=Path('/tmp/claude-0/s/537791819289/scratchpad/xmas'); TAG=os.environ.get('TAG','a'); W0=X.parent/('nb_'+TAG); shutil.rmtree(W0,ignore_errors=True); (W0/'audio').mkdir(parents=True)
sys.path.insert(0,'/home/user/audio/music-to-midi')
from modules import workbench as W
import pretty_midi
W.WORK=W0/'colab'
b=np.load(X/'beats.npy')-3.5; voz,fs=sf.read(X/'xmas.wav',always_2d=True); n=len(voz); rng=np.random.default_rng(0)
bass,dr,ha=np.zeros(n),np.zeros(n),np.zeros(n)
for i,t in enumerate(b):
    if t<0 or t>55.5: continue
    k=(i-8)%3; bar=(i-8)//3; root=50+[0,7,9,5][(bar//2)%4]; L=int(.4*fs); T=np.arange(L)/fs; o=int(t*fs); L=min(L,n-o); T=T[:L]
    if k==0: bass[o:o+L]+=.3*np.sin(2*np.pi*440*2**((root-12-69)/12)*T)*np.exp(-T*3)
    ha[o:o+L]+=.05*sum(np.sin(2*np.pi*440*2**((root+j-69)/12)*T) for j in(0,4,7))*np.exp(-T*2)
    dr[o:o+L]+=rng.normal(size=L)*np.exp(-T*50)*(.05 if k==0 else .15)
st=lambda a:np.stack([a,a],1); mix=voz+st(bass+dr+ha); sf.write(W0/'audio'/'Minha Música.wav',mix,fs,subtype='FLOAT')
fake={'vocals':voz,'drums':st(dr),'bass':st(bass),'guitar':st(ha*.5),'piano':st(ha*.5),'other':st(ha*0)}
W.run_separator=lambda src,model,work:({'noreverb':voz} if 'dereverb' in model else fake,fs)
d=3.49
def game(stem,out,size,language,detail=None):
    pm=pretty_midi.PrettyMIDI();I=pretty_midi.Instrument(80);rows=['inicio_s,fim_s,altura,voz']
    for a,e,p in W.V.read_game(X/'game.mid'):
        if e>d and a-d<56: I.notes.append(pretty_midi.Note(90,int(p),max(0,a-d),e-d)); rows.append(f'{max(0,a-d):.3f},{e-d:.3f},{p+.21:.3f},1')
    pm.instruments.append(I); pm.write(str(out)); detail and Path(detail).write_text('\n'.join(rows)+'\n')
W.B.game=game
def bp(stem,part,out):
    pm=pretty_midi.PrettyMIDI();I=pretty_midi.Instrument(33); I.notes=[pretty_midi.Note(80,45,float(t),float(t)+.3) for t in b[8::3] if 0<t<55]; pm.instruments.append(I); pm.write(str(out))
W.B.basic_pitch=bp; W.B.setup_adt_str=lambda:'py'; W.B.adt_str=lambda s,o,python:bp(s,'drums',o)
W.U.find_folder=lambda f:W0/'audio'
got=[]
import librosa
_c=np.load(X/'crepe.npz'); W.V._crepe=lambda m,fs,n: librosa.hz_to_midi(np.interp(np.arange(n)*W.V.DT,np.arange(len(_c['f']))*.01,_c['f']))
ip=types.ModuleType('IPython');idp=types.ModuleType('IPython.display');idp.Audio=lambda p:p;idp.display=lambda p:print('ÁUDIO',p,os.path.getsize(p));ip.display=idp;sys.modules.update({'IPython':ip,'IPython.display':idp})
g=types.ModuleType('google');c=types.ModuleType('google.colab');c.drive=types.SimpleNamespace(mount=lambda p:None);c.files=types.SimpleNamespace(download=got.append);g.colab=c
sys.modules.update({'google':g,'google.colab':c})
import subprocess as sp; real=sp.run; sp.run=lambda a,*k,**q: types.SimpleNamespace(returncode=0) if a[0]=='git' else real(a,*k,**q)
nb=json.load(open('/home/user/audio/music-to-midi/notebooks/Song_Workbench.ipynb')); ns={}
rep=dict(a.split('=>') for a in sys.argv[1:])
for i,cell in enumerate(nb['cells']):
    if cell['cell_type']!='code' or i==1: continue
    s=''.join(cell['source'])
    for a,e in rep.items(): s=s.replace(a,e)
    if 'LETRA =' in s: s=s.replace('LETRA = """\n','LETRA = """\nprimeira linha\nsegunda linha')
    print(f'\n######## célula {i}: {s.splitlines()[0]}',flush=True); exec(compile(s,f'c{i}','exec'),ns)
P=ns['P']; print('\n==== verificação')
print('baixados',got); z=zipfile.ZipFile(got[-1]); print([(x.filename,x.file_size) for x in z.infolist()])
f=json.loads(z.read('ficha.json')); print({k:(v if k!='ritmo' else {a:c for a,c in v.items() if a!='beats'}) for k,v in f.items() if k not in('estrutura',)})
pm=pretty_midi.PrettyMIDI(str(P.export/'Minha Música.mid')) if (P.export/'Minha Música.mid').exists() else None
m=sorted(P.export.glob('*.mid')); print([q.name for q in m])
full=[q for q in m if '__' not in q.name and 'instr' not in q.name][0]; pm=pretty_midi.PrettyMIDI(str(full)); db=pm.get_downbeats(); one=b[8::3]; one=one[(one>1)&(one<54)]
print('compasso no MIDI',pm.time_signature_changes,'erro das barras (ms, mediana/máx)',1000*np.median([abs(db-t).min() for t in one]).round(4),1000*max(abs(db-t).min() for t in one))
raw=W.V.read_game(P.midi/P.state['midi']['vocals']); v=[i for i in pm.instruments if i.name=='vocals'][0]
print('notas da voz: ',len(raw),len(v.notes),'deslocamento máx ms',1000*max(abs(a[0]-q.start) for a,q in zip(raw,sorted(v.notes,key=lambda q:q.start))))
if 'fusion' in P.state['midi']['vocals']: e=pretty_midi.PrettyMIDI(str(full.with_name(full.stem+'__vocals_expressivo.mid'))).instruments[0]; print('expressivo: bends',len(e.pitch_bends),'último',e.pitch_bends[-1].pitch)
txt=full.with_name(full.stem+'.remi.txt').read_text().splitlines(); print(txt[2:6]); print([l for l in txt if l.startswith('NOTE')][:6])
import tempfile; t=tempfile.mkdtemp(); z.extractall(t); a,_=sf.read(t+'/audio/voz.mp3'); o=voz.mean(1); k=min(len(a),len(o)); 
s=slice(10*fs,14*fs); lag=np.fft.irfft(np.fft.rfft(a[s],2**19)*np.conj(np.fft.rfft(o[s],2**19))).argmax(); print('MP3: atraso em amostras',lag if lag<2**18 else lag-2**19,'duração',len(a)/fs,len(o)/fs)
print('no Drive há zip?',list((W0/'audio').rglob('*.zip')))

assert not list((W0/'audio').rglob('*.zip'))
P.state['midi'].pop('drums'); m3=W.listen_mp3(P)
import librosa
a,_=librosa.load(str(m3),sr=22050); r=W.saved_rhythm(P); print('sem bateria: duração',len(a)/22050,'batidas antes de 3 s',[round(x,2) for x in r['beats'] if x<3],'first',r['first'])
(P.root/'rhythm.json').unlink()
try: W.listen_mp3(P); print('ERRO: devia recusar')
except RuntimeError as e: print('recusa certa:',e)
W.export(P); z=W.pack(P); print('sem ritmo ok')
