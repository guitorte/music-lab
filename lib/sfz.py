"""Sampler SFZ em Python: toca notas MIDI com instrumentos SFZ, sem DAW nem plugin.

É a mesma ideia do Kontakt (zonas = amostra × faixa de teclas × faixa de velocity, round robin,
envelope, loop, choke), num formato aberto e em texto. Cobre o subconjunto de opcodes que as
bibliotecas livres usadas aqui escrevem (sfzinstruments, freepats, mapas gerados para a VCSL):

  pré-processador  #define (nomes mais longos primeiro), #include (depois de substituir os defines)
  cabeçalhos  <control> <global> <master> <group> <region> <curve>
  amostra     sample, default_path, offset, offset_random, end
  mapa        key, lokey, hikey, pitch_keycenter, lovel, hivel, lorand, hirand,
              seq_length, seq_position, locc/hicc (contra o valor padrão do CC), trigger (só attack)
  afinação    transpose, tune, pitch_keytrack
  volume      volume, group_volume, master_volume, global_volume, amplitude, amp_veltrack,
              amp_velcurve_N, amp_random, pan
  envelope    ampeg_delay, _attack, _hold, _decay, _sustain, _release
  loop        loop_mode (no_loop, one_shot, loop_continuous, loop_sustain), loop_start, loop_end
  vozes       group + off_by + off_time (choke: chimbal, triângulo), note_polyphony, *silence
  filtro      cutoff (passa-baixa de 2 polos, fil_type ignorado)
  controles   *_onccN e *ccN somam ao opcode base usando o valor padrão do CC (set_ccN / set_hdccN),
              com as curvas 0–6 do ARIA e as <curve> do arquivo. CC64 (pedal) é tratado no tempo.

Ignorado sem erro: LFOs, envelopes de filtro/afinação, crossfades, ressonância de cordas (regiões com
locc64), amostras de release. Afinar entre amostras é por reamostragem (soxr), como num sampler comum.
"""
import os, re
import numpy as np, soundfile as sf, soxr
from scipy import signal

NOTE = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}
# curvas predefinidas do ARIA (índice → função de x em 0..1)
CURVES = {0: lambda x: x, 1: lambda x: 2 * x - 1, 2: lambda x: 1 - x, 3: lambda x: 1 - 2 * x,
          4: lambda x: x * x, 5: lambda x: np.sqrt(x), 6: lambda x: np.sqrt(1 - x)}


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
    # "opcode=valor": o valor vai até o próximo opcode ou cabeçalho (nomes de amostra podem ter espaços)
    for m in re.finditer(r'<(\w+)>|([\w$]+)=(.*?)(?=\s+[\w$]+=|\s*<|\s*$)', text, re.S):
        if m.group(1):
            yield ('h', m.group(1).lower(), None)
        else:
            yield ('o', m.group(2), m.group(3).strip())


def parse(path):
    """Lê um .sfz e devolve (regiões com herança aplicada, controles padrão, curvas do arquivo)."""
    base = os.path.dirname(os.path.abspath(path))
    defines = {}

    def subst(line):
        for k in sorted(defines, key=len, reverse=True):
            line = line.replace(k, defines[k])
        return line

    def load(p):
        out = []
        for line in open(p, encoding='utf-8', errors='replace').read().splitlines():
            s = line.split('//')[0].strip()
            m = re.match(r'#define\s+(\$\w+)\s+(.*)', s)
            if m:
                defines[m.group(1)] = m.group(2).strip(); continue
            m = re.match(r'#include\s+"(.*)"', subst(s))
            if m:
                out.append(load(os.path.join(base, m.group(1).replace('\\', '/')))); continue
            out.append(subst(line))
        return '\n'.join(out)

    order = ['control', 'global', 'master', 'group']
    levels = {k: {} for k in order}
    regions, curves, cur, curh, curve = [], {}, None, None, None
    for kind, a, b in _tokens(load(path)):
        if kind == 'h':
            if cur is not None:
                regions.append(cur); cur = None
            if curve is not None:
                curves[int(curve.pop('curve_index', -1))] = curve; curve = None
            curh = a
            if a == 'region':
                cur = {}
                for lv in order:
                    cur.update(levels[lv])
            elif a == 'curve':
                curve = {}
            elif a in levels:  # um cabeçalho novo zera o próprio nível e os de baixo
                for lv in order[order.index(a):]:
                    levels[lv] = {}
            continue
        if curh == 'region' and cur is not None:
            cur[a] = b
        elif curh == 'curve' and curve is not None:
            curve[a] = b
        elif curh in levels:
            levels[curh][a] = b
    if cur is not None:
        regions.append(cur)
    if curve is not None:
        curves[int(curve.pop('curve_index', -1))] = curve
    ctl = levels['control']
    cc = {64: 0.0}
    for k, v in ctl.items():
        m = re.fullmatch(r'set_(hd)?cc(\d+)', k)
        if m:
            cc[int(m.group(2))] = float(v) if m.group(1) else float(v) / 127
    curve_fn = {}
    for i, pts in curves.items():
        xs = sorted(int(k[1:]) for k in pts if re.fullmatch(r'v\d+', k))
        ys = [float(pts[f'v{x:03d}'] if f'v{x:03d}' in pts else pts[f'v{x}']) for x in xs]
        curve_fn[i] = (lambda xs, ys: lambda x: float(np.interp(x * 127, xs, ys)))(xs, ys)
    out = []
    dp = ctl.get('default_path', '')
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
    return out, cc, curve_fn


class Instrument:
    """Instrumento SFZ carregado. `render(notes, fs)` devolve áudio estéreo float32.

    notes: lista de (pitch, t_on, dur, velocity) em segundos.
    """

    def __init__(self, path, seed=0):
        self.path = path
        raw, self.cc, self.curves = parse(path)
        self.regions = []
        for r in raw:
            if not self._cc_ok(r):
                continue
            v = lambda k, d: self._val(r, k, d)
            curve = {int(k.split('_')[-1]): float(x) for k, x in r.items() if re.fullmatch(r'amp_velcurve_\d+', k)}
            self.regions.append(dict(
                path=r['path'], lokey=note_num(r.get('lokey', '0')), hikey=note_num(r.get('hikey', '127')),
                center=note_num(r.get('pitch_keycenter', r.get('lokey', '60'))),
                lovel=int(v('lovel', 1)), hivel=int(v('hivel', 127)), lorand=v('lorand', 0), hirand=v('hirand', 1),
                seq_len=int(v('seq_length', 1)), seq_pos=int(v('seq_position', 1)),
                transpose=v('transpose', 0), tune=v('tune', 0), keytrack=v('pitch_keytrack', 100),
                db=v('volume', 0) + v('group_volume', 0) + v('master_volume', 0) + v('global_volume', 0),
                amp=max(v('amplitude', 100), 0) / 100, veltrack=v('amp_veltrack', 100), curve=curve,
                amp_random=v('amp_random', 0), pan=v('pan', 0),
                delay=v('ampeg_delay', 0), attack=v('ampeg_attack', 0), hold=v('ampeg_hold', 0),
                decay=v('ampeg_decay', 0), sustain=np.clip(v('ampeg_sustain', 100), 0, 100) / 100,
                release=max(v('ampeg_release', 0.001), 0.001),
                loop=r.get('loop_mode', 'no_loop'), ls=int(v('loop_start', 0)), le=int(v('loop_end', 0)),
                offset=int(v('offset', 0)), offset_random=int(v('offset_random', 0)), end=int(v('end', 0)) or None,
                group=int(v('group', 0)), off_by=int(v('off_by', 0)) if 'off_by' in r else None,
                off_time=v('off_time', 0.006), poly=int(v('note_polyphony', 0)) or None,
                cutoff=v('cutoff', 0)))
        if not self.regions:
            raise ValueError(f'nenhuma região tocável em {path}')
        self.rng = np.random.default_rng(seed)
        self.seq = {}
        self.cache = {}

    def retune(self, verbose=False):
        """Mede a afinação de cada amostra (pyin, 0.01 semitom) e corrige o `tune` de cada região para o A440.

        Para bibliotecas com amostras desafinadas entre si (a sanfona HN variava de −16 a +8 cents).
        Não use em piano: a inarmonicidade das cordas engana o pyin para cima (~+10 cents).
        Devolve {amostra: correção em cents}.
        """
        import librosa
        fix = {}
        for r in self.regions:
            p = r['path']
            if os.path.basename(p).startswith('*'):
                continue
            if p not in fix:
                x, sr = self._sample(p); m = x[r['offset']:].mean(1)
                seg = m[int(0.15 * sr):int(1.0 * sr)]
                if len(seg) < sr // 4:
                    fix[p] = 0.0; continue
                f, _, _ = librosa.pyin(seg, fmin=30, fmax=2500, sr=sr, frame_length=4096, resolution=0.01)
                f = np.nanmedian(f)
                exp = 440 * 2 ** ((r['center'] - 69) / 12)
                # desvio da amostra crua, já descontando o tune que o mapa aplica
                fix[p] = 0.0 if not np.isfinite(f) else float(-(1200 * np.log2(f / exp)))
            r['tune'] = fix[p]
        if verbose:
            print('  retune (cents):', {os.path.basename(k)[:24]: round(v) for k, v in fix.items()})
        return fix

    def _curve(self, idx):
        return self.curves.get(idx) or CURVES.get(idx, CURVES[0])

    def _val(self, r, name, default):
        """Valor do opcode + modulações por CC no valor padrão do controle (curva incluída)."""
        x = float(r.get(name, default))
        for k, amt in r.items():
            m = re.fullmatch(re.escape(name) + r'_?(?:on)?cc(\d+)', k)
            if m:
                n = int(m.group(1)); c = r.get(f'{name}_curvecc{n}')
                x += float(amt) * self._curve(int(c) if c else 0)(self.cc.get(n, 0.0))
        return x

    def _cc_ok(self, r):
        for k, val in r.items():
            m = re.fullmatch(r'(lo|hi)cc(\d+)', k)
            if m:
                c = self.cc.get(int(m.group(2)), 0.0) * 127
                if (m.group(1) == 'lo' and c < float(val)) or (m.group(1) == 'hi' and c > float(val)):
                    return False
        return True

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
        return (1 - t) + t * g if t >= 0 else (1 - abs(t)) + abs(t) * (1 - g)

    def pick(self, key, vel):
        """Regiões que tocam para esta nota (todas as camadas que casam, uma tomada por sorteio/sequência)."""
        c = [r for r in self.regions if r['lokey'] <= key <= r['hikey'] and r['lovel'] <= vel <= r['hivel']]
        if not c:
            return []
        rnd = self.rng.random()
        n = self.seq.get(key, 0); self.seq[key] = n + 1
        return [r for r in c if (r['lorand'] <= rnd < r['hirand'] or (r['hirand'] >= 1 and rnd >= r['lorand']))
                and (n % r['seq_len']) + 1 == r['seq_pos']]

    def plan(self, notes, sustain=()):
        """Vozes (região, tecla, vel, t0, t_solta, corte) com pedal, choke e note_polyphony resolvidos."""
        voices = []
        for key, t0, dur, vel in sorted(notes, key=lambda n: n[1]):
            off = t0 + dur
            for a, b in sustain:
                if a <= off < b:
                    off = b; break
            for r in self.pick(int(key), int(vel)):
                voices.append(dict(r=r, key=int(key), vel=int(vel), t0=t0, off=off, cut=None))
        starts = sorted((v['t0'], i) for i, v in enumerate(voices))
        times = np.array([s[0] for s in starts])
        for i, v in enumerate(voices):
            r = v['r']
            if r['off_by'] is None and not r['poly']:
                continue
            j = np.searchsorted(times, v['t0'], side='right')
            for t, k in starts[j:]:
                w = voices[k]['r']
                if (r['off_by'] is not None and w['group'] == r['off_by']) or \
                   (r['poly'] and voices[k]['key'] == v['key'] and w['group'] == r['group']):
                    v['cut'] = t; break
        return voices

    def render(self, notes, fs, length=None, sustain=()):
        """sustain: lista de (t_down, t_up) do pedal; nota solta com o pedal abaixado espera ele subir."""
        voices = self.plan(notes, sustain)
        tail = max((v['off'] for v in voices), default=0) + 4.0
        N = int((length or tail) * fs); out = np.zeros((N, 2), np.float32)
        for v in voices:
            r = v['r']; t0 = v['t0']
            i0 = int(round((t0 + r['delay']) * fs))
            if i0 >= N:
                continue
            if os.path.basename(r['path']).startswith('*'):  # *silence e afins: voz muda, só serve para choke
                continue
            x, sr = self._sample(r['path'])
            off = r['offset'] + (int(self.rng.integers(0, r['offset_random'] + 1)) if r['offset_random'] else 0)
            x = x[off:r['end']]
            semis = (v['key'] - r['center']) * r['keytrack'] / 100 + r['transpose'] + r['tune'] / 100
            ratio = 2 ** (semis / 12)
            one_shot = r['loop'] == 'one_shot'
            rel_t = r['release']
            if v['cut'] is not None and (one_shot or v['cut'] < v['off']):
                hold_t, rel_t = v['cut'] - t0, min(r['off_time'], rel_t) if r['off_time'] > 0 else 0.006
            elif one_shot:
                hold_t = np.inf
            else:
                hold_t = v['off'] - t0
            # comprimento em amostras da fonte; loop estende a amostra repetindo [loop_start, loop_end)
            dur_out = (len(x) / (sr * ratio)) if not np.isfinite(hold_t) else hold_t + rel_t * 1.2 + 0.01
            need = int(dur_out * sr * ratio) + 64
            looped = r['loop'] in ('loop_continuous', 'loop_sustain') and r['le'] > r['ls']
            if looped and need > len(x):
                ls, le = r['ls'] - off, min(r['le'] - off, len(x))
                if 0 <= ls < le:
                    seg = x[ls:le]; reps = int(np.ceil((need - ls) / len(seg)))
                    x = np.concatenate([x[:ls], np.tile(seg, (reps, 1))])
            src = x[:need]
            y = soxr.resample(src, sr * ratio, fs, quality='HQ') if (ratio != 1 or sr != fs) else src.copy()
            L = min(len(y), N - i0)
            if L <= 0:
                continue
            y = y[:L]; tt = np.arange(L) / fs
            env = np.ones(L)
            if r['attack'] > 0:
                env = np.clip(tt / r['attack'], 0, 1)
            if r['decay'] > 0 and r['sustain'] < 1:
                td = np.clip(tt - r['attack'] - r['hold'], 0, None)
                env = env * np.where(tt < r['attack'] + r['hold'], 1.0,
                                     r['sustain'] + (1 - r['sustain']) * np.exp(-td * 6.9 / r['decay']))
            elif r['sustain'] < 1:
                env = env * np.where(tt < r['attack'] + r['hold'], 1.0, r['sustain'])
            if np.isfinite(hold_t):
                lvl = np.interp(hold_t, tt, env) if hold_t < tt[-1] else env[-1]
                rel = lvl * np.exp(-np.clip(tt - hold_t, 0, None) / max(rel_t / 6.9, 1e-4))  # −60 dB em `release`
                env = np.where(tt < hold_t, env, rel)
            g = r['amp'] * 10 ** (r['db'] / 20) * self._velgain(r, v['vel'])
            if r['amp_random']:
                g *= 10 ** (self.rng.uniform(-abs(r['amp_random']), 0) / 20)
            y = y * (env * g)[:, None]
            if r['cutoff'] > 0 and r['cutoff'] < fs / 2:
                y = signal.sosfilt(signal.butter(2, r['cutoff'], 'lowpass', fs=fs, output='sos'), y, axis=0)
            if r['pan']:
                p = (np.clip(r['pan'], -100, 100) + 100) / 200 * np.pi / 2
                y = y * (np.array([np.cos(p), np.sin(p)]) * np.sqrt(2))
            out[i0:i0 + L] += y.astype(np.float32)
        return out
