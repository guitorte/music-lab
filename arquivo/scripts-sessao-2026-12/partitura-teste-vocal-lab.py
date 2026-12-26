import sys,types,json,csv,shutil,numpy as np,librosa,os
from pathlib import Path
R=Path(sys.argv[1]); S=Path('/tmp/claude-0/s/537791819289/scratchpad'); T=S/'labt'; shutil.rmtree(T,ignore_errors=True); T.mkdir()
sys.path.insert(0,str(R/'vocal-lab')); import vocal_lab as V
import pretty_midi
V.WORK=T/'w'; V._need=lambda *a:None
c=np.load(S/'xmas/crepe.npz'); vo=V._voice(); vo._crepe=lambda m,fs,n: librosa.hz_to_midi(np.interp(np.arange(n)*vo.DT,np.arange(len(c['f']))*.01,c['f'])); V._voice=lambda:vo
K=round(3.49/vo.DT); d=K*vo.DT
def game(wav,out,size,lang,tempo):
    ns=[(a-d,b-d,p) for a,b,p in vo.read_game(S/'xmas/game.mid') if b>d and a-d<56]
    pm=pretty_midi.PrettyMIDI(initial_tempo=tempo); I=pretty_midi.Instrument(0); I.notes=[pretty_midi.Note(90,int(p),max(0,a),b) for a,b,p in ns]; pm.instruments.append(I); pm.write(str(out/f'{wav.stem}.mid'))
    with open(out/f'{wav.stem}.csv','w',newline='') as f:
        w=csv.DictWriter(f,['onset','offset','pitch']); w.writeheader()
        for a,b,p in ns: w.writerow(dict(onset=a,offset=b,pitch=librosa.midi_to_note(p,unicode=False,cents=True)))
V.run_game=game
nb=json.load(open(R/'vocal-lab/Vocal_Stem_Lab.ipynb')); [compile(''.join(x['source']),'c','exec') for x in nb['cells'] if x['cell_type']=='code']
lab=V.start('teste',T/'drive'); V.load(lab,S/'xmas/xmas.wav'); lab.state['bpm']=146.3
src=''.join(nb['cells'][9]['source']); ns=dict(V=V,LAB=lab); exec(src,ns); print('devolve',ns['MIDI'].name)
A=list(csv.reader(open(ns['MIDI'].with_suffix('.csv')))); B=list(csv.reader(open(S/'xmas/out/xmas_fusao_notas.csv'))); print('idêntico ao aprovado:',A==B)
m=pretty_midi.PrettyMIDI(str(ns['MIDI'])); print('tempo do .mid',m.get_tempo_changes()[1],'notas',len(m.instruments[0].notes)); print(sorted(p.name for p in (T/'drive').rglob('*') if 'midi' in str(p.parent)))
vo.fuse=lambda *a:1/0; print('se a fusão quebra:',V.transcribe(lab).name)
