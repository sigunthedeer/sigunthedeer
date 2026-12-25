"""Film look: scene-linear -> display. Halation, soft shoulder, split tone, vignette, grain."""
import cv2, numpy as np, OpenEXR
cv2.setNumThreads(1)

def load(p):
    with OpenEXR.File(p) as f:
        c = f.channels(); im = c['RGB'].pixels if 'RGB' in c else np.stack([c[k].pixels for k in 'RGB'], -1)
    return np.nan_to_num(im.astype(np.float32)).clip(0, 200)

def blur(im, s, down=4):
    h, w = im.shape[:2]; sm = cv2.resize(im, (w//down, h//down), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(sm, (0, 0), s/down), (w, h), interpolation=cv2.INTER_LINEAR)

_v = {}
def vignette(h, w, k):
    if (h, w, k) not in _v:
        y, x = np.mgrid[0:h, 0:w].astype(np.float32); r = np.hypot((x-w/2)/(w/2), (y-h/2)/(h/2)*.62); _v[h, w, k] = (1-k*np.clip(r, 0, 1.3)**2.4)[..., None]
    return _v[h, w, k]

def grade(x, exposure=1., contrast=1.12, sat=.92, vig=.42, hal=.10, tint=((.985, 1.0, 1.045), (1.035, 1.0, .95)), toe=.0035):
    """x linear float32 -> display float 0..1"""
    x = x*exposure
    if hal:
        s = x.shape[1]/1920; hi = np.maximum(x-.7, 0)
        x = x+blur(hi, 14*s)*np.array([1., .42, .18], np.float32)*hal*2.2+blur(x, 60*s, 8)*hal*.35
    x = x*vignette(*x.shape[:2], vig) if vig else x
    x = np.maximum(x-toe*.4, 0)
    y = 1-np.exp(-x*1.9); y = y**(1/2.2)               # soft shoulder
    y = np.clip(.5+(y-.46)*contrast, 0, 1) if contrast != 1 else y
    y = y*y*(3-2*y)*.28+y*.72
    l = (y@np.array([.2126, .7152, .0722], np.float32))[..., None]; y = l+(y-l)*sat
    sh, hh = np.array(tint[0], np.float32), np.array(tint[1], np.float32)
    return np.clip(y*(sh*(1-l)+hh*l), 0, 1).astype(np.float32)

_g = None
def grain(y, i, amt=.022):
    """cheap grain: random crops of precomputed noise fields, strongest in the mids"""
    global _g
    h, w = y.shape[:2]
    if _g is None:
        r = np.random.default_rng(1); n = r.standard_normal((1400, 2300)).astype(np.float32); _g = cv2.GaussianBlur(n, (0, 0), .75); _g /= _g.std()
    r = np.random.default_rng(i*7919+13); oy, ox = r.integers(0, 1400-h), r.integers(0, 2300-w)
    n = _g[oy:oy+h, ox:ox+w][..., None]*(1 if r.random() < .5 else -1); l = y.mean(-1, keepdims=True)
    return np.clip(y+n*amt*(.35+1.3*np.sqrt(np.clip(l*(1-l), 0, 1))), 0, 1)

def save(p, y): cv2.imwrite(p, (np.clip(y, 0, 1)[..., ::-1]*255+.5).astype(np.uint8))
