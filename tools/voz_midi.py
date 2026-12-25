#!/usr/bin/env python3
"""Voz isolada -> MIDI, sem IA: mede a altura (pYIN), decide as notas (Viterbi) e guarda a expressão.

    python tools/voz_midi.py vocal.wav -o saida/ [--game game.mid] [--segunda-opiniao f0.npz] [--bpm 120]

Escreve em saida/:
  <nome>_limpo.mid       notas + força (sem pitch bend; use este para arranjo e quantização)
  <nome>_expressivo.mid  o mesmo, com deslizes e vibrato em pitch bend (±2 semitons)
  <nome>_notas.csv       início, fim, altura com cents, força e o motivo de cada dúvida
  <nome>_conferir.wav    voz na esquerda, MIDI expressivo na direita (nível igualado)

`--game`: .mid do GAME (OpenVPI) para a mesma voz. Os cortes entre notas passam a ser os dele; altura,
força e deslizes continuam medidos aqui. Se o .mid for da música inteira e o áudio um trecho, o
deslocamento é achado sozinho (ou informe `--desloc`, em s: posição do trecho dentro do .mid).

`--segunda-opiniao`: .npz com `f` (Hz) e `dt` (s) de outro medidor de altura (ex.: CREPE).
As notas em que os dois discordam saem marcadas.
Limites: uma voz por vez; coro e dobras viram uma linha só. Ver docs/06-transcricao-midi.md.
"""
import argparse
import csv
from pathlib import Path

import librosa
import mido
import numpy as np
import soundfile as sf
from scipy.ndimage import median_filter, uniform_filter1d
from scipy.signal import butter, find_peaks, sosfiltfilt

SR, HOP = 22050, 220          # quadros de ~10 ms
DT = HOP / SR
TROCA, SILENCIO = 5.0, 3.0    # custo de mudar de nota / entrar e sair do silêncio
SIGMA, TETO = 0.45, 4.0       # tolerância de afinação (semitons) e custo máximo por quadro
MIN_NOTA = 0.07               # s
VALE_DB, VALE_JAN = 5.0, 0.12 # queda de nível que separa sílabas na mesma altura
ATAQUE = 3.8                  # salto médio do espectro (dB) que conta como consoante
CURTA = 0.15                  # s; abaixo disso, sem ataque próprio, é deslize e não nota
SILABA = 0.14                 # s; menor sílaba aceita ao dividir uma nota repetida
FORA_DO_TOM = 0.8             # custo extra por quadro das notas fora da escala


def medir(x):
    f, voz, _ = librosa.pyin(x, fmin=80, fmax=900, sr=SR, frame_length=2048,
                             hop_length=HOP, resolution=0.1)
    m = librosa.hz_to_midi(np.where(voz, f, np.nan))
    s = sosfiltfilt(butter(2, [200, 4000], "bandpass", fs=SR, output="sos"), x)
    e = librosa.feature.rms(y=s, frame_length=1024, hop_length=HOP)[0][:len(m)]
    M = librosa.feature.melspectrogram(y=x, sr=SR, n_fft=1024, hop_length=HOP, n_mels=60, fmin=200, fmax=8000)
    M = librosa.power_to_db(M, top_db=60)
    fl = np.r_[0, 0, np.maximum(0, M[:, 3:] - M[:, :-3]).mean(0)]
    pk, _ = find_peaks(fl, height=ATAQUE, distance=8, prominence=1.5)
    return m, 20 * np.log10(e + 1e-6), pk[pk < len(m)]


def afinacao(m):
    """Desvio global da voz em relação ao Lá 440, em semitons."""
    return float(np.angle(np.nanmean(np.exp(2j * np.pi * m))) / 2 / np.pi)


def escala(q):
    """As 7 notas (escala maior e suas relativas) que cobrem mais tempo cantado."""
    h = np.bincount(q[q >= 0] % 12, minlength=12)
    k = max(range(12), key=lambda k: h[(k + np.array([0, 2, 4, 5, 7, 9, 11])) % 12].sum())
    return {(k + g) % 12 for g in (0, 2, 4, 5, 7, 9, 11)}


def viterbi(m, db, esc=None):
    """Um estado por semitom + silêncio. Devolve a altura por quadro (-1 = silêncio)."""
    lo, hi = int(np.nanmin(m)) - 1, int(np.nanmax(m)) + 2
    P = np.arange(lo, hi + 1); n = len(P)
    extra = np.array([FORA_DO_TOM if esc and p % 12 not in esc else 0.0 for p in P])
    ouve = db > np.percentile(db, 95) - 35
    custo = np.empty((len(m), n + 1))
    for t, v in enumerate(m):
        if np.isnan(v) or not ouve[t]:
            custo[t, :n] = 1.0 if ouve[t] else 2.5; custo[t, n] = 0.3 if ouve[t] else 0.0
        else:
            custo[t, :n] = np.minimum(0.5 * ((v - P) / SIGMA) ** 2, TETO) + extra; custo[t, n] = 2.0
    D = custo[0].copy(); volta = np.zeros((len(m), n + 1), int)
    for t in range(1, len(m)):
        j = int(np.argmin(D[:n])); novo = np.empty(n + 1); de = np.arange(n + 1)
        op = np.stack([D[:n], np.full(n, D[j] + TROCA), np.full(n, D[n] + SILENCIO)])
        k = op.argmin(0); novo[:n] = op.min(0)
        de[:n] = np.where(k == 0, np.arange(n), np.where(k == 1, j, n))
        if D[j] + SILENCIO < D[n]: novo[n], de[n] = D[j] + SILENCIO, j
        else: novo[n] = D[n]
        D = novo + custo[t]; volta[t] = de
    s = np.empty(len(m), int); s[-1] = D.argmin()
    for t in range(len(m) - 1, 0, -1): s[t - 1] = volta[t, s[t]]
    return np.where(s == n, -1, s + lo)


def vales(db, a, b):
    """Pontos dentro de [a, b) em que o nível cai VALE_DB e volta a subir."""
    w = int(VALE_JAN / DT); d = uniform_filter1d(db, 3)
    return [t for t in range(a + 3, b - 3)
            if d[t] <= d[max(a, t - 5):min(b, t + 6)].min()
            and min(d[max(a, t - w):t].max(), d[t + 1:min(b, t + w)].max()) - d[t] >= VALE_DB]


def separa(db, atq, a, b):
    """Divide um trecho de mesma altura em sílabas: ataques primeiro, vales onde não houver ataque."""
    g = int(SILABA / DT); cortes = []
    for t in [*atq[(atq > a) & (atq < b)], *vales(db, a, b)]:
        if min(t - a, b - t, *[abs(t - c) for c in cortes]) >= g: cortes.append(int(t))
    lim = [a, *sorted(cortes), b]
    return list(zip(lim[:-1], lim[1:]))


def junta_deslizes(ts, atq):
    """Pedaço curto, ligado ao vizinho e sem consoante entre os dois: é deslize, vira parte dele."""
    tem = lambda t: len(atq) and np.abs(atq - t).min() <= 5
    k = 0
    while k < len(ts):
        i, j, p = ts[k]; viz = []
        if (j - i) * DT < CURTA:
            if k + 1 < len(ts) and ts[k + 1][0] - j <= 3 and not tem(j): viz.append(k + 1)
            if k and i - ts[k - 1][1] <= 3 and not tem(i): viz.append(k - 1)
            viz = [v for v in viz if abs(ts[v][2] - p) <= 3]
        if viz:
            v = max(viz, key=lambda v: ts[v][1] - ts[v][0])
            ts[v] = (min(i, ts[v][0]), max(j, ts[v][1]), ts[v][2]); ts.pop(k); k = max(k - 1, 0)
        else: k += 1
    return ts


def le_mid(path):
    t, on, ns = 0, {}, []
    for e in mido.MidiFile(path):
        t += e.time
        if e.type == "note_on" and e.velocity: on[e.note] = t
        elif e.type in ("note_on", "note_off") and e.note in on: ns.append((on.pop(e.note), t, e.note))
    return sorted(ns)


def acha_desloc(ns, m):
    """Deslocamento (s) em que as notas do .mid mais coincidem com a altura medida."""
    fim = max(n[1] for n in ns); roll = np.full(int(fim / DT) + 2, np.nan)
    for a, b, p in ns: roll[int(a / DT):int(b / DT)] = p
    K = range(-int(0.5 / DT), max(1, len(roll) - len(m) // 2)); idx = np.flatnonzero(~np.isnan(m)); pts = []
    for k in K:
        q = idx + k; q_ok = (q >= 0) & (q < len(roll))
        pts.append(np.sum(np.abs(roll[q[q_ok]] - m[idx[q_ok]]) < 0.6))
    k = int(np.argmax(pts)); return K[k] * DT, pts[k] / len(idx)


def funde(ext, m, af, ts, atq, esc):
    """Cortes do GAME + mudanças claras de altura que só nós vimos; altura decidida pela nossa medida."""
    segs = []
    for a, b, p in ext:
        i, j = max(0, int(round(a / DT))), min(len(m), int(round(b / DT)))
        if j - i < 3: continue
        g = int(SILABA / DT)
        c = [y[0] for x, y in zip(ts[:-1], ts[1:]) if x[2] != y[2] and y[0] - x[1] <= 3 and i + g <= y[0] <= j - g]
        lim = [i, *c, j]; segs += [(x, y, p) for x, y in zip(lim[:-1], lim[1:])]
    segs = junta_deslizes(segs, atq); out = []; dele = []
    for i, j, p in segs:
        k = min(3, (j - i) // 5); v = m[i + k:j - k]; v = v[~np.isnan(v)] - af
        if len(v) >= 4:
            P = np.arange(int(np.median(v)) - 2, int(np.median(v)) + 4)
            c = [np.minimum(0.5 * ((v - q) / SIGMA) ** 2, TETO).mean() + (0 if q % 12 in esc else FORA_DO_TOM) for q in P]
            q = int(P[int(np.argmin(c))])
            if q % 12 not in esc and p % 12 in esc and abs(p - q) == 1: q = p  # desempate a favor do GAME
            out.append((i, j, q))
        else: out.append((i, j, p))
        dele.append(p)
    return out, dele


def notas(m, db, atq, outra=None, ext=None):
    af = afinacao(m); esc = escala(viterbi(m - af, db)); q = viterbi(m - af, db, esc); saida = []
    lim = np.r_[0, np.flatnonzero(np.diff(q)) + 1, len(q)]
    ts = [(i, j, int(q[a])) for a, b in zip(lim[:-1], lim[1:]) if q[a] >= 0 for i, j in separa(db, atq, a, b)]
    ts = junta_deslizes(ts, atq); dele = [None] * len(ts)
    if ext: ts, dele = funde(ext, m, af, ts, atq, esc)
    nivel = [np.percentile(db[i:j], 90) for i, j, _ in ts]
    ref = np.percentile(nivel, [5, 95])
    for (i, j, p), niv, pg in zip(ts, nivel, dele):
        v = m[i:j]; v = v[~np.isnan(v)] - af
        if (j - i) * DT < MIN_NOTA or len(v) < 4: continue
        perto = v[np.abs(v - p) < 1]; alt = float(np.median(perto if len(perto) >= 4 else v))
        forca = int(np.clip(np.interp(niv, ref, [50, 115]), 30, 120))
        por = []
        if (j - i) * DT < 0.10: por.append("muito curta")
        if p % 12 not in esc: por.append("fora do tom")
        if pg is not None and pg != p: por.append(f"GAME ouviu {librosa.midi_to_note(pg, unicode=False)}")
        if abs(alt - p) > 0.35: por.append("entre dois semitons")
        if len(v) < 0.5 * (j - i): por.append("altura mal definida")
        if outra is not None:
            o = outra[i:j] - af; o = o[~np.isnan(o)]
            if len(o) < 3 or abs(np.median(o) - np.median(v)) > 0.5: por.append("medidores discordam")
        saida.append(dict(ini=i * DT, fim=j * DT, midi=p, alt=alt, forca=forca, duvida="; ".join(por), i=i, j=j))
    return saida, af, esc


def curva(m, af, n):
    """Desvio (semitons) quadro a quadro em relação à nota escrita, sem buracos."""
    c = m[n["i"]:n["j"]] - af - n["midi"]; ok = ~np.isnan(c)
    c = np.interp(np.arange(len(c)), np.flatnonzero(ok), c[ok])
    return np.clip(median_filter(c, 3, mode="nearest"), -2, 2)


def escreve_mid(path, ns, m, af, bpm, bends):
    mid = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mid.tracks.append(tr)
    tk = lambda s: int(round(s * bpm / 60 * 480)); ev = []
    for n in ns:
        if bends:
            c = curva(m, af, n)
            for k in range(0, len(c), 2):
                ev.append((tk(n["ini"] + k * DT), 1, mido.Message("pitchwheel", pitch=int(np.clip(c[k] / 2 * 8192, -8192, 8191)))))
            ev.append((tk(n["fim"]), 0.5, mido.Message("pitchwheel", pitch=0)))
        ev.append((tk(n["ini"]), 2, mido.Message("note_on", note=n["midi"], velocity=n["forca"])))
        ev.append((tk(n["fim"]), 0, mido.Message("note_off", note=n["midi"], velocity=0)))
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm)))
    t0 = 0
    for t, _, msg in sorted(ev, key=lambda e: e[:2]): tr.append(msg.copy(time=t - t0)); t0 = t
    mid.save(path)


def sintetiza(ns, m, af, dur, fs):
    y = np.zeros(int(dur * fs) + fs)
    for n in ns:
        L = int((n["fim"] - n["ini"]) * fs); c = curva(m, af, n)
        p = np.interp(np.arange(L) / fs / DT, np.arange(len(c)), c) + n["midi"]
        f = 440 * 2 ** ((p - 69) / 12); ph = 2 * np.pi * np.cumsum(f) / fs
        s = sum(np.sin(k * ph) / k ** 1.6 for k in range(1, 6)); r = min(int(.012 * fs), L // 2)
        s[:r] *= np.linspace(0, 1, r); s[-r:] *= np.linspace(1, 0, r)
        a = int(n["ini"] * fs); y[a:a + L] += s * (n["forca"] / 127) ** 2
    return y[:int(dur * fs)]


def oitavas(m, outra, ext):
    """O pYIN confunde um 2º harmônico forte com a nota: onde GAME e segunda opinião concordam a uma oitava, vale a deles."""
    m = m.copy()
    for a, b, p in ext:
        s = slice(max(0, int(round(a / DT))), max(0, int(round(b / DT)))); d = m[s] - outra[s]
        erro = (np.abs(np.abs(d) - 12) < 1) & (np.abs(outra[s] - p) < 1.5)
        m[s] = np.where(erro, m[s] - 12 * np.sign(d), m[s])
    return m


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("audio", type=Path); ap.add_argument("-o", "--saida", type=Path, default=Path("."))
    ap.add_argument("--segunda-opiniao", type=Path); ap.add_argument("--bpm", type=float, default=120)
    ap.add_argument("--game", type=Path); ap.add_argument("--desloc", type=float)
    a = ap.parse_args(); a.saida.mkdir(parents=True, exist_ok=True)
    z, fs = sf.read(a.audio, always_2d=True); mono = z.mean(1)
    m, db, atq = medir(librosa.resample(mono, orig_sr=fs, target_sr=SR)); outra = None
    if a.segunda_opiniao:
        o = np.load(a.segunda_opiniao); to = np.arange(len(o["f"])) * float(o["dt"])
        outra = librosa.hz_to_midi(np.interp(np.arange(len(m)) * DT, to, o["f"]))
    ext = None
    if a.game:
        ext = le_mid(a.game); d, pt = (a.desloc, None) if a.desloc is not None else acha_desloc(ext, m)
        print(f"GAME: trecho começa em {d:.2f} s do .mid" + (f" ({pt:.0%} da voz coincide)" if pt is not None else ""))
        if pt is not None and pt < 0.5: raise SystemExit("O .mid não parece ser desta voz.")
        ext = [(x - d, y - d, p) for x, y, p in ext if y > d and x - d < len(m) * DT]
    if ext and outra is not None: m = oitavas(m, outra, ext)
    ns, af, esc = notas(m, db, atq, outra, ext); base = a.saida / a.audio.stem
    escreve_mid(f"{base}_limpo.mid", ns, m, af, a.bpm, False)
    escreve_mid(f"{base}_expressivo.mid", ns, m, af, a.bpm, True)
    with open(f"{base}_notas.csv", "w", newline="") as h:
        w = csv.writer(h); w.writerow(["inicio_s", "fim_s", "nota", "midi", "cents", "forca", "duvida"])
        for n in ns:
            w.writerow([f"{n['ini']:.3f}", f"{n['fim']:.3f}", librosa.midi_to_note(n["midi"], unicode=False), n["midi"],
                        round(100 * (n["alt"] - n["midi"])), n["forca"], n["duvida"]])
    y = sintetiza(ns, m, af, len(mono) / fs, fs)
    y *= np.sqrt(np.mean(mono ** 2) / (np.mean(y ** 2) + 1e-12)); st = np.stack([mono, y], 1)
    sf.write(f"{base}_conferir.wav", st * min(1, 0.79 / np.abs(st).max()), fs, subtype="PCM_24")
    print(f"{len(ns)} notas, {sum(bool(n['duvida']) for n in ns)} com dúvida; afinação da voz {100 * af:+.0f} cents; "
          f"escala: {' '.join(librosa.midi_to_note(p, octave=False, unicode=False) for p in sorted(esc))}")


if __name__ == "__main__":
    main()
