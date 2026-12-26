import sys,csv,json,numpy as np,pretty_midi,music21 as m
S='/tmp/claude-0/s/537791819289/scratchpad/'; A=S+'zfinal/zerozero_'; B=sys.argv[1]+'/zerozero_'
print('notas da voz:',open(S+'zerozero_notas.csv').read()==open(B+'notas.csv').read())
f=lambda p:[(float(n.getOffsetInHierarchy(x)),n.pitch.midi,float(n.quarterLength)) for x in[m.converter.parse(p)] for n in x.recurse().notes]
sy=lambda p:[k.number for x in[m.converter.parse(p)] for k in x.parts[0].getElementsByClass('Measure') if k.getElementsByClass('SystemLayout')]
print('partitura, nota a nota:',f(A+'partitura.musicxml')==f(B+'partitura.musicxml'),'quebras de linha:',sy(A+'partitura.musicxml')==sy(B+'partitura.musicxml'))
for n in('voz_expressivo','completo'):
    x,y=[[(i.name,[(k.pitch,k.velocity,k.start,k.end) for k in i.notes]) for i in pretty_midi.PrettyMIDI(p+n+'.mid').instruments] for p in(A,B)]
    ok=[a[0]==b[0] and [k[:2] for k in a[1]]==[k[:2] for k in b[1]] for a,b in zip(x,y)]; d=max(abs(p[2]-q[2]) for a,b in zip(x,y) for p,q in zip(a[1],b[1])); print(n,'partes e notas iguais',all(ok),'maior diferença de tempo ms',round(d*1000,2))
a=np.array(json.load(open(S+'zrhythm.json'))['beats']); b=np.array(json.load(open(B+'ritmo.json'))['beats']); print('batidas: diferença máx ms',round(1000*np.abs(a[:min(len(a),len(b))]-b[:min(len(a),len(b))]).max(),1),len(a),len(b))
