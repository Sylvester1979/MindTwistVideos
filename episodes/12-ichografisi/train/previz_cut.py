"""Cuts the previz together: warp for the camera moves, the sand of rust/sand.cpp, the words of words.py, shot number and clock on top. The sound is laid under it afterwards (mix.py).
ENV=env.npy SAND=folder python previz_cut.py keysdir W H STEP out.mp4 warp_binary font.ttf [first_shot last_shot]      END=end.mp4 (of end.py) takes the place of shots 34-35"""
import sys, os, subprocess, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from shots import SHOTS, T, TOTAL, FPS, HAZE, STEAM, CUPS, TAGS, WALL, SAID, TAPE, DARK, parent; from times import NOTES
D, w, h, STEP, OUT, WARP, FT = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), *sys.argv[5:8]; R = sys.argv[8:10]; FINAL = bool(os.environ.get('FINAL')); W, HH = (1080, 1920) if FINAL else (720, 1280); M = W / 720      # FINAL=1: full size, no draft bar, near-lossless piece for tools/final.sh
def font(s, k=500):
    f = ImageFont.truetype(FT, s)
    try: f.set_variation_by_axes([k, 100])
    except Exception: pass
    return f
F, FS, FG = font(34), font(22, 600), font(round(32 * M), 600); st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def wrap(t, f, width):
    L = ['']
    for q in t.split(): L = L[:-1] + [(L[-1] + ' ' + q).strip()] if f.getlength((L[-1] + ' ' + q).strip()) < width else L + [q]
    return L
def bar(s, f0):                                          # the text under the picture and the line on top, as rgba
    im = Image.new('RGBA', (W, HH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 44), fill=(0, 0, 0, 150)); d.text((16, 10), 'ΠΛΑΝΟ ' + s[0], font=FS, fill=(255, 255, 255, 255)); d.text((W / 2, 10), 'ΠΡΟΧΕΙΡΟ', font=FS, fill=(255, 255, 255, 130), anchor='ma'); return im
def tag(im, cam, a, HEAD, name, way='right'):                         # a name, a thin line to the head
    p = np.array(HEAD) + (0, 0, .06) - cam[:3]; z = p @ cam[9:12]; k = cam[12] * W / w; x, y = W / 2 + p @ cam[3:6] / z * k, HH / 2 - p @ cam[6:9] / z * k; r = .105 / z * k; q = Image.new('RGBA', (W, HH), (0, 0, 0, 0)); d = ImageDraw.Draw(q); c = (250, 246, 238, int(255 * a)); tw = FG.getlength(name) + 33 * M
    if way == 'up':
        p = np.array(HEAD) + (0, 0, .012) - cam[:3]; z = p @ cam[9:12]; x, y = W / 2 + p @ cam[3:6] / z * k, HH / 2 - p @ cam[6:9] / z * k; y1 = max(y - 40 * M, 92 * M); u = float(np.clip(x - tw / 2, 28 * M, W - 28 * M - tw)); d.line([(x, y - 4 * M), (x, y1)], fill=c, width=round(2 * M)); d.ellipse((x - 4 * M, y - 8 * M, x + 4 * M, y), fill=c)
        for ch in name: d.text((u, y1 - 10 * M), ch, font=FG, fill=c, anchor='ls'); u += FG.getlength(ch) + 3 * M
        return Image.alpha_composite(im, q)
    x0 = x + r; x1 = min(x0 + 30 * M, W - 24 * M - tw); y1 = y - 46 * M; d.line([(x0, y), (x1, y1), (x1 + tw, y1)], fill=c, width=round(2 * M)); d.ellipse((x0 - 4 * M, y - 4 * M, x0 + 4 * M, y + 4 * M), fill=c); u = x1 + 4 * M
    for ch in name: d.text((u, y1 - 7 * M), ch, font=FG, fill=c, anchor='ls'); u += FG.getlength(ch) + 3 * M
    return Image.alpha_composite(im, q)
import functools, words, beam
ENV = np.load(os.environ['ENV']) if os.environ.get('ENV') else np.abs(np.random.default_rng(8).normal(0, .1, round(TOTAL / FPS * 100) + 1))      # loudness of the speech, 100 a second (mix.py)
def line(a, b, m=90):                                    # the sound line of a phrase: the real loudness between two moments of the film
    q = np.array_split(ENV[int(a * 100):max(int(b * 100), int(a * 100) + m)], m); q = np.array([x.max() for x in q]); return np.clip((q / (np.percentile(q, 97) + 1e-9)) ** .8, .04, 1)
def spoken(s, NF, f0):                                   # [(from, to, tape?, who, text, said from, said to)] in seconds of the shot: the breaths of times.py; a long breath shares its time by length and stays until the next begins
    tp = s[0] in TAPE; Q = [(a - TAPE[s[0]][1], b - TAPE[s[0]][1], w, x) for a, b, w, x in TAPE[s[0]][4]] if tp else [(a - parent(s[0])[1], b - parent(s[0])[1], '', x) for a, b, _, x in SAID.get(parent(s[0])[0], ())]; o = []      # a split shot goes on with the words of the first piece
    for a, b, who, x in Q:
        L = words.phrases(x, 70, True, 880) if tp else words.phrases(x); n = np.cumsum([0] + [len(q) + 2 for q in L]) / sum(len(q) + 2 for q in L); o += [[a + (b - a) * u, 0, tp, who, q, a + (b - a) * u, a + (b - a) * v] for u, v, q in zip(n, n[1:], L)]
    for q, r in zip(o, o[1:] + [None]): q[1] = min(r[0] if r else NF / FPS, q[6] + .45); q[0] = q[0] - .06 if q[0] > .03 else q[0] - 1; q.append(f0 / FPS)
    return o
@functools.lru_cache(4)
def plate(tp, who, q, said, a, b):
    if not tp: return words.plate(lambda i: words.narr(i, q), W, HH)
    L = words.balance(q, words.font(70, 470, True), 880); nt = NOTES.get(q); f = lambda i: words.tape(i, L, said / 24, line(a, b), who, y=1590 - 84 * (len(L) - 1) - (78 if nt else 0)); return words.plate((lambda i: words.note(f(i), nt)) if nt else f, W, HH)
SAND = os.environ.get('SAND', ''); CNT = [int(l.split()[1]) for l in open(SAND + '/count.txt')] if SAND else []      # folder of rust/sand.sh: 01.mkv, 31.mkv (31 and 32 in one), count.txt
def sand(name): a = T[[q[0] for q in SHOTS].index('31')][1] if name == '32' else 0; return subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f"{SAND}/{'01' if name == '01' else '31'}.mkv", '-vf', f'trim=start_frame={a},setpts=PTS-STARTPTS,scale={W}:{HH}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
@functools.lru_cache(1)
def last(): return words.plate(words.closing, W, HH)
@functools.lru_cache(8)
def number(n): return words.plate(lambda i: words.number(i, n), W, HH)
v = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{HH}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '12' if FINAL else '21', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for s, (f0, NF) in zip(SHOTS, T):
    if R and not R[0] <= s[0] <= R[1]: continue
    top = bar(s, f0); d = os.path.join(D, s[0]); p = None; END = os.environ.get('END') if s[0] in ('34', '35') else None; SP = [] if END else spoken(s, NF, f0)
    if END: p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', END, '-vf', f'trim=start_frame={0 if s[0] == "34" else T[-2][1]}:end_frame={T[-2][1] if s[0] == "34" else T[-2][1] + T[-1][1]},setpts=PTS-STARTPTS,scale={W}:{HH}:flags=area:in_color_matrix=bt709:out_range=pc', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    elif s[1] in ('men', 'empty', 'gone', 'gear'):
        for q in os.listdir(d):
            if q[0] == 'k' and q.endswith('.png'): cv2.cvtColor(cv2.imread(f'{d}/{q}'), cv2.COLOR_BGR2RGB).tofile(f'{d}/{q[:-4]}.rgb')
        FO = np.fromfile(d + '/focus.f32', np.float32); cam = np.fromfile(d + '/cam.f32', np.float32).reshape(NF, 13); p = subprocess.Popen([WARP, d, str(w), str(h), str(STEP), str(NF), d + '/focus.f32', '.012' if s[1] != 'gear' else '.005'], stdout=subprocess.PIPE, env=dict(os.environ, DEPTH='1'))
    elif s[1] == 'sand': p = sand(s[0])
    WL = [(words.etched(*q[0], q[7]['glass']) if 'glass' in q[7] else words.mask(q[0], q[7].get('it')), *q[1:]) for q in WALL.get(s[0], ())]
    LB = words.plate(lambda i: words.label(i), W, HH) if s[0] == '02' else None
    for f in range(NF):
        t = f / FPS; u = f / max(1, NF - 1)
        if END and f0 + f >= TOTAL - round(DARK * FPS): a = np.zeros((HH, W, 3))      # the recorder is switched off: black
        elif END or s[1] == 'sand': a = np.frombuffer(p.stdout.read(W * HH * 3), np.uint8).reshape(HH, W, 3)
        elif p:
            a = np.frombuffer(p.stdout.read(w * h * 3), np.uint8).reshape(h, w, 3); z = np.frombuffer(p.stdout.read(w * h * 4), np.float32).reshape(h, w); a = cv2.resize(a, (W, HH), interpolation=cv2.INTER_CUBIC).astype(np.float32); c_ = cam[f].copy(); c_[12] *= W / w; z = cv2.resize(z, (W, HH), interpolation=cv2.INTER_NEAREST) if s[0] in HAZE or s[0] in STEAM or s[0] in WALL else None
            for SG, wl, *pos, t0, t1, o_ in WL:
                k = float(st(t0, t0 + .5, t) * (1 - st(t1 - .5, t1, t))); a = beam.write(a, z, c_, SG, wl, *pos, .92 * k, o_.get('ink'), o_.get('glow', 1.), FO[min(f, len(FO) - 1)], .012 if s[1] != 'gear' else .005, 'glass' in o_) if k > 0 else a
            if s[0] in HAZE: q = HAZE[s[0]]; q = q[0] + (q[1] - q[0]) * u; a = beam.haze(a, z, c_, t, q, n=28, q=round(4 * M)); a = beam.motes(a, z, c_, t, min(1, 1.6 * q))
            for i in STEAM.get(s[0], ()): a = beam.steam(a, z, c_, t + 3, CUPS[i], .65, seed=i)
        else: a = np.zeros((HH, W, 3))
        a = np.array(a, np.float32)
        for u_, v_, tp, who, q, a_, b_, t_ in SP:
            if u_ <= t < v_: k = float(st(u_, u_ + .1, t) * (1 - st(v_ - .1, v_, t))); a = words.lay(a, plate(tp, who, q, (24 if q[0] == '(' else round(24 * min(1, max(0, t - a_) / (b_ - a_) * 1.08))) if tp else 0, t_ + a_, t_ + b_), k)
        if s[0] in ('31', '32') and (k := float(st(.55, .85, t)) if s[0] == '31' else float(1 - st(.9, 1.2, t))) > 0: a = words.lay(a, number(CNT[f + (251 if s[0] == '32' else 0)]), k)      # the 23.000 stays up into 32: it is the number that counts
        if s[0] == '35' and t > 1.2: a = words.lay(a, last(), float(st(1.2, 1.7, t)))
        if LB: a = words.lay(a, LB, float(st(.3, .8, t) * (1 - st(3.8, 4.4, t))))
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA'); im = im if FINAL else Image.alpha_composite(im, top)
        for hd, nm, t0, t1, way in TAGS.get(s[0], ()):
            k = float(st(t0, t0 + .4, t) * (1 - st(t1 - .3, t1, t)))
            if k > 0: im = tag(im, cam[f], k, hd, nm, way)
        c = (f0 + f) / FPS; FINAL or ImageDraw.Draw(im).text((W - 16, 10), '%d:%04.1f' % (c // 60, c % 60), font=FS, fill=(255, 255, 255, 255), anchor='ra'); v.stdin.write(np.asarray(im.convert('RGB')).tobytes())
    if p: p.stdout.close(); p.wait()
    print(s[0], flush=True)
v.stdin.close(); v.wait(); print('done', OUT)
