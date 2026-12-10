import numpy as np
from scipy import signal
from scipy.ndimage import median_filter
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm

for p in ["/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/opentype/inter/Inter-Medium.otf"]:
    fm.fontManager.addfont(p)
plt.rcParams.update({"font.family": "Inter", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#9a9a9a", "axes.labelcolor": "#444", "xtick.color": "#555", "ytick.color": "#555",
                     "axes.titlesize": 10, "axes.titleweight": "medium", "figure.dpi": 200})
BER, IA = "#7a7a7a", "#2b6fd6"
sr = 44100
ai = np.load("/home/claude/work/ai.npy")
be = np.load("/home/claude/work/be.npy")
OUT = "/home/claude/work/figs/"


def bp(x, lo, hi, order=6):
    sos = signal.butter(order, [lo, hi], btype="band", fs=sr, output="sos")
    return signal.sosfiltfilt(sos, x)


def suptitle(fig, title, sub):
    fig.text(0.012, 0.97, title, fontsize=12, weight="medium", va="top", color="#111")
    fig.text(0.012, 0.885, sub, fontsize=9, va="top", color="#555")


# F1 ---------------------------------------------------------------- waveform overlay
t0, dur = 90.0, 0.05
fig, axs = plt.subplots(1, 2, figsize=(7.6, 2.9))
for ax, (lo, hi, name, verdict) in zip(axs, [(150, 1000, "Graves (150 a 1.000 Hz)", "as ondas quase se sobrepõem"),
                                              (1000, 4000, "Médios-agudos (1 a 4 kHz)", "as ondas não coincidem")]):
    A, B = bp(ai, lo, hi), bp(be, lo, hi)
    s = slice(int(t0 * sr), int((t0 + dur) * sr))
    a, b = A[s] / np.sqrt(np.mean(A[s] ** 2)), B[s] / np.sqrt(np.mean(B[s] ** 2))
    tt = np.arange(len(a)) / sr * 1000
    ax.plot(tt, b, color=BER, lw=1.6, label="Berlim")
    ax.plot(tt, a, color=IA, lw=1.0, label="IA")
    r = np.corrcoef(a, b)[0, 1]
    rs = f"{r:.2f}".replace(".", ",")
    ax.set_title(f"{name} · semelhança {rs}\n{verdict}", loc="left", fontsize=9.5)
    ax.set_xlabel("milésimos de segundo, a partir de 1'30\" (90 s)")
    ax.set_yticks([])
    ax.set_xlim(0, dur * 1000)
fig.legend(*axs[0].get_legend_handles_labels(), frameon=False, loc="upper right", bbox_to_anchor=(0.995, 0.995), ncol=2, fontsize=8)
suptitle(fig, "Nos graves, a IA contém a mesma onda de Berlim; nos médios-agudos, não",
         "O mesmo instante nos dois arquivos, cada onda ajustada à mesma escala de altura para comparar só o desenho.")
fig.tight_layout(rect=(0, 0, 1, 0.83))
fig.savefig(OUT + "prova_1_onda.png")
plt.close(fig)

# F2 ---------------------------------------------------------------- loudness over time
def st(path):
    d = np.loadtxt(path)
    return d[:, 0], d[:, 1]
tb, lb = st(OUT + "st_berlin.txt")
ta, la = st(OUT + "st_src.txt")
fig, ax = plt.subplots(figsize=(7.6, 3.1))
ax.plot(tb, np.maximum(lb, -70), color=BER, lw=1.4, label="Berlim")
ax.plot(ta, np.maximum(la, -70), color=IA, lw=1.4, label="IA")
ax.axvspan(10, 205, color="#f1f1f1", zorder=0)
ax.text(107, -26, "silêncio (10 a 205 s)", ha="center", color="#555", fontsize=8.5)
ax.text(214.5, -6, "aplauso", ha="center", color="#555", fontsize=8.5)
ax.annotate("", xy=(150, -40.7), xytext=(150, -54.0), arrowprops=dict(arrowstyle="<->", color="#222", lw=1))
ax.text(152, -47.5, "+13,3 LU", fontsize=9, color="#111", va="center")
ax.set_xlim(0, 223); ax.set_ylim(-70, 0)
ax.set_xlabel("tempo no arquivo (segundos)"); ax.set_ylabel("LUFS")
ax.text(6, -6, "aplauso", ha="center", color="#555", fontsize=8.5)
ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.06, 0.95), fontsize=8)
suptitle(fig, "O silêncio da IA fica cerca de 13 LU acima do de Berlim o tempo todo; o aplauso, só 7 LU",
         "Volume percebido a cada décimo de segundo, medido em janelas de 3 s (ITU-R BS.1770). Quanto mais perto de zero, mais alto.")
fig.tight_layout(rect=(0, 0, 1, 0.84))
fig.savefig(OUT + "prova_2_volume.png")
plt.close(fig)

# F3 ---------------------------------------------------------------- spectrograms
fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.3), sharey=True)
seg = slice(int(60 * sr), int(120 * sr))
ims = []
for ax, x, name in zip(axs, (be, ai), ("Berlim", "IA")):
    f, t, S = signal.spectrogram(x[seg], sr, nperseg=4096, noverlap=2048)
    D = 10 * np.log10(S + 1e-20)
    im = ax.pcolormesh(t + 60, f / 1000, D, vmin=-150, vmax=-80, cmap="magma", shading="auto", rasterized=True)
    ax.axhline(16, color="#ffffff", lw=0.8, ls="--")
    ax.set_title(name, loc="left")
    ax.set_xlabel("tempo no arquivo (segundos)")
    ims.append(im)
axs[0].set_ylabel("frequência (kHz)")
axs[0].text(61, 17.2, "16 kHz", color="white", fontsize=8)
axs[0].text(90, 19.0, "buracos do MP3 acima de ~7,5 kHz", color="white", fontsize=8, ha="center")
axs[1].text(90, 19.0, "som contínuo até 20 kHz", color="white", fontsize=8, ha="center")
cax = fig.add_axes([0.905, 0.15, 0.015, 0.59])
cb = fig.colorbar(ims[1], cax=cax)
cb.set_label("intensidade (dB)", fontsize=8)
suptitle(fig, "Acima de ~7,5 kHz, a cópia MP3 de Berlim tem buracos; a IA preenche tudo até 20 kHz",
         "Mapa de calor das frequências (1 a 2 min do arquivo), mesma escala de cor nos dois. Mais claro = mais intenso. Preto = nada.")
fig.subplots_adjust(top=0.74, bottom=0.15, left=0.08, right=0.88, wspace=0.08)
fig.savefig(OUT + "prova_3_espectro.png")
plt.close(fig)

# F4 ---------------------------------------------------------------- events
hop = int(0.01 * sr)
def rise(x):
    y = bp(x, 300, 8000, order=4)
    n = len(y) // hop
    e = 10 * np.log10((y[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-20)
    return e - median_filter(e, size=201)
rb, ra = rise(be), rise(ai)
moments = [(57.05, "Estalo apagado (57,0 s)", "Berlim: 14,4 dB → IA: até 4,5 dB"),
           (94.95, "Clique novo (95,0 s)", "só existe na IA"),
           (52.87, "Evento exagerado (52,9 s)", "Berlim: 5 dB → IA: 11 dB")]
fig, axs = plt.subplots(2, 3, figsize=(7.6, 3.9), sharey=True)
for j, (tc, title, note) in enumerate(moments):
    k0, k1 = int((tc - 0.35) / 0.01), int((tc + 0.35) / 0.01)
    tt = np.arange(k0, k1) * 0.01
    for i, (r, name, col) in enumerate(((rb, "Berlim", BER), (ra, "IA", IA))):
        ax = axs[i, j]
        ax.bar(tt, np.clip(r[k0:k1], 0, None), width=0.01, color=col, align="edge")
        ax.axhline(8, color="#bbb", lw=0.7, ls="--")
        if i == 1: ax.axhspan(0, 4.2, color="#2b6fd6", alpha=0.07, lw=0)
        ax.set_ylim(0, 14); ax.set_xlim(tt[0], tt[-1])
        if j == 0: ax.set_ylabel(f"{name}\ndB acima do fundo")
        if i == 0: ax.set_title(title, loc="left", fontsize=9.5)
        if i == 1: ax.set_xlabel(note, fontsize=8)
        ax.tick_params(labelsize=7.5)
axs[0, 0].text(axs[0, 0].get_xlim()[0] + 0.01, 8.4, "limiar de 8 dB", fontsize=7, color="#888")
axs[1, 0].text(axs[1, 0].get_xlim()[0] + 0.01, 4.6, "faixa do grão normal da IA (até 4,2 dB)", fontsize=7, color="#2b6fd6")
suptitle(fig, "Acontecimentos que somem, surgem ou crescem na IA",
         "Quanto cada instante de 10 ms se destaca do próprio fundo (300 Hz a 8 kHz), em 0,7 s. Em cima: Berlim; embaixo: IA.")
fig.tight_layout(rect=(0, 0, 1, 0.86))
fig.savefig(OUT + "prova_4_eventos.png")
plt.close(fig)

# F5 ---------------------------------------------------------------- register change at 29.29 s
fig, axs = plt.subplots(1, 2, figsize=(7.6, 3.1), sharey=True)
tc = 29.29
for ax, x, name in zip(axs, (be, ai), ("Berlim", "IA")):
    s = slice(int((tc - 0.2) * sr), int((tc + 0.2) * sr))
    f, t, S = signal.spectrogram(x[s], sr, nperseg=512, noverlap=448)
    D = 10 * np.log10(S + 1e-20)
    D = D - np.median(D, axis=1, keepdims=True)
    ax.pcolormesh((t + tc - 0.2) , f / 1000, D, vmin=0, vmax=20, cmap="magma", shading="auto", rasterized=True)
    ax.set_ylim(0, 16)
    ax.set_title(name, loc="left")
    ax.set_xlabel("tempo no arquivo (segundos)")
axs[0].set_ylabel("frequência (kHz)")
axs[0].annotate("blocos repetidos", xy=(tc, 11), xytext=(tc + 0.06, 13.5), color="white", fontsize=8,
                arrowprops=dict(arrowstyle="->", color="white", lw=0.8))
axs[1].annotate("pequeno estalo grave", xy=(tc, 0.7), xytext=(tc + 0.05, 4.5), color="white", fontsize=8,
                arrowprops=dict(arrowstyle="->", color="white", lw=0.8))
suptitle(fig, "Em 29,3 s, o \"tique agudo\" de Berlim tem forma de artefato de MP3",
         "Mapa de calor de 0,4 s, cada faixa comparada com seu nível típico. Blocos retangulares repetidos são típicos de compressão.")
fig.subplots_adjust(top=0.78, bottom=0.16, left=0.08, right=0.98, wspace=0.06)
fig.savefig(OUT + "prova_5_registro.png")
plt.close(fig)
print("ok")
