#!/usr/bin/env python3
"""Notas de voz (CSV do voz_midi.py) -> partitura: PDF + MusicXML + áudio de conferência.

    python tools/midi_partitura.py musica_notas.csv -o saida/ --pulso-de game_musica_inteira.mid \\
        --desloc 3.5 --inicio 8 --linhas 17 --titulo "Nome" [--voz stem.wav]

O pulso vem dos ataques de `--pulso-de` (quanto mais longo o .mid, mais confiável; sem ele, usa o CSV).
`--desloc`: posição (s) do trecho dentro desse .mid. A batida 0 é a primeira achada pelo rastreador;
`--inicio` é a batida do primeiro compasso e define onde cai o "um" (confira com --listar).
Com o pacote do Song Workbench, `--ritmo ficha.json` (ou rhythm.json) usa as batidas, o compasso e o "um" de lá
no lugar de `--pulso-de`, `--compasso` e `--inicio`.
Quantiza em colcheias, ou em semicolcheias com `--grade 4` (canto rápido). PDF via Chromium; precisa de music21 e verovio.
"""
import argparse
import csv
import json
import subprocess
import tempfile
from pathlib import Path

import mido
import numpy as np


LINHAS_PAG = 15   # sistemas que cabem numa página A4 em pdf()


def ataques(path):
    t, on, ns = 0, {}, []
    for e in mido.MidiFile(path):
        t += e.time
        if e.type == "note_on" and e.velocity: on[e.note] = t
        elif e.type in ("note_on", "note_off") and e.note in on: ns.append((on.pop(e.note), t))
    return np.array(sorted(ns))


def pulso(on, lo=100, hi=200, W=16):
    """BPM em que os ataques mais se concentram (média por janelas) e o nível do acaso (p95)."""
    B = np.arange(lo, hi, .5); rng = np.random.default_rng(0)
    c = lambda o: np.abs(np.exp(2j * np.pi * np.outer(B, o) / 60).mean(1))
    jan = [on[(on >= a) & (on < a + W)] for a in np.arange(on[0], max(on[-1] - W, on[0] + 1), W / 2)]
    jan = [o for o in jan if len(o) >= 8]
    s = np.mean([c(o) for o in jan], 0)
    nulo = [np.mean([c(rng.uniform(0, W, len(o))) for o in jan], 0).max() for _ in range(60)]
    return B[s.argmax()], s.max(), np.percentile(nulo, 95)


def batidas(on, dur, bpm, tol=.08, lam=60, sig=.035, dt=.01):
    """Programação dinâmica (Ellis): batidas perto do pulso que caem sobre os ataques."""
    P = 60 / bpm; tt = np.arange(0, on[-1] + dur[-1] + 2, dt)
    f = sum(np.exp(-.5 * ((tt - o) / sig) ** 2) * min(1, .4 + d) for o, d in zip(on, dur))
    L = np.arange(int(P * (1 - tol) / dt), int(P * (1 + tol) / dt) + 2); pen = lam * np.log(L * dt / P) ** 2
    D = f.copy(); volta = np.full(len(tt), -1)
    for t in range(L[-1], len(tt)):
        c = D[t - L] - pen; j = c.argmax(); D[t] += c[j]; volta[t] = t - L[j]
    t = len(tt) - L[-1] + D[-L[-1]:].argmax(); b = []
    while t >= 0: b.append(t * dt); t = volta[t]
    return np.array(b[::-1])


def quantiza(ns, b, g=2):
    """(início, duração, midi) em batidas, sem sobreposição; `g` partes por batida (2 = colcheia, 4 = semicolcheia).

    Em semicolcheias, a colcheia vizinha ganha os empates: lê-se melhor e o canto não é tão exato."""
    pos = lambda t: np.interp(t, b, np.arange(len(b))); u = 1 / g
    def perto(x):
        c = round(x * 2) / 2
        return c if g > 2 and abs(x - c) < .16 else round(x * g) / g
    ini = [perto(pos(n[0])) for n in ns]
    for k in range(1, len(ini)):
        if ini[k] <= ini[k - 1]:
            p = pos(ns[k][0]); ant = ini[k - 2] if k > 1 else -9
            if g > 2 and ini[k - 1] - u > ant and pos(ns[k - 1][0]) < ini[k - 1] and p < ini[k] + u / 2: ini[k - 1] -= u
            else: ini[k] = ini[k - 1] + u
    out = []
    for k, n in enumerate(ns):
        fim = max(ini[k] + u, perto(pos(n[1])))
        if k + 1 < len(ns) and (fim > ini[k + 1] or ini[k + 1] - pos(n[1]) < (.6 if g == 2 else .4)): fim = ini[k + 1]
        out.append((ini[k], fim - ini[k], n[2]))
    return out


def acidentes(p, ks):
    """Mostra o acidente só quando ele muda o que a armadura ou o compasso já dizem."""
    from music21 import pitch
    arm = {x.step: x.accidental.alter for x in ks.alteredPitches}
    for m in p.getElementsByClass("Measure"):
        vale = {}
        for n in m.recurse().notes:
            k = (n.pitch.step, n.pitch.octave); alt = n.pitch.alter
            muda = alt != vale.get(k, arm.get(n.pitch.step, 0)) and not (n.tie and n.tie.type in ("stop", "continue"))
            if n.pitch.accidental is None and muda: n.pitch.accidental = pitch.Accidental("natural")
            if n.pitch.accidental is not None:
                n.pitch.accidental.displayType = "always" if muda else "never"; n.pitch.accidental.displayStatus = muda
            vale[k] = alt


def partitura(q, a, bpm):
    from music21 import clef, expressions, key, layout, metadata, meter, note, stream, tempo
    s = stream.Score(); s.metadata = metadata.Metadata(title=a.titulo, composer=a.autor)
    p = stream.Part(); p.partName = ""; fim = max(i + d for i, d, _ in q)
    n_c = int(np.ceil((fim - a.inicio) / a.compasso)); t = a.inicio; ks = key.KeySignature(a.armadura)
    fl = stream.Stream()
    for i, d, m in q:
        if i > t: fl.append(note.Rest(quarterLength=i - t))
        x = note.Note(m)
        if x.pitch.accidental and x.pitch.accidental.name == "flat" and a.armadura >= 0: x.pitch = x.pitch.getEnharmonic()
        x.quarterLength = d; fl.append(x); t = i + d
    r = a.inicio + n_c * a.compasso - t
    if r > 0: fl.append(note.Rest(quarterLength=r))
    fl.insert(0, clef.Treble8vbClef()); fl.insert(0, ks); fl.insert(0, meter.TimeSignature(f"{a.compasso}/4"))
    for m in fl.makeMeasures(): p.append(m)
    p.makeTies(inPlace=True); acidentes(p, ks)
    ms = list(p.getElementsByClass("Measure")); ms[0].insert(0, tempo.MetronomeMark(number=round(bpm)))
    linha = 0
    for k, m in enumerate(ms):
        b0 = a.inicio + k * a.compasso
        if k and (b0 - a.linhas) % (a.compasso * a.por_linha) == 0:
            linha += 1; m.insert(0, layout.PageLayout(isNew=True) if linha % LINHAS_PAG == 0 else layout.SystemLayout(isNew=True))
        for mk in a.marca or []:
            bt, nome = mk.split("=", 1)
            if float(bt) == b0: m.insert(0, expressions.RehearsalMark(nome))
        m.makeBeams(inPlace=True)
    s.append(p); return s


def pdf(xml, saida, chrome):
    import verovio
    v = verovio.toolkit(); v.setOptions(dict(pageWidth=2100, pageHeight=2970, scale=72, adjustPageHeight=False,
        breaks="encoded", minLastJustification=0, pageMarginTop=100, pageMarginBottom=80, pageMarginLeft=130, pageMarginRight=130,
        spacingSystem=7, header="auto", footer="none", scaleToPageSize=True))
    v.loadFile(str(xml)); pg = "".join(f"<div>{v.renderToSVG(i + 1)}</div>" for i in range(v.getPageCount()))
    with tempfile.TemporaryDirectory() as d:
        h = Path(d) / "p.html"
        h.write_text("<meta charset=utf-8><style>@page{size:A4;margin:0}body{margin:0}div{width:210mm;height:296.5mm;"
                     "overflow:hidden;break-after:page}div:last-child{break-after:auto}svg{width:210mm;height:297mm}</style>" + pg)
        subprocess.run([chrome, "--headless", "--no-sandbox", "--no-pdf-header-footer", f"--print-to-pdf={saida}", h.as_uri()],
                       check=True, capture_output=True, timeout=90)


def confere(q, b, a, saida):
    """Voz na esquerda; partitura tocada no pulso real, com metrônomo, na direita."""
    import soundfile as sf
    z, fs = sf.read(a.voz, always_2d=True); v = z.mean(1); y = np.zeros(len(v)); c = np.zeros(len(v))
    seg = lambda x: np.interp(x, np.arange(len(b)), b) - a.desloc
    for i, d, m in q:
        t0, t1 = seg(i), seg(i + d); L = int((t1 - t0) * fs * .95); t = np.arange(L) / fs; f = 440 * 2 ** ((m - 69) / 12)
        s = sum(np.sin(2 * np.pi * k * f * t) / k ** 1.6 for k in range(1, 6)); r = min(int(.012 * fs), L // 2)
        s[:r] *= np.linspace(0, 1, r); s[-r:] *= np.linspace(1, 0, r); o = max(0, int(t0 * fs)); s = s[:len(y) - o]; y[o:o + len(s)] += s
    for k in range(len(b)):
        o = int((b[k] - a.desloc) * fs); L = int(.03 * fs)
        if k < a.inicio or o < 0 or o + L > len(c): continue
        um = (k - a.inicio) % a.compasso == 0; t = np.arange(L) / fs
        c[o:o + L] += np.sin(2 * np.pi * (1800 if um else 1200) * t) * np.exp(-t / .006) * (1 if um else .45)
    y *= np.sqrt(np.mean(v ** 2) / np.mean(y ** 2)); st = np.stack([v, y + .22 * c], 1)
    sf.write(saida, st * min(1, .79 / np.abs(st).max()), fs, subtype="PCM_24")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("notas", type=Path); ap.add_argument("-o", "--saida", type=Path, default=Path("."))
    ap.add_argument("--pulso-de", type=Path); ap.add_argument("--desloc", type=float, default=0.0); ap.add_argument("--bpm", type=float)
    ap.add_argument("--compasso", type=int, default=4); ap.add_argument("--inicio", type=int, default=0)
    ap.add_argument("--linhas", type=int, default=0, help="batida em que começa uma linha"); ap.add_argument("--por-linha", type=int, default=4)
    ap.add_argument("--armadura", type=int, default=0, help="sustenidos (+) ou bemóis (-)")
    ap.add_argument("--marca", action="append", help="batida=texto, no início de um compasso")
    ap.add_argument("--titulo", default=""); ap.add_argument("--autor", default=""); ap.add_argument("--voz", type=Path)
    ap.add_argument("--listar", action="store_true"); ap.add_argument("--chrome", default="/opt/pw-browsers/chromium")
    ap.add_argument("--ritmo", type=Path, help="ficha.json ou rhythm.json do Song Workbench"); ap.add_argument("--grade", type=int, default=2, choices=(2, 4))
    a = ap.parse_args(); a.saida.mkdir(parents=True, exist_ok=True)
    ns = [(float(r["inicio_s"]) + a.desloc, float(r["fim_s"]) + a.desloc, int(r["midi"])) for r in csv.DictReader(open(a.notas))]
    ev = ataques(a.pulso_de) if a.pulso_de else np.array([n[:2] for n in ns]); on, dur = ev[:, 0], ev[:, 1] - ev[:, 0]
    if a.ritmo:
        r = json.loads(a.ritmo.read_text()); r = r.get("ritmo", r); b = np.array(r["beats"])
        if not r["meter"].endswith("/4"): raise SystemExit(f"--ritmo: compasso {r['meter']} ainda não é escrito aqui.")
        passo = np.median(np.diff(b[-9:])); falta = int(np.ceil(max(0, ns[-1][1] - b[-1]) / passo)) + 1
        b = np.r_[b, b[-1] + passo * np.arange(1, falta + 1)]   # o rastreador para antes de um final sem bateria
        a.bpm, a.compasso, a.inicio = r["bpm"], r["per_bar"], r["first"]
        atraso = np.interp([n[0] for n in ns], b, np.arange(len(b))); atraso = float(np.median((atraso - np.round(atraso * a.grade) / a.grade)))
        b = b + atraso * 60 / a.bpm; print(f"voz {1000 * atraso * 60 / a.bpm:+.0f} ms em relação às batidas (descontado)")
        if np.interp(ns[0][0], b, np.arange(len(b))) < a.inicio - .25: a.inicio -= a.compasso   # anacruse
    bpm, s, acaso = (a.bpm, 1, 0) if a.bpm else pulso(on)
    print(f"pulso {bpm:.1f} BPM (sinal {s:.2f}, acaso {acaso:.2f})")
    if s < acaso: raise SystemExit("Pulso indistinguível do acaso: use um .mid mais longo ou --bpm.")
    b = b if a.ritmo else batidas(on, dur, bpm); q = quantiza(ns, b, a.grade); pos = [np.interp(n[0], b, np.arange(len(b))) for n in ns]
    er = np.abs([x[0] - p for x, p in zip(q, pos)]); print(f"{len(q)} notas; ajuste médio {er.mean():.2f} de tempo, máximo {er.max():.2f}")
    if a.listar:
        for x in q: print(x)
    base = a.saida / a.notas.stem.replace("_notas", ""); xml = Path(f"{base}_partitura.musicxml")
    partitura(q, a, bpm).write("musicxml", xml); pdf(xml, Path(f"{base}_partitura.pdf").resolve(), a.chrome)
    if a.voz: confere(q, b, a, f"{base}_partitura_conferir.wav")


if __name__ == "__main__":
    main()
