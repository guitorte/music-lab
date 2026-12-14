import numpy as np, soundfile as sf, soxr, subprocess, pyloudnorm as pyln
fs=48000; m=pyln.Meter(fs)
forte,_=sf.read('Ela_nao_tem_nocao_S_e_guitarra_forte.wav'); nova,_=sf.read('Ela_nao_tem_nocao_Costello.wav'); slap,_=sf.read('Ela_nao_tem_nocao_Costello_slapback.wav')
mm,fm=sf.read('ref/mm.wav'); mm=soxr.resample(mm,fm,fs)
f_=np.linspace(0,1,int(0.03*fs))[:,None]; gap=np.zeros((int(0.5*fs),2)); big=np.zeros((int(1.0*fs),2))
def clip(x,a,b,L=-16.0):
    z=x[int(a*fs):int(b*fs)].copy(); z*=10**((L-m.integrated_loudness(z))/20); z[:len(f_)]*=f_; z[-len(f_):]*=f_[::-1]; return z
# loudest 6 s of Miracle Man (refrão) + intro
w=6*fs; Ls=[m.integrated_loudness(mm[i:i+w]) for i in range(0,len(mm)-w,fs)]; t_mm=int(np.argmax(Ls))
parts=[]
for a in [1,26,41,80,151]:
    parts+=[clip(forte,a,a+6),gap,clip(nova,a,a+6),big]
parts+=[clip(mm,1,7),gap,clip(mm,t_mm,t_mm+6),big]
parts+=[clip(nova,13.5,19.5),gap,clip(slap,13.5,19.5)]
sf.write('/tmp/ab.wav',np.concatenate(parts),fs,subtype='PCM_24')
subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/tmp/ab.wav','-b:a','320k','AB_atual_vs_Costello_e_referencia.mp3'],check=True)
print('mm refrão em',t_mm,'s')
for p in ['Ela_nao_tem_nocao_S_e_guitarra_forte.wav','Ela_nao_tem_nocao_Costello.wav']:
    r=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',p,'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr
    print(p,[l.strip() for l in r.splitlines() if 'LRA:' in l][-1])
