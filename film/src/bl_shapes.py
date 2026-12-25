"""His outline, without Blender."""
import numpy as np, cv2, os, functools
from script import WORK
@functools.lru_cache(1)
def _mesh():
    p = f'{WORK}/man.npz'
    if not os.path.exists(p):
        import bl; v, f = bl.man_mesh(.01); np.savez(p, v=v, f=f)
    z = np.load(p); return z['v'], z['f']
def man_silhouette(px):
    v, f = _mesh(); ss = 4 if px < 900 else 2; h = v[:, 2].max()-v[:, 2].min(); k = px*ss/h
    x = (v[:, 0]-v[:, 0].min())*k+4*ss; y = (v[:, 2].max()-v[:, 2])*k+4*ss; im = np.zeros((int(y.max())+4*ss, int(x.max())+4*ss), np.uint8)
    tri = np.stack([x[f], y[f]], -1); 
    for q in np.round(tri).astype(np.int32): cv2.fillConvexPoly(im, q, 255)
    return cv2.resize(im, (im.shape[1]//ss, im.shape[0]//ss), interpolation=cv2.INTER_AREA).astype(np.float32)/255
