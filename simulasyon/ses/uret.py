"""Filmin bütün sesi: deniz, rüzgâr, müzik, efekt. Örnek ya da kayıt yok, hepsi hesap.
uret.py SES_KLASORU KANAL_KLASORU   (sonra: miks.py KANAL_KLASORU CIKTI.wav)"""
import sys, os, json, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, resample_poly
from scipy.ndimage import uniform_filter1d
H = os.path.dirname(os.path.abspath(__file__)); O = json.load(open(H+"/olaylar.json")); C = O["CUE"]; SP = O["SPAN"]; SR = 48000; TOT = O["TOTAL"]; N = int(round(TOT*SR)); R = np.random.default_rng(7)
st = lambda i: C[i]["start"]; en = lambda i: C[i]["end"]; S0 = lambda i: SP[i]["start"]; S1 = lambda i: SP[i]["end"]
T = np.arange(N)/SR
bus = {k: np.zeros((N, 2), np.float32) for k in ["amb", "muz", "efk", "ses", "hol", "oda"]}
def filt(x, lo=None, hi=None, o=2, zero=False):
    f = sosfiltfilt if zero else sosfilt
    if lo and hi: s = butter(o, [lo, min(hi, 23000)], "band", fs=SR, output="sos")
    elif lo: s = butter(o, lo, "high", fs=SR, output="sos")
    else: s = butter(o, hi, "low", fs=SR, output="sos")
    return f(s, x, axis=0)
def put(b, t, x, g=1., pan=0., hol=0., oda=0.):
    i = int(round(t*SR)); x = np.asarray(x, np.float32)
    if x.ndim == 1: a = (pan+1)*np.pi/4; x = np.stack([x*np.cos(a), x*np.sin(a)], 1)*1.4142
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), N-i)
    if n <= 0: return
    bus[b][i:i+n] += x[:n]*g
    if hol: bus["hol"][i:i+n] += x[:n]*g*hol
    if oda: bus["oda"][i:i+n] += x[:n]*g*oda
tt = lambda d: np.arange(int(d*SR))/SR
noise = lambda d: R.standard_normal(int(d*SR))
def seg(points, t=T):  # (zaman, değer) kırık çizgi, yumuşatılmış
    p = np.array(points); return np.interp(t, p[:, 0], p[:, 1])
def fade(x, a=.005, b=.02):
    n, m = int(a*SR), int(b*SR); x = x.copy()
    if n: x[:n] *= np.linspace(0, 1, n)[(...,)+(None,)*(x.ndim-1)]
    if m: x[-m:] *= np.linspace(1, 0, m)[(...,)+(None,)*(x.ndim-1)]
    return x
NOTA = dict(C=0, D=2, E=4, F=5, G=7, A=9, B=11)
def hz(n): p = NOTA[n[0]]; r = n[1:]; p += r.count("#")-r.count("b"); o = int(r.strip("#b")); return 440*2**((p+12*(o+1)-69)/12)
def piyano(f, d=6., v=.7):  # keçe piyano: uyumsuz kısmiler, frekansa bağlı sönüm
    t = tt(d); y = np.zeros(len(t)); B = 3e-4*(f/220)**1.2
    for n in range(1, 15):
        fn = n*f*np.sqrt(1+B*n*n)
        if fn > 9000: break
        a = np.sin(np.pi*n*.13)/n**(1.55-.4*v); tau = 3.4*(220/f)**.45/(1+.33*(n-1)+(n*f/2600))
        for de, w in ((-.35, .5), (.3, .5)): y += a*w*np.exp(-t/tau)*np.sin(2*np.pi*(fn*(1+de*4e-4))*t+n*.7)
    y += filt(noise(d), 200, 900)*np.exp(-t/.018)*.18
    return fade(y*(1-np.exp(-t/.004)), .001, .3)*v
def ped(notes, d, bright=.5, at=1.6, re=2.2):  # sıcak yaylı/analog ped
    t = tt(d); out = np.zeros((len(t), 2)); lfo = .5+.5*np.sin(2*np.pi*.11*t+R.random()*6)
    for nn in notes:
        f = hz(nn)
        for k in range(5):
            de = 1+(k-2)*.0021+R.normal()*3e-4; pan = (k-2)*.42; y = np.zeros(len(t)); vib = .0012*np.sin(2*np.pi*(4.2+k*.23)*t+k)
            ph = 2*np.pi*f*de*(t+np.cumsum(vib)/SR)+R.random()*6
            for h in range(1, 11):
                if f*h > 7000: break
                c = 260+2600*bright; y += np.sin(ph*h+h*h*.3)/h/(1+(f*h/c)**2.2)*(1+.35*(h > 2)*(lfo-.5))
            a = (pan+1)*np.pi/4; out[:, 0] += y*np.cos(a); out[:, 1] += y*np.sin(a)
    e = np.minimum(1, t/at)**1.5*np.minimum(1, (d-t)/re)**1.3; return out*e[:, None]*.075
def bum(f0=92, f1=34, d=3.2, g=1.):  # sinema darbesi
    t = tt(d); ph = 2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-t*9))/SR; y = np.tanh(1.8*np.sin(ph))*np.exp(-t*1.5)*(1-np.exp(-t*400)); y += filt(noise(d), None, 300)*np.exp(-t*7)*1.4; y += filt(noise(d), 1200, 5000)*np.exp(-t*60)*.35; return fade(y*g, .0005, .3)
def supurme(d, f0, f1, q=.35, curve=1., stereo=True):  # frekansı kayan gürültü bandı (STFT)
    n = int(d*SR); W = 2048; hop = 512; out = np.zeros((n+W, 2)); win = np.hanning(W); fr = np.fft.rfftfreq(W, 1/SR)+1
    x = R.standard_normal((n+W, 2))
    for i in range(0, n, hop):
        k = (i/n)**curve; c = f0*(f1/f0)**k; m = np.exp(-.5*(np.log(fr/c)/q)**2); X = np.fft.rfft(x[i:i+W]*win[:, None], axis=0); out[i:i+W] += np.fft.irfft(X*m[:, None], axis=0)*win[:, None]
    out = out[:n]; return out/(np.sqrt((out**2).mean())+1e-9)*.2
def tik(f=2600, d=.05, g=1.): t = tt(d); return fade((np.sin(2*np.pi*f*t)*np.exp(-t*190)+.5*np.sin(2*np.pi*f*1.83*t)*np.exp(-t*320)+filt(noise(d), 3000)*np.exp(-t*700)*.5)*g, .0003, .01)
def tak(f=130, d=.28, g=1., sert=.5): t = tt(d); ph = 2*np.pi*np.cumsum(f*(1+.9*np.exp(-t*55)))/SR; return fade((np.sin(ph)*np.exp(-t*24)+filt(noise(d), 700, 3800)*np.exp(-t*130)*sert+filt(noise(d), None, 500)*np.exp(-t*50)*.6)*g, .0004, .03)
def ariza(d=.16):  # dijital bozulma
    n = int(d*SR); y = np.zeros(n); i = 0
    while i < n: L = int(R.integers(180, 1500)); f = R.choice([60, 110, 440, 1760, 3300]); t = np.arange(min(L, n-i))/SR; y[i:i+L] = (np.sign(np.sin(2*np.pi*f*t))*.4 if R.random() < .6 else R.standard_normal(len(t))*.35)*R.choice([0, .5, 1], p=[.2, .3, .5]); i += L
    return fade(filt(y, 90, 9000), .0005, .004)
def ez(x, bits, rate):  # bit ezici
    k = max(1, int(SR/rate)); i = (np.arange(len(x))//k)*k; q = 2**(bits-1); return np.round(x[i]*q)/q

# ---------- olay zamanları (sahnelerle aynı formüller)
baslik = en("a5")+.25; piks0 = st("b2")+.5; pikhit = en("b2")-.28; pl0 = st("b3")+.9; pl1 = st("b4")+.05; sonme = st("c3")+1.12; varis = en("c4")+.75; ac = en("d2")-.15; don0 = st("d4")+.2; olc = st("d7")+.55; dag0 = st("e2")-.15; dus = st("e4")-.55
tDeniz = st("g2")+.34; tAy = st("g3")+.26; tRuz = st("g4")+.44; tYuz = st("g7")-.1; OD = O["oda"]; KU = O["kup"]

# ---------- deniz ve rüzgâr
def dalgalar():
    out = np.zeros((N, 2)); low = filt(R.standard_normal((N, 2)), 35, 170)*1.5; wash = filt(R.standard_normal((N, 2)), 220, 1500); his = filt(R.standard_normal((N, 2)), 1800, 7500); e = np.zeros((N, 2)); h = np.zeros((N, 2)); t = -6.
    while t < TOT:
        p = R.uniform(-.7, .7); a = R.uniform(.55, 1.); up = R.uniform(1.6, 2.8); dn = R.uniform(2.2, 3.6); u = T-t; w = np.where(u < up, np.clip(u/up, 0, 1)**2.4, np.exp(-np.maximum(u-up, 0)/dn*1.7)); w2 = np.where(u < up+.5, np.clip((u-.5)/up, 0, 1)**3, np.exp(-np.maximum(u-up-.5, 0)/dn*1.1))
        for c, s in ((0, -1), (1, 1)): k = 1+s*p*.55; e[:, c] += w*a*k; h[:, c] += w2*a*k
        t += R.uniform(3.4, 5.6)
    return low*(.35+.35*np.minimum(e, 1.6))+wash*(.10+.62*np.minimum(e, 1.8))+his*(.05+.42*np.minimum(h, 1.8))
deniz = dalgalar(); deniz /= np.sqrt((deniz**2).mean())
def ruzgar():
    x = filt(R.standard_normal((N, 2)), 160, 900); y = filt(R.standard_normal((N, 2)), 500, 1700, 2); g = uniform_filter1d(np.interp(T, np.arange(0, TOT+2, .9), R.random(len(np.arange(0, TOT+2, .9)))), int(.6*SR)); return x*(.25+1.1*g[:, None]**2)+y*(g[:, None]**4)*1.2
ruz = ruzgar(); ruz /= np.sqrt((ruz**2).mean())
eps = .012
D = seg([(0, 0), (2.4, .9), (S1("sahil"), .8), (S1("baslik")-.6, .85), (S1("baslik"), .5), (piks0, .5), (pikhit-.05, .75), (pikhit, 0), (S0("koni")-.05, 0), (S0("koni")+.4, .75), (ac, .75), (ac+eps, 0), (S0("soyma"), 0), (S0("soyma")+.5, .95), (tDeniz, .95), (tDeniz+eps, 0), (en("h6")+3.2, 0), (S0("son")+5.8, 0), (S0("son")+7.2, .5), (TOT-.9, .5), (TOT-.05, 0)])
Wd = seg([(0, 0), (3, .5), (S1("baslik"), .5), (piks0, .25), (pikhit, 0), (S0("koni"), 0), (S0("koni")+.4, .5), (ac, .5), (ac+eps, .0), (S0("dag"), 0), (S0("dag")+.3, .55), (S1("dag")-.02, .6), (S1("dag"), 0), (S0("soyma"), 0), (S0("soyma")+.5, .6), (tDeniz, .75), (tRuz, .9), (tRuz+eps, 0), (TOT, 0)])
x = deniz*D[:, None]; i0, i1 = int(piks0*SR), int(pikhit*SR); k = np.linspace(0, 1, i1-i0)[:, None]; rough = np.zeros_like(x[i0:i1]); M = 14
for j in range(M): a, b = [(i1-i0)*q//M for q in (j, j+1)]; rough[a:b] = np.stack([ez(np.clip(x[i0+a:i0+b, c]*.3, -1, 1), 9-j*.45, 24000*(.72**j)+350) for c in (0, 1)], 1)/.3
x[i0:i1] = x[i0:i1]*(1-k**.6)+rough*k**.6
bus["amb"] += (x*.050+ruz*Wd[:, None]*.028).astype(np.float32)

# ---------- müzik
def P(t, n, v=.5, pan=0., d=7.): put("muz", t, piyano(hz(n), d, v), .20, pan, .55)
def PED(t, notes, d, g=1., br=.4, at=1.6, re=2.2): put("muz", t, ped(notes, d, br, at, re), g, 0, .35)
def bas(t, n, d, g=1.):
    u = tt(d); f = hz(n); y = np.sin(2*np.pi*f*u)+.35*np.sin(4*np.pi*f*u)+.12*np.sin(6*np.pi*f*u); put("muz", t, np.tanh(y)*np.minimum(1, u/.5)*np.minimum(1, (d-u)/1.), .10*g)
a = S0("sahil"); PED(1.2, ["D2", "A2", "D3", "F3"], 13.2, .8, .22, 4); bas(1.2, "D1", 13, .8)
for t, n, v in [(1.5, "D4", .4), (2.45, "F4", .45), (4.85, "A4", .4), (10.0, "E4", .42), (13.0, "C5", .4)]: P(t, n, v, R.uniform(-.3, .3))
a = S0("baslik"); PED(a, ["Bb1", "F2", "D3", "A3"], baslik-a+.4, .95, .3, 2, .6); bas(a, "Bb1", baslik-a, .9); put("efk", baslik-2.6, fade(supurme(2.6, 180, 3800, .5, 1.6)*(tt(2.6)/2.6)[:, None]**2.6, .01, .02), .75, hol=.3)
put("efk", baslik, bum(110, 31, 4.6), .42, hol=.5); PED(baslik, ["D2", "A2", "D3", "A3", "E4"], S1("baslik")-baslik+.2, 1.25, .62, .05, .7); bas(baslik, "D1", 4, 1.3)
for i, n in enumerate(["D5", "A4", "F4", "E4"]): P(baslik+.12+i*.68, n, .75, -.3+i*.2)
a = S0("piksel"); PED(a, ["D2", "D3", "Eb3"], pikhit-a+.1, .7, .3, 1.5, .1)
t = st("b1")+.0; k = 0
while t < pikhit-.1: put("muz", t, tak(48, .3, 1, .12), .18+.12*(k/24)); t += .5*(1-.55*max(0, (t-piks0)/(pikhit-piks0))); k += 1
put("efk", piks0, supurme(pikhit-piks0, 240, 5200, .3, 1.5)*(tt(pikhit-piks0)[:, None]/(pikhit-piks0))**2, .85, hol=.2); put("efk", pikhit, bum(140, 40, 2.4), .5, hol=.35); put("efk", pikhit, tak(200, .3, 1, 1), .4)
for i in range(46): put("efk", pikhit+.03+R.exponential(.35), tik(R.choice([1200, 1800, 2400, 3600]), .04), .035*R.random()+.01, R.uniform(-.9, .9), .5)
a = S0("planck"); PED(a, ["D2", "A2"], pl1-a, .7, .25, 1.5, .05); L = pl1-pl0; u = tt(L)
sh = np.zeros((len(u), 2))  # sonsuza düşen Shepard tonu
for c in range(2):
    for j in range(9): o = (j-u*.42) % 9; f = 26*2**o; sh[:, c] += np.sin(2*np.pi*np.cumsum(f)/SR+j+c*.6)*np.exp(-.5*((o-4)/1.7)**2)
put("muz", pl0, fade(sh*np.linspace(.12, 1, len(u))[:, None]**1.5, .5, .015), .070, hol=.4); put("efk", pl0, fade(supurme(L, 300, 9000, .4, 1.4)*(u/L)[:, None]**2.2, .2, .01), .8, hol=.15)
K = [.21, .39, .56, .71, .83]
for f in K: put("efk", pl0+L*f, tak(72, .5, 1, .1), .32, hol=.6); P(pl0+L*f, ["D5", "C5", "A4", "F4", "E4"][K.index(f)], .45, R.uniform(-.4, .4))
put("efk", pl1, bum(70, 27, 4), .40, hol=.5); PED(pl1+.1, ["D3", "A3", "E4", "B4"], S1("planck")-pl1+.6, .42, .8, .5, 1)
for i in range(60): put("efk", pl1+.1+i*.095, tik([2349, 2794, 3520, 4699][i % 4], .05), .012*(1-i/80), np.sin(i*2.4)*.9, .7)
a = S0("gunes"); PED(a, ["F2", "C3", "A3", "G4"], sonme-a, 1.0, .5, 1.5, .03); bas(a, "F1", sonme-a, .8); P(a+.3, "A4", .45); P(en("c1")+.1, "C5", .45, .2); P(en("c2")+.2, "G4", .4, -.2)
d = 2.2; u = tt(d); f = 174*np.exp(-u*1.7); put("muz", sonme, np.stack([np.sum([np.sin(2*np.pi*np.cumsum(f*m*(1+c*.004))/SR)/m for m in (1, 2, 3, 4, 5)], 0) for c in (0, 1)], 1)*np.exp(-u*1.5)[:, None], .10, hol=.4); put("efk", sonme, ariza(.12), .12, hol=.4)
t = sonme+.85; g = 0
while t < varis-.05: put("efk", t, tik(1900 if g % 2 else 2300, .04), .050, .15*(-1)**g, .25); t += max(.11, .5-.022*g); g += 1
put("efk", varis-1.6, fade(supurme(1.6, 120, 2400, .5, 1.3)*(tt(1.6)/1.6)[:, None]**2.2, .01, .01), .8); put("efk", varis, bum(95, 28, 3.4), .52, hol=.5); PED(varis, ["D2", "A2", "F3"], S1("gunes")-varis+.2, 1.0, .25, .04, .8)
a = S0("koni"); PED(a, ["D2", "A2", "E3"], ac-a, .55, .3, 1.5, .02); put("efk", ac, fade(supurme(1.3, 3800, 160, .45, .7)*np.exp(-tt(1.3)*2.4)[:, None], .002, .1), 1.1, hol=.6); put("efk", ac, bum(80, 30, 3.5), .38, hol=.6); PED(ac+.05, ["Bb1", "F2", "C3", "E3", "A3"], S1("koni")-ac+.3, .85, .35, .8, 1.2)
for t, n in [(ac+.5, "E5"), (ac+1.4, "C5"), (en("d3")+.15, "A4"), (don0+3.2, "E4"), (don0+4.2, "F4")]: P(t, n, .4, R.uniform(-.4, .4))
put("efk", don0, fade(supurme(3.1, 500, 1100, .4)*np.sin(np.pi*tt(3.1)/3.1)[:, None]**1.5, .01, .01), .55, hol=.3)
for i in range(130): t = don0+3.1*R.beta(2.2, 2.2); put("efk", t, tik(R.uniform(1500, 5200), .03), .022*R.random(), -.8+1.6*(t-don0)/3.1, .4)
a = S0("yarik"); arp = ["D3", "A3", "E4", "F4", "A4", "E4", "C5", "A4"]; PED(a, ["D2", "A2"], S1("yarik")-a, .55, .25, 1.5, 1.5); i = 0; t = a+.2
while t < olc: put("muz", t, piyano(hz(arp[i % 8]), 1.6, .45)*.8, .10+.05*min(1, i/20), np.sin(i*.9)*.6, .5); t += .25; i += 1
t = a+.4
while t < S1("yarik")-.2: r = .030; t += R.exponential(r*(1 if t < olc else 1.3)); put("efk", t, tik(R.choice([3100, 3500, 4200, 5000]), .025), .009*R.random()+.003, .3+.5*R.random(), .25)
u = tt(2.6); put("efk", olc, fade((np.sin(2*np.pi*1244.5*u)+.4*np.sin(2*np.pi*2489*u))*np.exp(-u*1.6), .003, .1), .035, .2, .6); put("efk", olc, tak(300, .2, 1, .9), .22, .2, .4); put("efk", olc+.02, bum(70, 32, 2.4), .24, hol=.4); PED(olc+.1, ["Bb1", "Bb2", "F3"], S1("yarik")-olc, .7, .22, .5, 1.5)
for t, n in [(st("d8")+.0, "Bb4"), (en("d8")+.3, "A4"), (en("d9")+.2, "D4")]: P(t, n, .5)
a = S0("dag"); PED(a, ["D2", "A2", "D3"], S1("dag")-a+.1, .7, .3, .8, .3)
for k, n in enumerate(["D3", "A3", "D4", "E4", "F4", "A4", "C5", "D5", "E5"]): t = dag0+k*.34; P(t, n, .5+.03*k, -.6+k*.15); put("efk", t, tak(150-9*k, .3, 1, .5), .10+.045*(k < 6), hol=.4)
PED(dag0+3.0, ["D2", "A2", "F3", "C4", "E4"], S1("dag")-dag0-2.9, 1.0, .6, .3, .3)
a = S0("tisort"); PED(a, ["Bb1", "F2", "D3", "A3", "C4"], S1("tisort")-a+.3, .85, .45, .8, 1); put("efk", dus, tak(85, .5, 1, .25), .42, hol=.35); put("efk", dus-.28, fade(supurme(.32, 500, 1800, .5), .05, .06), .55); P(dus+.1, "F4", .5); P(en("e4")+.2, "A4", .5, .2); P(en("e4")+1.0, "D5", .5, -.2)
a = S0("kup"); t0, t1 = KU["t0"], KU["t1"]; PED(a, ["G2", "D3", "A3"], t0-a+.4, .75, .3, 1., .6); i = 0; t = a+.3
while t < t1:
    p = max(0, (t-t0)/(t1-t0)); put("muz", t, tak(46, .3, 1, .1), .16+.22*p, hol=.1); q = ["G3", "D4", "A4", "Bb4", "D5", "A4", "F4", "D4"]
    for s in range(4):
        if t+s*.125 < t1: put("muz", t+s*.125, piyano(hz(q[(i*4+s) % 8])*(2 if p > .5 and s % 2 else 1), .9, .5), .055+.10*p, np.sin((i*4+s)*1.3)*.7, .45)
    t += .5; i += 1
put("efk", t0-.2, fade(supurme(t1-t0+.2, 200, 6500, .5, 1.3)*(tt(t1-t0+.2)/(t1-t0+.2))[:, None]**1.8, .1, .02), .85, hol=.2)
n = 0; t = t0
while t < t1: put("efk", t, tik(2100+900*(t-t0)/(t1-t0), .03), .030, R.uniform(-.7, .7), .2); t += max(.028, .22*np.exp(-(t-t0)*1.1))
put("efk", t1, bum(85, 29, 4), .42, hol=.6); PED(t1, ["G1", "G2", "D3", "Bb3", "F4", "A4"], KU["hop"][0]-t1+.6, 1.15, .55, .3, 1.2); P(t1+.3, "D5", .5); P(en("f4")+.15, "Bb4", .5, .2); P(st("f5")+.45, "A4", .5, -.2)
d0, d1, d2, d3 = KU["dal"]; L = d1-st("f4")+.15; put("efk", st("f4")-.1, fade(supurme(L, 2600, 260, .5, .8)*(np.sin(np.pi*np.clip(tt(L)/L, 0, 1))**1.2)[:, None], .02, .05), .8, hol=.25); L = d3-d2; put("efk", d2, fade(supurme(L, 240, 5200, .5, 1.2)*(np.sin(np.pi*np.clip(tt(L)/L, 0, 1)**1.6)**1.1)[:, None], .02, .05), .85, hol=.25)
put("efk", en("f4")-1.35, tik(1700, .06), .10, -.1, .4)
for i in range(26): put("efk", en("f4")-.70+.03*i+R.uniform(0, .02), tik(1700*(1+.12*(i % 4)), .05), .055, R.uniform(-.9, .9), .35)
hp = KU["hop"]; PED(hp[0]-.1, ["A1", "E2", "Bb2", "E3"], S1("kup")-hp[0]+.1, .9, .35, .8, .05); L = S1("kup")-hp[0]; put("efk", hp[0], fade(supurme(L, 250, 7000, .45, 1.4)*(tt(L)/L)[:, None]**2, .1, .008), .9, hol=.1)
for i, t in enumerate(hp): put("efk", t, tik(2700, .05), .075+.03*i/len(hp), .5*np.sin(i*2.1), .3); put("efk", t, tak(190, .1, 1, .3), .07)
put("efk", S1("kup")-.02, tak(60, .4, 1, .2), .3, hol=.5)
a = S0("soyma"); PED(a+.3, ["D2", "A2", "D3", "F3"], tAy-a-.3, .8, .25, 2, .012); P(a+.35, "D4", .45); P(en("g1")+.15, "A4", .45, .2)
for t, g in ((tDeniz, .42), (tAy, .46), (tRuz, .40), (tYuz, .5)): put("efk", t-.02, ariza(.17), .15); put("efk", t, tak(64, .5, 1, .5), g, hol=.35)
u = tt(tYuz-tRuz+1); hum = np.sin(2*np.pi*50*u)+.4*np.sin(2*np.pi*100*u)+.18*np.sin(2*np.pi*150*u)+.06*np.sin(2*np.pi*250*u); put("amb", tRuz, fade(hum, .4, .5), .0085)
L = tYuz-st("g6"); PED(st("g6")-.3, ["D2", "Eb2"], L+.3, .75, .2, L*.8, .02); put("efk", tYuz-1.5, fade(supurme(1.5, 150, 3000, .5, 1.3)*(tt(1.5)/1.5)[:, None]**2.4, .01, .008), .8)
put("efk", tYuz, bum(62, 26, 5), .52, hol=.7); PED(tYuz, ["D2", "Eb3", "A3", "Bb3"], S0("oda")+1.0-tYuz, .85, .5, .02, 1.6); P(tYuz+.02, "D3", .8); P(tYuz+.04, "Eb4", .55, .3)
# oda: bilgisayar fanı, tek nota, sonra sessizlik
fan = filt(R.standard_normal((N, 2)), 90, 420)+.35*filt(R.standard_normal((N, 2)), 900, 2600)+(.25*np.sin(2*np.pi*117*T))[:, None]; off, cut = OD["off"], en("h3")+.5
F = seg([(0, 0), (S0("oda")-.3, 0), (S0("oda")+1.4, 1), (off, 1), (off+.10, .12), (off+.9, .02), (cut-.01, .02), (cut, .75), (OD["dead"]-.004, .75), (OD["dead"], 0), (TOT, 0)]); bus["amb"] += (fan*F[:, None]*.010).astype(np.float32)
PED(S0("oda")+.6, ["D2", "A2", "E3"], off-S0("oda")-.3, .5, .22, 1.5, .4); P(st("h1")+.42, "A3", .6); P(st("h1")+.45, "E4", .45, .2); P(en("h2")+.05, "F4", .4)
put("efk", st("h1")+.36, tak(95, .4, 1, .7), .34, oda=.6); put("efk", st("h1")+.36, ariza(.08), .05, oda=.4)
put("efk", off, tak(420, .12, 1, 1.), .20, oda=.7); put("efk", OD["tErr"]-.01, ariza(.13), .11, oda=.5); put("efk", OD["tErr"], bum(60, 30, 2.4), .26, hol=.6)
def kalp(t, g): put("efk", t, tak(52, .3, 1, .04), .34*g); put("efk", t+.24, tak(46, .3, 1, .03), .22*g)
t = cut+.3; g = .6
while t < st("h5")-.2: kalp(t, g); t += .98; g += .12
PED(cut, ["D2", "A2", "Bb3"], st("h5")-cut+.3, .6, .22, 1.2, .3)
T0, T1 = st("h5")+.75, st("h6")-.55; L = T1-T0; PED(T0-.1, ["D2", "Eb3", "A3", "C#4", "E4"], L+.1, .8, .6, L*.9, .25); put("efk", T0-.1, fade(supurme(L+.1, 220, 5200, .5, 1.2)*(tt(L+.1)/L)[:, None]**1.7, .1, .05), .55, oda=.3)
for t in OD["tiles"]: put("efk", t+R.uniform(0, .03)+.05, tak(R.uniform(90, 260), .14, 1, .9), .035+.05*R.random(), float(np.clip(-.8+1.6*(1-(t-T0)/L)+R.normal()*.25, -.95, .95)), oda=.55)
for t in OD["pieces"]: put("efk", t+.06, tak(R.uniform(65, 110), .4, 1, .9), .30 if t < 180 else .24, R.uniform(-.5, .5), oda=.6)
put("efk", OD["tLamp"], tak(900, .06, 1, 1.4), .22, -.3, oda=.8); put("efk", OD["tLate"]+.05, tik(1700, .06), .10, oda=.8)
put("efk", OD["dead"], tak(340, .1, 1, 1.2), .34); put("efk", OD["dead"], bum(58, 30, 1.6), .30)
a = S0("son")
for i in range(6): put("efk", a+.45+i*.2, tik(2100, .05), .17, oda=.5)
PED(a+4.3, ["Bb1", "F2", "D3", "A3", "C4"], 2.1, .7, .35, .5, .7); P(a+4.5, "A4", .5); P(a+4.9, "F4", .4, .2); PED(a+6.0, ["D2", "A2", "F#3", "A3", "E4"], TOT-a-6.0, .9, .4, .4, 1.4); P(a+6.1, "D4", .5); P(a+6.3, "F#4", .5, .2); P(a+6.6, "A4", .45, -.2)

# ---------- seslendirme
VD = sys.argv[1]; vo = np.zeros(N); sos = [butter(2, 78, "high", fs=SR, output="sos")]
for id in C:
    y, sr = sf.read(f"{VD}/{id}.wav"); y = y if y.ndim == 1 else y.mean(1); y = resample_poly(y, 160, 147) if sr == 44100 else y; y = sosfilt(sos[0], y); y = y+.32*filt(y, 2400, 5200, 1)-.16*filt(y, 220, 420, 1); act = np.abs(y) > .04*np.abs(y).max(); y = y/np.sqrt((y[act]**2).mean())*.115
    e = np.sqrt(uniform_filter1d(y**2, int(.012*SR))+1e-9); y *= np.minimum(1, (.13/np.maximum(e, 1e-4))**.45)  # hafif sıkıştırma
    if id == "g5":
        n = len(y); k = np.clip((np.arange(n)/n-.38)/.3, 0, 1); M = 16; z = y.copy()
        for j in range(M): a, b = n*j//M, n*(j+1)//M; q = np.clip((j/M-.38)/.4, 0, 1); z[a:b] = ez(y[a:b]*3, 9-3.7*q, 14000*(1-q)+4600)/3
        z = filt(z, 120, 6000); y = y*(1-k)+z*k*.95
    i = int(round(st(id)*SR)); n = min(len(y), N-i); vo[i:i+n] += y[:n]
bus["ses"] += np.stack([vo, vo], 1).astype(np.float32)

# ---------- yankılar
def ir(d, lo, hi, pre=.012): n = int(d*3*SR); t = np.arange(n)/SR; x = R.standard_normal((n, 2)); y = filt(x, lo, hi)*np.exp(-t*6.9/d)[:, None]*.7+filt(x, lo, hi*.35)*np.exp(-t*4.6/d)[:, None]*.6; y = np.concatenate([np.zeros((int(pre*SR), 2)), y]); return y/np.sqrt((y**2).sum(0).mean())
def yan(x, h): return np.stack([fftconvolve(x[:, c], h[:, c])[:N] for c in (0, 1)], 1)
hol = yan(bus["hol"], ir(3.4, 160, 6500, .025)); oda = yan(bus["oda"]+bus["ses"]*.10, ir(.42, 200, 7000, .004)); vh = yan(bus["ses"], ir(1.5, 300, 5000, .03))*.075
# kesik anlarında hol kuyruğu da kesilsin
kes = np.ones(N)
for t, w in ((pikhit-.004, 0), (OD["dead"], 1)): i = int(t*SR); n = int(.35*SR); kes[i:i+n] *= np.linspace(.0 if w else .3, 1, n)
os.makedirs(sys.argv[2], exist_ok=True)
for n, b in (("muzik", bus["muz"]), ("hol", hol), ("ortam", bus["amb"]), ("efekt", bus["efk"]), ("oda", oda), ("ses", bus["ses"]), ("sesyanki", vh), ("vo", vo), ("kes", kes)): np.save(f"{sys.argv[2]}/{n}.npy", b.astype(np.float32))
