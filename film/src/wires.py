"""Export the room as bare edges, for the shot where it is taken apart."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from bl import *
import room as R
from script import WORK
reset(); R.build((), False)
segs = []
bpy.context.view_layer.update()
for o in bpy.data.objects:
    M_ = np.array(o.matrix_world)
    if o.type == 'MESH':
        if o.name.startswith(('sky', 'leaves')) and o.name.startswith('sky'): continue
        n = len(o.data.vertices); v = np.empty(n*3, np.float32); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3)@M_[:3, :3].T+M_[:3, 3]
        e = np.empty(len(o.data.edges)*2, np.int32); o.data.edges.foreach_get('vertices', e); e = e.reshape(-1, 2)
        if o.name.startswith('curt'): e = e[np.abs(e[:, 0]-e[:, 1]) != 1]
        segs.append(np.stack([v[e[:, 0]], v[e[:, 1]]], 1))
    elif o.type == 'CURVE' and not o.name.startswith('br'):
        for sp in o.data.splines:
            p = np.array([q.co[:3] for q in sp.points])@M_[:3, :3].T+M_[:3, 3]; segs.append(np.stack([p[:-1], p[1:]], 1))
S = np.concatenate(segs).astype(np.float32)
v, f = man_mesh(.045); e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
np.savez(f'{WORK}/wires.npz', room=S, man=np.stack([v[e[:, 0]], v[e[:, 1]]], 1).astype(np.float32))
print('segments', len(S), 'total length', np.linalg.norm(S[:, 0]-S[:, 1], axis=1).sum(), 'man', len(e))
