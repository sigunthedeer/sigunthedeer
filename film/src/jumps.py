"""list sudden frame-to-frame jumps in the rendered chunks, next to the cuts that are meant to be there"""
import subprocess, glob, numpy as np, film as F
W, H = 160, 90; fr = {}
for p in sorted(glob.glob(f'{F.WORK}/frames/?????.mkv')):
    a = int(p[-9:-4]); r = subprocess.run(['ffmpeg', '-v', 'error', '-threads', '1', '-i', p, '-vf', f'scale={W}:{H}:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    x = np.frombuffer(r, np.uint8).reshape(-1, H, W).astype(np.float32); [fr.__setitem__(a+i, f) for i, f in enumerate(x)]
want = [('lamp', F.LAMP), ('cut', F.CUT_B1)]+[(f'pop{i}', p) for i, p in enumerate(F.POP)]+[('dark', F.B('b12')+.25), ('gone', F.GONE), ('black', F.B('c10')+6.7), ('e4', F.B('e4')+1.5), ('unmake', F.A('f1')-.9), ('clayoff', F.beats()['lamp']+.25), ('title', F.E0), ('room', F.E0+10.9), ('off', F.E0+14.6)]
m = {i: max(np.abs(fr[i]-fr[i-1]).mean(), np.percentile(np.abs(fr[i]-fr[i-1]), 99.5)/8) for i in sorted(fr) if i-1 in fr}; seen, odd = set(), []
for i, v in m.items():      # a jump is a change much larger than its neighbours
    near = np.median([m[j] for j in range(i-6, i+7) if j in m and j != i])
    if v > 1.4 and v > 2.4*near+.4:
        n = min(want, key=lambda k: abs(k[1]*24-i)); (seen.add(n[0]) if abs(n[1]*24-i) < 14 else odd.append((i, round(i/24, 2), round(float(v), 1))))
print(len(fr), 'of', F.TOTAL, 'frames; planned cuts seen:', sorted(seen)); print('unplanned:', odd or 'none')
