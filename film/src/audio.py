"""Sound. Synthesised beds and hits, laid out on the same clock as the picture. Voice (and any extra
recorded elements in audio/fx) are mixed in when present. usage: audio.py out.wav"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
import film as F
from script import *
SR = 48000; T = F.T; A, B = F.A, F.B; DUR = T['end'][1]; N = int(DUR*SR)+SR; rng = np.random.default_rng(0)
tt = np.arange(N, dtype=np.float64)/SR
def bus(): return np.zeros((N, 2), np.float32)
def filt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, 'hp', fs=SR, output='sos'), x, axis=0)
    if hi: x = sosfilt(butter(o, hi, 'lp', fs=SR, output='sos'), x, axis=0)
    return x
def noise(d, ch=2): return rng.standard_normal((int(d*SR), ch)).astype(np.float32)
def env(pts):
    """automation: [(time, value), ...]"""
    x, y = zip(*sorted(pts)); return np.interp(tt, x, y).astype(np.float32)[:, None]
def put(b, x, t, g=1., pan=0.):
    x = np.asarray(x, np.float32); x = np.stack([x, x], 1) if x.ndim == 1 else x
    i = int(t*SR); s0 = max(0, -i); i = max(0, i); n = min(len(x)-s0, N-i)
    if n > 0: b[i:i+n] += x[s0:s0+n]*g*np.float32([math.cos((pan+1)*math.pi/4)*1.414, math.sin((pan+1)*math.pi/4)*1.414])
def ir(d, hi, lo=120, seed=1, pre=.012):
    r = np.random.default_rng(seed); n = int(d*SR); x = r.standard_normal((n, 2))*np.exp(-6.9*np.arange(n)/n)[:, None]; x = filt(x, lo, hi); x = np.concatenate([np.zeros((int(pre*SR), 2)), x]); return (x/np.sqrt((x**2).sum(0))).astype(np.float32)
def rev(x, h, wet): return x+wet*np.stack([fftconvolve(x[:, c], h[:, c])[:len(x)] for c in (0, 1)], 1).astype(np.float32)
def ad(d, a=.002, k=6.): t = np.arange(int(d*SR))/SR; return np.minimum(1, t/a)*np.exp(-k*t/d*1.)
def fade(x, a, b):
    n = len(x); e = np.ones(n); na, nb = int(a*SR), int(b*SR); e[:na] = np.linspace(0, 1, na); e[n-nb:] *= np.linspace(1, 0, nb); return x*(e[:, None] if x.ndim > 1 else e)

amb, hits, vo = bus(), bus(), bus()
hall, room_ir, vast = ir(3.8, 2600, 90, 1), ir(.42, 5200, 200, 2, .004), ir(8.5, 1900, 60, 3, .03)
cut = F.CUT_B1; dark = B('b12')+.5; c10e = B('c10'); b6 = F.beats()

# --- the room breathing
rt = filt(noise(DUR+1)[:N], 28, 210)*.9; rt2 = filt(noise(DUR+1)[:N], 300, 1800)*.05
amb += (rt+rt2)*.055*env([(0, 0), (2, .8), (F.LAMP, 1), (cut-3.6, 1), (cut-3, .45), (cut, 1), (dark, .8), (dark+3, 0), (A('f1')-1, 0), (A('f1'), .9), (b6['wipe']+.3, .9), (b6['wipe']+1.6, 0), (T['end'][0]+10.8, 0), (T['end'][0]+10.9, 1), (T['end'][0]+14.55, 1), (T['end'][0]+14.6, .7), (T['end'][0]+15.3, 0)])
hum = sum(np.sin(2*np.pi*50*k*tt+k)*g for k, g in ((1, .5), (2, 1.), (3, .22), (4, .35), (6, .12))).astype(np.float32)[:, None]
amb += hum*.0060*env([(0, 0), (F.LAMP-.01, 0), (F.LAMP+.02, 1), (dark-.5, 1), (dark-.45, 3), (dark, 2.2), (dark+.02, 0), (A('f1')-.9, 0), (A('f1')-.8, 1), (b6['lamp']+.2, 1), (b6['lamp']+.26, 0), (T['end'][0]+10.99, 0), (T['end'][0]+11.03, 1), (T['end'][0]+14.59, 1), (T['end'][0]+14.6, 0)])
# --- the clock. it fades with the clock on the wall
def tick(f, s):
    r = np.random.default_rng(s); n = int(.09*SR); t = np.arange(n)/SR; x = sum(np.sin(2*np.pi*f*k*t+k)*np.exp(-t*(70+50*k))/k for k in (1, 1.53, 2.41, 3.77)); x += r.standard_normal(n)*np.exp(-t*900)*.8; return x
ck = bus(); tk, tc = tick(1850, 1), tick(1480, 2)
def ticking(t0, t1, vol):
    k = 0; t = math.ceil(t0)
    while t < t1: put(ck, tk if k % 2 == 0 else tc, t, .040*vol(t), .42); k += 1; t += 1.
ticking(.6, F.CLOCK_GONE[1], lambda t: min(1, t/4)*(1-F.sm(F.CLOCK_GONE[0], F.CLOCK_GONE[1], t)))
ticking(T['end'][0]+10.9, T['end'][0]+14.6, lambda t: 1.)
hits += rev(ck, room_ir, .55)
def click(t, g=1.):
    n = int(.06*SR); x = rng.standard_normal(n)*np.exp(-np.arange(n)/SR*420); x = filt(x, 700, 6500); y = np.zeros(n); y[int(.012*SR):] = x[:n-int(.012*SR)]*.6; b = bus()[:SR]; b[:n] = (x+y)[:, None]; put(hits, rev(b, room_ir, .8), t, .16*g, -.5)
click(F.LAMP-.005); click(T['end'][0]+11.0); click(T['end'][0]+14.6); click(b6['lamp']+.25)

# --- drones: slow beating partials
def drone(freqs, seed, lfo=.07, bright=600):
    r = np.random.default_rng(seed); out = np.zeros((N, 2), np.float32)
    for f, g in freqs:
        for c in (0, 1):
            for d in (-.0035, .0021): p = r.random()*6.28; out[:, c] += (g*np.sin(2*np.pi*f*(1+d*(1+.4*c))*tt+p+.7*np.sin(2*np.pi*lfo*(1+c*.2)*tt+p))*(.7+.3*np.sin(2*np.pi*lfo*.61*tt+p*2))).astype(np.float32)
    return np.tanh(out*.8)
d1 = drone([(41.2, 1.), (61.8, .5), (82.5, .28), (87.3, .16)], 1)
amb += d1*.085*env([(0, 0), (A('a3'), 0), (A('a5'), .35), (A('a7'), .75), (B('a8')+.4, 1.0), (cut-1.2, .15), (cut, .0), (cut+.1, .5), (A('b9'), .8), (A('b10')-.2, .5), (B('b10'), .7), (A('b11'), 1.5), (dark, 1.9), (dark+3.4, .3), (A('c1'), .25), (A('c6'), .4), (F.GONE-.02, .55), (F.GONE, 0), (c10e, 0), (A('d1'), 0), (A('d3'), .3), (B('d4')+1, .9), (A('e1'), .7), (A('e3'), 1.0), (A('e4')-.6, 1.3), (A('e4')-.1, .3), (B('e4')+1.5, .8), (B('e4')+1.52, 0), (DUR, 0)])
air = filt(noise(DUR+1)[:N], 380, 1500, 2); sw = (.6+.4*np.sin(2*np.pi*.083*tt)*np.sin(2*np.pi*.031*tt+1)).astype(np.float32)[:, None]
amb += air*sw*.018*env([(0, 0), (A('c1')-.6, 0), (A('c1')+2.5, 1), (F.GONE-.01, 1), (F.GONE, .30), (A('c9'), .55), (c10e, .4), (c10e+2.2, .35), (c10e+6.6, 1.6), (c10e+6.7, 0), (DUR, 0)])
hi = drone([(1318.5, .30), (1327., .28), (1975.5, .10)], 5, .11)
amb += rev(hi, hall, .8)*.0085*env([(0, 0), (A('c2'), 0), (A('c4'), .8), (F.GONE-.01, 1), (F.GONE, 0), (c10e+2.2, 0), (c10e+6.5, 2.6), (c10e+6.7, 0), (DUR, 0)])

# --- hits
def thud(f0=95, f1=34, d=1.3, g=1.): t = np.arange(int(d*SR))/SR; ph = 2*np.pi*(f1*t+(f0-f1)*(1-np.exp(-t*16))/16); x = np.sin(ph)*np.exp(-t*4.2/d); x += filt(rng.standard_normal(len(t)), 60, 900)*np.exp(-t*48)*.5; return x*g
hb = bus()
put(hb, thud(120, 38, 1.8), cut, .42)
for i, p in enumerate(F.POP): put(hb, thud(110-6*i, 36, 1.2), p-.01, .26+.03*i, (-.45, .6, -.15, 0, .05, .5, -.4)[i])
put(hb, thud(90, 27, 3.4), A('b11')-.35, .55)
put(hb, thud(140, 30, 2.6), dark, .5)
put(hb, thud(70, 24, 4.), B('e4')+1.5, .5)
put(hb, thud(70, 26, 4.), F.E0+.02, .5)
hits += rev(hb, hall, .5)
# riser into the doorway
def riser(d, f0, f1, seed): 
    r = np.random.default_rng(seed); n = int(d*SR); t = np.arange(n)/SR; u = t/d; out = np.zeros((n, 2)); 
    for k in range(9): f = f0*(1+k*.0595*.5)*(f1/f0)**(u**1.7); ph = 2*np.pi*np.cumsum(f)/SR; out[:, k % 2] += np.sin(ph+r.random()*6.28)
    out += filt(r.standard_normal((n, 2)), 400, 3000)*(u[:, None]**3)*1.2; return out*(u[:, None]**2.4)*.16
a, b = A('b10')+1.0, A('b11')-.36; put(hits, rev(np.concatenate([riser(b-a, 110, 330, 2), np.zeros((SR, 2))]).astype(np.float32), hall, .3), a, .55)
a, b = c10e+2.2, c10e+6.68; r_ = riser(b-a, 70, 280, 4); put(hits, r_, a, .95)
# breath, close, behind the right ear
def breath(d, inh, seed): r = np.random.default_rng(seed); n = int(d*SR); u = np.arange(n)/n; x = r.standard_normal(n); x = filt(x, 500 if inh else 300, 2600 if inh else 1500)+.5*filt(x, 1100, 1400 if not inh else 1900); return x*np.sin(np.pi*u**(.8 if inh else .5))**1.6
put(hits, breath(1.5, True, 1), c10e+3.0, .055, .85); put(hits, breath(1.7, False, 2), c10e+4.7, .075, .92)
# lights failing: buzz
n = int(.5*SR); t = np.arange(n)/SR; bz = np.sign(np.sin(2*np.pi*100*t))*.3+rng.standard_normal(n)*.2; put(hits, filt(bz, 200, 4000)*(np.sin(t*90)*np.sin(t*37) < .1), B('b12'), .035)

# --- particles
pa, pb_, pc, arr, sb, sc, br = F.dots(); pb = bus()
def pip(f, d=.05): t = np.arange(int(d*SR))/SR; return np.sin(2*np.pi*f*t)*np.exp(-t*110)+rng.standard_normal(len(t))*np.exp(-t*1500)*.5
bank = [pip(f) for f in rng.uniform(900, 4200, 64)]
def grains(times, xs, gmax, cap):
    o = np.argsort(times); times, xs = times[o], xs[o]; dens = np.gradient(np.arange(len(times)), np.maximum(times, 0)+np.arange(len(times))*1e-9); keep = rng.random(len(times)) < np.minimum(1, cap/np.maximum(dens, 1e-3))
    for t, x, d in zip(times[keep], xs[keep], dens[keep]): put(pb, bank[rng.integers(64)], t, gmax*(1 if d < 6 else max(.10, (6/d)**.42)), float(np.clip(x*2-1, -1, 1))*.8)
grains(arr, pa[:, 0], .16, 420); grains(sb, pb_[:, 0], .10, 300); grains(sc, pc[:, 0], .09, 300)
hits += rev(pb, hall, .35)

# --- passing out of one room into the next
us = np.array([F.nest_u(t) for t in np.arange(A('e1'), B('e4'), .02)])
for k in range(1, F.NL+1):
    i = np.argmax(us >= k-.02); t = A('e1')+i*.02
    if k < F.NL: 
        d = 2.6; n = int(d*SR); u = np.arange(n)/n; w = filt(noise(d), 90, 700)*(np.sin(np.pi*u)**3)[:, None]; put(hits, w, t-d*.55, .16); put(hits, rev(np.pad(np.stack([thud(80, 30, 1.6)]*2, 1), ((0, SR), (0, 0))).astype(np.float32), hall, .5), t, .16)

# --- the confession: everything goes, then a very large space
sweep = noise(1.7); u = np.linspace(0, 1, len(sweep))[:, None]; put(hits, filt(sweep, 2500, 9000)*np.sin(np.pi*u)**2, b6['wipe']+.25, .030)
pad = drone([(55., .8), (82.4, .5), (110., .35), (164.8, .22), (220., .10), (277.2, .06)], 9, .05); pv = rev(filt(pad, 40, 900), vast, 1.6)
o0, o1 = F.OFF0, F.OFF1
amb += pv*.050*env([(0, 0), (b6['go']-.5, 0), (b6['go']+5, .35), (A('f4'), .55), (B('f4'), .9), (A('f6'), 1.5), (o0, 1.7), (o1-.1, .25), (o1+.2, 0), (DUR, 0)])
rn = np.random.default_rng(6).random(600); lb = bus()
for i, r in enumerate(np.sort(rn)): 
    tq = o0+F.sm(0, 1, 0)+(o1-o0)*(.5-math.sin(math.asin(1-2*r)/3)); put(lb, bank[i % 64], tq, .045*(.4+rng.random()), rng.uniform(-.9, .9))
hits += rev(lb, vast, .5)
amb += d1*.0+pv*.03*env([(0, 0), (F.E0, 0), (F.E0+.1, .9), (F.E0+4, .5), (F.E0+9.5, 0), (DUR, 0)])

# --- voice
from glob import glob
sc_env = np.ones(N, np.float32)
for i, _, _ in LINES:
    p = f'{WORK}/audio/vo/{i}.wav'
    if os.path.exists(p):
        x, sr = sf.read(p, dtype='float32'); x = x if x.ndim == 1 else x.mean(1)
        if sr != SR: x = resample_poly(x, SR, sr)
        put(vo, x, T[i][0]); a, b = int(max(0, (T[i][0]-.25)*SR)), int((T[i][1]+.35)*SR); sc_env[a:b] = .62
k = int(.18*SR); sc_env = np.convolve(sc_env, np.ones(k)/k, 'same').astype(np.float32)[:, None]
if vo.any():
    vo = filt(vo, 70); low = filt(vo, None, 180); vo = (vo+low*.35).astype(np.float32)       # close to the microphone
    r = np.sqrt((vo[np.abs(vo).max(1) > .01]**2).mean()); vo *= .105/r
    vo = np.tanh(vo*1.6)/1.6; drywet = rev(vo, ir(.9, 3500, 250, 7), .055); vb = rev(vo, vast, .16)-vo
    late = env([(0, 0), (b6['go'], 0), (B('f4'), .5), (B('f6'), 1.2), (B('f6')+4, 1.2), (A('g1'), 0), (DUR, 0)]); vo = drywet+vb*late
# extra recorded elements: audio/fx/<name>.wav placed by cues.json
cues = f'{WORK}/audio/fx/cues.json'
if os.path.exists(cues):
    for c in json.load(open(cues)):
        x, sr = sf.read(f"{WORK}/audio/fx/{c['file']}", dtype='float32'); x = resample_poly(x, SR, sr, axis=0) if sr != SR else x; x = x if x.ndim > 1 else np.stack([x, x], 1)
        x = x[int(c.get('skip', 0)*SR):]; 
        if 'dur' in c: x = x[:int(c['dur']*SR)]
        x = x/max(1e-6, np.sqrt((x**2).mean()))*.05; x = fade(x, min(c.get('in', .01), len(x)/SR/2), min(c.get('out', .05), len(x)/SR/2)); put(amb if c.get('bed') else hits, x, eval(c['at'], {'A': A, 'B': B, 'F': F, 'b6': b6}), c.get('gain', 1.), c.get('pan', 0.))
bed = amb*sc_env+hits*(.5+.5*sc_env)
if os.environ.get('STEMS'): sf.write(f'{WORK}/audio/bed.wav', bed, SR, subtype='FLOAT'); sf.write(f'{WORK}/audio/voice.wav', vo, SR, subtype='FLOAT')
mix = (bed+vo)*1.42
mix = mix[:int(DUR*SR)]; pk = np.abs(mix).max(); print('peak', round(float(pk), 3)); lim = .87
g = np.minimum(1, lim/np.maximum(1e-6, np.abs(mix).max(1))); w = int(.004*SR); from scipy.ndimage import minimum_filter1d, uniform_filter1d
g = uniform_filter1d(minimum_filter1d(g, 2*w+1), 2*w+1); mix = mix*g[:, None]
sf.write(sys.argv[1], mix, SR, subtype='PCM_24')
