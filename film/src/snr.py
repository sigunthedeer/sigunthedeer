import numpy as np, soundfile as sf; from scipy.signal import butter, sosfilt; from script import *
b,sr=sf.read(f'{WORK}/audio/bed.wav',dtype='float32'); v,_=sf.read(f'{WORK}/audio/voice.wav',dtype='float32'); T=timeline()
s=butter(3,[300,4000],'bp',fs=sr,output='sos'); B_=sosfilt(s,b.mean(1)); V=sosfilt(s,v.mean(1)); r=lambda x,a,c:20*np.log10(np.sqrt((x[int(a*sr):int(c*sr)]**2).mean())+1e-9)
print('  '.join(f'{i}:{r(V,*T[i])-r(B_,*T[i]):.0f}/{r(v.mean(1),*T[i])-r(b.mean(1),*T[i]):.0f}' for i,_,_ in LINES))
