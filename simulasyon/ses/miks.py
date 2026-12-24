"""Kanalları karıştırır: konuşma altında kısma, sınırlayıcı, ses yüksekliği. miks.py KANAL_KLASORU CIKTI.wav"""
import sys, os, json, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
from scipy.ndimage import maximum_filter1d, uniform_filter1d
H = os.path.dirname(os.path.abspath(__file__)); O = json.load(open(H+"/olaylar.json")); SP = O["SPAN"]; SR = 48000; TOT = O["TOTAL"]
B = {n: np.load(f"{sys.argv[1]}/{n}.npy") for n in ("muzik", "hol", "ortam", "efekt", "oda", "ses", "sesyanki", "vo", "kes")}; N = len(B["vo"]); T = np.arange(N)/SR
MUZ, HOL, ORT, EFK, SES = 10**(-11.5/20), 10**(-7/20), 10**(0/20), 10**(-4/20), 1.06; G = float(os.environ.get("KAZANC", "1.5"))
env = np.sqrt(np.maximum(uniform_filter1d(B["vo"]**2, int(.05*SR)), 0)); on = maximum_filter1d((env > .012).astype(np.float32), int(.36*SR)); on = uniform_filter1d(on, int(.24*SR))
d1, d2 = (1-.45*on)[:, None], (1-.25*on)[:, None]; muz = B["muzik"]*MUZ*d1; hol = B["hol"]*HOL*d1*B["kes"][:, None]; efk = B["efekt"]*EFK*d2; amb = B["ortam"]*ORT*(1-.42*on)[:, None]; ses = B["ses"]*SES+B["sesyanki"]
mix = muz+hol+amb+efk+B["oda"]*EFK+ses; i, j = int(O["oda"]["dead"]*SR)+int(.25*SR), int((SP["son"]["start"]+.3)*SR); mix[i:j] *= .15
mix = sosfilt(butter(2, 24, "high", fs=SR, output="sos"), mix, axis=0)*np.minimum(1, np.minimum(T/.05, (TOT-T)/.25))[:, None]
def sinir(x, ce=.74):
    p = np.abs(x).max(1); w = int(.004*SR); g = np.minimum(1, ce/np.maximum(maximum_filter1d(p, 2*w+1), 1e-6)); g = np.minimum(g, uniform_filter1d(g, int(.06*SR))); return x*uniform_filter1d(g, w)[:, None]
out = sinir(mix*G); sf.write(sys.argv[2], out, SR, subtype="PCM_24"); rms = lambda x: 20*np.log10(np.sqrt((x**2).mean())+1e-9)
for id, s in SP.items(): i, j = int(s["start"]*SR), int(s["end"]*SR); o = on[i:j] > .5; f = lambda x: f"{rms(x[i:j][o]*G) if o.any() else -99:6.1f}/{rms(x[i:j][~o]*G):6.1f}"; print(f"{id:7s} toplam {rms(out[i:j]):6.1f} | konuşurken/susarken: müzik {f(muz+hol)}  ortam {f(amb)}  efekt {f(efk+B['oda'])}  ses {f(ses)} | tepe {np.abs(out[i:j]).max():.2f}")
