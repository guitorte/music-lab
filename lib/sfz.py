"""Sampler SFZ mínimo em Python: toca notas MIDI com instrumentos SFZ, sem DAW nem plugin.

É a mesma ideia do Kontakt (zonas = amostra × faixa de teclas × faixa de velocity, round robin,
release), num formato aberto e em texto. Cobre o subconjunto de opcodes que as bibliotecas usadas
aqui realmente escrevem (sfzinstruments, mapas gerados para a VCSL):

  cabeçalhos  <control> <global> <master> <group> <region> (herança na ordem do SFZ)
  amostra     sample, default_path, offset, end
  mapa        key, lokey, hikey, pitch_keycenter, lovel, hivel, lorand, hirand,
              seq_length, seq_position, trigger (só attack; regiões de release são ignoradas)
  afinação    transpose, tune, pitch_keytrack
  volume      volume, amp_veltrack, amp_velcurve_N, ampeg_attack, ampeg_release, pan
  pedal       CC64 (sustain) segura as notas até o pedal subir

O que fica de fora (e é ignorado sem erro): filtros, LFOs, crossfades, loops, opcodes *_onccN.
Afinar entre amostras é por reamostragem (soxr), como num sampler comum.
"""
import os, re
import numpy as np, soundfile as sf, soxr

NOTE = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}


def note_num(v):
    """'A0', 'Db4', 'c#3' ou '60' → número MIDI (C4 = 60, convenção SFZ)."""
    v = v.strip()
    if re.fullmatch(r'-?\d+', v):
        return int(v)
    m = re.fullmatch(r'([a-gA-G])([#b]?)(-?\d+)', v)
    if not m:
        raise ValueError(f'nota inválida: {v}')
    n = NOTE[m.group(1).lower()] + {'#': 1, 'b': -1, '': 0}[m.group(2)]
    return n + (int(m.group(3)) + 1) * 12


def _tokens(text):
    text = re.sub(r'//[^\n]*', '', text)
    # "opcode=valor" onde o valor vai até o próximo opcode ou cabeçalho (amostras podem ter espaços)
    for m in re.finditer(r'<(\w+)>|(\w+)=(.*?)(?=\s+\w+=|\s*<|\s*$)', text, re.S):
        if m.group(1):
            yield ('h', m.group(1).lower(), None)
        else:
            yield ('o', m.group(2), m.group(3).strip())


def parse(path):
    """Lê um .sfz (com #include e #define) e devolve a lista de regiões já com a herança aplicada."""
    base = os.path.dirname(os.path.abspath(path))
    defines = {}

    def load(p):
        t = open(p, encoding='utf-8', errors='replace').read()
        out = []
        for line in t.splitlines():
            s = line.strip()
            m = re.match(r'#define\s+(\$\w+)\s+(.*)', s)
            if m:
                defines[m.group(1)] = m.group(2).strip(); continue
            m = re.match(r'#include\s+"(.*)"', s)
            if m:
                out.append(load(os.path.join(base, m.group(1).replace('\\', '/')))); continue
            for k, v in defines.items():
                line = line.replace(k, v)
            out.append(line)
        return '\n'.join(out)

    levels = {'control': {}, 'global': {}, 'master': {}, 'group': {}}
    order = ['control', 'global', 'master', 'group']
    regions, cur, curh = [], None, None
    for kind, a, b in _tokens(load(path)):
        if kind == 'h':
            if cur is not None:
                regions.append(cur); cur = None
            curh = a
            if a == 'region':
                cur = {}
                for lv in order:
                    cur.update(levels[lv])
            elif a in levels:
                # um cabeçalho novo zera o próprio nível e os de baixo
                for lv in order[order.index(a):]:
                    levels[lv] = {}
            continue
        if curh == 'region' and cur is not None:
            cur[a] = b
        elif curh in levels:
            levels[curh][a] = b
    if cur is not None:
        regions.append(cur)
    dp = levels['control'].get('default_path', '')
    out = []
    for r in regions:
        if 'sample' not in r or r.get('trigger', 'attack') not in ('attack', 'first', 'legato'):
            continue
        rr = dict(r)
        rel = (r.get('default_path', dp) + r['sample']).replace('\\', '/')
        rr['path'] = os.path.normpath(os.path.join(base, rel))
        if 'key' in r:
            k = note_num(r['key']); rr.setdefault('lokey', str(k)); rr.setdefault('hikey', str(k))
            rr.setdefault('pitch_keycenter', str(k))
        out.append(rr)
    return out


class Instrument:
    """Instrumento SFZ carregado. `render(notes, fs)` devolve áudio estéreo float32.

    notes: lista de (pitch, t_on, dur, velocity) em segundos.
    """

    def __init__(self, path, seed=0):
        self.path = path
        self.regions = []
        for r in parse(path):
            f = lambda k, d: float(r.get(k, d))
            curve = {int(k.split('_')[-1]): float(v) for k, v in r.items() if k.startswith('amp_velcurve_')}
            self.regions.append(dict(
                path=r['path'], lokey=note_num(r.get('lokey', '0')), hikey=note_num(r.get('hikey', '127')),
                center=note_num(r.get('pitch_keycenter', r.get('lokey', '60'))),
                lovel=int(f('lovel', 1)), hivel=int(f('hivel', 127)), lorand=f('lorand', 0), hirand=f('hirand', 1),
                seq_len=int(f('seq_length', 1)), seq_pos=int(f('seq_position', 1)),
                transpose=f('transpose', 0), tune=f('tune', 0), keytrack=f('pitch_keytrack', 100),
                volume=f('volume', 0), veltrack=f('amp_veltrack', 100), curve=curve,
                attack=f('ampeg_attack', 0), release=f('ampeg_release', 0.001), pan=f('pan', 0),
                offset=int(f('offset', 0)), end=int(f('end', 0)) or None))
        if not self.regions:
            raise ValueError(f'nenhuma região tocável em {path}')
        self.rng = np.random.default_rng(seed)
        self.seq = {}
        self.cache = {}

    def _sample(self, p):
        if p not in self.cache:
            x, sr = sf.read(p, dtype='float32', always_2d=True)
            if x.shape[1] == 1:
                x = np.repeat(x, 2, 1)
            self.cache[p] = (x[:, :2], sr)
        return self.cache[p]

    @staticmethod
    def _velgain(r, v):
        if r['curve']:
            pts = {0: 0.0, 127: 1.0}; pts.update(r['curve']); xs = sorted(pts)
            g = np.interp(v, xs, [pts[k] for k in xs])
        else:  # curva padrão do SFZ: ganho ∝ velocity², escalado por amp_veltrack
            g = (v / 127) ** 2
        t = r['veltrack'] / 100
        return (1 - t) + t * g

    def pick(self, key, vel):
        """Regiões que tocam para esta nota (todas as camadas que casam, uma tomada por grupo de rand/seq)."""
        c = [r for r in self.regions if r['lokey'] <= key <= r['hikey'] and r['lovel'] <= vel <= r['hivel']]
        if not c:
            return []
        rnd = self.rng.random()
        n = self.seq.get(key, 0); self.seq[key] = n + 1
        return [r for r in c if r['lorand'] <= rnd < r['hirand'] or (r['hirand'] >= 1 and rnd >= r['lorand'])
                if (n % r['seq_len']) + 1 == r['seq_pos']]

    def render(self, notes, fs, length=None, sustain=()):
        """sustain: lista de (t_down, t_up) do pedal; nota solta com o pedal abaixado espera ele subir."""
        tail = max((t + d for _, t, d, _ in notes), default=0) + 3.0
        N = int((length or tail) * fs); out = np.zeros((N, 2), np.float32)
        for key, t0, dur, vel in notes:
            off = t0 + dur
            for a, b in sustain:
                if a <= off < b:
                    off = b; break
            for r in self.pick(int(key), int(vel)):
                x, sr = self._sample(r['path'])
                x = x[r['offset']:r['end']]
                semis = (key - r['center']) * r['keytrack'] / 100 + r['transpose'] + r['tune'] / 100
                ratio = 2 ** (semis / 12)
                # tocar mais rápido = fingir que a amostra foi gravada numa taxa menor
                need = int((off - t0 + r['release'] + 0.05) * fs * ratio * sr / fs) + 64
                seg = x[:need]
                y = soxr.resample(seg, sr * ratio, fs, quality='HQ') if (ratio != 1 or sr != fs) else seg.copy()
                L = len(y); tt = np.arange(L) / fs
                env = np.ones(L, np.float32)
                if r['attack'] > 0:
                    env *= np.clip(tt / r['attack'], 0, 1)
                hold = off - t0
                rel = np.where(tt < hold, 1.0, np.exp(-(tt - hold) / max(r['release'] / 6.9, 1e-4)))  # −60 dB em `release`
                env *= rel.astype(np.float32)
                g = 10 ** (r['volume'] / 20) * self._velgain(r, vel)
                p = (np.clip(r['pan'], -100, 100) + 100) / 200 * np.pi / 2
                pg = np.array([np.cos(p), np.sin(p)], np.float32) * np.sqrt(2) if r['pan'] else np.ones(2, np.float32)
                i0 = int(round(t0 * fs))
                if i0 >= N:
                    continue
                j = min(N, i0 + L)
                out[i0:j] += (y[:j - i0] * (env[:j - i0, None] * g) * pg)
        return out
