"""Episode 11 mix, on engine/sound.py (docs/CINE.md, «Ήχος»). voice + three effects + the user's music -> audio/mix.wav (-14 LUFS).
Effects (user 23/12, 00:39: yes, low): wind in the opening and over the empty field, the shots of 37 and 41 on their flashes
(render11.shots_at), the brazier under the singing. Files in sfx/ (Epidemic; PREVIEWS in the draft, download_sound_effect before
publishing): rev 9c1ae9de «Revolver, Shot, Long Tail» · far f4864378 «Long Distance Pistol, Single Fire, Reverberant» ·
wind 40ec4d06 «Open Field, Distant Trees, Quiet Howling 02» · fire 951f2f06 «Campfire, Close, Moderate Size»
usage: MT_ROOT=/home/user/ep11 python3 mix11.py [music dB under the voice, default -14]"""
import os, sys, json, subprocess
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
voc = wide(vo)
# «Μην πυροβολείτε! Θα σας στείλουμε μπίρα!» comes from the field (user 23/12, 23:15). FIELD=A 30 m · B 70 m · 0 off; no echo, no tail (23:30)
FIELD = os.environ.get('FIELD', 'A')
if FIELD != '0':
    a, b = 37.02, 39.50; i, k = int(a * SR), int(b * SR); dist, rel = {'A': (30., -2.0), 'B': (70., -3.5)}[FIELD]; e = int(.03 * SR); seg = vo[i:k].copy(); seg[:e] *= np.linspace(0, 1, e); seg[-e:] *= np.linspace(1, 0, e)
    y = outdoors(seg, dist, diffuse={'A': -17, 'B': -13}[FIELD]); kw = lambda x: float(np.sqrt(np.mean(np.fft.irfft(np.fft.rfft(x) * (1 / np.sqrt(1 + (300 / np.maximum(np.fft.rfftfreq(len(x), 1 / SR), 1)) ** 4)), len(x)) ** 2)))        # loudness by ear: without the lows
    y *= db(rel) * kw(seg) / kw(y[:len(seg)].mean(1)); gate = np.ones(N, np.float32); gate[i:k] = 0; voc = voc * gate[:, None]; m_ = min(len(y), N - i); voc[i:i + m_] += y[:m_]
    F = F + place(wind[80 * SR:], a - .5, [(a - .5, -90), (a, 0), (b - .2, 0), (b + .7, -90)], lw - 1, V, N)                                       # the open air around it
mix = voc + wide(np.asarray(F, np.float32))
def lufs(x):
    t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=x.astype(np.float32).tobytes(), capture_output=True).stderr.decode()
    return float([l for l in t.splitlines() if l.strip().startswith('I:')][-1].split()[1])


# «The Final thaw», Suno 88189afa-d3b7-48cf-8410-37400bed1342 (the user's pick, 23/12), 180.00 s, D minor -> D, played whole from 0:00,
# uncut: its own shape lands on ours (hush 0:54-1:00 under «Εσείς θέλετε;», entry 1:00.1, theme 1:14 on the beer, hush 1:46, peak
# 2:22 on «ο πόλεμος ξανάρχισε», D major 2:48, last chord 2:53.6). The mix only leans on two places where it is fuller than the picture
SCENE = [(0, 3), (5.2, 3), (6.2, 0), (98.6, 0), (100.4, -5), (105.5, -5), (107.5, 0), (143.6, 0), (145.4, -4.5), (153.0, -4.5), (156.0, 0),   # start · burial · «κι όμως» · the last sentence (mixcheck 23/12: the voice stood only 4-9 LU above the last chord)
         (173.0, 0), (173.7, -4.5), (176.0, -4.5), (177.0, 0), (177.6, 0), (T - .05, -60)]                                                # the track is 1 s longer than the picture
MEQ = 'highpass=f=30:poles=2,equalizer=f=180:t=q:w=0.9:g=-3,equalizer=f=320:t=q:w=1.0:g=-1.5'   # as for ep10
if has:
    m0 = load(MF, MEQ, 2); m = np.zeros((N, 2), np.float32); k = min(N, len(m0)); m[:k] = m0[:k]
    g = db((float(sys.argv[1]) if len(sys.argv) > 1 else -14) + lufs(wide(vo)) - lufs(m))
    act = speaking(vo); m = m * g
    # tools/specheck.py, 23/12: the voice is thinnest at 800-1000 Hz and the violas sit there (17 dB apart, elsewhere 21-41): 3.5 dB more room, only while he speaks
    X_ = np.fft.rfft(m, axis=0); f_ = np.fft.rfftfreq(len(m), 1 / SR); bell = np.exp(-(np.log2(np.maximum(f_, 1) / 900) / .55) ** 2); part = np.fft.irfft(X_ * bell[:, None], len(m), axis=0)
    m = (m + part * (db(-3.5 * np.clip(act * 1.6, 0, 1)) - 1)[:, None]).astype(np.float32); m = make_room(m, act) * db(curve(SCENE + [(N / SR, -60)], N))[:, None] * hush(X['s37'][0], N, depth=-6, swell=2)
    fr = SR; q = lambda x, t: 20 * np.log10(rms(x[int(t * SR):int((t + 2) * SR)]))
    print('music', len(m0) / SR, 's, gain', round(20 * np.log10(g), 1), '| 2 s levels, music - voice:', ' '.join(f'{t}:{q(m, t):.0f}/{q(vo, t):.0f}' for t in range(0, int(T) - 2, 6)))
    mix = mix + m
    if os.environ.get('STEMS'): np.savez(f'{ROOT}/audio/stems.npz', voice=voc.mean(1), music=m.astype(np.float32), fx=np.asarray(F, np.float32)); sys.exit()
master(mix, f'{ROOT}/audio/mix.wav'); print('mix ok', T, 'music' if has else 'no music')
