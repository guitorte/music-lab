#!/usr/bin/env python3
"""Mede a transcrição da voz e o ritmo, e aponta onde ouvir. Sem gabarito: são provas cruzadas, não uma nota final.

    python tools/avalia_voz.py notas.csv f0.npz --game game.csv --ritmo ficha.json --bateria bateria.mid
    python tools/avalia_voz.py notas.csv f0.npz --silabas "0-3:5,4-7.5:5,8.5-12.6:6"     # erro por frase
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

MAIOR = np.array([0, 2, 4, 5, 7, 9, 11])


def relatorio(notas, med, dt, game=None, ritmo=None, bateria=(), grade=4, info=None, silabas=None):
    N = [(float(n["inicio_s"]), float(n["fim_s"]), int(n["midi"]), n["duvida"], n["nota"]) for n in notas]; L = []
    dur = sum(b - a for a, b, *_ in N); tune = (info or {}).get("tuning_cents", 0) / 100
    h = np.zeros(12); [h.__setitem__(p % 12, h[p % 12] + b - a) for a, b, p, *_ in N]
    esc = max((set((k + MAIOR) % 12) for k in range(12)), key=lambda e: h[list(e)].sum())
    L.append(f"NOTAS: {len(N)}, {sum(bool(n[3]) for n in N)} com dúvida, {sum(n[2] % 12 not in esc for n in N)} fora da escala; extensão {min(N, key=lambda n: n[2])[4]} a {max(N, key=lambda n: n[2])[4]}")
    for k, nome in (("pitch", "pYIN"), ("crepe", "CREPE")):
        if k not in med: continue
        ok = tot = oit = 0   # só o miolo (20-80%): as pontas são deslizes e consoantes
        for a, b, p, *_ in N:
            v = med[k][int(round(a / dt)):int(round(b / dt))] - tune; v = v[len(v) // 5:len(v) - len(v) // 5]; v = v[~np.isnan(v)]
            tot += len(v); ok += (np.abs(v - p) < 1).sum(); oit += (np.abs(np.abs(v - p) - 12) < 1).sum()
        L.append(f"ALTURA contra {nome}: {ok / tot:.0%} do miolo das notas a menos de 1 semitom; {oit / tot:.1%} a uma oitava")
    if game:
        t = np.arange(0, N[-1][1], dt); q = np.full(len(t), -1.0); g = q.copy()
        for a, b, p, *_ in N: q[(t >= a) & (t < b)] = p
        for a, b, p in game: g[(t >= a) & (t < b)] = round(p)
        k = (q > 0) & (g > 0); L.append(f"CONTRA O GAME: {len(game)} notas lá; altura igual em {np.mean(q[k] == g[k]):.0%} do tempo comum")
    if ritmo:
        b = np.array(ritmo["beats"]); n, f = ritmo["per_bar"], ritmo["first"]; passo = float(np.median(np.diff(b)))
        pos = lambda t: np.interp(t, b, np.arange(len(b))); x = pos([k[0] for k in N if k[0] < b[-1]])
        e = x * grade - np.round(x * grade); e -= np.median(e); er = np.abs(e - np.round(e)).mean() / grade
        L.append(f"RITMO: {ritmo['meter']}, {ritmo['bpm']:.1f} BPM, primeiro \"um\" em {b[f]:.2f} s, confiança {ritmo['confidence']}")
        L.append(f"  notas na grade de 1/{grade} de batida: erro médio {1000 * er * passo:.0f} ms (acaso {1000 * passo / grade / 4:.0f} ms)")
        lugar = lambda ts: " ".join(f"{k + 1}:{v}" for k, v in enumerate(np.bincount((np.round(pos(ts)).astype(int) - f) % n, minlength=n)))
        ini = [N[0][0]] + [q[0] for p, q in zip(N, N[1:]) if q[0] - p[1] > 1.2]
        L.append(f"  início de frase por batida do compasso: {lugar(ini)}")
        for nome, ps in (("caixa", (38, 40)), ("bumbo", (35, 36))):
            ts = [t for t, p in bateria if p in ps]
            if len(ts) >= 8: L.append(f"  {nome} por batida do compasso: {lugar(ts)}")
    if silabas:
        L.append("SÍLABAS (frase: esperadas / notas)"); tot = 0
        for a, b, s in silabas:
            c = sum(a <= n[0] < b for n in N); tot += abs(c - s); L.append(f"  {a:g}-{b:g} s: {s} / {c}")
        L.append(f"  erro somado por frase: {tot} em {sum(s for *_, s in silabas)} sílabas")
    L.append("OUVIR (dúvidas): " + ("; ".join(f"{a:.1f} s {nm} ({d})" for a, _, _, d, nm in N if d) or "nenhuma"))
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("notas", type=Path); ap.add_argument("f0", type=Path); ap.add_argument("--game", type=Path); ap.add_argument("--ritmo", type=Path)
    ap.add_argument("--bateria", type=Path); ap.add_argument("--grade", type=int, default=4); ap.add_argument("--silabas"); ap.add_argument("--afinacao", type=float, default=0, help="cents")
    a = ap.parse_args(); z = np.load(a.f0); g = r = None; bat = []
    if a.game: g = [(float(x["inicio_s"]), float(x["fim_s"]), float(x["altura"])) for x in csv.DictReader(open(a.game)) if x["voz"] == "1"]
    if a.ritmo: r = json.loads(a.ritmo.read_text()); r = r.get("ritmo", r)
    if a.bateria:
        import mido
        t = 0
        for e in mido.MidiFile(a.bateria):
            t += e.time
            if e.type == "note_on" and e.velocity: bat.append((t, e.note))
    sil = [(float(x.split(":")[0].split("-")[0]), float(x.split(":")[0].split("-")[1]), int(x.split(":")[1])) for x in a.silabas.split(",")] if a.silabas else None
    print(relatorio(list(csv.DictReader(open(a.notas))), {k: z[k].astype(float) for k in ("pitch", "crepe") if k in z.files}, float(z["dt"]), g, r, bat, a.grade, {"tuning_cents": a.afinacao}, sil))


if __name__ == "__main__":
    main()
