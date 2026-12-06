"""Renderiza um .mid com instrumentos SFZ (amostras reais), sem DAW. Opcionalmente faz o A/B com o GM.

Uso:
  python tools/render_sfz.py musica.mid --map baixo=/x/growlybass_clean.sfz --map epiano=/x/jRhodes3d-st-no-xfade.sfz \\
         --out out/musica_sfz [--gain baixo=-3] [--gm] [--lufs -16]

--map   NOME=arquivo.sfz. NOME é o nome da trilha no .mid ou o índice dela (0, 1, …; ver a lista impressa).
        Trilhas sem mapa são renderizadas pelo FluidSynth/GM, para nada sumir da mix.
--transpose NOME=semitons  desloca as notas da trilha antes do sampler (ex.: Growlybass soa uma oitava abaixo
        da tecla, convenção de partitura de baixo → --transpose baixo=12).
--match-gm  cada parte SFZ recebe o mesmo loudness que a mesma trilha tem no render GM (só o timbre muda no A/B;
        o equilíbrio fica o que o arranjo já tinha). Aplicado antes de --gain.
--gm    também renderiza o arquivo inteiro com FluidR3_GM e entrega as duas mixes com o MESMO loudness (A/B justo).
--lufs  loudness da mix bruta (padrão −16: deixa folga para a master; isto não é master).

Saídas em --out: <trilha>.wav por parte (float), mix_sfz.wav (24-bit) + .mp3 320, e com --gm mix_gm.wav/.mp3.
O sampler é `lib/sfz.py` (subconjunto de opcodes documentado lá). Ver docs/05-reescrita-de-arranjo.md.
"""
import argparse, os, subprocess, sys, tempfile
import numpy as np, soundfile as sf, pyloudnorm as pyln, pretty_midi, mido

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from lib.sfz import Instrument
from lib.metrics import true_peak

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
    ap.add_argument('--transpose', action='append', default=[]); ap.add_argument('--match-gm', action='store_true')
    ap.add_argument('--gm', action='store_true'); ap.add_argument('--lufs', type=float, default=-16.0)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); fs = a.fs; meter = pyln.Meter(fs)
    maps = dict(s.split('=', 1) for s in a.map); gains = {k: float(v) for k, v in (s.split('=', 1) for s in a.gain)}
    transp = {k: int(v) for k, v in (s.split('=', 1) for s in a.transpose)}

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
    parts, gm_tracks = {}, []; tmp = tempfile.mkdtemp()
    for k, (ti, name) in enumerate(zip(note_tracks, names)):
        notes, ped = read(mf.tracks[ti]); print(f'  {k}: {name}  ({len(notes)} notas)')
        sfz = maps.get(name) or maps.get(str(k))
        if not sfz:
            gm_tracks.append(ti); continue
        tr_ = transp.get(name, transp.get(str(k), 0)); notes = [(p + tr_, t, d, v) for p, t, d, v in notes]
        z = Instrument(sfz, seed=k).render(notes, fs, length, sustain=ped)
        if a.match_gm:
            p = os.path.join(tmp, f'{k}.mid'); only_tracks(a.mid, {ti}, p)
            Lg = meter.integrated_loudness(fit(fluid(p, os.path.join(tmp, f'{k}.wav'), fs), N)); Ls = meter.integrated_loudness(fit(z, N))
            z = z * 10 ** ((Lg - Ls) / 20); print(f'     loudness igualado ao GM: {Ls:.1f} → {Lg:.1f} LUFS')
        parts[name] = fit(z, N); print(f'  {name}: SFZ {os.path.basename(sfz)}  pico {20*np.log10(np.abs(z).max()+1e-12):.1f} dBFS')
    if gm_tracks:
        p = os.path.join(tmp, 'rest.mid'); only_tracks(a.mid, set(gm_tracks), p)
        parts['_gm_resto'] = fit(fluid(p, os.path.join(tmp, 'rest.wav'), fs), N)
        print(f'  sem mapa → GM: {[names[note_tracks.index(i)] for i in gm_tracks]}')
    for name, z in parts.items():
        z = z * 10 ** (gains.get(name, 0) / 20); parts[name] = z
        sf.write(os.path.join(a.out, f'{name}.wav'), z.astype(np.float32), fs, subtype='FLOAT')

    mix = sum(parts.values()); L = meter.integrated_loudness(mix); mix = mix * 10 ** ((a.lufs - L) / 20)
    write_pair(mix, fs, os.path.join(a.out, 'mix_sfz'))
    print(f'mix SFZ: {a.lufs:.1f} LUFS, true peak {true_peak(mix):.1f} dBTP')
    if a.gm:
        g = fit(fluid(a.mid, os.path.join(tmp, 'gm.wav'), fs), N); g = g * 10 ** ((a.lufs - meter.integrated_loudness(g)) / 20)
        write_pair(g, fs, os.path.join(a.out, 'mix_gm'))
        print(f'mix GM:  {meter.integrated_loudness(g):.1f} LUFS, true peak {true_peak(g):.1f} dBTP (A/B com volume igualado)')


if __name__ == '__main__':
    main()
