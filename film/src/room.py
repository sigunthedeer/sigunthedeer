"""The Room. Seven things change in it. One thing arrives.
usage: python room.py <out.exr> --state N [--man] [--cam wide|door] [--samples S] [--scale P] [--lamp 0/1]"""
import sys, os, math, random, argparse
sys.path.insert(0, os.path.dirname(__file__))
from bl import *

# order of the changes = order in which the narrator names them later
ORDER = ['chair', 'books', 'plant', 'rug', 'painting', 'clock', 'window']
CAM = dict(loc=(0.05, -1.75, 1.32), lens=26)
DOOR = (1.42, 2.27, 2.06)      # x0, x1, height
WIN = (-2.28, -1.12, .92, 2.2)  # x0, x1, z0, z1
Y = 5.0; XW = 3.2; H = 2.72

def wallpaper():
    m = M('wallpaper'); v = m.coord((1, 1, 1))
    sp = m.add('ShaderNodeSeparateXYZ'); m.ln(v, sp.inputs[0])
    add = m.add('ShaderNodeMath', operation='ADD'); m.ln(sp.outputs[0], add.inputs[0]); m.ln(sp.outputs[1], add.inputs[1])
    mu = m.add('ShaderNodeMath', operation='MULTIPLY'); m.ln(add.outputs[0], mu.inputs[0]); mu.inputs[1].default_value = 7.5
    fr = m.add('ShaderNodeMath', operation='FRACT'); m.ln(mu.outputs[0], fr.inputs[0])
    base = m.ramp(fr.outputs[0], [(0, srgb('#5d6b5c')), (.47, srgb('#5d6b5c')), (.5, srgb('#53614f')), (.97, srgb('#53614f')), (1, srgb('#5d6b5c'))])
    n = m.noise(v, 1.3, 9, .65); st = m.ramp(n, [(.3, (.72, .70, .62)), (.62, (1, 1, 1))])
    mx = m.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = .8
    m.ln(base, mx.inputs[6]); m.ln(st, mx.inputs[7]); m.col(mx.outputs[2]); m.set(Roughness=.82, Specular_IOR_Level=.25)
    m.bump(m.noise(v, 90, 3), .12, .002); return m.m

def floor_mat():
    m = M('floor'); v = m.coord((1, 1, 1), rot=(0, 0, math.pi/2))
    b = m.add('ShaderNodeTexBrick'); b.offset = .37; b.inputs['Scale'].default_value = 1
    b.inputs['Brick Width'].default_value = 1.5; b.inputs['Row Height'].default_value = .115; b.inputs['Mortar Size'].default_value = .0022
    b.inputs['Color1'].default_value = srgb('#6d4a2e'); b.inputs['Color2'].default_value = srgb('#4d311d'); b.inputs['Mortar'].default_value = srgb('#150d08')
    m.ln(v, b.inputs['Vector'])
    g = m.noise(m.coord((16, 1.1, 1)), 2.2, 9, .62, .8); gr = m.ramp(g, [(.25, (.55, .5, .46)), (.75, (1.12, 1.1, 1.05))])
    mx = m.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = 1
    m.ln(b.outputs[0], mx.inputs[6]); m.ln(gr, mx.inputs[7]); m.col(mx.outputs[2])
    m.rgh(m.ramp(m.noise(m.coord(), 3, 6), [(.3, (.24,)*3), (.7, (.46,)*3)])); m.bump(b.outputs[1], -.35, .003); return m.m

def rug_mat():
    m = M('rug'); v = m.coord(); sp = m.add('ShaderNodeSeparateXYZ'); m.ln(v, sp.inputs[0])
    def ab(i, k):
        a = m.add('ShaderNodeMath', operation='ABSOLUTE'); m.ln(sp.outputs[i], a.inputs[0])
        d = m.add('ShaderNodeMath', operation='DIVIDE'); m.ln(a.outputs[0], d.inputs[0]); d.inputs[1].default_value = k; return d.outputs[0]
    mxx = m.add('ShaderNodeMath', operation='MAXIMUM'); m.ln(ab(0, 1.42), mxx.inputs[0]); m.ln(ab(1, .98), mxx.inputs[1])
    ring = m.ramp(mxx.outputs[0], [(0, srgb('#6b2420')), (.60, srgb('#7a2b24')), (.605, srgb('#c2a878')), (.63, srgb('#1f2b3d')), (.80, srgb('#26344a')), (.805, srgb('#c2a878')), (.83, srgb('#6b2420'))])
    ring.node.color_ramp.interpolation = 'CONSTANT'
    vo = m.add('ShaderNodeTexVoronoi', feature='F1', distance='MANHATTAN'); vo.inputs['Scale'].default_value = 5.5; vo.inputs['Randomness'].default_value = 0; m.ln(v, vo.inputs['Vector'])
    pat = m.ramp(vo.outputs['Distance'], [(0, (1.9, 1.5, 1.0)), (.16, (1.9, 1.5, 1.0)), (.18, (1, 1, 1)), (.36, (1, 1, 1)), (.38, (.55, .5, .5)), (.5, (1, 1, 1))]); pat.node.color_ramp.interpolation = 'CONSTANT'
    mx = m.add('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = .8
    m.ln(ring, mx.inputs[6]); m.ln(pat, mx.inputs[7]); m.col(mx.outputs[2]); m.set(Roughness=1, Sheen_Weight=.3, Specular_IOR_Level=.05)
    m.bump(m.noise(v, 240, 2), .6, .004); return m.m

def painting_mat():
    """a small house in a dark field, one lit window"""
    import numpy as np
    W, Hh = 720, 480; rng = np.random.default_rng(4)
    from scipy.ndimage import gaussian_filter as gf
    y, x = np.mgrid[0:Hh, 0:W]/Hh
    n = sum(gf(rng.standard_normal((Hh, W)), (s, s*3))*s*1.8 for s in (3, 8, 24, 60))
    sky = np.stack([.30+.32*(y/.62), .33+.25*(y/.62), .36+.10*(y/.62)], -1)*(1+.16*n[..., None])
    hz = .62+.018*np.sin(x*4+1)+.01*np.sin(x*11)
    gnd = np.stack([.16+.12*(y-.6), .17+.10*(y-.6), .09+.05*(y-.6)], -1)*(1+.35*n[..., None])
    im = np.where((y > hz)[..., None], gnd, sky)
    hx, hw, hh = .93, .13, .115
    wall = (abs(x-hx) < hw) & (y < .665) & (y > .665-hh); im[wall] = np.array([.13, .11, .10])*(1+.2*n[wall][:, None])
    ry = .665-hh; roof = (y <= ry) & (y > ry-.085*(1-abs(x-hx)/(hw+.02))); im[roof] = (.07, .06, .06)
    win = (abs(x-hx-.045) < .014) & (abs(y-.612) < .019); im[win] = (1.0, .72, .28)
    for tx, th in ((.34, .27), (.4, .2), (1.22, .24)):
        tr = (abs(x-tx) < .055*np.clip((y-(.66-th))/th, 0, 1)*(1+.5*np.sin(y*90))) & (y < .665); im[tr] = (.05, .065, .05)
    im = np.clip(gf(im, (1.1, 1.1, 0)), 0, 1); brush = gf(rng.standard_normal((Hh, W)), (.8, 4)); im = np.clip(im*(1+.25*brush[..., None]), 0, 1)
    img = bpy.data.images.new('paint', W, Hh); a = np.ones((Hh, W, 4), np.float32); a[..., :3] = im[::-1]; img.pixels.foreach_set(a.ravel()); img.pack()
    m = M('painting'); t = m.add('ShaderNodeTexImage'); t.image = img; tc = m.add('ShaderNodeTexCoord'); m.ln(tc.outputs['Generated'], (mp := m.add('ShaderNodeMapping')).inputs[0])
    mp.inputs['Rotation'].default_value = (math.pi/2, 0, 0); mp.inputs['Scale'].default_value = (1, 1, 1)
    sp = m.add('ShaderNodeSeparateXYZ'); m.ln(tc.outputs['Generated'], sp.inputs[0]); cb = m.add('ShaderNodeCombineXYZ'); m.ln(sp.outputs[0], cb.inputs[0]); m.ln(sp.outputs[2], cb.inputs[1])
    m.ln(cb.outputs[0], t.inputs[0]); m.col(t.outputs[0]); m.set(Roughness=.42, Specular_IOR_Level=.4); return m.m

def plant(loc, rng):
    leaf = M('leaf'); leaf.col(leaf.ramp(leaf.noise(leaf.coord(), 6), [(.3, srgb('#1d3a1c')), (.7, srgb('#3e6a30'))])); leaf.set(Roughness=.38, Specular_IOR_Level=.5)
    pot = plain('pot', '#a8593a', .75, noise=.15); lathe('pot', [(0, 0), (.13, 0), (.175, .3), (.19, .3), (.19, .335), (.165, .335), (.16, .29), (0, .29)], pot, loc)
    soil = plain('soil', '#1c130d', 1); lathe('soil', [(0, .292), (.163, .292)], soil, loc)
    stem = plain('stem', '#4a3a22', .8); V, F = [], []
    for s in range(5):
        a = rng.uniform(0, 6.28); top = Vector((math.cos(a)*rng.uniform(.08, .24), math.sin(a)*rng.uniform(.05, .2), rng.uniform(1.0, 1.55)))
        pts = [Vector((math.cos(a)*.03, math.sin(a)*.03, .28)).lerp(top, t)+Vector((.03*math.sin(t*7+s), .03*math.cos(t*5+s), 0)) for t in [i/10 for i in range(11)]]
        o = tube('stem', pts, .008, stem, 6); o.location = loc
        for i in range(24):
            t = rng.uniform(.28, 1); k = min(int(t*10), 9); p = pts[k].lerp(pts[k+1], t*10-k)
            yaw = rng.uniform(0, 6.28); pit = rng.uniform(-.9, .45); L = rng.uniform(.13, .23)*(1.2-.4*t); W = L*.36
            d = Vector((math.cos(yaw)*math.cos(pit), math.sin(yaw)*math.cos(pit), math.sin(pit))); sd = d.cross(Vector((0, 0, 1))).normalized(); up = sd.cross(d)
            b = len(V); N = 6
            for j in range(N+1):
                u = j/N; w = W*math.sin(math.pi*min(1, u*1.02+.03))**.8*(1-.35*u); c = p+d*(L*(u+.12))-Vector((0, 0, 1))*(L*.45*u*u)
                V += [c-sd*w*.5+up*w*.16, c, c+sd*w*.5+up*w*.16]
            for j in range(N):
                q = b+j*3; F += [(q, q+1, q+4, q+3), (q+1, q+2, q+5, q+4)]
    o = mesh_obj('leaves', V, F, leaf.m, True); o.location = loc

def books_row(x_front, y0, y1, z, rng, depth, fill=1.0):
    pal = ['#6e2b24', '#24384f', '#3d4a35', '#8a6a3a', '#2b2622', '#7d7566', '#4b2f45', '#a38d63', '#38444b', '#5a1f1f', '#c0b391', '#1f3a37']
    y = y0
    while y < y1-.02:
        w = rng.uniform(.018, .052); h = rng.uniform(.19, .285); d = rng.uniform(.14, .2)
        if y+w > y0+(y1-y0)*fill: break
        tilt = rng.uniform(-.012, .012)
        c = rng.choice(pal); mt = bpy.data.materials.get('bk'+c) or plain('bk'+c, c, .6, noise=.12, nscale=20)
        box('book', (x_front+d/2, y+w/2, z+h/2), (d, w*.95, h), mt, .003, (tilt, 0, 0))
        if rng.random() < .55:
            g = bpy.data.materials.get('gold') or plain('gold', '#b8975a', .35, .8)
            for zz in (.2, .78): box('band', (x_front+.0002, y+w/2, z+h*zz), (.0016, w*.9, .006), g, 0, (tilt, 0, 0))
        y += w+rng.uniform(0, .002)

def build(gone=(), with_man=False, lamp=1., night=1., hall=1., man_y=6.45):
    gone = set(gone); wp = wallpaper(); trim = plain('trim', '#cfc6b2', .5, noise=.05, bump=.05); ceil = plain('ceil', '#b9b3a4', .9, noise=.06, nscale=2)
    fl = floor_mat(); dark = wood('dwood', '#2a170c', '#5a3820', 1, .35); darkz = wood('dwoodz', '#2a170c', '#5a3820', 1, .35, 'Z'); darky = wood('dwoody', '#2a170c', '#5a3820', 1, .35, 'Y')
    # shell
    y0 = -2.2
    mesh_obj('floor', [(-XW, y0, 0), (XW, y0, 0), (XW, Y+3.4, 0), (-XW, Y+3.4, 0)], [(0, 1, 2, 3)], fl)
    mesh_obj('ceil', [(-XW, y0, H), (XW, y0, H), (XW, Y+.12, H), (-XW, Y+.12, H)], [(3, 2, 1, 0)], ceil)
    for x in (-XW, XW): mesh_obj('side', [(x, y0, 0), (x, Y+.02, 0), (x, Y+.02, H), (x, y0, H)], [(0, 1, 2, 3)], wp)
    mesh_obj('front', [(-XW, y0, 0), (XW, y0, 0), (XW, y0, H), (-XW, y0, H)], [(0, 1, 2, 3)], wp)
    def wall(x0, x1, z0, z1):
        o = box('bw', ((x0+x1)/2, Y+.06, (z0+z1)/2), (x1-x0, .12, z1-z0), wp, 0)
        # keep pattern continuous in object space
        o.data.transform(Matrix.Translation(((x0+x1)/2, 0, (z0+z1)/2))); o.location = (0, Y+.06, 0)
    dx0, dx1, dh = DOOR; wx0, wx1, wz0, wz1 = WIN
    if 'window' in gone: wall(-XW, dx0, 0, H)
    else:
        wall(-XW, wx0, 0, H); wall(wx1, dx0, 0, H); wall(wx0, wx1, 0, wz0); wall(wx0, wx1, wz1, H)
    wall(dx1, XW, 0, H); wall(dx0, dx1, dh, H)
    # trims
    for a, b in ((-XW, dx0-.09), (dx1+.09, XW)): box('base', ((a+b)/2, Y-.011, .07), (b-a, .022, .14), trim, .005)
    for s in (-1, 1): box('base', (s*(XW-.011), (y0+Y)/2, .07), (.022, Y-y0, .14), trim, .005); box('crown', (s*(XW-.03), (y0+Y)/2, H-.035), (.06, Y-y0, .07), trim, .02)
    box('crown', (0, Y-.03, H-.035), (2*XW, .06, .07), trim, .02)
    for x in (dx0-.045, dx1+.045): box('frame', (x, Y-.018, dh/2+.02), (.09, .05, dh+.04), trim, .008)
    box('frame', ((dx0+dx1)/2, Y-.02, dh+.055), (dx1-dx0+.2, .056, .11), trim, .008)
    # hallway
    hw = plain('hallwall', '#4d5349', .9, noise=.1, nscale=1.5)
    for x, k in ((dx0-.12, 0), (dx1+.12, 1)): mesh_obj('hw', [(x, Y+.12, 0), (x, Y+3.4, 0), (x, Y+3.4, H), (x, Y+.12, H)], [(0, 1, 2, 3)], hw)
    mesh_obj('hend', [(dx0-.12, Y+3.4, 0), (dx1+.12, Y+3.4, 0), (dx1+.12, Y+3.4, H), (dx0-.12, Y+3.4, H)], [(0, 1, 2, 3)], hw)
    mesh_obj('hc', [(dx0-.12, Y+.12, H-.2), (dx1+.12, Y+.12, H-.2), (dx1+.12, Y+3.4, H-.2), (dx0-.12, Y+3.4, H-.2)], [(3, 2, 1, 0)], hw)
    box('door', (dx1+.02, Y+.55, dh/2), (.042, .83, dh-.01), plain('doorp', '#a49b86', .55, noise=.05), .004, (0, 0, -.06))
    if hall: h = area('hall', (1.85, Y+2.2, 2.45), (0, 0, 0), .3, 7*hall, (.60, .76, 1.0)); h.rotation_euler = (Vector((1.85, Y+3.4, 1.2))-h.location).to_track_quat('-Z', 'Y').to_euler(); h.data.spread = math.radians(120)
    # window
    if 'window' not in gone:
        cx, cz, w, h = (wx0+wx1)/2, (wz0+wz1)/2, wx1-wx0, wz1-wz0
        for x in (wx0-.04, wx1+.04): box('wf', (x, Y-.015, cz), (.08, .05, h+.16), trim, .008)
        for z in (wz0-.04, wz1+.04): box('wf', (cx, Y-.015, z), (w+.16, .05, .08), trim, .008)
        box('sill', (cx, Y-.06, wz0-.02), (w+.24, .15, .035), trim, .008); box('mul', (cx, Y+.06, cz), (.035, .04, h), trim, .004); box('mul', (cx, Y+.06, cz+.1), (w, .04, .035), trim, .004)
        # night outside: gradient sky + bare tree + moon
        sky = M('sky'); g = sky.coord((1, 1, 1), 'Generated'); sp = sky.add('ShaderNodeSeparateXYZ'); sky.ln(g, sp.inputs[0])
        sky.ln(sky.ramp(sp.outputs[2], [(.18, (.30, .36, .46)), (.42, (.10, .17, .32)), (.8, (.02, .045, .12))]), sky.bsdf.inputs['Emission Color']); sky.set(Base_Color=(0, 0, 0, 1), Emission_Strength=.30*night)
        mesh_obj('sky', [(-9, Y+7, -2), (3, Y+7, -2), (3, Y+7, 7), (-9, Y+7, 7)], [(0, 1, 2, 3)], sky.m)
        bark = plain('bark', '#050608', 1); rng = random.Random(11)
        def branch(p, d, L, r, n):
            if n == 0 or r < .003: return
            q = p+d*L; tube('br', [p, p.lerp(q, .5)+Vector((rng.uniform(-.05, .05)*L, 0, rng.uniform(-.05, .05)*L)), q], r, bark, 5)
            for _ in range(2 if n > 1 else 1)[:3] if False else range(rng.choice((2, 2, 3))):
                e = d.copy(); e.rotate(Euler((rng.uniform(-.3, .3), rng.uniform(-.75, .75), 0))); branch(q, e.normalized(), L*rng.uniform(.62, .85), r*.62, n-1)
        branch(Vector((-2.95, Y+4.2, -1.1)), Vector((.03, 0, 1)), 1.6, .062, 8)
        moon = area('moon', (-3.9, Y+3.2, 3.9), (0, 0, 0), .5, 330*night, (.50, .68, 1.0)); moon.rotation_euler = (Vector((.5, 2.0, 0))-moon.location).to_track_quat('-Z', 'Y').to_euler()
        # curtains
        cur = fabric('curtain', '#8d8265', 200)
        for x0_, x1_ in ((wx0-.24, wx0+.13), (wx1-.13, wx1+.24)):
            V, F = [], []; N, K = 60, 14
            for j in range(K+1):
                for i in range(N+1):
                    u, t = i/N, j/K; V.append((x0_+(x1_-x0_)*u, Y-.115+.032*math.sin(u*34+.6*math.sin(t*3))*(.55+.45*(1-t)), .12+(wz1+.13-.12)*t))
            for j in range(K):
                for i in range(N): q = j*(N+1)+i; F.append((q, q+1, q+N+2, q+N+1))
            o = mesh_obj('curt', V, F, cur, True); o.modifiers.new('so', 'SOLIDIFY').thickness = .004
        tube('rod', [(wx0-.33, Y-.115, wz1+.15), (wx1+.33, Y-.115, wz1+.15)], .011, plain('brass', '#7d6234', .3, 1))
    # painting
    if 'painting' not in gone:
        px, pz, pw, ph = .32, 1.66, .96, .64; gold = plain('pframe', '#7e6234', .4, .75, noise=.25, nscale=30, bump=.2)
        for dx, dz, sx, sz in ((0, ph/2+.03, pw+.14, .07), (0, -ph/2-.03, pw+.14, .07), (pw/2+.035, 0, .07, ph+.06), (-pw/2-.035, 0, .07, ph+.06)): box('pf', (px+dx, Y-.022, pz+dz), (sx, .044, sz), gold, .012)
        o = box('canvas', (px, Y-.012, pz), (pw, .01, ph), painting_mat(), 0)
    # clock
    if 'clock' not in gone:
        cx, cz = 2.74, 1.86
        for prof, mt in (([(0, 0), (.185, 0), (.195, .02), (.195, .045), (.178, .052), (.170, .036)], plain('crim', '#33200f', .35)), ([(0, .03), (.171, .03)], plain('cface', '#e9e2cc', .6))):
            o = lathe('ck', prof, mt, (cx, Y, cz), 64); o.rotation_euler = (math.pi/2, 0, 0)
        ink = plain('ink', '#111111', .6)
        for k in range(12):
            a = k*math.pi/6; box('tk', (cx+math.sin(a)*.145, Y-.034, cz+math.cos(a)*.145), (.007 if k % 3 else .012, .003, .026 if k % 3 else .036), ink, 0, (0, a, 0))
        for a, L, w in ((math.radians(97), .085, .013), (math.radians(77), .128, .008)): box('hd', (cx+math.sin(a)*L/2, Y-.038, cz+math.cos(a)*L/2), (w, .003, L), ink, 0, (0, a, 0))
    # sideboard + things on it
    sb = (.32, 4.74); box('sb', (sb[0], sb[1], .46), (1.56, .44, .62), dark, .012)
    for x in (-.39, 0, .39): box('sbd', (sb[0]+x*1.29, sb[1]-.225, .46), (.485, .018, .56), dark, .008); 
    br = plain('knob', '#8d6f3d', .3, 1)
    for x in (-.32, .19, .30): o = lathe('kn', [(0, .028), (.012, .024), (.014, .012), (.005, 0)], br, (sb[0]+x, sb[1]-.234, .5), 16); o.rotation_euler = (math.pi/2, 0, 0)
    for x in (-.7, .7):
        for y in (-.16, .16): lathe('leg', [(0, 0), (.014, 0), (.024, .15), (0, .15)], dark, (sb[0]+x, sb[1]+y, 0), 16)
    box('radio', (.82, 4.72, .865), (.34, .17, .19), wood('rw', '#4a2712', '#7d4a24', 1.4, .3), .02); box('rg', (.77, 4.633, .865), (.2, .006, .145), fabric('rgf', '#b39a68', 400), .004)
    o = lathe('dial', [(0, .02), (.022, .018), (.024, 0)], br, (.925, 4.634, .89), 24); o.rotation_euler = (math.pi/2, 0, 0)
    lathe('vase', [(0, 0), (.045, 0), (.075, .07), (.07, .14), (.03, .2), (.028, .235), (.04, .25), (.03, .245), (.02, .2), (0, .19)], plain('vase', '#2f4c55', .16, spec=.6), (.02, 4.74, .77))
    cream = plain('cream', '#d9cba6', .8)
    lathe('tlb', [(0, 0), (.06, 0), (.062, .015), (.018, .03), (.03, .1), (.014, .2), (.01, .27)], br, (-.28, 4.74, .77))
    sh = M('shade2'); sh.set(Base_Color=srgb('#e6cf9a'), Roughness=.9, Transmission_Weight=0, Emission_Color=(1, .58, .22, 1), Emission_Strength=1.55*lamp)
    lathe('tls', [(.125, .235), (.075, .4)], sh.m, (-.28, 4.74, .77)); 
    if lamp: point('tl', (-.28, 4.74, 1.09), 9*lamp, (1, .60, .28), .03)
    # rug, table
    if 'rug' not in gone: o = box('rug', (.08, 2.55, .008), (2.84, 1.96, .016), rug_mat(), .005)
    tx, ty = .42, 2.62; box('tt', (tx, ty, .405), (1.06, .56, .035), dark, .012)
    for x in (-.46, .46):
        for y in (-.21, .21): lathe('tleg', [(0, 0), (.013, 0), (.022, .39), (0, .39)], dark, (tx+x, ty+y, 0), 16)
    lathe('cup', [(0, 0), (.026, 0), (.038, .03), (.041, .08), (.038, .08), (.034, .03), (0, .012)], plain('cup', '#d8d2c2', .2, spec=.6), (tx+.24, ty-.06, .4235)); lathe('tea', [(0, .066), (.038, .066)], plain('tea', '#2a1207', .05), (tx+.24, ty-.06, .4235))
    lathe('saucer', [(0, 0), (.04, 0), (.074, .012), (.072, .015), (.04, .004), (0, .004)], plain('cup2', '#d8d2c2', .2, spec=.6), (tx+.24, ty-.06, .4225))
    box('tb', (tx-.18, ty+.02, .438), (.24, .165, .03), plain('tb', '#39424f', .55, noise=.1), .003, (0, 0, .3)); box('tb2', (tx-.17, ty+.02, .4645), (.19, .13, .022), plain('tb2', '#83321f', .55, noise=.1), .003, (0, 0, -.12))
    # armchair (left), turned toward the viewer
    ch = fabric('chair', '#3f8068' if 'chair' not in gone else '#a8452a', 220); par = bpy.data.objects.new('ch', None); link(par)
    parts = [cushion('seat', (0, -.03, .36), (.62, .66, .2), ch, .012), cushion('seat2', (0, -.05, .475), (.56, .62, .15), ch, .012), cushion('back', (0, .31, .72), (.66, .2, .78), ch, .014, (-.17, 0, 0)),
             cushion('armL', (-.39, -.02, .45), (.17, .74, .42), ch, .01), cushion('armR', (.39, -.02, .45), (.17, .74, .42), ch, .01)]
    for x in (-.36, .36):
        for y in (-.32, .3): parts.append(lathe('cl', [(0, 0), (.015, 0), (.027, .26), (0, .26)], dark, (x, y, 0), 16))
    for o in parts: o.parent = par
    par.location = (-1.72, 3.2, 0); par.rotation_euler = (0, 0, math.radians(38)); par.scale = (1.12,)*3
    # floor lamp
    lx, ly = -2.62, 3.95; lathe('lb', [(0, 0), (.15, 0), (.15, .018), (.02, .035), (.012, .06), (.012, 1.52)], br, (lx, ly, 0))
    s1 = M('shade'); s1.set(Base_Color=srgb('#e8d3a0'), Roughness=.9, Emission_Color=(1, .60, .25, 1), Emission_Strength=2.1*lamp); lathe('ls', [(.235, 1.36), (.15, 1.68)], s1.m, (lx, ly, 0), 64)
    if lamp: point('fl', (lx, ly, 1.53), 38*lamp, (1, .62, .30), .05)
    if 'plant' not in gone: plant((-.86, 4.55, 0), random.Random(5))
    # bookcase, right wall
    bx, by0, by1, bh = XW-.27, 2.35, 4.25, 2.12
    for y in (by0, by1): box('bs', (bx+.13, y, bh/2), (.27, .028, bh), darkz, .004)
    box('bsb', (XW-.008, (by0+by1)/2, bh/2), (.012, by1-by0, bh), darkz, 0); zs = [.1, .47, .84, 1.21, 1.58]
    for z in zs+[bh]: box('bsh', (bx+.13, (by0+by1)/2, z-.013), (.26, by1-by0, .026), darky, .004)
    rng = random.Random(21)
    for i, z in enumerate(zs):
        for a, b, f in ((by0+.02, (by0+by1)/2-.08, .97), ((by0+by1)/2-.05, by1-.02, .82)):
            st = rng.getstate()
            if 'books' in gone and i in (2, 3): rng.seed(100+i); continue
            books_row(bx+.02, a, b, z, rng, .2, f)
    lathe('globe', [(0, 0), (.05, 0), (.05, .01), (.008, .02), (.008, .05)]+[(.085*math.sin(t*math.pi/12), .135-.085*math.cos(t*math.pi/12)) for t in range(1, 13)], plain('globe', '#4c6a72', .35, noise=.4, nscale=25), (bx+.13, by1-.25, bh))
    # small frames on left wall
    for y, z, s in ((2.6, 1.62, .3), (3.15, 1.5, .22), (3.12, 1.82, .2)): box('lf', (-XW+.012, y, z), (.024, s, s*1.25), dark, .005); box('lp', (-XW+.02, y, z), (.012, s*.74, s*.95), cream, 0)
    # low fill, as if from a tv behind the camera
    area('fill', (0, -1.9, 2.0), (math.radians(76), 0, 0), 1.8, 16*lamp+1.5, (1.0, .80, .58))
    k = area('key2', (.9, .2, 2.5), (0, 0, 0), .5, 34*lamp, (1.0, .70, .40)); k.rotation_euler = (Vector((3.0, 4.0, .9))-k.location).to_track_quat('-Z', 'Y').to_euler(); k.data.spread = math.radians(110)
    if with_man: man((2.02, man_y, 0), rot=-.16)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--state', type=int, default=0); ap.add_argument('--man', action='store_true')
    ap.add_argument('--cam', default='wide'); ap.add_argument('--samples', type=int, default=256); ap.add_argument('--res', type=int, default=1920); ap.add_argument('--lamp', type=float, default=1.); ap.add_argument('--threads', type=int, default=0); ap.add_argument('--clay', action='store_true')
    a = ap.parse_args(); s = reset((a.res, a.res//2), a.samples)
    if a.threads: s.render.threads_mode = 'FIXED'; s.render.threads = a.threads
    build(ORDER[:a.state], a.man, a.lamp)
    if a.clay: s.view_layers[0].material_override = plain('clay', '#8c8c8c', .9)
    L = CAM['loc']; c = camera(L, (L[0], 10, L[2]), CAM['lens'])
    if a.cam == 'door':  # same eye point, narrower view: an exact optical crop of the wide frame
        tx, tz = 1.99, 1.40; k = 4.2; dy = 1/(CAM['lens']/36); c.data.lens = CAM['lens']*k
        d = 6.45-L[1]; c.data.shift_x = (tx-L[0])/d*CAM['lens']*k/36; c.data.shift_y = (tz-L[2])/d*CAM['lens']*k/36
    render(a.out)
