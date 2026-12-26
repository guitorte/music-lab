#!/usr/bin/env python3
"""Pacote do Song Workbench (célula 9) -> tudo o que se entrega de uma música, num comando.

    python tools/pacote_workbench.py musica__pacote.zip -o saida/ --audio-repo ../audio [--titulo "Nome"]

Refaz a fusão da voz e o ritmo com o código atual do repositório `guitorte/audio` (branch com `rhythm.py` e
`voice.py`), e escreve em saida/: notas da voz (CSV), MIDI expressivo, MIDI completo, MP3 da voz e de tudo com o
ritmo, partitura (PDF e MusicXML), ritmo (JSON) e o relatório de avaliação.
Se o ouvido discordar do ritmo: --compasso 3/4, --um 2, --bpm 86. O método está em docs/09.
Precisa de ffmpeg, fluidsynth + fluid-soundfont-gm (sem eles o MP3 sai com senoides) e Chromium para o PDF.
"""
import argparse
import csv
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
QUINTAS = {"C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5, "F#": 6, "C#": -5, "G#": -4, "D#": -3, "A#": -2, "F": -1}


def armadura(tom):
    """'C# minor' -> 4 (sustenidos positivos, bemóis negativos)."""
    nome, modo = tom.split(); f = QUINTAS[nome] - (3 if modo == "minor" else 0)
    return f + 12 if f < -6 else f


def inicio_frase(notas, r, pausa=.9, por_linha=4):
    """Batida (módulo da linha) em que mais frases começam: ali a partitura quebra a linha."""
    b = np.array(r["beats"]); pos = lambda t: np.interp(t, b, np.arange(len(b))); n, tam = r["per_bar"], r["per_bar"] * por_linha
    ini = [notas[0]["start"]] + [y["start"] for x, y in zip(notas, notas[1:]) if y["start"] - x["end"] > pausa]
    barras = [int(np.floor((pos(t) - r["first"]) / n + .3)) * n + r["first"] for t in ini]   # anacruse curta é do compasso seguinte
    return int(np.bincount(np.array(barras) % tam, minlength=tam).argmax())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pacote", type=Path); ap.add_argument("-o", "--saida", type=Path, required=True)
    ap.add_argument("--audio-repo", type=Path, default=AQUI.parent.parent / "audio"); ap.add_argument("--titulo")
    ap.add_argument("--compasso", default="auto"); ap.add_argument("--um", default="auto"); ap.add_argument("--bpm", type=float)
    ap.add_argument("--grade", type=int, default=4, choices=(2, 4)); ap.add_argument("--linhas", type=int)
    ap.add_argument("--chrome", default="/opt/pw-browsers/chromium")
    a = ap.parse_args(); a.saida.mkdir(parents=True, exist_ok=True)
    if not (a.audio_repo / "music-to-midi/modules/rhythm.py").exists():
        raise SystemExit(f"{a.audio_repo} não tem music-to-midi/modules/rhythm.py: clone guitorte/audio no branch certo (docs/09).")
    sys.path.insert(0, str(a.audio_repo / "music-to-midi"))
    import librosa
    import soundfile as sf
    from modules import workbench as W
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp); z = t / "z"
        with zipfile.ZipFile(a.pacote) as f: f.extractall(z)
        ficha = json.loads((z / "ficha.json").read_text(encoding="utf-8")); nome = Path(ficha["musica"]).stem
        W.WORK = t / "colab"; pasta = t / "musicas"; pasta.mkdir()
        # a mix não vem no pacote: é a soma dos stems
        st = {p.stem: librosa.load(str(p), sr=44100)[0] for p in sorted((z / "audio").glob("*.mp3"))}
        mix = sum(st.values()); sf.write(pasta / f"{nome}.wav", mix * .9 / np.abs(mix).max(), 44100, subtype="PCM_24")
        P = W.open_project(pasta / f"{nome}.wav", pasta)
        for f in (z / "midi").iterdir(): shutil.copy(f, P.midi / f.name)
        P.state["midi"] = dict(ficha["atual"]); cfg = W.separation_settings(P)
        d = W.instruments_dir(P, cfg["instruments_model"], cfg["instruments_from"]); d.mkdir(parents=True, exist_ok=True)
        for k, v in (("bateria", "drums"), ("baixo", "bass"), ("harmonia", "guitar")):
            if k in st: sf.write(d / f"{v}.wav", st[k], 44100, subtype="PCM_24")
        voz = ficha.get("voz"); notas = m = None
        if voz:
            g = P.midi / voz["game"]; m = W.V.load_measures(P.midi / voz["f0"]); bruto = m["pitch"].copy()
            notas, info = W.V.fuse(m, W.V.read_game(g, g.with_suffix(".csv")))
            fus = P.midi / ficha["atual"]["vocals"]; W.V.write_csv(notas, fus.with_suffix(".csv"))
            W.V.to_midi(notas, m["pitch"], info["tuning_cents"], bends=False).write(str(fus)); P.state["vocal"] = {**voz, **info}
        P.save()
        r = W.rhythm(P, a.compasso, a.um, a.bpm); W.export(P); s = a.saida / nome
        Path(f"{s}_ritmo.json").write_text(json.dumps(r))
        shutil.copy(P.export / f"{P.name}.mid", f"{s}_completo.mid")
        for partes, fim in (("voz + ritmo", "voz_e_ritmo"), ("tudo + ritmo", "tudo_e_ritmo")): shutil.copy(W.listen_mp3(P, partes), f"{s}_{fim}.mp3")
        if not voz: print("Sem fusão da voz no pacote: paro antes da partitura."); return
        shutil.copy(P.export / f"{P.name}__vocals_expressivo.mid", f"{s}_voz_expressivo.mid"); W.V.write_csv(notas, Path(f"{s}_notas.csv"))
        tom = P.state["structure"]["key"]; ln = a.linhas if a.linhas is not None else inicio_frase(notas, r)
        if r["meter"].endswith("/4"):
            subprocess.run([sys.executable, AQUI / "midi_partitura.py", f"{s}_notas.csv", "-o", a.saida, "--ritmo", f"{s}_ritmo.json", "--grade", str(a.grade),
                            "--linhas", str(ln), "--armadura", str(armadura(tom)), "--titulo", a.titulo or nome, "--chrome", a.chrome], check=True)
        else: print(f"Compasso {r['meter']}: a partitura só sai em x/4 por enquanto.")
        sys.path.insert(0, str(AQUI)); import avalia_voz
        bat = [(n.start, n.pitch) for i in __import__("pretty_midi").PrettyMIDI(str(P.midi / ficha["atual"]["drums"])).instruments for n in i.notes] if "drums" in ficha["atual"] else []
        txt = avalia_voz.relatorio(list(csv.DictReader(open(f"{s}_notas.csv"))), {**m, "pitch": bruto}, W.V.DT, W.V.read_game(g, g.with_suffix(".csv")), r, bat, a.grade, info)
        Path(f"{s}_avaliacao.txt").write_text(txt + "\n", encoding="utf-8"); print("\n" + txt)


if __name__ == "__main__":
    main()
