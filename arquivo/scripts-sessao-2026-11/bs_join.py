# Bastard in Practice: cola a intro antes da faixa.  A = intro inteira + parada de 2 tempos; B = intro até o fim do 1º ciclo, emenda contínua.
import numpy as np, soundfile as sf, pyloudnorm as pyln, subprocess, sys, json
from scipy import signal
sys.path.insert(0,'/home/claude/music-lab'); from lib.metrics import true_peak, codec_peaks
D='/home/claude/bastard'; a,fs=sf.read(f'{D}/intro.flac'); b,_=sf.read(f'{D}/faixa.flac')
# grades ajustadas aos golpes graves (bs_grid + ajuste por reta): t = c0 + k*c1
ci=(-0.0186,0.37136); cf=(0.0292,0.37095)
ti=lambda k: ci[0]+k*ci[1]; tf=lambda k: cf[0]+k*cf[1]
# o riff da faixa (tempo 1) corresponde aos tempos 5, 21, 37 da intro (ciclo de 16 tempos)
# ajuste local aos golpes (grave, caixa e agudos, colcheias incluídas) perto de cada emenda: a intro acelera um pouco no 2º ciclo
T1_FAIXA=0.410; T21_INTRO=7.785; T35_INTRO=12.972; T37_INTRO=13.713
D_A=T37_INTRO-T1_FAIXA; D_B=T21_INTRO-T1_FAIXA
# ---- intro: brilho igual ao da banda da faixa (medido sem a voz: intro −3 a −4 dB acima de 8 kHz) e mesmo nível
def shelf(x,f0=8000,g=2.5,q=0.707):
    A=10**(g/40); w=2*np.pi*f0/fs; al=np.sin(w)/(2*q); cw=np.cos(w); s=2*np.sqrt(A)*al
    bb=[A*((A+1)+(A-1)*cw+s),-2*A*((A-1)+(A+1)*cw),A*((A+1)+(A-1)*cw-s)]; aa=[(A+1)-(A-1)*cw+s,2*((A-1)-(A+1)*cw),(A+1)-(A-1)*cw-s]
    return signal.lfilter(np.array(bb)/aa[0],np.array(aa)/aa[0],x,axis=0)
M=pyln.Meter(fs)
ai=shelf(a)
L_band=M.integrated_loudness(a[int(ti(5)*fs):int(ti(35)*fs)])
L_new=M.integrated_loudness(ai[int(ti(5)*fs):int(ti(35)*fs)]); ai*=10**((L_band-L_new)/20)       # o shelf não muda o volume
# limitador só na intro, teto = pico real da faixa original (a faixa fica intacta)
TETO=true_peak(b)
def limiter(x,ceil_db,look=0.003,rel=0.06):
    c=10**(ceil_db/20); L=int(look*fs); pk=np.abs(x).max(1)
    need=np.minimum(1,c/np.maximum(pk,1e-9))
    g=np.lib.stride_tricks.sliding_window_view(np.r_[need,np.ones(L)],L+1).min(1)   # mínimo à frente (lookahead)
    out=np.empty_like(g); r=np.exp(-1/(rel*fs)); s=1.0
    for i,v in enumerate(g): s=v if v<s else v+(s-v)*r; out[i]=s
    return x*out[:,None],out
for it in range(4):
    tp=true_peak(ai)
    if tp<=TETO: break
    ai,gr=limiter(ai,TETO-0.15-0.1*it)
GR=20*np.log10(np.maximum(gr,1e-9)) if 'gr' in dir() else np.zeros(1)
info={'D_A':D_A,'D_B':D_B,'teto_dbtp':TETO,'tp_intro_final':true_peak(ai),'gr_p99':float(-np.percentile(GR,1)),'gr_max':float(-GR.min()),'L_intro':L_band}
# ---- A: intro inteira, para no tempo 35 (3º tempo do último compasso), 2 tempos de ar, faixa entra no 1
stop=T35_INTRO; f0=0.04; iS=int(stop*fs); iF=iS-int(f0*fs)
A_=ai[:iS].copy(); A_[iF:]*=(0.5+0.5*np.cos(np.linspace(0,np.pi,iS-iF)))[:,None]
t_start_track=0.10                                    # pula o resíduo de −37 dB do início do arquivo (silêncio até 0,15 s)
i0=int(round((D_A+t_start_track)*fs)); outA=np.zeros((i0+len(b)-int(t_start_track*fs),2))
outA[:len(A_)]=A_; outA[i0:]=b[int(t_start_track*fs):]
# ---- B: emenda contínua no fim do 1º ciclo (tempo 21): intro some enquanto entra a puxada da faixa (0,14→0,30 s), golpe do tempo 1 intacto
x0,x1=0.14,0.30; iB=int(round(D_B*fs)); j0=int(x0*fs); j1=int(x1*fs)
outB=np.zeros((iB+len(b),2)); outB[:iB+j0]=ai[:iB+j0]
th=np.linspace(0,np.pi/2,j1-j0)[:,None]
outB[iB+j0:iB+j1]=ai[iB+j0:iB+j1]*np.cos(th)+b[j0:j1]*np.sin(th)          # potência constante (tomadas sem correlação)
outB[iB+j1:]=b[j1:]
# ---- prova: depois da emenda, amostra por amostra igual à faixa
okA=np.array_equal(outA[i0:],b[int(t_start_track*fs):]); okB=np.array_equal(outB[iB+j1:],b[j1:])
info.update(identicoA=bool(okA),identicoB=bool(okB),durA=len(outA)/fs,durB=len(outB)/fs,parada=(stop,D_A+T1_FAIXA),emendaB=D_B+x1)
for nome,o in [('A_intro_inteira_com_parada',outA),('B_intro_curta_continua',outB)]:
    base=f'{D}/Bastard_in_Practice_com_intro_{nome}'
    sf.write(base+'_24bit.wav',o,fs,subtype='PCM_24')
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i',base+'_24bit.wav','-b:a','320k',base+'.mp3'],check=True)
    info[nome]={'LUFS':M.integrated_loudness(o),'tp':true_peak(o),'codec':codec_peaks(base+'_24bit.wav')}
print(json.dumps(info,indent=1,default=float))
