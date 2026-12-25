"""BLIND SPOT. Every frame, as a function of time.
python film.py still T out.png | python film.py range A B out.mkv"""
import sys, os, math, functools, subprocess
os.environ.setdefault('OMP_NUM_THREADS', '1'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from look import *
from script import *
W, H = 1920, 960; OUTH = 1080
T = timeline(); A = lambda i: T[i][0]; B = lambda i: T[i][1]
HQ = os.environ.get('PLATES', f'{WORK}/hq')

def sm(a, b, x):
    t = min(1., max(0., (x-a)/(b-a))); return t*t*(3-2*t)
def smoother(t): t = min(1., max(0., t)); return t*t*t*(t*(6*t-15)+10)
def lerp(a, b, t): return a+(b-a)*t
@functools.lru_cache(40)
def plate(n):
    p = f'{HQ}/{n}.exr'
    if not os.path.exists(p):
        alt = os.environ.get('DRAFT'); assert alt, p
        return np.full((H, W, 3), .05, np.float32)
    im = load(p)
    if n in ('n2', 'n2t'):      # the night shift is watching the first room
        im = cv2.resize(im, (W, H)) if im.shape[1] != W else im.copy()
        for sg, src in ((-1, 's0'), (1, 's7m')):
            u0, u1, v0, v1 = .5+sg*.2322-.0715, .5+sg*.2322+.0715, .3945, .5555
            if n == 'n2t': u0, u1, v0, v1 = [(q-(c-.5/2.3))*2.3 for q, c in ((u0, .5), (u1, .5), (v0, .455), (v1, .455))]
            X0, X1, Y0, Y1 = [int(round(q*k)) for q, k in ((u0, W), (u1, W), (v0, H), (v1, H))]; f = grade(plate(src), exposure=.9, hal=0)[:, 105:1815].mean(-1, keepdims=True)**1.7
            g = cv2.resize(cv2.resize(f, (300, 168), interpolation=cv2.INTER_AREA), (X1-X0, Y1-Y0), interpolation=cv2.INTER_LINEAR)[..., None]*np.float32([.34, .62, .50])+np.float32([.004, .012, .009])
            g *= (1-.22*(np.arange(Y1-Y0) % 4 < 2))[:, None, None].astype(np.float32); a, b = max(0, X0), min(W, X1); 
            if b > a: im[Y0:Y1, a:b] = g[:, a-X0:b-X0]
    return cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC).clip(0) if im.shape[1] != W else im
def window(im, x0, y0, w, h, out=(W, H)):
    """show the rectangle (fractions of im) full frame"""
    ih, iw = im.shape[:2]; M = np.float32([[w*iw/out[0], 0, x0*iw+.5*w*iw/out[0]-.5], [0, h*ih/out[1], y0*ih+.5*h*ih/out[1]-.5]])
    return cv2.warpAffine(im, M, out, flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
def noise1(t, seed=0, f=1.):
    return sum(math.sin(t*f*k+seed*1.7+k*k)*w for k, w in ((1.0, .5), (2.3, .3), (5.1, .2)))
GRADE = dict(exposure=.92)

# ------------------------------------------------------------------ 1. the room
CHG0, CHG1 = B('a2')+.6, A('a8')-1.2      # all seven changes happen between these
def change_windows():
    n = 7; L = CHG1-CHG0; out = []
    starts = [0, .13, .27, .40, .53, .665, .80]; dur = [.24, .15, .15, .15, .15, .13, .18]   # fractions of the whole
    return [(CHG0+s*L, CHG0+min(1, s+d)*L) for s, d in zip(starts, dur)]
CHG = change_windows()
MAN = (A('b11')-61.0, A('b11')-53.0)       # he is fully there 53 s before the narrator says so
CLOCK_GONE = CHG[5]
LAMP = 5.6
ZOOM_END = 1.075; ZC = (.52, .475)

@functools.lru_cache(4)
def room_mix(ws):
    x = plate('s0').copy()
    for i, w in enumerate(ws):
        if w > 0: x += w*(plate(f's{i+1}')-plate(f's{i}'))
    return x
def room(t, ws, man=0., zoom=1., lamp=1., dark='s0_dark'):
    ws = tuple(round(w, 4) for w in ws); act = tuple(w if w in (0., 1.) else 0. for w in ws)
    x = room_mix(act).copy()
    for i, w in enumerate(ws):
        if 0 < w < 1: x += w*(plate(f's{i+1}')-plate(f's{i}'))
    if man: x += man*(plate('s7m')-plate('s7'))
    x = np.maximum(x, 0)
    if lamp != 1: x = lerp(plate(dark), x, lamp)
    x = x*(1+.012*noise1(t, 3, 5)*min(1, lamp))
    w = 1/zoom; return window(x, ZC[0]*(1-w), ZC[1]*(1-w), w, w)

def shot_room(t):
    lamp = 0. if t < LAMP else (.55 if t < LAMP+.05 else (.12 if t < LAMP+.13 else 1-.25*math.exp(-(t-LAMP-.13)*7)))
    ws = [sm(a, b, t) for a, b in CHG]
    z = 1+(ZOOM_END-1)*sm(LAMP, B('a8')+4, t) if t > LAMP else 1.
    x = room(t, ws, .88*sm(*MAN, t), z, lamp)
    return grade(x*sm(2.2, 5.0, t), **GRADE)

# ------------------------------------------------------------------ 2. the answer
POP = [A('b2'), A('b3'), A('b4'), A('b5'), A('b6'), word_at('b7', 'clock'), word_at('b8', 'window')]
CUT_B1 = B('a8')+3.2                        # hard cut back to how it was
UC, VC, KD = .5+(1.99-.05)/8.2*(26/36), .5-(1.40-1.32)/8.2*(26/36)*2, 4.2   # where the close plate sits in the wide one
def g_full(u, v): return u[0] >= .05 and u[-1] <= .95 and v[0] >= .05 and v[-1] <= .95
def shot_answer(t):
    if t < A('b10')+.9:
        n = sum(t >= p for p in POP)
        hit = max([math.exp(-(t-p)*9) for p in POP+[CUT_B1] if t >= p] or [0])
        x = room(t, [1.]*n+[0.]*(7-n), 1. if n else 0., ZOOM_END); return grade(x*(1+.5*hit), **GRADE)
    # one continuous move, from the whole room to where a face should be
    u = smoother((t-A('b10')-.9)/(A('b11')-A('b10')-1.2)); k0, k1 = ZOOM_END, KD*1.04
    k = k0*(k1/k0)**u
    late = sm(A('b11')-.5, B('b12')+3.6, t); k *= 1+.85*late
    # interpolate the fixed point so that he ends in the middle
    c0 = ZC; w = 1/k; wa, wb = 1/k0, 1/k1; f = (wa-w)/(wa-wb) if w > wb else 1.
    cx = lerp(c0[0]+(.5-c0[0])*wa, UC, f); cy = lerp(c0[1]+(.5-c0[1])*wa, VC, f)-.056*late
    lamp = 1-sm(B('b12')+.4, B('b12')+.5, t); buzz = 1
    if B('b12')-.0 < t < B('b12')+.5: buzz = 1-.6*(math.sin(t*90)*math.sin(t*37) > .1)
    lamp *= buzz
    x0, y0 = cx-w/2, cy-w/2
    # the close plate covers only the middle of the wide one: lay it in where it exists, with a soft edge
    X0, Y0, S_ = (x0-(UC-.5/KD))*KD, (y0-(VC-.5/KD))*KD, w*KD
    gu = X0+S_*(np.arange(W, dtype=np.float32)+.5)/W; gv = Y0+S_*(np.arange(H, dtype=np.float32)+.5)/H; fe = .05
    edge = lambda g: np.clip(np.minimum(g, 1-g)/fe, 0, 1) if g[0] < fe or g[-1] > 1-fe else np.ones_like(g)
    if g_full(gu, gv): mask = 1.
    else: mu, mv = edge(gu), edge(gv); mask = (mv[:, None]*mu[None])[..., None]; mask = mask*mask*(3-2*mask)*sm(1.12, 1.45, k)
    out = 0
    if np.ndim(mask):
        x = room_mix((1.,)*7)+(plate('s7m')-plate('s7')); wide = window(np.maximum(x, 0), x0, y0, w, w)
        if lamp < 1: wide = lerp(window(plate('s7m_dark'), x0, y0, w, w), wide, lamp)
        out = wide*(1-mask)
    d = plate('door1') if lamp == 1 else lerp(plate('door0'), plate('door1'), lamp)
    out = out+window(d, X0, Y0, S_, S_)*mask
    dim = 1-.42*sm(A('b10')+1, A('b11'), t)
    dim = lerp(1.7, dim, lamp) if lamp < 1 else dim
    x = out*dim*(1+.012*noise1(t, 3, 5)); fade = 1-sm(B('b12')+2.7, B('b12')+3.9, t)
    return grade(x*fade, **{**GRADE, 'vig': .42+.25*sm(A('b10')+1, A('b11'), t)})

# ------------------------------------------------------------------ 3. the hole
LX, MX = .20, .80                            # light and man: 0.6 frame widths apart = 15.5 deg at 2.2 widths
@functools.lru_cache(2)
def man_alpha(size, blur_=0.):
    from bl_shapes import man_silhouette
    a = man_silhouette(size); return cv2.GaussianBlur(a, (0, 0), blur_) if blur_ else a
@functools.lru_cache(1)
def fog_fields():
    r = np.random.default_rng(8); out = []
    for s in (150, 70, 34):
        n = r.standard_normal((H//4+200, W//4+900)).astype(np.float32); n = cv2.GaussianBlur(n, (0, 0), s/4); out.append(n/n.std())
    return out
def fog(t, calm=True):
    f = fog_fields(); y = np.linspace(0, 1, H//4, dtype=np.float32)[:, None]
    n = 0
    for k, (g, sp, a) in enumerate(zip(f, (3.0, 5.5, 9.0), (.5, .3, .2))):
        ox = (t*sp) % 890; M = np.float32([[1, 0, ox], [0, 1, 60+30*math.sin(t*.05+k)]])
        n = n+a*cv2.warpAffine(g, M, (W//4, H//4), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT)
    x = np.linspace(0, 1, W//4, dtype=np.float32)[None]
    quiet = 1-.72*np.exp(-((x-MX)/.13)**2-((y-.52)/.33)**2) if calm else 1.
    b = (.150-.05*(y-.45)**2*2.4)*(1+.085*n*quiet)
    return cv2.resize(b, (W, H), interpolation=cv2.INTER_CUBIC)[..., None]*np.array([.90, 1.0, 1.06], np.float32)
def put(alpha, cx, top):
    """place an alpha map into a full frame"""
    h, w = alpha.shape; x0, y0 = int(round(cx*W-w/2)), int(round(top*H)); out = np.zeros((H, W), np.float32)
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x0+w), min(H, y0+h)
    out[Y0:Y1, X0:X1] = alpha[Y0-y0:Y1-y0, X0-x0:X1-x0]; return out[..., None]
GONE = B('c7')+1.55
MH = 262                                     # his height in px: fits inside the blind spot with room to spare
def shot_hole(t):
    x = fog(t); on = sm(A('c1')-.6, A('c1')+2.6, t)
    if t < GONE:
        a = man_alpha(MH, 1.1); y = np.linspace(0, 1, a.shape[0], dtype=np.float32)[:, None]; m = put(a*(.90-.34*y**3), MX, .455-.5*MH/H+.075)
        x = x*(1-m)+m*.018*np.array([.9, 1, 1.1], np.float32)
    # the light
    ly = .455; pw = sm(A('c2')+2.2, A('c2')+4.2, t)*(1-sm(B('c10')+1.6, B('c10')+2.6, t))*(1+.06*noise1(t, 9, 2.2))
    if pw > 0:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r2 = (xx-LX*W)**2+(yy-ly*H)**2
        x = x+pw*(np.exp(-r2/(2*5.2**2))[..., None]*np.array([7, .35, .22], np.float32)+np.exp(-np.sqrt(r2)/26)[..., None]*np.array([.34, .018, .012], np.float32))
    # and later, something that is only a change in the fog
    u = sm(B('c10')+2.2, B('c10')+6.6, t)
    if u > 0:
        S = int(2350*(1+.10*u)); a = man_alpha_big(); sc = S/a.shape[0]; h = H/sc; w = W/sc
        a = window(a, (.5*a.shape[1]-w/2)/a.shape[1], (.055*a.shape[0]-.0*h)/a.shape[0]-.09/2.2, w/a.shape[1], h/a.shape[0])[..., None]*u**1.6
        x = x*(1-a*.93)
    x = x*on
    if t > B('c10')+6.7: x = x*0
    return grade(x, exposure=1.0, vig=.16, hal=.06, contrast=1.08)
@functools.lru_cache(1)
def man_alpha_big():
    a = man_alpha(1100); h, w = a.shape; c = np.zeros((h+160, 2600), np.float32); c[80:80+h, 1300-w//2:1300-w//2+w] = a
    return cv2.GaussianBlur(c, (0, 0), 16)

# ------------------------------------------------------------------ 4. the world
@functools.lru_cache(1)
def dots():
    r = np.random.default_rng(12); N = 26000
    def sample(pdf, n):
        c = np.cumsum(pdf); return np.interp(r.random(n), c/c[-1], np.linspace(0, 1, len(pdf)))
    x = np.linspace(-1, 1, 6000)
    a = np.cos(math.pi*x/.155)**2*np.sinc(x/.78)**2*np.exp(-(x/.62)**2)
    b = np.exp(-((x-.235)/.095)**2)+np.exp(-((x+.235)/.095)**2)
    Y_ = lambda: .5+.40*(2*r.beta(2.2, 2.2, N)-1)
    pa = np.stack([.08+.84*sample(a, N), Y_()], 1); pb = np.stack([.08+.84*sample(b, N), pa[:, 1]+r.normal(0, .01, N)], 1)
    al = man_alpha(760, 5.); g = np.linspace(0, 1, al.shape[0])[:, None]; al = al**2*(1.15*np.exp(-(g/.42)**2)+.10*(1-g)); p = (al/al.sum()).ravel(); k = r.choice(p.size, N, p=p); h, w = al.shape
    pc = np.stack([.5+((k % w)+r.random(N)-w/2)/W, .10+((k//w)+r.random(N))/H], 1)
    stray = r.random(N) < .42; pc[stray] = np.stack([r.random(stray.sum()), r.random(stray.sum())], 1)
    t0, t1 = A('d2')+.9, B('d2')+.4
    early = np.array([0, .75, 1.35, 1.9, 2.35, 2.75, 3.1, 3.4, 3.68, 3.93, 4.15, 4.35, 4.53, 4.7]); n = len(early); L = t1-t0-4.7
    tail = t0+4.7+L*np.log1p(np.linspace(0, 1, N-n)*220)/math.log(221)
    arr = np.concatenate([t0+early, tail]); order = r.permutation(N)
    # first dots should look random, not neat
    sb = word_at('d3', 'check')+r.random(N)*(B('d3')-word_at('d3', 'check')+.2)
    s0 = word_at('d4', 'programmers'); sc = s0+r.beta(1.5, 1.2, N)*(B('d4')-s0+.2)
    return pa, pb, pc, arr, sb, sc, .55+.45*r.random(N)
DOT_ARRIVALS = lambda: dots()[3][:14]
def shot_world(t, freeze=False):
    pa, pb, pc, arr, sb, sc, br = dots()
    on = t >= arr; pos = np.where((t >= sc)[:, None], pc, np.where((t >= sb)[:, None], pb, pa))[on]
    last = np.where(t >= sc, sc, np.where(t >= sb, sb, arr))[on]; age = t-last; n = on.sum()
    base = lerp(1., .30, min(1, n/9000)); amp = br[on]*(base+(2.6 if n < 60 else 1.0)*np.exp(-age*5))*(1-.0*age)
    im = np.zeros((H, W), np.float32); px, py = pos[:, 0]*W-.5, pos[:, 1]*H-.5; ix, iy = np.floor(px).astype(int), np.floor(py).astype(int); fx, fy = px-ix, py-iy
    for dx, dy, w in ((0, 0, (1-fx)*(1-fy)), (1, 0, fx*(1-fy)), (0, 1, (1-fx)*fy), (1, 1, fx*fy)):
        X, Y_ = ix+dx, iy+dy; ok = (X >= 0) & (X < W) & (Y_ >= 0) & (Y_ < H); im += np.bincount(Y_[ok]*W+X[ok], (w*amp)[ok], W*H).reshape(H, W).astype(np.float32)
    s = lerp(2.3, 1.15, min(1, n/3000)); im = cv2.GaussianBlur(im, (0, 0), s)*s*s*5.2; im = im+blur(im, 22)*.5
    x = im[..., None]*np.array([.80, .97, 1.0], np.float32)*.62+.0022
    # d1: the fog is gone; only darkness and a thin floor of light
    return x*(1-0*t)
def shot_world_g(t): return grade(shot_world(t), exposure=1.0, vig=.25, hal=.08)

# ------------------------------------------------------------------ 5. the rooms
SR, SCY = .30, .455; NL = 6
P0 = (.5, (SCY-SR/2)/(1-SR)); KT = 2.3
def nest_u(t):
    """how many rooms we have backed out of"""
    a, b = A('e1')+1.0, B('e3')-1.2; x = min(1, max(0, (t-a)/(b-a)))
    f = lambda x: x+.16*math.sin(2*math.pi*(x-.5))*0; e = .16
    y = (x*x/(2*e) if x < e else (x-e/2 if x < 1-e else 1-e-(1-x)**2/(2*e)))/(1-e); return NL*y
@functools.lru_cache(1)
def tv0():
    return shot_world(B('d4')+2.2)
def nested(t):
    u = nest_u(t); k = min(NL-1, int(u)); f = u-k
    if u <= 0: return tv0()
    w = SR**(1-f)
    fl = 1+.05*noise1(t, 5, 9)
    def level(k, x0, y0, w, out, depth):
        """draw room k seen through window (x0,y0,w) at size out"""
        if k < 0: return window(tv0(), x0, y0, w, w, out)
        near = 1-sm(.35, .42, w); pl = mt = 0
        if near < 1: pl = window(plate(f'n{k}'), x0, y0, w, w, out)*(1-near); mt = window(plate(f'n{k}m'), x0, y0, w, w, out)*(1-near)
        if near > 0:
            a = (.5-.5/KT, SCY-.5/KT); pl = pl+window(plate(f'n{k}t'), (x0-a[0])*KT, (y0-a[1])*KT, w*KT, w*KT, out)*near; mt = mt+window(plate(f'n{k}tm'), (x0-a[0])*KT, (y0-a[1])*KT, w*KT, w*KT, out)*near
        mt = np.clip(mt[..., :1], 0, 1); amb = lerp(1., 1.15, .5+.5*math.sin(k*2.1))
        res = pl*fl*amb
        # the picture on that screen is the previous room
        sx0, sy0 = (.5-SR/2-x0)/w*out[0], (SCY-SR/2-y0)/w*out[1]; sw, sh = SR/w*out[0], SR/w*out[1]
        if sw < 14 or depth > 3: return res+mt*.12
        X0, Y0, X1, Y1 = max(0, math.floor(sx0)), max(0, math.floor(sy0)), min(out[0], math.ceil(sx0+sw)), min(out[1], math.ceil(sy0+sh))
        if X1 <= X0 or Y1 <= Y0: return res
        come = sm(.305, .40, w) if depth == 0 else 1.       # whoever is watching fades in as we leave the picture
        if come < 1:
            gx = np.clip(np.minimum(np.arange(out[0])+1-sx0, sx0+sw-np.arange(out[0])), 0, 1); gy = np.clip(np.minimum(np.arange(out[1])+1-sy0, sy0+sh-np.arange(out[1])), 0, 1)
            ins = (gy[:, None]*gx[None]).astype(np.float32)[..., None]; mt = mt+(1-come)*np.clip(ins-mt, 0, 1); res = res*(1-(1-come)*ins)
        # render the child at the size it is seen at, supersampled when small
        ss = 1 if sw > 900 else 2; cw, ch = max(4, int(round(sw*ss))), max(2, int(round(sh*ss)))
        if sw > out[0]*1.001:   # only part of it is visible
            c = level(k-1, (X0-sx0)/sw, (Y0-sy0)/sh, (X1-X0)/sw, (X1-X0, Y1-Y0), depth+1)
        else:
            c = level(k-1, 0, 0, 1, (cw, ch), depth+1)
            M = np.float32([[cw/sw, 0, (X0-sx0)*cw/sw+.5*cw/sw-.5], [0, ch/sh, (Y0-sy0)*ch/sh+.5*ch/sh-.5]])
            if ss == 2: c = cv2.blur(c, (2, 2))
            c = cv2.warpAffine(c, M, (X1-X0, Y1-Y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        g = lerp(1.0, 1.55, sm(.95, .5, sw/out[0]) if sw < out[0]*.95 else 0)     # a screen glows a little more than what it shows
        res[Y0:Y1, X0:X1] += c*g*mt[Y0:Y1, X0:X1]; return res
    if depth_clear(w): pass
    return level(k, P0[0]*(1-w), P0[1]*(1-w), w, (W, H), 0)
def depth_clear(w): return False
def shot_rooms(t):
    x = nested(t); e = 1.
    if t > B('e4')+1.5: x = x*0
    p = sm(B('e3')-.5, B('e4')+1.5, t)
    if p: x = window(x, .5*(1-1/(1+.05*p))+.012*p, .42*(1-1/(1+.05*p)), 1/(1+.05*p), 1/(1+.05*p))
    return grade(x, exposure=lerp(1.0, 1.12, sm(0, 1, nest_u(t))), vig=lerp(.25, .38, sm(0, 1, nest_u(t))), hal=.10)

# ------------------------------------------------------------------ 6. the confession
@functools.lru_cache(1)
def wire():
    z = np.load(f'{WORK}/wires.npz'); r = np.random.default_rng(3)
    def pts(S, step, off=(0, 0, 0)):
        L = np.linalg.norm(S[:, 1]-S[:, 0], axis=1); n = np.maximum(2, np.ceil(L/step)).astype(int); i = np.repeat(np.arange(len(S)), n)
        s = np.concatenate([(np.arange(k)+.5)/k for k in n]).astype(np.float32); p = S[i, 0]+(S[i, 1]-S[i, 0])*s[:, None]+np.float32(off); return p.astype(np.float32), (L[i]/n[i]).astype(np.float32)
    R, wr = pts(z['room'], .008); Mn, wm = pts(z['man'], .02); o = r.permutation(len(R)); return R[o], wr[o], Mn, wm
def cam(eye, target, lens):
    f = target-eye; f = f/np.linalg.norm(f); s = np.cross(f, [0, 0, 1.]); s /= np.linalg.norm(s); u = np.cross(s, f); return np.stack([s, u, f]).astype(np.float32), lens/36*W
def splat(im, P, w, eye, Rm, foc, col, size=1.):
    q = (P-eye.astype(np.float32))@Rm.T; z = q[:, 2]; ok = z > .15; q, z, w = q[ok], z[ok], (w[ok] if np.ndim(w) else w)
    px, py = W/2+q[:, 0]/z*foc-.5, H/2-q[:, 1]/z*foc-.5; ok = (px > 1) & (px < W-2) & (py > 1) & (py < H-2); px, py, z = px[ok], py[ok], z[ok]; w = w[ok] if np.ndim(w) else w
    a = w*foc/z; ix, iy = px.astype(int), py.astype(int); fx, fy = px-ix, py-iy; acc = np.zeros(W*H)
    for dx, dy, k in ((0, 0, (1-fx)*(1-fy)), (1, 0, fx*(1-fy)), (0, 1, (1-fx)*fy), (1, 1, fx*fy)): acc += np.bincount((iy+dy)*W+ix+dx, k*a, W*H)
    im += acc.reshape(H, W, 1).astype(np.float32)*np.float32(col)
F2 = lambda w, n=1: word_at('f2', w, n)
@functools.lru_cache(1)
def beats(): return dict(wipe=F2('never'), lamp=F2('lamp'), door=F2('doorway'), cam=F2('camera'), go=F2('computer')-.2)
GX, GY, GZ = 9.6, 13.0, 5.2
@functools.lru_cache(1)
def grid():
    n = (31, 27, 15); g = np.stack(np.meshgrid(*[np.arange(k)-k//2 for k in n], indexing='ij'), -1).reshape(-1, 3)
    g = g[np.any(g != 0, 1)]; r = np.random.default_rng(5); return (g*np.float32([GX, GY, GZ])).astype(np.float32), r.random(len(g)).astype(np.float32), np.linalg.norm(g*np.float32([GX, GY, GZ]), axis=1)
@functools.lru_cache(1)
def cell():
    """a room, from far away: a box, a doorway, a chair, someone"""
    x, y0, y1, h = 3.2, -2.2, 5.0, 2.72; c = np.array([(sx, y, z) for sx in (-x, x) for y in (y0, y1) for z in (0, h)], float); E = [(a, b) for a in range(8) for b in range(a+1, 8) if bin(a ^ b).count('1') == 1]
    S = [(c[a], c[b]) for a, b in E]; d = [(1.42, 5, 0), (1.42, 5, 2.06), (2.27, 5, 2.06), (2.27, 5, 0)]; S += list(zip(d[:-1], d[1:]))
    P = np.concatenate([np.array(a)+(np.array(b)-np.array(a))*np.linspace(0, 1, 14)[:, None] for a, b in S]); L = np.concatenate([np.full(14, np.linalg.norm(np.array(b)-np.array(a))/14) for a, b in S]); return P.astype(np.float32), L.astype(np.float32)
OFF0, OFF1 = B('f6')+.5, B('f6')+3.7
def shot_unmake(t):
    b = beats(); L0 = np.array([.05, -1.75, 1.32])
    wipe = (t-b['wipe']-.3)/1.5; lamp = 1.
    if t < b['go']+1.6:
        x = plate('s0')*(1+.012*noise1(t, 3, 5))
        clay = plate('s0_clay')
        if t > b['lamp']+.25: clay = clay*np.float32([.22, .30, .44])*.62
        if wipe > 0:
            col = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]; m = np.clip((wipe*1.1-col)*60, 0, 1); x = x*(1-m)+clay*m+np.exp(-((wipe*1.1-col)*220)**2)*np.float32([.5, .7, .8])*(wipe < 1.1)
    else: x = np.zeros((H, W, 3), np.float32)
    w = sm(b['door']-.1, b['door']+.6, t); hide = 1-.75*sm(b['door'], b['door']+.8, t)-.25*sm(b['cam'], b['cam']+1.2, t)
    x = x*hide
    if w > 0:
        go = max(0, t-b['go']); D = OFF1-b['go']; u = go/D; e = smoother(u*1.06)
        dist = .0+7.5*sm(0, .30, u)+235*max(0, (u-.27)/.73)**3.1; yaw = -.62*smoother(u*1.25); el = .52*smoother((u-.06)*1.25)
        c = np.array([.1, 1.6, 1.25]); back = np.array([math.sin(yaw)*math.cos(el), -math.cos(yaw)*math.cos(el), math.sin(el)])
        eye = lerp(L0, c+back*3.4, sm(0, .22, u))+back*dist; tgt = lerp(np.array([.05, 10, 1.32]), c, sm(0, .26, u)); Rm, foc = cam(eye, tgt, 26)
        R_, wr, Mn, wm = wire(); far = np.linalg.norm(eye-c); n = int(len(R_)*min(1, max(.02, 9/far))); k = len(R_)/n
        im = np.zeros((H, W, 3), np.float32); off = sm(OFF0, OFF1, t); g = lerp(.013, .040, sm(20, 120, far))*lerp(1, .62, sm(120, 330, far))
        splat(im, R_[:n], wr[:n]*k, eye, Rm, foc, np.float32([.55, .80, .88])*g)
        # he turns to keep facing us
        a = math.atan2(eye[0]-2.02, -(eye[1]-6.45)); a = lerp(-.16, a, sm(.10, .28, u)); ca, sa = math.cos(a), math.sin(a)
        Q = Mn@np.float32([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]])+np.float32([2.02, 6.45, 0])
        splat(im, Q, wm, eye, Rm, foc, np.float32([1.0, .62, .50])*g*2.1*sm(b['go']+.8, b['go']+3.5, t))
        lampc = np.float32([1., .62, .28]); splat(im, np.float32([[-2.62, 3.95, 1.5]]), 1., eye, Rm, foc, lampc*lerp(0., .9, sm(20, 90, far)))
        G, rnd, gd = grid(); vis = sm(.33, .50, u)
        if vis > 0:
            P, L_ = cell(); reach = 15+400*max(0, (u-.33)/.5)**2; on = gd < reach; Gv = G[on]; rv = rnd[on]; dcam = np.linalg.norm(Gv-eye.astype(np.float32), axis=1)
            att = 1/(1+(dcam/(.95*far+14))**4); alive = (rv > off) if off > 0 else np.ones(len(Gv), bool)      # they go out one by one
            near = alive & (dcam < 170); far_ = alive & ~near; fade = np.clip((reach-gd[on])/18, 0, 1)*vis
            for idx, st in ((near, 1), (far_, 7)):
                Pn = P[::st]; Gi = Gv[idx]
                if len(Gi): splat(im, (Gi[:, None]+Pn[None]).reshape(-1, 3), (np.repeat((fade*att)[idx][:, None], len(Pn), 1)*L_[::st][None]*st).ravel(), eye, Rm, foc, np.float32([.55, .80, .88])*g*.8)
            Gi = Gv[alive]
            if len(Gi): splat(im, Gi+np.float32([-2.62, 3.95, 1.5]), (fade*att)[alive]*(.7+.6*rv[alive]), eye, Rm, foc, lampc*lerp(1., 2.6, sm(60, 330, far)))
        im = im*(1-sm(OFF1-.1, OFF1+.25, t)*1.); x = x+(im+blur(im, 5, 2)*.8)*w
    return grade(x, **{**GRADE, 'vig': .30})

# ------------------------------------------------------------------ 7. your room
def font(n, s): return ImageFont.truetype(f'/usr/share/fonts/{n}', s)
def text(lines):
    im = Image.new('L', (W, H)); d = ImageDraw.Draw(im)
    for s, f, y, tr in lines:
        w = sum(d.textlength(c, font=f)+tr for c in s)-tr; x = (W-w)/2
        for c in s: d.text((x, y), c, font=f, fill=255, anchor='ls'); x += d.textlength(c, font=f)+tr
    return np.asarray(im, np.float32)[..., None]/255
@functools.lru_cache(2)
def card(n):
    if n == 0: return text([('BLIND SPOT', font('opentype/inter/Inter-ExtraLight.otf', 92), 505, 38)])
    f = font('opentype/inter/Inter-Light.otf', 27)
    return text([('Every image in this film was computed.', f, 400, 1.5), ('There was no camera, no actor and no room.', f, 446, 1.5), ('The voice is synthetic.', f, 492, 1.5), ('The eye test is real. Try it again.', f, 584, 1.5)])
E0 = A('end')
def shot_end(t):
    x = np.zeros((H, W, 3), np.float32); u = t-E0
    if u < 4.2: a = sm(.0, .06, u)*(1-sm(3.6, 4.1, u)); return np.repeat(card(0)*a*.93, 3, 2)
    if u < 10.: a = sm(4.6, 5.2, u)*(1-sm(9.2, 9.8, u)); return np.repeat(card(1)*a*.80, 3, 2)
    if 10.9 < u < 14.6:       # the room again. everything is back where it was. nearly
        lamp = 1. if u > 11.02 or 10.94 < u < 10.98 else .1
        return grade(room(t, [1.]+[0.]*6, 0., 1., lamp), **GRADE)
    return x

SHOTS = [(0, shot_room), (CUT_B1, shot_answer), (A('c1')-.7, shot_hole), (A('d1')-.4, shot_world_g), (A('e1')+1.0, shot_rooms), (A('f1')-.9, shot_unmake), (OFF1+.3, shot_end)]
def frame(i):
    t = i/FPS; f = [s for a, s in SHOTS if t >= a][-1]; y = f(t)
    y = grain(y, i, .014); out = np.zeros((OUTH, W, 3), np.float32); m = (OUTH-H)//2; out[m:m+H] = y; return (out*255+.5).astype(np.uint8)
TOTAL = int(round(T['end'][1]*FPS))
if __name__ == '__main__':
    if sys.argv[1] == 'still': cv2.imwrite(sys.argv[3], frame(int(float(sys.argv[2])*FPS))[..., ::-1])
    else:
        a, b = int(sys.argv[2]), min(TOTAL, int(sys.argv[3]))
        p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{OUTH}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '10', '-pix_fmt', 'yuv420p', '-threads', '1', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', sys.argv[4]], stdin=subprocess.PIPE)
        for i in range(a, b): p.stdin.write(frame(i).tobytes())
        p.stdin.close(); sys.exit(p.wait())
