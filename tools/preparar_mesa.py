"""Prepara uma sessão para a mesa de rascunho (tools/mesa/index.html).

Gera, numa pasta:
  manifest.json        faixas, ganhos de partida, referências
  <id>.mp3             prévia leve para o navegador (MP3 192k, toca em qualquer celular)
  alta/<id>.flac       a mesma faixa em 24-bit, que tools/aplicar_mesa.py usa no render de verdade

Todas as faixas saem com o mesmo comprimento e o mesmo início (deslocamentos já aplicados),
então a mesa só precisa tocá-las juntas.

Uso (CLI):  python tools/preparar_mesa.py spec.json saida/
spec.json = {"titulo": "...", "taxa": 48000, "faixas": [
    {"id": "voz", "nome": "Voz", "arquivo": "voz.flac", "deslocamento_s": 1.648, "ganho_db": 0,
     "mudo": false, "tipo": "faixa", "cor": "voz"},
    {"id": "ref", "nome": "Instrumental original", "arquivo": "instr.flac", "tipo": "referencia"}]}
Também importável: preparar(titulo, faixas, saida, taxa) com "audio" (array) no lugar de "arquivo".
"""
import json, os, subprocess, sys
import numpy as np, soundfile as sf, soxr


def _carregar(f, taxa):
    x, fs = sf.read(f, dtype='float64', always_2d=True)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, 1)
    return soxr.resample(x, fs, taxa) if fs != taxa else x


def preparar(titulo, faixas, saida, taxa=48000, kbps=192):
    os.makedirs(os.path.join(saida, 'alta'), exist_ok=True)
    sinais = []
    for f in faixas:
        x = f['audio'] if 'audio' in f else _carregar(f['arquivo'], taxa)
        n0 = int(round(f.get('deslocamento_s', 0) * taxa))
        if n0 > 0:
            x = np.vstack([np.zeros((n0, 2)), x])
        elif n0 < 0:
            x = x[-n0:]
        sinais.append(x)
    N = max(len(x) for x in sinais)
    man = {'titulo': titulo, 'taxa': taxa, 'duracao_s': round(N / taxa, 3), 'faixas': []}
    for f, x in zip(faixas, sinais):
        x = np.vstack([x, np.zeros((N - len(x), 2))])
        pico = float(np.abs(x).max())
        if pico > 0.999:                       # só a prévia precisaria; a versão alta guarda o valor real
            print(f'aviso: {f["id"]} passa de 0 dBFS ({20*np.log10(pico):+.1f}); a prévia é reduzida, o ganho volta no manifest')
        red = min(1.0, 0.999 / max(pico, 1e-9))
        sf.write(os.path.join(saida, 'alta', f['id'] + '.flac'), x, taxa, subtype='PCM_24') if red == 1.0 else \
            sf.write(os.path.join(saida, 'alta', f['id'] + '.flac'), x * red, taxa, subtype='PCM_24')
        tmp = os.path.join(saida, f'.{f["id"]}.wav')
        sf.write(tmp, (x * red).astype(np.float32), taxa, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', tmp, '-b:a', f'{kbps}k', os.path.join(saida, f['id'] + '.mp3')], check=True)
        os.remove(tmp)
        rms = float(np.sqrt((x ** 2).mean()))
        man['faixas'].append({
            'id': f['id'], 'nome': f['nome'], 'tipo': f.get('tipo', 'faixa'), 'cor': f.get('cor', ''),
            'ganho_db': f.get('ganho_db', 0.0), 'mudo': f.get('mudo', False),
            'compensacao_db': round(-20 * np.log10(red), 2),      # ganho que a prévia perdeu para não estourar
            'rms_db': round(20 * np.log10(rms + 1e-12), 2),
            'arquivo': f['id'] + '.mp3', 'alta': 'alta/' + f['id'] + '.flac'})
    json.dump(man, open(os.path.join(saida, 'manifest.json'), 'w'), ensure_ascii=False, indent=1)
    return man


if __name__ == '__main__':
    spec = json.load(open(sys.argv[1]))
    m = preparar(spec['titulo'], spec['faixas'], sys.argv[2], spec.get('taxa', 48000))
    print(json.dumps({k: v for k, v in m.items() if k != 'faixas'}, ensure_ascii=False), len(m['faixas']), 'faixas')
