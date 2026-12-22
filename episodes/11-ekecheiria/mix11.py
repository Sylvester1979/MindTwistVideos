"""Episode 11 mix, on engine/sound.py (docs/CINE.md, «Ήχος»). voice + three effects + the user's music -> audio/mix.wav (-14 LUFS).
Effects (user 23/12, 00:39: yes, low): wind in the opening and over the empty field, the shots of 37 and 41 on their flashes
(render11.shots_at), the brazier under the singing. Files in sfx/ (Epidemic; PREVIEWS in the draft, download_sound_effect before
publishing): rev 9c1ae9de «Revolver, Shot, Long Tail» · far f4864378 «Long Distance Pistol, Single Fire, Reverberant» ·
wind 40ec4d06 «Open Field, Distant Trees, Quiet Howling 02» · fire 951f2f06 «Campfire, Close, Moderate Size»
usage: MT_ROOT=/home/user/ep11 python3 mix11.py [music dB under the voice, default -14]"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', '..', 'engine'), HERE]
from sound import *
ROOT = os.environ.setdefault('MT_ROOT', '/home/user/ep11'); TL = json.load(open(f'{ROOT}/timeline.json')); T = TL['T']; N = int(T * SR); X = json.load(open(f'{ROOT}/audio/sfx_times.json'))
VOICE_EQ = 'highpass=f=60:poles=2,equalizer=f=150:t=q:w=1.0:g=4'                       # approved for ep08-10
v = load(f'{ROOT}/audio/voice_edit.wav', VOICE_EQ); vo = np.zeros(N, np.float32); i = int(TL['voff'] * SR); k = min(N - i, len(v)); vo[i:i + k] = v[:k]; V = active_rms(vo)
S = f'{ROOT}/sfx/'; MF = f'{ROOT}/music/music.wav'; has = os.path.exists(MF)
wind = load(S + 'wind.mp3', 'highpass=f=80:poles=2,equalizer=f=2500:t=q:w=0.8:g=-4'); lw = LEVEL['wind'] if has else LEVEL['wind_no_music']
fire = load(S + 'fire.mp3', 'highpass=f=70:poles=2,equalizer=f=700:t=q:w=0.8:g=4,lowpass=f=4500:poles=2')[4 * SR:]
rev = load(S + 'rev.mp3', 'highpass=f=60:poles=2,equalizer=f=400:t=q:w=0.8:g=3,lowpass=f=3600:poles=2'); far = load(S + 'far.mp3', 'highpass=f=60:poles=2,equalizer=f=400:t=q:w=0.8:g=3,lowpass=f=2600:poles=2')
F = 0
(a, b), (c, d) = X['wind']
F = F + place(wind[5 * SR:], 0, [(0, -14), (.8, 0), (b - 1.2, 0), (b, -90)], lw, V, N) + place(wind[50 * SR:], c - .4, [(c - .4, -90), (c + .3, 0), (d - .5, 0), (d + .4, -90)], lw + 1, V, N)
a, b = X['brazier']; F = F + place(fire, a - .1, [(a - .1, -90), (a + .15, 0), (b - .2, 0), (b + .25, -90)], LEVEL['fire'], V, N)


def shots(x, starts, times, rel, tail):
    o = 0
    for s, t in zip(starts, times):
        y = x[int(max(0, s - .10) * SR):int((s + tail) * SR)]; on = onset(y); o = o + place(y, t - on, [(t - .03, -90), (t - .005, 0), (t + tail * .45, -8), (t + tail - .15, -60)], rel, V, N, ref=rms(y[int(on * SR):int((on + .35) * SR)]))
    return o


F = F + shots(rev, (0.05, 3.0, 6.05), X['s37'], -11, 2.0) + shots(far, (4.1, 4.1), X['s41'], -13, 2.2)
mix = wide(vo) + wide(np.asarray(F, np.float32))
if has:
    m0 = load(MF, 'highpass=f=30:poles=2', 2); m = np.zeros((N, 2), np.float32); k = min(N, len(m0)); m[:k] = m0[:k]
    g = db((float(sys.argv[1]) if len(sys.argv) > 1 else -14)) * V / active_rms(m); mix = mix + make_room(m * g, speaking(vo)) * hush(X['s37'][0], N)
    print('music', len(m0) / SR, 's, gain', round(20 * np.log10(g), 1))
master(mix, f'{ROOT}/audio/mix.wav'); print('mix ok', T, 'music' if has else 'no music')
