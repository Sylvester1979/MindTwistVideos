#!/usr/bin/env python3
"""Δοκιμή του tools/qc.py: ένα σωστό μικρό «επεισόδιο» πρέπει να περνά χωρίς λάθος, και κάθε χαλασμένο αντίγραφο να πιάνεται
από τον δικό του έλεγχο. Τρέχει παντού (ffmpeg, numpy, opencv), ~1′. Μετά από κάθε αλλαγή στο qc.py: python3 tools/qc_test.py"""
import contextlib, copy, io, json, os, shutil, subprocess, sys, tempfile
import numpy as np, cv2
D = tempfile.mkdtemp(); os.environ['MT_ROOT'] = D; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import qc
for d in ('plates', 'audio', 'depth_hd', 'fonts'): os.makedirs(f'{D}/{d}')
bad = 0


def run(name, fn, *want, **kw):
    """want = κομμάτια κειμένου που πρέπει να βγουν σε γραμμή ✘ ή !· κανένα = πρέπει να περάσει καθαρό"""
    global bad
    o = io.StringIO()
    with contextlib.redirect_stdout(o): rc = fn(**kw)
    lines = [l for l in o.getvalue().splitlines() if l[:1] in '✘!']
    good = all(any(w in l for l in lines) for w in want) if want else (rc == 0 and not lines)
    hard = [w for w in want if any(w in l and l[0] == '✘' for l in lines)]
    if hard and rc != 1: good = False
    print('✔' if good else '✘', name, '' if good else f'\n   περίμενα {want or "καθαρό"}, βγήκε (έξοδος {rc}):\n   ' + '\n   '.join(lines or ['τίποτα'])); bad += not good


# ------------------------------------------------ timeline
word = lambda w, k, a, b: dict(w=w, k=k, t0=a, t1=b)
GOOD = dict(T=8.0, voff=0.3, shots=[dict(k='S01', t0=0., t1=2.6), dict(k='S02', t0=2.6, t1=5.2), dict(k='S03', t0=5.2, t1=8.0)],
            subs=[dict(t0=.5, t1=2.5, text='Είναι Δεκέμβρης του 1914.', k='S01'), dict(t0=3.0, t1=4.9, text='Κανείς δεν πυροβολεί.', k='S02'), dict(t0=5.6, t1=7.2, text='Ακούγεται ένα τραγούδι.', k='S03')],
            words=[word('Είναι', 'S01', .5, 1.), word('1914.', 'S01', 1.8, 2.35), word('Κανείς', 'S02', 3., 3.5), word('πυροβολεί.', 'S02', 4., 4.75), word('Ακούγεται', 'S03', 5.6, 6.2), word('τραγούδι.', 'S03', 6.4, 7.05)])


def put(t=GOOD, **ch):
    t = copy.deepcopy(t)
    for path, v in ch.items():
        o = t; ks = path.split('__')
        for k in ks[:-1]: o = o[int(k)] if k.isdigit() else o[k]
        o[ks[-1]] = v
    json.dump(t, open(f'{D}/timeline.json', 'w'))


sr = 16000; v = np.zeros(8 * sr, np.float32); tt = np.arange(8 * sr) / sr
for s in GOOD['subs']: v[int((s['t0'] - .3) * sr):int((s['t1'] - .45) * sr)] = .2
v = v * np.sin(2 * np.pi * 140 * tt)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-i', '-', f'{D}/audio/voice_edit.wav'], input=v.astype(np.float32).tobytes(), check=True)
put(); run('σωστό timeline', qc.check_timeline)
put(T=181., shots__2__t1=181.); run('πάνω από 3′', qc.check_timeline, 'διάρκεια')
put(shots__1__t0=2.9); run('κενό ανάμεσα σε πλάνα', qc.check_timeline, 'κενά')
put(subs__0__t1=2.99); open(f'{D}/oldrender.py', 'w').write('x = 1\n')
run('υπότιτλοι ο ένας πάνω στον άλλο (όπως στα 08 και 09)', qc.check_timeline, 'πάνω στον άλλο', render=f'{D}/oldrender.py')
run('το ίδιο με τον νέο τρόπο: κανένα πρόβλημα', qc.check_timeline)
put(subs__1__t1=3.4); run('υπότιτλος που δεν προλαβαίνει να διαβαστεί', qc.check_timeline, 'δεν προλαβαίνει')
put(subs__1__t0=5.25, subs__1__t1=5.9, subs__1__text='Σιωπή.', subs__2__t0=6.0); run('υπότιτλος εκεί που δεν μιλάει κανείς', qc.check_timeline, 'δεν μιλάει')
put(shots__0__t1=1.7, shots__1__t0=1.7); run('κοπή πριν τελειώσει η φράση', qc.check_timeline, 'κοπές πριν')
put(words__0__t1=2.2); run('ύποπτος χρόνος λέξης', qc.check_timeline, 'ύποπτοι')

# ------------------------------------------------ plates
rng = np.random.default_rng(1); noise = cv2.resize(rng.integers(40, 215, (68, 38), np.uint8), (1530, 2720), interpolation=cv2.INTER_CUBIC)
good = np.repeat(noise[..., None], 3, 2)
for k in ('S01', 'S02', 'S03'): cv2.imwrite(f'{D}/plates/{k}.png', good); np.save(f'{D}/depth_hd/{k}.npy', np.tile(np.linspace(0, 1, 1360, dtype=np.float32)[:, None], (1, 765)))
put(); run('σωστές πλάκες', qc.check_plates)
def plate(im): cv2.imwrite(f'{D}/plates/S02.png', im)
plate(good[:1530]); run('λάθος αναλογία', qc.check_plates, 'αναλογία')
f = good.copy(); cv2.rectangle(f, (54, 54), (1476, 2666), (8, 8, 8), 5); plate(np.maximum(f, 0)); run('ζωγραφισμένο πλαίσιο (όπως στο πλάνο 33)', qc.check_plates, 'πλαίσιο')
f = good.copy(); cv2.circle(f, (700, 1500), 120, (30, 120, 235), -1); plate(f); run('πορτοκαλί φλόγα σε ασπρόμαυρη πλάκα', qc.check_plates, 'χρώμα')
os.remove(f'{D}/plates/S02.png'); run('πλάκα που λείπει', qc.check_plates, 'λείπουν'); plate(good)
os.remove(f'{D}/depth_hd/S03.npy'); run('ζωγραφιά χωρίς χάρτη βάθους (όπως σε όλο το επ. 10)', qc.check_plates, 'χωρίς χάρτη'); np.save(f'{D}/depth_hd/S03.npy', np.load(f'{D}/depth_hd/S01.npy'))

# ------------------------------------------------ camera
os.makedirs(f'{D}/r')
def cam(name, spec, *want):
    p = f'{D}/r/{name}.py'; open(p, 'w').write(f'from cine import *\ndef comp(t): return play(dict(key="S01", span=(0, 8), {spec}), t)\n')
    sys.modules.get('cine') and sys.modules['cine'].scene.cache_clear(); run({'ok': 'κάμερα μέσα στη ζωγραφιά', 'out': 'κάμερα που βγαίνει από τη ζωγραφιά', 'soft': 'υπερβολικό zoom'}[name], qc.check_camera, *want, path=p, step=2.)
put(); cam('ok', 'cam=((.5, .5, 1.1), (.5, .5, 1.25)), par=((-10, 10), (0, 0))'); cam('out', 'cam=((.1, .5, 1.1), (.1, .5, 1.1)), par=((400, 400), (0, 0))', 'βγαίνει'); cam('soft', 'cam=((.5, .5, 2.4), (.5, .5, 2.4))', 'μεγέθυνση')

# ------------------------------------------------ video
TAG = ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv']
def make(name, vf='null', af='anull', tags=TAG, dur=8, size='1080x1920', fps=30):
    o = f'{D}/{name}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'testsrc2=s={size}:r={fps}:d={dur},hue=s=0,scale=out_color_matrix=bt709,format=yuv420p', '-f', 'lavfi', '-i', f'anoisesrc=d={dur}:c=pink:r=48000:a=0.6:seed=3,volume=-1.6dB,aformat=channel_layouts=stereo',
                    '-vf', vf, '-af', f'alimiter=limit=0.7:level=disabled,loudnorm=I=-14:TP=-1.5:linear=false,aresample=48000,{af}', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '28', *tags, '-c:a', 'aac', '-b:a', '192k', '-shortest', o], check=True); return o
vid = lambda name, label, *want, **k: run(label, qc.check_video, *want, path=make(name, **k))
put(); vid('good', 'σωστό βίντεο')
vid('untag', 'χωρίς ετικέτα χρώματος (όπως τα επ. 02–10)', 'BT.709', tags=[])
vid('short', 'λείπουν καρέ', 'το timeline θέλει', dur=7)
vid('size', 'λάθος μέγεθος', '720×1280', size='720x1280')
vid('fps', '24 καρέ/″', '24/1', fps=24)
vid('black', 'μαύρα καρέ στη μέση', 'μαύρα', vf="drawbox=c=black:t=fill:enable='between(t,3,3.2)'")
vid('freeze', 'παγωμένη εικόνα', 'παγώνει', vf='trim=0:3,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=5')
vid('strobe', 'σειρά αναλαμπών', 'αναλαμπές', vf="drawbox=c=white:t=fill:enable='between(t,2,4)*lt(mod(t,0.2),0.1)'")
vid('blast', 'μία έκρηξη: δεν ενοχλεί', vf="drawbox=c=white:t=fill:enable='between(t,3,3.07)'")
vid('quiet', 'πολύ χαμηλή ένταση', 'LUFS', af='volume=-6dB')
vid('hot', 'κορυφή στο κόκκινο', 'κορυφή', af='volume=9dB,alimiter=limit=1:level=disabled')
vid('hole', 'σιωπή στη μέση', 'σιωπή', af="volume=0:enable='between(t,3,3.8)'")
vid('left', 'μόνο το αριστερό κανάλι', 'βουβό', af='pan=stereo|c0=c0|c1=0*c0')
shutil.rmtree(D); print('ΟΛΑ ΣΩΣΤΑ' if not bad else f'{bad} ΔΟΚΙΜΕΣ ΑΠΕΤΥΧΑΝ'); sys.exit(1 if bad else 0)
