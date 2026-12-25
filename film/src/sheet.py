"""contact sheet: python sheet.py out.png t1 t2 ..."""
import sys, time; from film import *
ims = []
for t in map(float, sys.argv[2:]):
    s = time.time(); f = frame(int(t*FPS))[60:1020]; ims.append(cv2.resize(f, (960, 480), interpolation=cv2.INTER_AREA)); print(f'{t:.1f}s {time.time()-s:.2f}', end='  ')
if len(ims) % 2: ims.append(ims[0]*0)
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(ims[i:i+2]) for i in range(0, len(ims), 2)])[..., ::-1]); print()
