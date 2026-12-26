import torch,torchcrepe,librosa,numpy as np
torch.set_num_threads(3)
x,fs=librosa.load('xmas/voc.wav',sr=16000,mono=True)
f,p=torchcrepe.predict(torch.tensor(x)[None],16000,160,80,900,'full',batch_size=256,decoder=torchcrepe.decode.viterbi,return_periodicity=True,device='cpu')
np.savez('xmas/crepe.npz',f=f[0].numpy(),p=p[0].numpy(),dt=.01); print('crepe',p.mean())
