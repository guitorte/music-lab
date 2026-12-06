# Tratamento da bateria nova (Suno) da "Máquina de Café": pratos lavados e espalhados.
# Separa agudos por complemento de fase zero (x - passa-baixas => soma exata), encurta a cauda dos pratos
# com expansor por "pico seguro" (o ataque passa, a lavagem cai) e estreita o estéreo só nos agudos.
import numpy as np, soundfile as sf
from scipy import signal
from scipy.ndimage import maximum_filter1d
FS=48000
def split(x,f):
    lp=signal.sosfiltfilt(signal.butter(4,f,'lowpass',fs=FS,output='sos'),x,axis=0); return lp,x-lp
def env_db(m,att=0.0005,rel=0.012):
    a=np.abs(m); e=np.empty_like(a); s=0.0; ca=np.exp(-1/(att*FS)); cr=np.exp(-1/(rel*FS))
    # seguidor de pico rápido (vetorizado por blocos de 1 ms para velocidade)
    blk=48; n=len(a)//blk; pk=a[:n*blk].reshape(n,blk).max(1); e=np.empty(n); s=0.0; cr=np.exp(-blk/(rel*FS))
    for i,v in enumerate(pk): s=v if v>s else s*cr; e[i]=s
    return 20*np.log10(e+1e-9)
def tail_cut(band,depth,hold_ms=60,thr=4.0,ratio=1.0,rel_ms=40):
    """reduz o que fica abaixo do pico recente: ataque intacto, cauda (lavagem) cai até 'depth' dB."""
    m=band.mean(1); e=env_db(m)                                # 1 valor por ms
    ph=maximum_filter1d(e,size=hold_ms,origin=-(hold_ms//2)+1)  # pico dos últimos hold_ms
    below=np.maximum(0,ph-e-thr)                                # quanto a cauda caiu abaixo do pico
    g=-np.minimum(depth,below*ratio)
    # suavização: ataque do ganho rápido para soltar o próximo golpe, liberação curta
    out=np.empty_like(g); s=0.0; up=np.exp(-1/2.0); dn=np.exp(-1/rel_ms)
    for i,v in enumerate(g): s=v+(s-v)*(up if v>s else dn); out[i]=s
    gs=np.repeat(out,48); gs=np.pad(gs,(0,len(m)-len(gs)),mode='edge')[:len(m)]
    return band*10**(gs/20)[:,None], gs
def narrow(band,side_gain):
    mid=(band[:,0]+band[:,1])/2; side=(band[:,0]-band[:,1])/2*side_gain; return np.stack([mid+side,mid-side],1)
def tratar(x):
    low,hi=split(x,2500); mid_,top=split(hi,5000)                # bandas: <2,5k | 2,5–5k | >5k (soma exata)
    mid_t,g1=tail_cut(mid_,depth=5.0,hold_ms=250,thr=4.0,ratio=0.8,rel_ms=35)
    top_t,g2=tail_cut(top,depth=8.0,hold_ms=250,thr=3.0,ratio=1.0,rel_ms=30)
    mid_t=narrow(mid_t,0.7); top_t=narrow(top_t,0.5)             # agudos menos espalhados (lado −3 / −6 dB)
    return low+mid_t+top_t,(g1,g2)
if __name__=='__main__':
    import sys
    x,fs=sf.read(sys.argv[1]); y,(g1,g2)=tratar(x)
    sf.write(sys.argv[2],y.astype(np.float32),fs,subtype='FLOAT')
    print('redução média na cauda: 2,5–5k %.1f dB | >5k %.1f dB'%(g1.mean(),g2.mean()))

def casar_timbre(nova,ref,fs=48000,lim=6.0,ntaps=4097,max_boost=3.0,sem_reforco_acima=3500):
    """EQ de fase linear que dá à bateria nova a curva média (1/3 de oitava) da bateria de referência; ±lim dB."""
    f,Pn=signal.welch(nova.mean(1),fs,nperseg=16384); _,Pr=signal.welch(ref.mean(1),fs,nperseg=16384)
    cs=20*2**(np.arange(0,30)/3); cs=cs[cs<20000]; d=[]
    for c in cs:
        m=(f>=c/2**(1/6))&(f<c*2**(1/6)); d.append(10*np.log10((Pr[m].mean()+1e-20)/(Pn[m].mean()+1e-20)))
    d=np.array(d); d-=np.median(d[(cs>200)&(cs<5000)])               # só a forma (o nível vem depois)
    d=np.convolve(np.pad(d,1,mode='edge'),np.ones(3)/3,'valid'); d=np.clip(d,-lim,max_boost)
    d[cs>sem_reforco_acima]=np.minimum(d[cs>sem_reforco_acima],0)   # não devolver o brilho que tiramos dos pratos
    ff=np.r_[0,cs,fs/2]; gg=10**(np.r_[d[0],d,d[-1]]/20)
    h=signal.firwin2(ntaps,ff/(fs/2),gg); y=signal.fftconvolve(nova,h[:,None],'same',axes=0)
    return y,dict(zip(np.round(cs).astype(int),np.round(d,1)))
