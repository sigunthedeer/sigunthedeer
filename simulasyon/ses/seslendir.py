"""Metni yerel bir sinir ağı ile (Supertonic 3, sherpa-onnx) seslendirir.
Her satır için birkaç deneme üretir, Whisper ile geri çözer ve en anlaşılır olanı seçer.
kullanım: seslendir.py MODEL WHISPER CIKTI SID [id...]"""
import sherpa_onnx, sys, json, re, os, numpy as np, soundfile as sf
from faster_whisper import WhisperModel
M, W, OUT, SID = sys.argv[1:5]; only = set(sys.argv[5:])
here = os.path.dirname(os.path.abspath(__file__)); os.makedirs(OUT, exist_ok=True)
S = sherpa_onnx
tts = S.OfflineTts(S.OfflineTtsConfig(model=S.OfflineTtsModelConfig(supertonic=S.OfflineTtsSupertonicModelConfig(
    duration_predictor=M+"/duration_predictor.onnx", text_encoder=M+"/text_encoder.onnx", vector_estimator=M+"/vector_estimator.onnx",
    vocoder=M+"/vocoder.onnx", tts_json=M+"/tts.json", unicode_indexer=M+"/unicode_indexer.bin", voice_style=M+"/voice.bin"), num_threads=int(os.environ.get("T", 4)), provider="cpu")))
asr = WhisperModel(W, device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("T", 4)))
norm = lambda s: re.sub(r"[^a-zçğıöşü0-9 ]", "", s.replace("İ","i").replace("I","ı").lower().replace("â","a")).split()
def wer(a, b):
    d = np.arange(len(b)+1)
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j]+1, d[j-1]+1, p+(x != y))
    return d[-1]/max(1, len(a))
def trim(x, sr, th=.012):
    e = np.sqrt(np.convolve(x**2, np.ones(441)/441, "same")); k = np.where(e > th)[0]
    a, b = max(0, k[0]-int(.03*sr)), min(len(x), k[-1]+int(.12*sr)); x = x[a:b].copy()
    f = int(.008*sr); x[:f] *= np.linspace(0, 1, f); f = int(.06*sr); x[-f:] *= np.linspace(1, 0, f); return x
rep = {}
for id, txt, *alt in json.load(open(here+"/metin.json")):
    say = alt[0] if alt else txt; short = .86 if len(txt) < 24 else 1.
    if only and id not in only: continue
    best = None
    for k in range(4):
        g = S.GenerationConfig(); g.sid = int(SID); g.num_steps = [16, 20, 24, 12][k]; g.speed = [.95, .92, .98, .9][k]*short; g.extra = {"lang": "tr"}
        a = tts.generate(say, g); sr = a.sample_rate; x = trim(np.array(a.samples, dtype=np.float64), sr)
        y = np.interp(np.arange(0, len(x), sr/16000), np.arange(len(x)), x).astype(np.float32)
        seg, _ = asr.transcribe(np.concatenate([np.zeros(4800, np.float32), y, np.zeros(8000, np.float32)]), language="tr", beam_size=3, word_timestamps=True, condition_on_previous_text=False)
        seg = list(seg); hyp = " ".join(s.text for s in seg).strip(); lp = np.mean([s.avg_logprob for s in seg]) if seg else -9
        e = wer(norm(say), norm(hyp)); sc = -e*3+lp
        if best is None or sc > best[0]: best = (sc, e, lp, hyp, x, sr, [[w.word.strip(), round(w.start-.3, 2), round(w.end-.3, 2)] for s in seg for w in s.words])
        if e == 0 and lp > -.25: break
    sc, e, lp, hyp, x, sr, words = best
    sf.write(f"{OUT}/{id}.wav", x, sr, subtype="FLOAT"); rep[id] = dict(text=txt, dur=round(len(x)/sr, 3), wer=round(float(e), 2), lp=round(float(lp), 2), hyp=hyp, words=words)
    print(f"{id:4} {len(x)/sr:5.2f}s wer {e:.2f} lp {lp:.2f} | {hyp}", flush=True)
p = OUT+"/rapor.json"; old = json.load(open(p)) if os.path.exists(p) else {}; old.update(rep); json.dump(old, open(p, "w"), ensure_ascii=False, indent=1)
