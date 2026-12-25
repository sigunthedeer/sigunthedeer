"""Rooms inside screens inside rooms. The screen always occupies the same rectangle of the frame,
so any room can be placed inside any other. usage: nested.py <out prefix> --level N [--tight] [--matte]"""
import sys, os, math, random, argparse
sys.path.insert(0, os.path.dirname(__file__))
from bl import *
# screen rect in frame fractions (2:1 frame, 2:1 screen)
SW, SCX, SCY = .30, .5, .455
CY, LENS = -4.2, 30.    # camera distance from screen plane (y=0), lens
FW = -CY*36/LENS        # frame width in metres at the screen plane
W = SW*FW; Hs = W/2     # physical screen size
CZ = 1.25; SZ = CZ+(.5-SCY)*FW/2

def screen(matte, col=(.62, .72, .80), power=1.):
    if matte: m = emit('screen', (1, 1, 1), 1.)
    else:       # lights the room, but is black to the camera: the picture is laid in later
        k = M('screen'); k.set(Base_Color=(0, 0, 0, 1), Specular_IOR_Level=0, Roughness=1, Emission_Color=(*col, 1)); lp = k.add('ShaderNodeLightPath'); mm = k.add('ShaderNodeMath', operation='MULTIPLY_ADD')
        k.ln(lp.outputs['Is Camera Ray'], mm.inputs[0]); mm.inputs[1].default_value = -2.2*power; mm.inputs[2].default_value = 2.2*power; k.ln(mm.outputs[0], k.bsdf.inputs['Emission Strength']); m = k.m
    mesh_obj('screen', [(-W/2, 0, SZ-Hs/2), (W/2, 0, SZ-Hs/2), (W/2, 0, SZ+Hs/2), (-W/2, 0, SZ+Hs/2)], [(0, 1, 2, 3)], m)

def shell(wall, floor, ceil, w=5.6, h=2.6, back=.5, front=-5.2):
    x = w/2
    mesh_obj('f', [(-x, front, 0), (x, front, 0), (x, back, 0), (-x, back, 0)], [(0, 1, 2, 3)], floor)
    mesh_obj('c', [(-x, front, h), (x, front, h), (x, back, h), (-x, back, h)], [(3, 2, 1, 0)], ceil)
    mesh_obj('b', [(-x, back, 0), (x, back, 0), (x, back, h), (-x, back, h)], [(0, 1, 2, 3)], wall)
    for s in (-x, x): mesh_obj('s', [(s, front, 0), (s, back, 0), (s, back, h), (s, front, h)], [(0, 1, 2, 3)], wall)

def bezel(mat, t=.03, d=.06, extra=0):
    for x, z, a, b in ((0, SZ+Hs/2+t/2, W+2*t, t), (0, SZ-Hs/2-t/2-extra/2, W+2*t, t+extra), (-W/2-t/2, SZ, t, Hs+2*t), (W/2+t/2, SZ, t, Hs+2*t)): box('bz', (x, d/2+.004, z), (a, d, b), mat, .003)
    box('bk', (0, .05, SZ), (W, .03, Hs), mat, 0)

def seat(y, mat, w=.74, h=.92, x=0., legs=None):
    cushion('sb', (x, y-.12, h/2+.12), (w, .2, h-.1), mat, .01); 
    for s in (-1, 1): cushion('sa', (x+s*(w/2+.02), y+.2, .42), (.15, .72, .44), mat, .008)
    cushion('ss', (x, y+.2, .36), (w, .6, .2), mat, .008)

def room(level, matte=False):
    import room as R
    blk = plain('blk', '#0b0b0c', .35); skin = plain('hs', '#1b1512', .8); P = 1.
    if level == 0:   # an ordinary living room
        shell(R.wallpaper(), R.floor_mat(), plain('c', '#a9a496', .9)); bezel(blk)
        box('st', (0, .1, .27), (2.1, .42, .46), wood('w', '#2a170c', '#5a3820'), .012); box('ft', (0, .02, SZ-Hs/2-.06), (.1, .1, .1), blk, .01)
        seat(-1.75, fabric('sofa', '#4b5560', 200), w=1.5, h=.86); viewer((.06, -1.62, .43), plain('sh', '#2b2f36', .9), 2, .02)
        viewer
        lathe('v', [(0, 0), (.06, 0), (.09, .1), (.05, .22), (.06, .25)], plain('v', '#7a4a34', .4), (-1.35, .12, .5)); R.plant((1.75, -.1, 0), random.Random(8))
        point('l', (-2.2, -.3, 1.5), 5, (1, .6, .3), .12)
    if level == 1:   # 1974
        pan = wood('panel', '#4a2a12', '#8a5426', .7, .38, 'Z'); shell(pan, plain('carpet', '#7a4a1c', 1, noise=.3, nscale=60, bump=.6), plain('c', '#b7a684', .95))
        for i in range(-13, 14): box('gr', (i*.21, .492, 1.3), (.012, .02, 2.6), plain('gr', '#1f1007', .8), 0)
        cas = wood('crt', '#3a1f0e', '#6e4020', 1., .3); bezel(blk, .04, .07); box('cs', (0, .2, SZ), (W+.62, .34, Hs+.3), cas, .03)
        for z in range(9): box('gl', (W/2+.19, .02, SZ-Hs/2+.08+z*.05), (.16, .02, .012), plain('gg', '#b79a62', .5), 0)
        o = lathe('kn', [(0, .05), (.03, .045), (.036, 0)], plain('kk', '#c9b78c', .3, .6), (W/2+.19, .02, SZ+Hs/2-.02)); o.rotation_euler = (math.pi/2, 0, 0)
        for s in (-1, 1): tube('ant', [(0, .2, SZ+Hs/2+.15), (s*.34, .2, SZ+Hs/2+.62)], .005, plain('chr', '#cccccc', .2, 1)); box('lg', (s*.7, .2, .22), (.05, .05, .44), cas, .01)
        box('ut', (0, .2, .42), (W+.7, .4, .05), cas, .01)
        seat(-1.7, fabric('ch', '#a3581c', 160), w=.8, h=.9); viewer((-.02, -1.58, .45), plain('sh', '#5a4a22', .9), 1, -.02)
        point('l', (2.1, -.2, 1.7), 7, (1, .5, .2), .15); lathe('sh', [(.2, 1.55), (.12, 1.85)], emit('e', (1, .45, .15), 1.6), (2.1, -.2, 0))
    if level == 2:   # night shift
        con = plain('ow', '#9aa3a3', .8, noise=.06, nscale=2); shell(con, plain('lino', '#4b5554', .25, noise=.1), plain('c', '#a5abab', .95), w=7, h=2.5); bezel(blk, .025, .05)
        box('desk', (0, -.1, .62), (3.2, .8, .04), plain('dk', '#c5c3bb', .4), .006); box('arm', (0, .06, .75), (.08, .08, .3), blk, .01)
        for s in (-1, 1):
            box('m2', (s*1.18, .06, SZ-.05), (.78, .04, .46), blk, .01); mesh_obj('ms', [(s*1.18-.37, .035, SZ-.26), (s*1.18+.37, .035, SZ-.26), (s*1.18+.37, .035, SZ+.16), (s*1.18-.37, .035, SZ+.16)], [(0, 1, 2, 3)], emit('ms', (.05, .16, .12), 0 if matte else .5))
            box('pc', (s*1.25, .0, .3), (.22, .5, .5), blk, .01)
        for i in range(6): box('cab', (-3.1+.0*i, -.2-i*.5, .9), (.5, .46, 1.8), plain('cb', '#5d6667', .45, .3), .01)
        box('kb', (0, -.33, .65), (.46, .15, .02), blk, .005); lathe('mug', [(0, 0), (.04, 0), (.04, .1), (.036, .1), (.036, .01)], plain('mg', '#d8d8d0', .3), (.42, -.3, .64))
        cushion('cb', (0, -1.42, .78), (.5, .1, .62), plain('cc', '#15181a', .8)); cushion('cs', (0, -1.15, .46), (.52, .5, .1), plain('cc', '#15181a', .8)); lathe('cp', [(.03, 0), (.03, .42)], blk, (0, -1.2, 0))
        viewer((0, -1.22, .47), plain('sh', '#39424a', .9), 1, 0)
        area('tube', (1.9, -1.5, 2.48), (0, 0, 0), 1.2, 7, (.72, .95, .92), .12)
    if level == 3:   # an audience
        dk = plain('bw', '#1c1013', .95); shell(dk, dk, plain('c', '#0b0809', 1), w=8.5, h=3.2, back=.25, front=-6); bezel(blk, .015, .04)
        red = fabric('cur', '#6d1016', 120); N, K = 150, 6
        for s in (-1, 1):
            V, F = [], []
            for j in range(K+1):
                for i in range(N+1): u = i/N; V.append((s*(W/2+.14+u*3.2), .12+.05*math.sin(u*120), j/K*3.2))
            for j in range(K):
                for i in range(N): q = j*(N+1)+i; F.append((q, q+1, q+N+2, q+N+1))
            mesh_obj('cu', V, F, red, True)
        rng = random.Random(3); st = fabric('st', '#5b1518', 150)
        for r, y in enumerate((-.95, -1.62, -2.32)):
            for i in range(-6, 7):
                x = i*.56+(.28 if r % 2 else 0); z = -.12-.13*(2-r) if False else -.30+.0*r
                cushion('s', (x, y-.12, .42+z+.1), (.48, .1, .72), st)
                if (r, i) == (1, 2) or rng.random() < .16: continue
                viewer((x, y, .34+z), plain('sh%d' % rng.randrange(5), rng.choice(['#2b2422', '#1f252c', '#33291f']), .9), rng.choice((0, 1, 2, 2, 3)), rng.uniform(-.03, .03), rng.uniform(.92, 1.03))
        P = 2.2
    if level == 4:   # a cell
        con = plain('con', '#5a5a58', .9, noise=.25, nscale=1.7, bump=.3); shell(con, plain('cf', '#3b3b3a', .35, noise=.3, nscale=2), con, w=4.4, h=3.4, back=.35, front=-5); bezel(blk, .05, .12)
        rng = random.Random(2)
        for i in range(14):
            x0 = rng.uniform(-.7, .7); x1 = x0+rng.uniform(-.9, .9); tube('cab', [(x0, .1, SZ+Hs/2), (x0+.02, .16, SZ+Hs/2+.35), ((x0+x1)/2, .28, 2.7), (x1, .3, 3.4)], rng.uniform(.008, .022), blk)
        ch = plain('mt', '#2b2d2e', .4, .8)
        for s in (-1, 1): tube('l', [(s*.2, -1.75, .0), (s*.2, -1.78, .95)], .012, ch); tube('l', [(s*.2, -1.35, 0), (s*.2, -1.35, .45)], .012, ch)
        box('cs', (0, -1.55, .45), (.42, .42, .02), ch); box('cb', (0, -1.775, .82), (.42, .015, .2), ch); viewer((0, -1.56, .45), plain('sh', '#8d8a80', .9), 0, 0)
    if level == 5:   # the first room again. he is facing you
        shell(R.wallpaper(), R.floor_mat(), plain('c', '#a9a496', .9)); bezel(blk)
        box('st', (0, .1, .27), (2.1, .42, .46), wood('w', '#2a170c', '#5a3820'), .012); box('ft', (0, .02, SZ-Hs/2-.06), (.1, .1, .1), blk, .01)
        seat(-1.55, fabric('ch5', '#a8452a', 200), w=.72, h=.88); viewer((0, -1.43, .43), plain('sh', '#2b2f36', .9), 2, 0)
        if not matte: man((.86, -1.75, 0), rot=.22)
        else: man((.86, -1.75, 0), rot=.22, mat=blk)
        area('f', (1.6, -4.6, 2.2), (math.radians(65), 0, math.radians(12)), .8, 7, (.8, .85, 1.0))
    amb = {0: (12, (1, .74, .48)), 1: (12, (1, .62, .34)), 2: (6, (.7, .95, .95)), 3: (9, (1, .5, .4)), 4: (9, (.85, .95, 1)), 5: (9, (.8, .85, 1))}[level]
    area('amb', (0, -4.9, 2.3), (math.radians(68), 0, 0), 2.6, *amb)   # what little light the rest of the house gives
    if level == 3:
        for s_ in (-1, 1): k = area('cl', (s_*2.6, -.5, .15), (0, 0, 0), .3, 10, (1, .45, .3)); k.rotation_euler = (Vector((s_*2.2, .1, 2.2))-k.location).to_track_quat('-Z', 'Y').to_euler()
    if level == 4: point('bulb', (1.35, -.9, 2.95), 26, (1, .86, .66), .04)
    screen(matte, power=P if not matte else 1)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--level', type=int); ap.add_argument('--tight', action='store_true'); ap.add_argument('--matte', action='store_true')
    ap.add_argument('--samples', type=int, default=96); ap.add_argument('--res', type=int, default=1920); ap.add_argument('--threads', type=int, default=0); a = ap.parse_args()
    s = reset((a.res, a.res//2), a.samples)
    if a.threads: s.render.threads_mode = 'FIXED'; s.render.threads = a.threads
    room(a.level, a.matte)
    if a.matte:
        for o in list(bpy.data.objects):
            if o.type == 'LIGHT': bpy.data.objects.remove(o)
        k = M('hold'); k.set(Base_Color=(0, 0, 0, 1), Specular_IOR_Level=0, Roughness=1); 
        for o in bpy.data.objects:
            if o.type in ('MESH', 'CURVE') and o.name != 'screen': o.data.materials.clear(); o.data.materials.append(k.m)
        s.cycles.max_bounces = 0; s.cycles.use_denoising = False; s.cycles.samples = 32
    k = 2.3 if a.tight else 1.; c = camera((0, CY, CZ), (0, 0, CZ), LENS*k)
    if a.tight: c.data.shift_y = (SZ-CZ)/FW*k*1.0
    render(a.out)
