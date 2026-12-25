"""Small modelling / shading toolkit on top of bpy. Everything in the film is built from this."""
import bpy, math, random
import numpy as np
from mathutils import Vector, Matrix, Euler

def reset(res=(1920, 960), samples=256, bounces=8):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.012
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = bounces; c.diffuse_bounces = min(5, bounces); c.glossy_bounces = 4
    c.transmission_bounces = 6; c.sample_clamp_indirect = 4.0; c.caustics_reflective = False; c.caustics_refractive = False
    r = s.render
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100
    r.image_settings.file_format = 'OPEN_EXR'; r.image_settings.color_depth = '16'; r.image_settings.color_mode = 'RGB'
    r.use_persistent_data = True
    s.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    return s

def link(o):
    bpy.context.scene.collection.objects.link(o); return o

def mesh_obj(name, verts, faces, mat=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces]); me.update()
    o = link(bpy.data.objects.new(name, me))
    if mat: me.materials.append(mat)
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    return o

def bevel(o, w=0.006, seg=2):
    m = o.modifiers.new('b', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'; return o

def subsurf(o, n=2):
    m = o.modifiers.new('s', 'SUBSURF'); m.levels = n; m.render_levels = n
    o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons)); return o

CUBE_F = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(name, c, s, mat, bev=0.006, rot=(0,0,0)):
    x, y, z = [k/2 for k in s]
    v = [(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    o = mesh_obj(name, v, CUBE_F, mat); o.location = c; o.rotation_euler = rot
    if bev: bevel(o, min(bev, min(s)*0.45))
    return o

def lathe(name, prof, mat, c=(0,0,0), seg=48, smooth=True):
    """prof: list of (r, z)"""
    v, f = [], []
    for r, z in prof:
        for i in range(seg):
            a = 2*math.pi*i/seg; v.append((r*math.cos(a), r*math.sin(a), z))
    for j in range(len(prof)-1):
        for i in range(seg):
            k = (i+1) % seg; f.append((j*seg+i, j*seg+k, (j+1)*seg+k, (j+1)*seg+i))
    o = mesh_obj(name, v, f, mat, smooth); o.location = c; return o

def tube(name, pts, r, mat, seg=10):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3
    sp = cu.splines.new('POLY'); sp.points.add(len(pts)-1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    o = link(bpy.data.objects.new(name, cu))
    if mat: cu.materials.append(mat)
    return o

def cushion(name, c, s, mat, puff=0.0, rot=(0,0,0), lv=3):
    """soft box: subdivided cube with creases softened"""
    o = box(name, c, s, mat, bev=0, rot=rot)
    m = o.modifiers.new('b', 'BEVEL'); m.width = min(s)*0.28; m.segments = 3
    subsurf(o, 2)
    if puff:
        t = bpy.data.textures.new(name+'t', 'CLOUDS'); t.noise_scale = 0.22
        d = o.modifiers.new('d', 'DISPLACE'); d.texture = t; d.strength = puff; d.texture_coords = 'GLOBAL'
    return o

# ---------- materials ----------
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16)/255 for i in (0, 2, 4)]
    return tuple((x/12.92 if x <= .04045 else ((x+.055)/1.055)**2.4) for x in c) + (1,)

class M:
    """node graph helper"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True
        s.t = s.m.node_tree; s.n = s.t.nodes; s.bsdf = s.n.get('Principled BSDF'); s.out = s.n.get('Material Output')
        if s.bsdf is None:
            s.bsdf = s.n.new('ShaderNodeBsdfPrincipled'); s.t.links.new(s.bsdf.outputs[0], s.out.inputs[0])
    def add(s, typ, **kw):
        n = s.n.new(typ)
        for k, v in kw.items(): setattr(n, k, v)
        return n
    def ln(s, a, b): s.t.links.new(a, b)
    def set(s, **kw):
        for k, v in kw.items(): s.bsdf.inputs[k.replace('_', ' ')].default_value = v
        return s
    def coord(s, scale=(1,1,1), kind='Object', rot=(0,0,0)):
        tc = s.add('ShaderNodeTexCoord'); mp = s.add('ShaderNodeMapping')
        mp.inputs['Scale'].default_value = scale; mp.inputs['Rotation'].default_value = rot
        s.ln(tc.outputs[kind], mp.inputs[0]); return mp.outputs[0]
    def noise(s, vec, scale=5, detail=6, rough=.55, dist=0):
        n = s.add('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist
        if vec: s.ln(vec, n.inputs['Vector'])
        return n.outputs[0]
    def ramp(s, fac, stops):
        r = s.add('ShaderNodeValToRGB'); e = r.color_ramp.elements
        while len(e) < len(stops): e.new(0.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = c if len(c) == 4 else (*c, 1)
        s.ln(fac, r.inputs[0]); return r.outputs[0]
    def bump(s, h, strength=.2, dist=.01):
        b = s.add('ShaderNodeBump'); b.inputs['Strength'].default_value = strength; b.inputs['Distance'].default_value = dist
        s.ln(h, b.inputs['Height']); s.ln(b.outputs[0], s.bsdf.inputs['Normal']); return s
    def col(s, sock): s.ln(sock, s.bsdf.inputs['Base Color']); return s
    def rgh(s, sock): s.ln(sock, s.bsdf.inputs['Roughness']); return s

def plain(name, hexc, rough=.6, metal=0., spec=.4, noise=0.0, nscale=8, bump=0.0):
    m = M(name); c = srgb(hexc); m.set(Base_Color=c, Roughness=rough, Metallic=metal, Specular_IOR_Level=spec)
    if noise or bump:
        n = m.noise(m.coord(), nscale, 8, .6)
        if noise:
            d = tuple(x*(1-noise) for x in c[:3])+(1,); u = tuple(min(1, x*(1+noise)) for x in c[:3])+(1,)
            m.col(m.ramp(n, [(.3, d), (.7, u)]))
        if bump: m.bump(n, bump, .01)
    return m.m

def emit(name, col, strength):
    m = M(name); m.set(Base_Color=(0,0,0,1), Emission_Color=(*col[:3], 1), Emission_Strength=strength); return m.m

def wood(name, dark, light, scale=1., rough=.4, axis='X', bump=.08):
    m = M(name); sc = {'X': (1.2, 14, 14), 'Y': (14, 1.2, 14), 'Z': (14, 14, 1.2)}[axis]
    v = m.coord(tuple(k*scale for k in sc))
    n = m.noise(v, 1.6, 9, .62, 1.2)
    m.col(m.ramp(n, [(.28, srgb(dark)), (.72, srgb(light))])); m.set(Roughness=rough, Specular_IOR_Level=.4)
    m.bump(n, bump, .004); return m.m

def fabric(name, hexc, weave=260, rough=.95, var=.18):
    m = M(name); v = m.coord(); c = srgb(hexc)
    w = m.add('ShaderNodeTexWave'); w.inputs['Scale'].default_value = weave/6.28; w.bands_direction = 'DIAGONAL'; m.ln(v, w.inputs[0])
    n = m.noise(v, 7, 6)
    m.col(m.ramp(n, [(.25, tuple(x*(1-var*1.6) for x in c[:3])), (.75, tuple(min(1, x*(1+var)) for x in c[:3]))]))
    m.set(Roughness=rough, Sheen_Weight=.35, Specular_IOR_Level=.15); m.bump(w.outputs[1], .25, .002); return m.m

# ---------- lights / camera ----------
def area(name, loc, rot, size, power, col=(1,1,1), size_y=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = power; l.color = col[:3]; l.size = size
    if size_y: l.shape = 'RECTANGLE'; l.size_y = size_y
    o = link(bpy.data.objects.new(name, l)); o.location = loc; o.rotation_euler = rot; return o
def point(name, loc, power, col=(1,1,1), r=.05):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = power; l.color = col[:3]; l.shadow_soft_size = r
    o = link(bpy.data.objects.new(name, l)); o.location = loc; return o
def camera(loc, target, lens=26, shift=(0,0), dof=None, fstop=2.8):
    c = bpy.data.cameras.new('cam'); c.lens = lens; c.shift_x, c.shift_y = shift; c.clip_end = 500; c.clip_start = .02
    o = link(bpy.data.objects.new('cam', c)); o.location = loc
    o.rotation_euler = (Vector(target)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    if dof: c.dof.use_dof = True; c.dof.focus_distance = dof; c.dof.aperture_fstop = fstop
    bpy.context.scene.camera = o; return o
def render(path):
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True)

# ---------- the man ----------
def smin(a, b, k): 
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
def capsule(P, a, b, r1, r2):
    a, b = np.array(a, float), np.array(b, float); ab = b-a
    t = np.clip(((P-a)@ab)/(ab@ab), 0, 1); return np.linalg.norm(P-(a+t[..., None]*ab), axis=-1)-(r1+(r2-r1)*t)
def ellipsoid(P, c, r):
    q = (P-np.array(c))/np.array(r); k = np.linalg.norm(q, axis=-1); return (k-1)*min(r)

def man_mesh(res=.0125, seated=False):
    """Tall, narrow, arms slightly too long, no face. Faces -Y, feet at z=0."""
    from skimage.measure import marching_cubes
    lo, hi = np.array([-.42, -.32, -.02]), np.array([.42, .32, 2.06])
    ax = [np.arange(l, h, res) for l, h in zip(lo, hi)]
    P = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    X, Y, Z = P[..., 0], P[..., 1], P[..., 2]
    # head, tilted
    a = math.radians(9); hc = np.array([.016, -.035, 1.785]); Q = P-hc
    qx = Q[..., 0]*math.cos(a)+Q[..., 2]*math.sin(a); qz = -Q[..., 0]*math.sin(a)+Q[..., 2]*math.cos(a)
    H = np.stack([qx, Q[..., 1], qz], -1)
    d = ellipsoid(H, (0, .012, .035), (.077, .098, .098))
    d = smin(d, ellipsoid(H, (0, -.022, -.055), (.054, .068, .078)), .05)
    for sx in (-1, 1): d = -smin(-d, ellipsoid(H, (sx*.031, -.098, .004), (.022, .017, .017)), .022)  # hollows only, no eyes
    d = smin(d, capsule(P, (.006, .004, 1.50), (.012, -.008, 1.74), .052, .043), .035)
    # torso + coat
    d = smin(d, capsule(P, (-.165, .012, 1.485), (.165, .012, 1.475), .064, .064), .07)
    def slab(z0, z1, w0, w1, t0, t1):
        t = np.clip((Z-z0)/(z1-z0), 0, 1); w = w0+(w1-w0)*t; th = t0+(t1-t0)*t
        r = np.sqrt((X/w)**2+((Y-.012)/th)**2); return np.maximum((r-1)*np.minimum(w, th), np.maximum(z0-Z, Z-z1))
    w = np.interp(Z, [.4, .7, 1.02, 1.12, 1.3, 1.5], [.212, .185, .157, .156, .178, .205]); th = np.interp(Z, [.4, .7, 1.02, 1.12, 1.5], [.158, .134, .109, .107, .110])
    body = np.maximum((np.sqrt((X/w)**2+((Y-.012)/th)**2)-1)*np.minimum(w, th), np.maximum(.40-Z, Z-1.5))
    folds = .006*np.sin(np.arctan2(Y, X)*11+Z*3)*np.clip((1.0-Z)/.5, 0, 1)
    d = smin(d, body+folds, .04)
    for sx in (-1, 1):
        sh, el, wr = (sx*.205, .012, 1.465), (sx*.252, .03, 1.09), (sx*.243, -.02, .74)
        arm = smin(capsule(P, sh, el, .056, .046), capsule(P, el, wr, .046, .037), .03)
        d = smin(d, arm, .022)
        d = smin(d, capsule(P, wr, (sx*.238, -.035, .655), .026, .03), .015)
        for k in range(4):
            fx = sx*(.238+(k-1.5)*.0); fy = -.06+k*.019
            d = smin(d, capsule(P, (fx, fy, .645), (fx-sx*.006, fy-.004, .525+.014*abs(k-1.4)), .0092, .0068), .007)
        d = smin(d, capsule(P, (sx*.088, .012, .5), (sx*.09, .015, .06), .062, .05), .02)
        d = smin(d, capsule(P, (sx*.09, .03, .045), (sx*.1, -.12, .035), .045, .036), .02)
    v, f, _, _ = marching_cubes(d, 0, spacing=(res,)*3); return v+lo, f[:, ::-1]

def man_material(coat='#0b0b0d', skin='#a89d92'):
    m = M('man'); g = m.add('ShaderNodeNewGeometry'); sp = m.add('ShaderNodeSeparateXYZ')
    tc = m.add('ShaderNodeTexCoord'); m.ln(tc.outputs['Object'], sp.inputs[0])
    def gt(v):
        k = m.add('ShaderNodeMath', operation='GREATER_THAN'); m.ln(sp.outputs[2], k.inputs[0]); k.inputs[1].default_value = v; return k.outputs[0]
    # skin above collar, or hands (z between .5 and .71 and |x|>.2)
    ab = m.add('ShaderNodeMath', operation='ABSOLUTE'); m.ln(sp.outputs[0], ab.inputs[0])
    xg = m.add('ShaderNodeMath', operation='GREATER_THAN'); m.ln(ab.outputs[0], xg.inputs[0]); xg.inputs[1].default_value = .205
    zl = m.add('ShaderNodeMath', operation='LESS_THAN'); m.ln(sp.outputs[2], zl.inputs[0]); zl.inputs[1].default_value = .715
    zg = gt(.5); a1 = m.add('ShaderNodeMath', operation='MULTIPLY'); m.ln(xg.outputs[0], a1.inputs[0]); m.ln(zl.outputs[0], a1.inputs[1])
    a2 = m.add('ShaderNodeMath', operation='MULTIPLY'); m.ln(a1.outputs[0], a2.inputs[0]); m.ln(zg, a2.inputs[1])
    mx = m.add('ShaderNodeMath', operation='MAXIMUM'); m.ln(a2.outputs[0], mx.inputs[0]); m.ln(gt(1.572), mx.inputs[1])
    r = m.ramp(mx.outputs[0], [(0, srgb(coat)), (1, srgb(skin))]); m.col(r); m.set(Roughness=.62, Specular_IOR_Level=.25)
    return m.m

def man(loc, rot=0, mat=None, res=.0125, name='man'):
    v, f = man_mesh(res); o = mesh_obj(name, v, f, mat or man_material(), smooth=True)
    o.location = loc; o.rotation_euler = (0, 0, rot); return o

def viewer_mesh(res=.011, hair=0, lean=0.):
    """someone sitting, seen from behind. origin at the seat, faces +Y"""
    from skimage.measure import marching_cubes
    lo, hi = np.array([-.36, -.3, 0.]), np.array([.36, .32, .98]); ax = [np.arange(l, h, res) for l, h in zip(lo, hi)]
    P = np.stack(np.meshgrid(*ax, indexing='ij'), -1); hx = lean
    d = smin(ellipsoid(P, (hx, .03, .80), (.076, .096, .098)), ellipsoid(P, (hx, .085, .72), (.052, .06, .07)), .05)
    for sx in (-1, 1): d = smin(d, ellipsoid(P, (hx+sx*.078, .04, .765), (.010, .02, .03)), .01)
    d = smin(d, capsule(P, (0, 0, .5), (hx*.8, .02, .72), .062, .052), .04)
    d = smin(d, capsule(P, (-.165, 0, .515), (.165, 0, .515), .066, .066), .08)
    d = smin(d, ellipsoid(P, (0, .01, .28), (.20, .125, .34)), .06)
    for sx in (-1, 1): d = smin(d, capsule(P, (sx*.205, .0, .50), (sx*.262, .05, .2), .055, .046), .03)
    if hair == 1: d = smin(d, ellipsoid(P, (hx, .005, .79), (.092, .098, .108)), .015); d = smin(d, ellipsoid(P, (hx, -.035, .655), (.085, .055, .13)), .03)
    if hair == 2: d = smin(d, ellipsoid(P, (hx, .012, .822), (.090, .102, .088)), .012)
    if hair == 3: d = smin(d, ellipsoid(P, (hx, -.0, .89), (.045, .045, .04)), .02); d = smin(d, ellipsoid(P, (hx, .01, .81), (.086, .1, .098)), .012)
    v, f, _, _ = marching_cubes(d, 0, spacing=(res,)*3); return v+lo, f[:, ::-1]

def viewer(loc, mat, hair=0, lean=0., scale=1., rot=0.):
    v, f = viewer_mesh(hair=hair, lean=lean); o = mesh_obj('viewer', v, f, mat, smooth=True); o.location = loc; o.scale = (scale,)*3; o.rotation_euler = (0, 0, rot); return o
