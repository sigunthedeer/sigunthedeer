"""A few recorded-sounding elements from ElevenLabs sound effects, to sit on top of the synthesised bed."""
import concurrent.futures as cf; from voice import *
FX = {
 'breath': ('one slow human breath very close to the microphone, soft inhale then long quiet exhale, intimate, no voice, dry', 5, .6),
 'whispers': ('many people whispering at once in a dark hall, unintelligible, layered, distant, unsettling', 12, .4),
 'house': ('quiet old house interior at night, faint room tone, one slow distant floorboard creak', 14, .5),
 'creak': ('a single long slow wooden door creak in an empty hallway, reverberant', 5, .6),
 'boom': ('very deep cinematic sub bass impact with long dark tail, horror film', 6, .6),
 'drone': ('dark ambient horror drone, low bowed metal, slowly evolving, tense, no melody', 20, .5)}
def gen(k):
    t, d, inf = FX[k]; o = f'{WORK}/audio/fx/{k}'
    if not os.path.exists(o+'.wav'):
        open(o+'.mp3', 'wb').write(post('/sound-generation?output_format=mp3_44100_128', dict(text=t, duration_seconds=d, prompt_influence=inf))); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', o+'.mp3', '-ar', '48000', o+'.wav'], check=True)
    return k
if __name__ == '__main__':
    os.makedirs(f'{WORK}/audio/fx', exist_ok=True)
    with cf.ThreadPoolExecutor(3) as p: print(list(p.map(gen, FX)))
    json.dump([

     dict(file='creak.wav', at="F.MAN[0]+1.2", gain=.10, pan=.45, out=1),
     dict(file='drone.wav', at="A('b10')", gain=.34, bed=1, **{'in': 4, 'out': 3}),
     dict(file='boom.wav', at="A('b11')-.35", gain=.9, out=1.5), dict(file='boom.wav', at="B('e4')+1.5", gain=.55, out=1.5),
     dict(file='breath.wav', at="B('c10')+2.6", gain=.42, pan=.8, out=.4),
     dict(file='whispers.wav', at="A('e3')+1.0", gain=.30, bed=1, **{'in': 6, 'out': .05}),
     dict(file='drone.wav', at="A('f4')-1", gain=.20, bed=1, **{'in': 6, 'out': 4}),
    ], open(f'{WORK}/audio/fx/cues.json', 'w'), indent=1)
