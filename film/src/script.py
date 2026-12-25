"""The narration, and the clock everything else runs on.
Each line: (id, text, silence after it in seconds). Real durations come from audio/vo/<id>.wav when present."""
import os, json, wave
FPS = 24
WORK = os.environ.get('FILM_WORK') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work')
LINES = [
 # the room
 ('a1', "This is a room.", 1.0),
 ('a2', "Take a good look at it. I'm going to ask you about it later.", 1.7),
 ('a3', "While you're looking, hold out one arm, and find your thumbnail. That's how much of the world you see in focus. Just that. The rest is mostly blur. You've never noticed, because every time you check on something, it turns sharp.", 1.8),
 ('a4', "Computers do this too. It's called foveated rendering. You draw the part that's being looked at, and you fake the rest. It saves power.", 1.9),
 ('a5', "Your eyes also jump. About three times a second, all day long. And while they're moving, you're practically blind. You ought to see a smear. You don't. Your brain cuts it out, and closes the gap.", 1.6),
 ('a6', "So you've been watching an edited version. Nobody told you there were cuts.", 1.8),
 ('a7', "Now. The room.", 1.1),
 ('a8', "What changed?", 4.0),
 # the answer
 ('b1', "This is how it looked a minute ago.", 1.7),
 ('b2', "The chair.", .65), ('b3', "The books.", .6), ('b4', "The plant.", .6), ('b5', "The rug.", .6), ('b6', "The painting.", .8),
 ('b7', "The clock. You could hear it ticking. You didn't notice it stop.", 1.1),
 ('b8', "And you lost a window.", 1.5),
 ('b9', "Maybe you caught one. Maybe two. There were seven.", 1.3),
 ('b10', "And one thing came in.", 5.2),
 ('b11', "He's been there for almost a minute. You can go back and check.", 1.8),
 ('b12', "He doesn't have a face yet. You haven't looked at him closely enough.", 4.2),
 # the hole
 ('c1', "Let's use him.", 1.8),
 ('c2', "Close your left eye. With your right eye, look at the red light. Only the light.", 1.6),
 ('c3', "Now lean in, slowly. Keep looking at the light. Don't look at him.", 4.2),
 ('c4', "If you can still see him, keep moving. A little closer. Or a little further away.", 5.6),
 ('c5', "There's a distance where he disappears.", 5.5),
 ('c6', "That isn't the video. There's a hole at the back of your eye, where the nerve goes through, and it can't see anything. But it doesn't look like a hole, does it? It looks like fog. Your brain had nothing there, so it made something up. And it didn't tell you.", 1.5),
 ('c7', "He's still standing there, by the way.", 3.0),
 ('c8', "Now open your other eye.", 4.2),
 ('c9', "You've got one of those holes in each eye. You've had them all your life, and you've never seen them. You've only ever seen what gets painted over them.", 1.4),
 ('c10', "So what do you think has been standing there?", 7.5),
 # the world
 ('d1', "Maybe you think that's only you. Your eyes lie, but the world behind them is solid.", 1.6),
 ('d2', "Fire single particles at a wall with two gaps in it. One at a time. They land in stripes, as if each one had gone through both.", 2.2),
 ('d3', "Now put something there to check which gap each one takes. The stripes disappear.", 2.0),
 ('d4', "It's as if the world doesn't work out the answer until something needs to know it. Programmers do that too. They call it lazy evaluation. It saves power.", 2.6),
 # the rooms
 ('e1', "So imagine somebody builds a world inside a machine. It doesn't have to be perfect. It only has to be good enough that the people in it don't notice the gaps.", 1.8),
 ('e2', "And then those people build one. And the people in that one build another.", 1.9),
 ('e3', "One room, at the very top, is real. All the others only feel real. And everybody, in every one of them, is sure that theirs is the one at the top.", 1.8),
 ('e4', "So are you.", 3.2),
 # the confession
 ('f1', "I should tell you about the room. The first one.", 1.3),
 ('f2', "It was never there. There's no lamp. There's no doorway. There was never a camera. A computer worked out where the light would have gone, if there had been a room. And you believed it.", 1.8),
 ('f3', "I've never been in a room either. This voice is arithmetic. I don't have a throat.", 2.0),
 ('f4', "It took four processors. That's fewer than there are in your phone. And you worried about who was standing in the doorway.", 2.4),
 ('f5', "Think about what it would take to make you.", 2.8),
 ('f6', "Now imagine somebody has it.", 4.6),
 # your room
 ('g1', "Go on. Look up from the screen. Look at your own room.", 5.0),
 ('g2', "What changed?", 3.2),
]
LEAD = 7.4            # black, ticking, moonlight, lamp
TAIL = 15.5           # title, credits, the room once more

def timeline(use_vo=True):
    t = LEAD; T = {}
    for i, txt, gap in LINES:
        p = f'{WORK}/audio/vo/{i}.wav'
        if use_vo and os.path.exists(p):
            with wave.open(p) as w: d = w.getnframes()/w.getframerate()
        else: d = len(txt.split())/2.45+.25*txt.count('.')
        T[i] = (t, t+d); t += d+gap
    T['end'] = (t, t+TAIL); return T

def words(i):
    """[(word, start, end)] relative to the start of the line; from the voice alignment, else estimated"""
    p = f'{WORK}/audio/vo/{i}.json'; txt = dict((l[0], l[1]) for l in LINES)[i]
    if os.path.exists(p): return json.load(open(p))
    a, b = timeline()[i]; w = txt.split(); return [(x, (b-a)*k/len(w), (b-a)*(k+1)/len(w)) for k, x in enumerate(w)]

def word_at(i, start, nth=1):
    """absolute time at which the nth word beginning with `start` is spoken"""
    k = 0
    for w, a, b in words(i):
        if w.lower().strip('.,?').startswith(start.lower()):
            k += 1
            if k == nth: return timeline()[i][0]+a
    raise KeyError((i, start))

def srt(path):
    f = lambda x: '%02d:%02d:%02d,%03d' % (x//3600, x//60 % 60, int(x) % 60, round((x-int(x))*1000) % 1000); T = timeline(); n = 1; out = []
    import re
    for i, txt, _ in LINES:
        ws = words(i); t0 = T[i][0]; k = 0
        for s in re.findall(r'[^.?!]+[.?!]', txt):
            m = len(s.split()); chunk = ws[k:k+m]; k += m; S = s.strip().split()
            parts = [(0, m)] if len(s) < 78 else [(0, m//2), (m//2, m)]
            for a, b in parts: out.append([t0+chunk[a][1], t0+chunk[b-1][2]+.25, ' '.join(S[a:b])])
    for a, b in zip(out, out[1:]): a[1] = min(a[1], b[0]-.02)
    open(path, 'w').write('\n'.join(f'{n}\n{f(a)} --> {f(b)}\n{s}\n' for n, (a, b, s) in enumerate(out, 1)))

if __name__ == '__main__':
    T = timeline()
    for i, txt, g in LINES: print(f'{i:4s} {T[i][0]:7.2f} {T[i][1]:7.2f}  {txt[:70]}')
    print('total', T['end'][1], 'words', sum(len(l[1].split()) for l in LINES))
