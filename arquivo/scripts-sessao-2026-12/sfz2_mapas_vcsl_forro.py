# Mapas SFZ gerados a partir de WAVs da VCSL (CC0) para o forró "Devendo": triângulo, pandeirola, zabumba
import numpy as np, soundfile as sf, os
V='/tmp/claude-0/s/873550419652/scratchpad/inst/VCSL/'
TRI=V+'Idiophones/Struck Idiophones/Triangles/'; TAM=V+'Idiophones/Struck Idiophones/Tambourine 1/'; BD=V+'Membranophones/Struck Membranophones/Bass Drum 1/'
def onset(f):  # pré-silêncio → offset, para o golpe cair no tempo
    x,sr=sf.read(f); m=np.abs(x).max(1) if x.ndim>1 else np.abs(x); return max(0,int(np.argmax(m>m.max()*0.1))-int(0.002*sr))
def region(f,extra=''): return f'<region> sample={f} offset={onset(f)} {extra}'.rstrip()
def rr(files,lo,hi,extra=''):
    n=len(files); return [region(f,f'lovel={lo} hivel={hi} lorand={i/n:.3f} hirand={(i+1)/n:.3f} {extra}') for i,f in enumerate(files)]
# triângulo: 80 = abafado (HitFM, mão fechada), 81 = aberto (Hit), cortado pelo próximo abafado (a mão fecha)
t=['// Triângulo 3 da VCSL (CC0). 80 = abafado, 81 = aberto (choke pelo abafado)','<global> loop_mode=one_shot',
   '<group> key=80 group=1']+rr([TRI+'Triangle3_HitFM_v1_rr1_Mid.wav',TRI+'Triangle3_HitFM_v1_rr2_Mid.wav'],1,60)+rr([TRI+'Triangle3_HitFM_v2_rr1_Mid.wav',TRI+'Triangle3_HitFM_v2_rr2_Mid.wav'],61,127)+\
  ['<group> key=81 group=2 off_by=1 off_time=0.04']+rr([TRI+'Triangle3_Hit_v1_rr1_Mid.wav',TRI+'Triangle3_Hit_v1_rr2_Mid.wav'],1,60)+rr([TRI+'Triangle3_Hit_v2_rr1_Mid.wav',TRI+'Triangle3_Hit_v2_rr2_Mid.wav'],61,127)
open('triangulo_vcsl.sfz','w').write('\n'.join(t)+'\n')
# pandeirola: 54; fraco = sacudida, médio/forte = golpe
p=['// Pandeirola 1 da VCSL (CC0), tecla 54','<global> loop_mode=one_shot amp_random=2','<group> key=54 group=1 off_by=1 off_time=0.08']+\
  rr([TAM+'Tamb1_Shake_rr1_Mid.wav',TAM+'Tamb1_Shake_rr2_Mid.wav'],1,45)+rr([TAM+'Tamb1_Hit_v1_rr1_Mid.wav'],46,80)+rr([TAM+'Tamb1_Hit_v2_rr1_Mid.wav'],81,127)
open('pandeirola_vcsl.sfz','w').write('\n'.join(p)+'\n')
# zabumba (bumbo): bumbo de concerto com maceta; o golpe seguinte abafa o anterior (mão do zabumbeiro)
L=[('v2',1,40),('v3',41,70),('v5',71,100),('v7',101,127)]
z=['// Bumbo 1 da VCSL (CC0) como zabumba, tecla 35','<global> loop_mode=one_shot','<group> key=35 group=1 off_by=1 off_time=0.10']
for v,lo,hi in L: z+=rr([BD+f'BDrumNew_hit_{v}_rr1_Sum.wav',BD+f'BDrumNew_hit_{v}_rr2_Sum.wav'],lo,hi)
open('zabumba_vcsl.sfz','w').write('\n'.join(z)+'\n')
print(open('triangulo_vcsl.sfz').read()[:600])
