"""Ekranda çizilen ses dalgası: gerçek seslendirmenin min/max zarfı. dalga.py SES_KLASORU"""
import sys, json, os, numpy as np, soundfile as sf
D = sys.argv[1]; out = {}
for id in ["g5"]:
    x, sr = sf.read(f"{D}/{id}.wav"); x = x/abs(x).max(); n = 126; e = np.array_split(x, n); out[id] = [round(float(v), 3) for a in e for v in (a.min(), a.max())]
json.dump(out, open(os.path.dirname(os.path.abspath(__file__))+"/dalga.json", "w"))
