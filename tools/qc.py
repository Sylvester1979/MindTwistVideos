#!/usr/bin/env python3
"""Αυτόματοι έλεγχοι πριν δει ο χρήστης οτιδήποτε. Μετράνε, δεν κρίνουν: ανατομία, ιστορική ακρίβεια, ρυθμός και
γούστο θέλουν πάντα μάτι και αυτί (docs/WORKFLOW.md, στάδιο 5).

  qc.py timeline [--render episodes/NN/renderNN.py]    πριν από το render: διάρκεια, πλάνα, υπότιτλοι, φωνή
  qc.py plates [S01 S02 …]                             οι ζωγραφιές: υπάρχουν, μέγεθος, πλαίσιο στην άκρη, ξένο χρώμα
  qc.py camera episodes/NN/renderNN.py [t0 t1]         κάθε κίνηση του engine/cine.py: άκρη ζωγραφιάς, μαλακή εικόνα
  qc.py video τελικό.mp4                               το αρχείο: καρέ, χρώμα, μαύρα/παγωμένα καρέ, αναλαμπές, ένταση, σιωπή

MT_ROOT = ο φάκελος του επεισοδίου. ✘ = λάθος, δεν παραδίδεται (έξοδος 1) · ! = κοίτα το · ✔ = εντάξει.
Κάθε έλεγχος έχει δοκιμή με επίτηδες χαλασμένο αρχείο: tools/qc_test.py"""
import json, os, re, subprocess, sys
import numpy as np
ROOT = os.environ.get('MT_ROOT', '.')
W, H, FPS = 1080, 1920, 30
MAX_T = 180.0                      # Shorts: 3′
CPS_WARN, CPS_BAD = 23, 30         # χαρακτήρες/″ (επ. 10: διάμεσος 15, το πιο γρήγορο 24,5)
SUB_MIN = 0.5                      # ″ στην οθόνη
SUB_SIZE_WARN = 48                 # οι υπότιτλοι είναι 58· οι μακριοί μικραίνουν ως το 40
CUT_EARLY = 0.45                   # ″ πριν τελειώσει η φράση (LEAD 0,35 = το κανονικό)
SHOT_LONG, SHOT_SHORT = 8.0, 0.8


class Report:
    def __init__(s): s.bad = s.warn = 0
    def ok(s, m): print('✔', m)
    def w(s, m): s.warn += 1; print('!', m)
    def x(s, m): s.bad += 1; print('✘', m)

    def many(s, items, good, bad, fail=True, show=6):
        """items = τα προβλήματα· κανένα = ✔ good"""
        if not items: return s.ok(good)
        (s.x if fail else s.w)(f'{bad}: {len(items)}')
        for i in items[:show]: print('    ', i)
        if len(items) > show: print(f'      … και άλλα {len(items) - show}')

    def end(s, what):
        print(f'— {what}: ' + ('ΔΕΝ ΠΕΡΝΑΕΙ' if s.bad else 'περνάει') + f' ({s.bad} λάθη, {s.warn} για κοίταγμα)'); return 1 if s.bad else 0


def mmss(t): return f'{int(t // 60)}:{t % 60:05.2f}'
def tl(): return json.load(open(f'{ROOT}/timeline.json'))


def runs(mask):
    """[(αρχή, τέλος)) των συνεχόμενων True"""
    d = np.diff(np.concatenate([[0], np.asarray(mask, np.int8), [0]])); return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def pcm(path, ch, sr=48000):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', str(ch), '-ar', str(sr), '-'], capture_output=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, ch)


def module(path):
    import importlib.util
    path = os.path.abspath(path); sys.path[:0] = [os.path.dirname(path), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'engine')]
    sp = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(path))[0], path); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m


# ---------------------------------------------------------------- timeline
def check_timeline(render=None):
    R = Report(); T = tl(); S, SH, WD, end = T['subs'], T['shots'], T.get('words', []), T['T']
    (R.x if end > MAX_T else R.ok)(f'διάρκεια {mmss(end)} (όριο 3:00)')
    holes = [f'{mmss(a["t1"])}: {a["k"]} → {b["k"]}, {b["t0"] - a["t1"]:+.2f}″' for a, b in zip(SH, SH[1:]) if abs(b['t0'] - a['t1']) > 0.02]
    if abs(SH[0]['t0']) > .02 or abs(SH[-1]['t1'] - end) > .02: holes.append(f'αρχή {SH[0]["t0"]}, τέλος {SH[-1]["t1"]}, βίντεο {end}')
    R.many(holes, f'{len(SH)} πλάνα, χωρίς κενά', 'κενά ή επικαλύψεις στα πλάνα')
    d = [(s['t1'] - s['t0'], s) for s in SH]
    R.many([f'{s["k"]} {v:.1f}″ στο {mmss(s["t0"])}' for v, s in d if v > SHOT_LONG or v < SHOT_SHORT], f'διάρκειες πλάνων {min(v for v, _ in d):.1f}–{max(v for v, _ in d):.1f}″', 'πλάνα πολύ μακριά ή πολύ σύντομα', fail=False)
    # το παράθυρο κάθε υπότιτλου, όπως το ζωγραφίζει ο renderer του επεισοδίου· χωρίς renderer, ο κανόνας του 22/12
    win = None
    if render:
        m = module(render)
        if hasattr(m, 'sub_windows'): win = [(a, b) for a, b, _ in m.sub_windows()[0]]
        else: win = [(s['t0'] - .05, s['t1'] + .1) for s in S]; R.w('ο renderer δεν έχει sub_windows(): παλιός τρόπος υποτίτλων (ως το 09)')
    if win is None: win = [(s['t0'] - .05, min(s['t1'] + .1, n['t0'] - .05 if n else 1e9)) for s, n in zip(S, S[1:] + [None])]
    R.many([f'{mmss(b[0])} «{S[i]["text"]}» + «{S[i + 1]["text"]}»' for i, (a, b) in enumerate(zip(win, win[1:])) if b[0] < a[1] - 1e-6], f'{len(S)} υπότιτλοι, κανένας πάνω στον άλλο', 'υπότιτλοι ο ένας πάνω στον άλλο')
    sp = [(len(s['text']) / max(.01, s['t1'] - s['t0']), s) for s in S]; line = lambda v, s: f'{mmss(s["t0"])} «{s["text"]}» {v:.0f} χαρ./″'
    R.many([line(v, s) for v, s in sp if v > CPS_BAD or s['t1'] - s['t0'] < SUB_MIN], 'όλοι προλαβαίνουν να διαβαστούν', 'υπότιτλοι που δεν προλαβαίνει κανείς')
    mid = [line(v, s) for v, s in sp if CPS_WARN < v <= CPS_BAD and s['t1'] - s['t0'] >= SUB_MIN]
    if mid: R.many(mid, '', 'υπότιτλοι γρήγοροι για κοινό 55+', fail=False)
    f = f'{ROOT}/fonts/EBGaramond.ttf'
    if os.path.exists(f):
        from PIL import ImageFont
        def size(t):
            z = 58
            while z > 40:
                F = ImageFont.truetype(f, z)
                try: F.set_variation_by_axes([560])
                except Exception: pass
                b = F.getbbox(t)
                if b[2] - b[0] + z < W - 80: break
                z -= 2
            return z
        R.many([f'{mmss(s["t0"])} «{s["text"]}» μέγεθος {size(s["text"])} αντί για 58' for s in S if size(s['text']) < SUB_SIZE_WARN], 'όλοι οι υπότιτλοι σε καλό μέγεθος', 'μακριοί υπότιτλοι που μικραίνουν', fail=False)
    if WD:
        R.many([f'{mmss(a["t0"])} «{a["w"]}» {a["t1"] - b["t0"]:.2f}″ πάνω στο «{b["w"]}»' for a, b in zip(WD, WD[1:]) if a['t1'] - b['t0'] > .25], 'χρόνοι λέξεων στη σειρά', 'ύποπτοι χρόνοι λέξεων (whisper)', fail=False)
        early = []
        for a, b in zip(SH, SH[1:]):
            i = [j for j, x in enumerate(WD) if x['k'] == a['k']]
            if i:
                e = min(WD[i[-1]]['t1'], WD[i[-1] + 1]['t0'] if i[-1] + 1 < len(WD) else 1e9) - b['t0']
                if e > CUT_EARLY: early.append(f'{mmss(b["t0"])} {a["k"]} → {b["k"]}: {e:.2f}″ πριν τελειώσει το «{WD[i[-1]]["w"]}»')
        R.many(early, 'καμία κοπή πριν τελειώσει η φράση', 'κοπές πριν τελειώσει η φράση', fail=False)
    v = f'{ROOT}/audio/voice_edit.wav'
    if os.path.exists(v):
        x = pcm(v, 1, 16000)[:, 0]; n = len(x) // 160; e = np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1) + 1e-12); on = e > np.percentile(e, 95) * 10 ** (-26 / 20)
        off = []
        for s in S:
            a, b = int((s['t0'] - T['voff']) * 100), int((s['t1'] - .15 - T['voff']) * 100); q = on[max(0, a):max(a + 1, b)]
            if len(q) == 0 or q.mean() < .5: off.append(f'{mmss(s["t0"])} «{s["text"]}» φωνή στο {100 * (q.mean() if len(q) else 0):.0f}% του χρόνου του')
        R.many(off, 'κάθε υπότιτλος έχει φωνή από κάτω', 'υπότιτλοι εκεί που δεν μιλάει κανείς')
    return R.end('timeline')


# ---------------------------------------------------------------- plates
def frame_line(g):
    """μια ίσια σκούρα γραμμή-πλαίσιο κοντά στην άκρη (επ. 4 S22, επ. 10 S33): πλευρές όπου υπάρχει"""
    out = []
    for name, a in (('αριστερά', g), ('δεξιά', g[:, ::-1]), ('πάνω', g.T), ('κάτω', g[::-1].T)):
        h = a.shape[0]; b = a[int(h * .1):int(h * .9), :150].astype(np.float32); n = 24
        p = np.stack([c.mean(0) for c in np.array_split(b, n)])                    # 24 κομμάτια κατά μήκος: η γραμμή πρέπει να περνά από σχεδόν όλα
        near = np.maximum(np.roll(p, 9, 1), 0), np.maximum(np.roll(p, -9, 1), 0)
        hit = ((np.minimum(*near) - p) > 35)[:, 10:-10].mean(0)
        if hit.max() > .8: out.append(f'{name}, {int(hit.argmax()) + 10} px από την άκρη')
    return out


def check_plates(keys=(), allow=()):
    import cv2
    R = Report(); T = tl() if os.path.exists(f'{ROOT}/timeline.json') else None
    need = [s['k'] for s in T['shots'] if s['k'][0] in 'SA'] if T else []; keys = list(keys) or need
    if not keys: R.x('δεν δόθηκαν πλάκες και δεν υπάρχει timeline.json'); return R.end('ζωγραφιές')
    miss = [k for k in keys if not os.path.exists(f'{ROOT}/plates/{k}.png')]; R.many(miss, f'{len(keys)} πλάκες, καμία δεν λείπει', 'λείπουν πλάκες')
    size, line, col = [], [], []
    for k in keys:
        if k in miss: continue
        im = cv2.imread(f'{ROOT}/plates/{k}.png'); h, w = im.shape[:2]
        if k[0] == 'A': continue                                                    # αρχείο: ό,τι μέγεθος και όψη έχει το ντοκουμέντο
        if w < 1400 or abs(w / h - 9 / 16) > .012: size.append(f'{k}: {w}×{h}')
        f = frame_line(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
        if f: line.append(f'{k}: ' + ' · '.join(f))
        hsv = cv2.cvtColor(cv2.resize(im, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2HSV); m = (hsv[..., 1] > 110) & (hsv[..., 2] > 70)
        if m.mean() > .0004 and k not in allow: col.append(f'{k}: {100 * m.mean():.2f}% της εικόνας')
    R.many(size, 'μέγεθος και αναλογία 9:16', 'μικρές πλάκες ή λάθος αναλογία'); R.many(line, 'κανένα ζωγραφισμένο πλαίσιο', 'πλαίσιο κοντά στην άκρη', fail=False)
    R.many(col, 'κανένα ξένο χρώμα', 'χρώμα σε ασπρόμαυρη πλάκα (σωστό μόνο για το κόκκινο του επεισοδίου)', fail=False)
    if T:
        nod = [k for k in keys if k[0] == 'S' and not os.path.exists(f'{ROOT}/depth_hd/{k}.npy')]
        R.many(nod, 'χάρτης βάθους για κάθε ζωγραφιά', 'ζωγραφιές χωρίς χάρτη βάθους (depth.py --hd)', fail=False)
    return R.end('ζωγραφιές')


# ---------------------------------------------------------------- camera
def check_camera(path, t0=None, t1=None, step=.25):
    os.environ['CINE_QC'] = '1'; R = Report(); T = tl(); m = module(path); import cine
    fn = next(getattr(m, n) for n in ('compose', 'comp') if hasattr(m, n)); two = fn.__code__.co_argcount > 1
    t0 = 0 if t0 is None else t0; t1 = T['T'] if t1 is None else t1; worst, soft = {}, {}
    for t in np.arange(t0 + .02, t1 - .02, step):
        del cine.QC[:]; fn(float(t), int(t * FPS)) if two else fn(float(t))
        for q in cine.QC:
            if q['out'] > worst.get(q['key'], (0,))[0]: worst[q['key']] = (q['out'], t, q['share'])
            if q['scale'] > soft.get(q['key'], (0,))[0]: soft[q['key']] = (q['scale'], t)
    if not soft: R.x('καμία κίνηση του cine σε αυτό το διάστημα'); return R.end('κάμερα')
    say = lambda k, v: f'{k} στο {mmss(v[1])}: {v[0]:.0f} px έξω, {100 * v[2]:.1f}% του κάδρου'
    R.many([say(k, v) for k, v in worst.items() if v[0] > 40], f'{len(soft)} ζωγραφιές: η κάμερα δεν βγαίνει από το χαρτί', 'η κάμερα βγαίνει από τη ζωγραφιά')
    edge = [say(k, v) for k, v in worst.items() if 14 < v[0] <= 40]
    if edge: R.many(edge, '', 'λίγα px έξω (καθρεφτισμένη λωρίδα στην άκρη)', fail=False)
    R.many([f'{k} στο {mmss(v[1])}: ×{v[0]:.2f}' for k, v in soft.items() if v[0] > 1.25], 'καμία ζωγραφιά δεν μεγεθύνεται πάνω από ×1,25', 'μεγέθυνση που μαλακώνει την εικόνα', fail=False)
    return R.end('κάμερα')


# ---------------------------------------------------------------- video
def check_video(path, use_timeline=True):
    R = Report(); T = tl() if use_timeline and os.path.exists(f'{ROOT}/timeline.json') else None
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', path], capture_output=True, text=True).stdout or '{}')
    v = next((s for s in j.get('streams', []) if s['codec_type'] == 'video'), None); a = next((s for s in j.get('streams', []) if s['codec_type'] == 'audio'), None)
    if not v: R.x('δεν ανοίγει ή δεν έχει εικόνα'); return R.end('βίντεο')
    n = int(v['nb_read_frames']); dur = float(j['format']['duration'])
    (R.ok if (v['width'], v['height'], v['r_frame_rate'], v['pix_fmt']) == (W, H, f'{FPS}/1', 'yuv420p') else R.x)(f'{v["width"]}×{v["height"]}, {v["r_frame_rate"]} καρέ/″, {v["codec_name"]} {v["pix_fmt"]}')
    (R.x if dur > MAX_T else R.ok)(f'διάρκεια {mmss(dur)}, {n} καρέ')
    if T: want = round(T['T'] * FPS); (R.ok if abs(n - want) <= 1 else R.x)(f'καρέ όσα λέει το timeline ({want})' if abs(n - want) <= 1 else f'{n} καρέ, το timeline θέλει {want}')
    tags = [v.get(k) for k in ('color_space', 'color_primaries', 'color_transfer')]
    (R.ok if tags == ['bt709'] * 3 else R.x)('χρώμα BT.709 με ετικέτα' if tags == ['bt709'] * 3 else f'χρώμα χωρίς σωστή ετικέτα BT.709 {tags}: το κόκκινο θα αλλοιωθεί')
    # εικόνα: κάθε καρέ σε μικρογραφία
    w, h = 108, 192; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', path, '-vf', f'scale={w}:{h}:flags=area,format=rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    lum, dif, prev = [], [], None
    while len(b := p.stdout.read(w * h * 3)) == w * h * 3:
        f = np.frombuffer(b, np.uint8).reshape(h, w, 3).astype(np.float32); g = f.mean(2); lum.append(g.mean()); dif.append(99. if prev is None else np.abs(g - prev).mean()); prev = g
    p.wait(); lum, dif = np.array(lum), np.array(dif); t = np.arange(len(lum)) / FPS; body = (t > .6) & (t < dur - 3.2)
    R.many([f'{mmss(x / FPS)}–{mmss(y / FPS)}' for x, y in runs((lum < 6) & body) if y - x >= 2], 'κανένα μαύρο καρέ', 'μαύρα καρέ')
    R.many([f'{mmss(x / FPS)}–{mmss(y / FPS)}' for x, y in runs((dif < .02) & body) if y - x >= 6], 'κανένα παγωμένο σημείο', 'η εικόνα παγώνει εντελώς')
    # αναλαμπές: πάνω από 3 ζευγάρια «φως-σκοτάδι» (≥10%) μέσα σε 1″ ενοχλούν και μπορούν να βλάψουν φωτοευαίσθητους
    sw = []; ref = lum[0] if len(lum) else 0; way = 0
    for i, x in enumerate(lum):
        if way >= 0 and x < ref - 25: sw.append(i); way = -1; ref = x
        elif way <= 0 and x > ref + 25: sw.append(i); way = 1; ref = x
        else: ref = max(ref, x) if way > 0 else min(ref, x) if way < 0 else ref
    sw = np.array(sw); fl = sorted({int(i) // FPS for i in sw if ((sw >= i) & (sw < i + FPS)).sum() > 6})
    R.many([mmss(x) for x in fl], 'καμία επικίνδυνη σειρά αναλαμπών', 'πάνω από 3 αναλαμπές σε 1″')
    # ήχος
    if not a: R.x('δεν έχει ήχο'); return R.end('βίντεο')
    x = pcm(path, 2); L = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', path, '-vn', '-af', 'ebur128=peak=true', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'\bI:\s+(-?[\d.]+|-inf) LUFS', L)[-1]); pk = float(re.findall(r'Peak:\s+(-?[\d.]+|-inf) dBFS', L)[-1])
    (R.ok if abs(I + 14) <= .7 else R.x)(f'ένταση {I:.1f} LUFS (στόχος −14)')
    (R.x if pk > -.8 else R.w if pk > -1.2 else R.ok)(f'κορυφή {pk:.1f} dB')
    if abs(len(x) / 48000 - n / FPS) > .15: R.x(f'ήχος {len(x) / 48000:.2f}″, εικόνα {n / FPS:.2f}″')
    r = np.sqrt((x ** 2).mean(0) + 1e-14); (R.x if min(r) < max(r) * .05 else R.ok)('ήχος και στα δύο κανάλια' if min(r) >= max(r) * .05 else 'το ένα κανάλι είναι σχεδόν βουβό')
    k = 480; q = np.sqrt((x[:len(x) // k * k].reshape(-1, k, 2) ** 2).mean((1, 2)) + 1e-14); tq = np.arange(len(q)) / 100
    R.many([f'{mmss(s / 100)}–{mmss(e / 100)}' for s, e in runs((q < 10 ** (-60 / 20)) & (tq > .3) & (tq < dur - 1.5)) if e - s >= 40], 'ο ήχος δεν σωπαίνει ποτέ εντελώς', 'σιωπή (κανόνας: βουτιά, όχι μηδενισμός)')
    return R.end('βίντεο')


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A or A[0] not in ('timeline', 'plates', 'camera', 'video'): print(__doc__); sys.exit(2)
    if A[0] == 'timeline': sys.exit(check_timeline(A[A.index('--render') + 1] if '--render' in A else None))
    if A[0] == 'plates': sys.exit(check_plates([k for k in A[1:] if not k.startswith('--')]))
    if A[0] == 'camera': f = A[1]; sys.argv = [f]; sys.exit(check_camera(f, *(float(v) for v in A[2:4])))
    sys.exit(check_video(A[1], '--no-timeline' not in A))
