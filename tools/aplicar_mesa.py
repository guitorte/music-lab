"""Aplica os ajustes copiados da mesa de rascunho (tools/mesa) aos stems em alta da sessão.

Reproduz o que o navegador faz, com as mesmas contas:
  corpo  = lowshelf 200 Hz (RBJ, S=1, como o BiquadFilterNode)
  brilho = highshelf 5 kHz (idem)
  lado   = StereoPannerNode (lei de potência constante para entrada estéreo)
  volume, mudo, solo, regiões (rampa de 20 ms nas bordas; "calar" = ganho_db ≤ −60)
Depois mede e avisa o que o ouvido pode não pegar, e opcionalmente masteriza (tools/master.py).

Uso: python tools/aplicar_mesa.py SESSAO/ ajustes.json saida_base [--master] [--target -13] [--ceiling -2]
"""
import argparse, json, os, subprocess, sys
import numpy as np, soundfile as sf
from scipy import signal
import pyloudnorm as pyln


def shelf(kind, f0, gain_db, fs):
    A = 10 ** (gain_db / 40); w0 = 2 * np.pi * f0 / fs; cw, sw = np.cos(w0), np.sin(w0)
    alpha = sw / 2 * np.sqrt(2)                       # S = 1, como na especificação do Web Audio
    k = 2 * np.sqrt(A) * alpha
    if kind == 'low':
        b = [A * ((A + 1) - (A - 1) * cw + k), 2 * A * ((A - 1) - (A + 1) * cw), A * ((A + 1) - (A - 1) * cw - k)]
        a = [(A + 1) + (A - 1) * cw + k, -2 * ((A - 1) + (A + 1) * cw), (A + 1) + (A - 1) * cw - k]
    else:
        b = [A * ((A + 1) + (A - 1) * cw + k), -2 * A * ((A - 1) + (A + 1) * cw), A * ((A + 1) + (A - 1) * cw - k)]
        a = [(A + 1) - (A - 1) * cw + k, 2 * ((A - 1) - (A + 1) * cw), (A + 1) - (A - 1) * cw - k]
    return np.array(b) / a[0], np.array(a) / a[0]


def pan(x, p):
    """StereoPannerNode com entrada estéreo; p em −1..1."""
    if p == 0:
        return x
    L, R = x[:, 0], x[:, 1]
    if p <= 0:
        t = (p + 1) * np.pi / 2; gl, gr = np.cos(t), np.sin(t)
        return np.stack([L + R * gl, R * gr], 1)
    t = p * np.pi / 2; gl, gr = np.cos(t), np.sin(t)
    return np.stack([L * gl, R + L * gr], 1)


def curva_regioes(regs, n, fs, rampa=0.02):
    g = np.zeros(n)
    for r in regs:
        i0, i1 = int(r['inicio_s'] * fs), min(n, int(r['fim_s'] * fs))
        if i1 <= i0:
            continue
        d = -120.0 if r['ganho_db'] <= -60 else float(r['ganho_db'])
        g[i0:i1] += d
    lin = 10 ** (g / 20)
    k = max(1, int(rampa * fs))                       # suaviza as bordas como o setTargetAtTime da prévia
    return np.convolve(lin, np.ones(k) / k, 'same')


def aplicar(sessao, aj):
    man = json.load(open(os.path.join(sessao, 'manifest.json')))
    fs = man['taxa']; meter = pyln.Meter(fs)
    faixas = [f for f in man['faixas'] if f.get('tipo') != 'referencia']
    est = {}
    for f in faixas:
        s = {'ganho_db': f.get('ganho_db', 0.0), 'mudo': f.get('mudo', False), 'solo': False, 'pan': 0, 'corpo_db': 0, 'brilho_db': 0}
        s.update(aj.get('faixas', {}).get(f['id'], {}))
        est[f['id']] = s
    algum_solo = any(s['solo'] for s in est.values())
    mix = None; voz = None; partes = {}
    for f in faixas:
        s = est[f['id']]
        x, fs2 = sf.read(os.path.join(sessao, f['alta']), dtype='float64', always_2d=True)
        x = x * 10 ** (f.get('compensacao_db', 0) / 20)
        if mix is None:
            mix = np.zeros_like(x); voz = np.zeros_like(x)
        partes[f['id']] = x                           # antes dos ajustes (para comparar com o ponto de partida)
        if s['mudo'] or (algum_solo and not s['solo']):
            continue
        y = x
        if s['corpo_db']:
            b, a = shelf('low', 200, s['corpo_db'], fs); y = signal.lfilter(b, a, y, axis=0)
        if s['brilho_db']:
            b, a = shelf('high', 5000, s['brilho_db'], fs); y = signal.lfilter(b, a, y, axis=0)
        y = y * 10 ** (s['ganho_db'] / 20)
        regs = [r for r in aj.get('regioes', []) if r['faixa'] == f['id']]
        if regs:
            y = y * curva_regioes(regs, len(y), fs)[:, None]
        y = pan(y, s['pan'] / 100)
        mix += y
        if f.get('cor') == 'voz':
            voz += y
    # ponto de partida (estado do manifest) para comparar
    base = sum(partes[f['id']] * 10 ** (f.get('ganho_db', 0) / 20) for f in faixas if not f.get('mudo'))
    vozb = sum(partes[f['id']] * 10 ** (f.get('ganho_db', 0) / 20) for f in faixas if f.get('cor') == 'voz' and not f.get('mudo'))
    L = lambda z: meter.integrated_loudness(z)
    info = {'LUFS_mix': L(mix), 'pico_dbfs': 20 * np.log10(np.abs(mix).max() + 1e-12)}
    if np.abs(voz).max() > 0:
        info['voz_menos_banda'] = L(voz) - L(mix - voz)
        info['voz_menos_banda_partida'] = L(vozb) - L(base - vozb)
    return mix, fs, info, est


def avisos(info, est, aj):
    out = []
    d = info.get('voz_menos_banda', 0) - info.get('voz_menos_banda_partida', 0)
    if abs(d) >= 1.5:
        out.append(f'A voz ficou {abs(d):.1f} dB {"mais à frente" if d > 0 else "mais escondida"} que no ponto de partida.')
    for k, s in est.items():
        if s['brilho_db'] >= 4:
            out.append(f'{k}: brilho +{s["brilho_db"]} dB — conferir sibilância/pratos depois do MP3.')
        if s['corpo_db'] >= 4:
            out.append(f'{k}: corpo +{s["corpo_db"]} dB — pode embolar com o baixo e fazer o limitador trabalhar.')
        if abs(s['pan']) >= 60 and s.get('corpo_db', 0) >= 0 and k.startswith(('baixo', 'bateria')):
            out.append(f'{k}: lado {s["pan"]} num instrumento de grave — em mono (celular) perde peso.')
    for r in aj.get('regioes', []):
        if r['fim_s'] - r['inicio_s'] < 0.1:
            out.append(f'região curta em {r["inicio_s"]} s ({r["faixa"]}): pode soar como clique.')
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('sessao'); ap.add_argument('ajustes'); ap.add_argument('saida')
    ap.add_argument('--master', action='store_true'); ap.add_argument('--target', default='-13'); ap.add_argument('--ceiling', default='-2')
    a = ap.parse_args()
    aj = json.load(open(a.ajustes))
    mix, fs, info, est = aplicar(a.sessao, aj)
    pk = np.abs(mix).max(); y = mix / pk * 0.5 if pk > 0.5 else mix
    sf.write(a.saida + '_mix.wav', y.astype(np.float32), fs, subtype='FLOAT')
    print(json.dumps({k: round(v, 2) for k, v in info.items()}, ensure_ascii=False))
    for w in avisos(info, est, aj):
        print('AVISO:', w)
    for c in aj.get('comentarios', []):
        print(f'comentário {c["t_s"]:.1f} s: {c["texto"]}')
    if a.master:
        here = os.path.dirname(os.path.abspath(__file__))
        subprocess.run([sys.executable, os.path.join(here, 'master.py'), a.saida + '_mix.wav', a.saida,
                        '--target', a.target, '--ceiling', a.ceiling, '--lowcut-63', '0'], check=True)
