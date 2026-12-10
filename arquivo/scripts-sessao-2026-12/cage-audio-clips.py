"""Áudio da exposição Cage: gravações completas + recortes de comparação.

Berlim: o MP3 original copiado sem recodificar. IA: src.wav -> MP3 320.
Recortes: mesmos instantes nas duas (alinhamento medido: 0 ms), sem igualar
volume (a diferença de volume é o assunto), fades de 20-50 ms.
"""
import subprocess, shutil, numpy as np
from scipy.signal import butter, sosfiltfilt

OUT = "/home/claude/music-lab/estudos/o-que-a-ia-ouviu-no-silencio/audio/"
BE_MP3 = "/home/claude/work/cmp/berlin.mp3"
AI_WAV = "/home/claude/work/src.wav"

def decode(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-acodec", "pcm_f32le", "-"],
                       capture_output=True, check=True)
    sr = int(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                             "stream=sample_rate", "-of", "csv=p=0", path], capture_output=True, text=True).stdout)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy(), sr

def mp3(x, sr, name):
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-",
                        "-c:a", "libmp3lame", "-b:a", "320k", OUT + name], input=x.astype(np.float32).tobytes())
    assert p.returncode == 0, name

def cut(x, sr, t0, t1, fade=0.02):
    y = x[int(t0 * sr):int(t1 * sr)].copy(); n = int(fade * sr)
    r = np.linspace(0, 1, n)[:, None]; y[:n] *= r; y[-n:] *= r[::-1]; return y

be, sb = decode(BE_MP3)
ai, sa = decode(AI_WAV)

shutil.copy(BE_MP3, OUT + "berlim.mp3")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", AI_WAV, "-c:a", "libmp3lame", "-b:a", "320k", OUT + "ia.mp3"], check=True)

clips = {"silencio": (100, 110, .05), "aplausos": (203, 215, .05),
         "acidente-57": (55.55, 58.55, .02), "acidente-95": (93.45, 96.45, .02), "acidente-53": (51.37, 54.37, .02)}
for name, (t0, t1, f) in clips.items():
    mp3(cut(be, sb, t0, t1, f), sb, f"{name}-berlim.mp3")
    mp3(cut(ai, sa, t0, t1, f), sa, f"{name}-ia.mp3")

# Só os agudos (> 7,5 kHz), 1'00"-1'15", mesmo ganho nas duas.
def hp(x, sr): return sosfiltfilt(butter(8, 7500, "highpass", fs=sr, output="sos"), x, axis=0)
hb, ha = hp(cut(be, sb, 60, 75, .05), sb), hp(cut(ai, sa, 60, 75, .05), sa)
g = 10 ** (-3 / 20) / max(np.abs(hb).max(), np.abs(ha).max())
print("ganho dos agudos: %.1f dB" % (20 * np.log10(g)))
mp3(hb * g, sb, "agudos-berlim.mp3"); mp3(ha * g, sa, "agudos-ia.mp3")
