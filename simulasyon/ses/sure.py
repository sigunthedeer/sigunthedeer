"""Seslendirme raporundan zaman çizelgesi için süreleri çıkarır: sure.py RAPOR_KLASORU"""
import json, sys, os
here = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1]; r = json.load(open(D+"/rapor.json")) if os.path.exists(D+"/rapor.json") else {}
out = {}
for id, txt, *_ in json.load(open(here+"/metin.json")):
    x = r.get(id); n = len(txt.split()); out[id] = dict(text=txt, dur=x["dur"] if x else round(.35+len(txt)*.063, 2), words=x["words"] if x and len(x["words"]) == n else [])
    if not x: print("tahmini", id)
json.dump(out, open(here+"/sureler.json", "w"), ensure_ascii=False, indent=0); print(round(sum(v["dur"] for v in out.values()), 1), "sn konuşma")
