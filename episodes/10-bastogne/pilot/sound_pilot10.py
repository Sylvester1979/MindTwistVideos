"""Sound of the pilot, version B: approved (user 22/12, 16:59). The example for the next mix: engine/sound.py used on ep10.
-> $MT_ROOT/pilot_snd/B.wav (108.50-133.95 s, at the level of the published mix) and, with `full`, B_full.wav: the whole video.
Voice, music and its scenes come from mix10.py up to its ducking line; from there on engine/sound.
Files in pilot_snd/ (Epidemic PREVIEWS, for listening tests only; a published video needs download_sound_effect, per video):
  boom3.mp3 4e3da17e «Explosions, Real, Boom, Distant Explosion 03» · fire.mp3 5f2b5f4e «Fire, Burning, Flames, Large, Movement 02»
  b17.mp3 df10216e «WW2, Boeing B-17 Flying Fortress X2, Approach, Pass Overhead 01» (no Ju 88 in the catalogue) · wind: sfx/wind_189cbb4b.mp3"""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); E = os.path.join(HERE, '..'); sys.path[:0] = [os.path.join(HERE, '..', '..', '..', 'engine'), E]
from sound import *
import sound
ROOT = os.environ.setdefault('MT_ROOT', '/home/user/ep10'); S = f'{ROOT}/pilot_snd/'; full = 'full' in sys.argv; sys.argv = ['mix10.py']
ns = {'__file__': f'{E}/mix10.py', '__name__': 'x'}
exec(compile(open(f'{E}/mix10.py').read().split("m *= (duck * auto)[:, None] * g")[0], 'mix10', 'exec'), ns)
N, vo, m, duck, auto, g, fx10 = (ns[k] for k in ('N', 'vo', 'm', 'duck', 'auto', 'g', 'fx'))
A0, A1, HIT = 108.50, 133.95, 126.30; s0, s1 = int(A0 * SR), int(A1 * SR); V = active_rms(vo[s0:s1])
W = f'{ROOT}/sfx/wind_189cbb4b.mp3'
wind = load(W, 'highpass=f=80:poles=2,equalizer=f=2500:t=q:w=0.8:g=-4')[40 * SR:70 * SR]
inside = load(W, 'highpass=f=90:poles=2,lowpass=f=650:poles=2')[70 * SR:90 * SR]                          # the same wind, heard from the dugout
plane = load(S + 'b17.mp3', 'highpass=f=70:poles=2,equalizer=f=350:t=q:w=0.9:g=4,lowpass=f=3200:poles=2')
peak = np.argmax(np.convolve(plane ** 2, np.ones(SR // 2), 'same')) / SR
boom = load(S + 'boom3.mp3', 'atrim=0:5.1,lowshelf=f=70:g=-4,equalizer=f=320:t=q:w=0.8:g=6,equalizer=f=900:t=q:w=0.8:g=5')      # body a phone can play
on = onset(boom)
fire = load(S + 'fire.mp3', 'highpass=f=70:poles=2,equalizer=f=700:t=q:w=0.8:g=6,equalizer=f=1800:t=q:w=0.8:g=5,lowpass=f=4500:poles=2')[SR:]
F = (wide(place(wind, 108.3, [(108.3, -90), (108.6, 0), (111.6, 0), (112.5, -90)], LEVEL['wind'], V, N))
     + wide(place(inside, 115.5, [(115.5, -90), (116.2, 0), (120.6, 0), (121.1, -90)], LEVEL['wind_inside'], V, N))
     + pan(place(plane[int(max(0, peak - 2.6) * SR):], 123.85, [(123.85, -90), (124.3, -3), (125.6, 0), (126.25, -1), (126.5, -8), (128.4, -14), (128.6, -90)], LEVEL['plane'], V, N),
           curve([(0, .38), (123.9, .38), (128.4, .62), (N / SR, .62)], N))                                # it crosses with the picture
     + wide(place(boom, HIT - on, [(HIT - .02, -90), (HIT - .005, 0), (128.2, 0), (129.0, -10), (131, -90)], LEVEL['far_blast'], V, N, ref=rms(boom[int(on * SR):int((on + .35) * SR)])))
     + wide(place(fire, 128.40, [(128.4, -90), (128.5, 0), (130.3, 0), (131.3, -12), (132.4, -90)], LEVEL['fire'], V, N)))
mus = make_room(m, speaking(vo)) * hush(HIT, N) * auto[:, None] * g
pub = load(f'{ROOT}/audio/mix.wav', None, 2)[94:]; base = (wide(vo) + m * (duck * auto)[:, None] * g)[s0:s1]              # 94 samples = the limiter's look-ahead
G = float((pub[s0:s1] * base).sum() / (base * base).sum())
y = ((wide(vo) + mus + F) * G)[s0:s1].astype(np.float32); r = np.ones(len(y), np.float32); k = int(.12 * SR); r[:k] = np.linspace(0, 1, k); k = int(.55 * SR); r[-k:] = np.linspace(1, 0, k)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'alimiter=limit=0.79:attack=1:release=60:level=disabled', '-c:a', 'pcm_s16le', S + 'B.wav'],
               input=(y * r[:, None]).tobytes(), check=True)
if full: master(wide(vo) + mus + F + wide(fx10), S + 'B_full.wav')
print('ok')
