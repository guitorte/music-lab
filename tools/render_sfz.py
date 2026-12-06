"""Renderiza um .mid com instrumentos SFZ (amostras reais), sem DAW. Opcionalmente faz o A/B com o GM.

Uso:
  python tools/render_sfz.py musica.mid --map baixo=/x/growlybass_clean.sfz --map epiano=/x/jRhodes3d-st-no-xfade.sfz \\
         --out out/musica_sfz [--gain baixo=-3] [--gm] [--lufs -16]

--map   NOME=arquivo.sfz[+outro.sfz]. NOME é o nome da trilha no .mid ou o índice dela (0, 1, …; ver a lista
        impressa). Com '+', a trilha toca em todos os instrumentos (cada um só soa nas teclas que mapeia).
--remap NOME=de:para,de:para  troca teclas antes do sampler (ex.: kit que não segue o GM: 48:45,50:45).
--retune NOME  mede cada amostra e corrige a afinação região a região (lib.sfz.Instrument.retune). Não em piano.
--skip  NOME  deixa a trilha fora da mix (ex.: guia de melodia). Pode repetir.
        Trilhas sem mapa são renderizadas pelo FluidSynth/GM, para nada sumir da mix.
--transpose NOME=semitons  desloca as notas da trilha antes do sampler (ex.: Growlybass soa uma oitava abaixo
        da tecla, convenção de partitura de baixo → --transpose baixo=12).
--match-gm  cada parte SFZ recebe o mesmo loudness que a mesma trilha tem no render GM (só o timbre muda no A/B;
        o equilíbrio fica o que o arranjo já tinha). Aplicado antes de --gain.
--balance NOME=LUFS  loudness alvo da parte, aplicado igual nas duas versões (quando o equilíbrio do próprio
        .mid não serve; ex.: CC7 que deixa a bateria 20 dB acima da sanfona).
--peak NOME=PLR  controle de pico da parte até a razão pico/loudness dada (lib.dsp.peak_control), igual nos dois lados.
--gm    também monta a versão GM, parte por parte, com o mesmo tratamento, e entrega as duas mixes com o MESMO
        loudness (A/B justo).
--lufs  loudness da mix bruta (padrão −16: deixa folga para a master; isto não é master).
--ceiling  true peak máximo das mixes (padrão −2 dBTP); se passar, as duas descem juntas.

Saídas em --out: <trilha>.wav por parte (float), mix_sfz.wav (24-bit) + .mp3 320, e com --gm mix_gm.wav/.mp3.
Ordem do tratamento por parte: --match-gm → --peak → --balance → --gain.
O sampler é `lib/sfz.py` (subconjunto de opcodes documentado lá). Ver docs/05-reescrita-de-arranjo.md.
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf, pyloudnorm as pyln, pretty_midi, mido

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from lib.sfz import Instrument
from lib.metrics import true_peak
from lib.dsp import peak_control

GM_SF2 = '/usr/share/sounds/sf2/FluidR3_GM.sf2'


def fluid(mid_path, wav, fs):
    subprocess.run(['fluidsynth', '-ni', '-q', '-g', '0.5', '-r', str(fs), '-F', wav, GM_SF2, mid_path],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    z, _ = sf.read(wav, always_2d=True); return z


def only_tracks(mid_path, keep, dst):
    """Cópia do .mid só com a trilha de tempo + as trilhas `keep` (índices de trilha mido)."""
    m = mido.MidiFile(mid_path); o = mido.MidiFile(ticks_per_beat=m.ticks_per_beat, type=1)
    for i, tr in enumerate(m.tracks):
        if i in keep or not any(msg.type in ('note_on', 'note_off') for msg in tr):
            o.tracks.append(tr)
    o.save(dst)


def fit(z, N):
    return z[:N] if len(z) >= N else np.pad(z, ((0, N - len(z)), (0, 0)))


def write_pair(z, fs, base):
    sf.write(base + '.wav', z, fs, subtype='PCM_24')
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', base + '.wav', '-c:a', 'libmp3lame',
                    '-b:a', '320k', base + '.mp3'], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mid'); ap.add_argument('--map', action='append', default=[]); ap.add_argument('--gain', action='append', default=[])
    ap.add_argument('--out', required=True); ap.add_argument('--fs', type=int, default=44100)
    ap.add_argument('--remap', action='append', default=[]); ap.add_argument('--skip', action='append', default=[])
    ap.add_argument('--retune', action='append', default=[])
    ap.add_argument('--balance', action='append', default=[]); ap.add_argument('--peak', action='append', default=[])
    ap.add_argument('--transpose', action='append', default=[]); ap.add_argument('--match-gm', action='store_true')
    ap.add_argument('--gm', action='store_true'); ap.add_argument('--lufs', type=float, default=-16.0)
    ap.add_argument('--ceiling', type=float, default=-2.0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); fs = a.fs; meter = pyln.Meter(fs)
    maps = dict(s.split('=', 1) for s in a.map); gains = {k: float(v) for k, v in (s.split('=', 1) for s in a.gain)}
    transp = {k: int(v) for k, v in (s.split('=', 1) for s in a.transpose)}
    balance = {k: float(v) for k, v in (s.split('=', 1) for s in a.balance)}
    peak = {k: float(v) for k, v in (s.split('=', 1) for s in a.peak)}
    remap = {k: {int(x.split(':')[0]): int(x.split(':')[1]) for x in v.split(',')} for k, v in (s.split('=', 1) for s in a.remap)}

    # notas lidas trilha a trilha (mido); pretty_midi só converte tick → segundos pelo mapa de tempo
    pm = pretty_midi.PrettyMIDI(a.mid); mf = mido.MidiFile(a.mid)
    note_tracks = [i for i, tr in enumerate(mf.tracks) if any(m.type == 'note_on' for m in tr)]
    names = [next((m.name for m in mf.tracks[i] if m.type == 'track_name'), f'trilha{i}') for i in note_tracks]
    length = pm.get_end_time() + 3.0; N = int(length * fs)

    def read(tr):
        notes, held, ped, down, tick = [], {}, [], None, 0
        for m in tr:
            tick += m.time; t = pm.tick_to_time(tick)
            if m.type == 'note_on' and m.velocity > 0:
                held.setdefault((m.channel, m.note), []).append((t, m.velocity))
            elif m.type in ('note_off', 'note_on') and held.get((m.channel, m.note)):
                t0, v = held[(m.channel, m.note)].pop(0); notes.append((m.note, t0, max(t - t0, 0.01), v))
            elif m.type == 'control_change' and m.control == 64:
                if m.value >= 64 and down is None: down = t
                elif m.value < 64 and down is not None: ped.append((down, t)); down = None
        return notes, ped

    print('trilhas:')
    tmp = tempfile.mkdtemp(); parts, gmp = {}, {}
    want_gm = a.gm or a.match_gm or bool(balance)

    def gm_solo(k, ti):
        p = os.path.join(tmp, f'{k}.mid'); only_tracks(a.mid, {ti}, p)
        return fit(fluid(p, os.path.join(tmp, f'{k}.wav'), fs), N)

    for k, (ti, name) in enumerate(zip(note_tracks, names)):
        notes, ped = read(mf.tracks[ti]); print(f'  {k}: {name}  ({len(notes)} notas)')
        if name in a.skip or str(k) in a.skip:
            print('     fora da mix (--skip)'); continue
        g = gm_solo(k, ti) if want_gm else None
        if g is not None:
            gmp[name] = g
        sfz = maps.get(name) or maps.get(str(k))
        if not sfz:  # sem mapa: o mesmo GM dos dois lados
            parts[name] = g if g is not None else gm_solo(k, ti); print('     sem mapa → GM'); continue
        tr_ = transp.get(name, transp.get(str(k), 0)); rm = remap.get(name, remap.get(str(k), {}))
        notes = [(rm.get(p, p) + tr_, t, d, v) for p, t, d, v in notes]
        insts = [Instrument(f, seed=k) for f in sfz.split('+')]
        if name in a.retune or str(k) in a.retune:
            [i.retune(verbose=True) for i in insts]
        z = fit(sum(fit(i.render(notes, fs, length, sustain=ped), N) for i in insts), N)
        if a.match_gm:
            Lg = meter.integrated_loudness(g); Ls = meter.integrated_loudness(z)
            z = z * 10 ** ((Lg - Ls) / 20); print(f'     loudness igualado ao GM: {Ls:.1f} → {Lg:.1f} LUFS')
        parts[name] = z; print(f'     SFZ {" + ".join(os.path.basename(f) for f in sfz.split("+"))}')

    # mesmo tratamento dos dois lados do A/B: equilíbrio por parte, controle de pico, ganho manual
    def treat(P, tag):
        for name in list(P):
            z = P[name]
            if name in peak:  # pico antes do equilíbrio: o controle de pico baixa o loudness
                z = peak_control(z, fs, peak[name], meter)
            if name in balance and np.abs(z).max() > 0:
                z = z * 10 ** ((balance[name] - meter.integrated_loudness(z)) / 20)
            P[name] = z * 10 ** (gains.get(name, 0) / 20)
        return P
    parts = treat(parts, 'sfz')
    for name, z in parts.items():
        sf.write(os.path.join(a.out, f'{name}.wav'), z.astype(np.float32), fs, subtype='FLOAT')
        print(f'  {name:34s} {meter.integrated_loudness(z):6.1f} LUFS  pico {20*np.log10(np.abs(z).max()+1e-12):6.1f} dBFS')
    mixes = {'mix_sfz': sum(parts.values())}
    if a.gm:
        mixes['mix_gm'] = sum(treat(gmp, 'gm').values())
    for k, z in mixes.items():
        mixes[k] = z * 10 ** ((a.lufs - meter.integrated_loudness(z)) / 20)
    # teto comum: se uma passar de --ceiling, as duas descem o mesmo tanto (o A/B continua com volume igual)
    over = max(0.0, max(true_peak(z) for z in mixes.values()) - a.ceiling)
    for k, z in mixes.items():
        z = z * 10 ** (-over / 20); write_pair(z, fs, os.path.join(a.out, k))
        print(f'{k}: {meter.integrated_loudness(z):.1f} LUFS, true peak {true_peak(z):.1f} dBTP')
    if over:
        print(f'  (as mixes desceram {over:.1f} dB juntas para o true peak ficar ≤ {a.ceiling} dBTP)')

if __name__ == '__main__':
    main()
