import csv,json,numpy as np,librosa,sys
S='/tmp/claude-0/s/537791819289/scratchpad/xmas/'
r=[(float(a['inicio_s']),float(a['fim_s']),int(a['midi']),a['duvida'],int(a['forca']),int(a['cents'])) for a in csv.DictReader(open(S+'out/xmas_notas.csv'))]
bp=json.load(open(S+'bp.json'))
F=[(0,3),(4,7.5),(8.5,12.6),(13.4,17.4),(17.9,22),(22.9,27),(27.9,32),(32.6,37),(37.4,42.4),(42.4,46.9),(46.9,52),(52,57)]
sil=[5,5,6,7,6,5,6,5,7,6,6,5]
for (a,b),s in zip(F,sil):
    v=[n for n in r if a<=n[0]<b]
    print(f'{a:5} sil={s} notas={len(v)} bp={sum(a<=n[0]<b for n in bp)}:',' '.join(f"{librosa.midi_to_note(n[2],unicode=False)}{'?' if n[3] else ''}({n[1]-n[0]:.2f})" for n in v))
