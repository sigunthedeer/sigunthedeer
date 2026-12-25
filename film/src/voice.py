"""Narration through ElevenLabs, with word timings. The key is injected by the environment; none is stored here."""
import sys, os, json, base64, subprocess, urllib.request, urllib.error, ssl
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from script import *
API = 'https://api.elevenlabs.io/v1'
def post(path, body, timeout=180):
    r = urllib.request.Request(API+path, json.dumps(body).encode(), {'Content-Type': 'application/json', **({'xi-api-key': os.environ['ELEVENLABS_API_KEY']} if os.environ.get('ELEVENLABS_API_KEY') else {})})
    try: return urllib.request.urlopen(r, timeout=timeout).read()
    except urllib.error.HTTPError as e: raise SystemExit(f'{path}: {e.code} {e.read()[:400]}')
def speak(text, voice, model, out, settings, prev=None, nxt=None, seed=7):
    b = dict(text=text, model_id=model, voice_settings=settings, seed=seed)
    if model != 'eleven_v3':
        if prev: b['previous_text'] = prev
        if nxt: b['next_text'] = nxt
    d = json.loads(post(f'/text-to-speech/{voice}/with-timestamps?output_format=mp3_44100_128', b))
    open(out+'.mp3', 'wb').write(base64.b64decode(d['audio_base64'])); json.dump(d['alignment'], open(out+'.raw.json', 'w'))
def finish(out):
    """decode, trim silence at the ends, turn character timings into word timings"""
    import soundfile as sf, numpy as np
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out+'.mp3', '-ar', '48000', '-ac', '1', out+'.full.wav'], check=True)
    x, sr = sf.read(out+'.full.wav'); w = int(.01*sr); e = np.sqrt(np.convolve(x**2, np.ones(w)/w, 'same')); on = np.where(e > max(.004, e.max()*.015))[0]
    a, b = max(0, on[0]-int(.03*sr)), min(len(x), on[-1]+int(.12*sr)); y = x[a:b].copy(); n = int(.012*sr); y[:n] *= np.linspace(0, 1, n); m = int(.06*sr); y[-m:] *= np.linspace(1, 0, m)
    sf.write(out+'.wav', y, sr, subtype='PCM_16'); al = json.load(open(out+'.raw.json')); W_, cur, t0, t1 = [], '', 0, 0; tag = False
    for c, s, f in zip(al['characters'], al['character_start_times_seconds'], al['character_end_times_seconds']):
        if c == '[': tag = True
        if tag: tag = c != ']'; continue
        if c.isspace():
            if cur: W_.append((cur, t0, t1)); cur = ''
        else:
            if not cur: t0 = s
            cur += c; t1 = f
    if cur: W_.append((cur, t0, t1))
    off = a/sr; json.dump([(w, max(0, s-off), max(0, f-off)) for w, s, f in W_], open(out+'.json', 'w')); os.remove(out+'.full.wav')

VOICE, MODEL = 'JBFqnCBsd6RMkjVDRZzb', 'eleven_v3'      # George
TAGS = {'a1': '[calm, quiet]', 'b1': '[calm]', 'b11': '[quietly]', 'c1': '[calm]', 'c7': '[quietly]', 'c10': '[softly]', 'd1': '[calm]', 'e1': '[calm]', 'e4': '[softly]', 'f1': '[quietly]', 'f6': '[softly]', 'g1': '[quietly]'}
TAKES = [['a1','a2','a3','a4'], ['a5','a6','a7','a8'], ['b1','b2','b3','b4','b5','b6','b7','b8','b9'], ['b10','b11','b12'], ['c1','c2','c3','c4','c5'], ['c6','c7','c8','c9','c10'], ['d1','d2','d3','d4'], ['e1','e2','e3','e4'], ['f1','f2','f3'], ['f4','f5','f6'], ['g1','g2']]
def take(k, seed=7):
    ids = TAKES[k]; tx = dict((l[0], l[1]) for l in LINES); d = f'{WORK}/audio/takes'; os.makedirs(d, exist_ok=True); o = f'{d}/{k}'
    speak('\n\n'.join((TAGS[i]+' ' if i in TAGS else '')+tx[i] for i in ids), VOICE, MODEL, o, dict(stability=.5, similarity_boost=.8), seed=seed)
def split(k):
    """cut one take into its lines, in the silences between them"""
    import soundfile as sf, numpy as np
    ids = TAKES[k]; tx = dict((l[0], l[1]) for l in LINES); o = f'{WORK}/audio/takes/{k}'; finish(o); x, sr = sf.read(o+'.wav'); W_ = json.load(open(o+'.json')); n = 0; os.makedirs(f'{WORK}/audio/vo', exist_ok=True); rep = []
    got = [w[0] for w in W_]; want = ' '.join(tx[i] for i in ids).split(); assert got == want, (k, got, want)
    e = np.sqrt(np.convolve(x**2, np.ones(480)/480, 'same')); th = max(.004, e.max()*.02)
    for j, i in enumerate(ids):
        m = len(tx[i].split()); ws = W_[n:n+m]; lo = (W_[n-1][2] if n else 0); hi = (W_[n+m][1] if n+m < len(W_) else len(x)/sr); n += m
        # search outward from the words for the true edges of the sound
        a = max(0, int(((lo+ws[0][1])/2 if j else 0)*sr)); b = min(len(x), int(((hi+ws[-1][2])/2 if n < len(W_) else hi)*sr))
        on = np.where(e[a:b] > th)[0]; a2, b2 = max(a, a+on[0]-int(.03*sr)), min(b, a+on[-1]+int(.14*sr)); y = x[a2:b2].copy(); f = int(.01*sr); g = int(.07*sr); y[:f] *= np.linspace(0, 1, f); y[-g:] *= np.linspace(1, 0, g)
        sf.write(f'{WORK}/audio/vo/{i}.wav', y, sr, subtype='PCM_16'); off = a2/sr; json.dump([(w, max(0, s-off), min(len(y)/sr, q-off)) for w, s, q in ws], open(f'{WORK}/audio/vo/{i}.json', 'w')); rep.append(f'{i}:{len(y)/sr:.1f}')
    return k, ' '.join(rep)
if __name__ == '__main__':
    import concurrent.futures as cf
    ks = [int(a) for a in sys.argv[1:]] or range(len(TAKES))
    with cf.ThreadPoolExecutor(2) as p: list(p.map(take, ks))
    for k in ks: print(*split(k))
