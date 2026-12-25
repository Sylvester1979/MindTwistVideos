"""Cuts the previz together: warp for the camera moves, plain drawings for dust and dots, the words in the two looks of words.py, shot number and clock on top. The sound is laid under it afterwards (mix.py).
ENV=env.npy python previz_cut.py keysdir W H STEP out.mp4 warp_binary font.ttf [first_shot last_shot]      END=end.mp4 (of end.py) takes the place of shots 34-35"""
import sys, os, subprocess, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from shots import SHOTS, T, TOTAL, FPS, HAZE, STEAM, CUPS, TAGS, WALL, SAID, TAPE
D, w, h, STEP, OUT, WARP, FT = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), *sys.argv[5:8]; R = sys.argv[8:10]; W, HH = 720, 1280
def font(s, k=500):
    f = ImageFont.truetype(FT, s)
    try: f.set_variation_by_axes([k])
    except Exception: pass
    return f
F, FS, FG = font(34), font(22, 600), font(32, 600); st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def wrap(t, f, width):
    L = ['']
    for q in t.split(): L = L[:-1] + [(L[-1] + ' ' + q).strip()] if f.getlength((L[-1] + ' ' + q).strip()) < width else L + [q]
    return L
def bar(s, f0):                                          # the text under the picture and the line on top, as rgba
    im = Image.new('RGBA', (W, HH), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 44), fill=(0, 0, 0, 150)); d.text((16, 10), 'ΠΛΑΝΟ ' + s[0], font=FS, fill=(255, 255, 255, 255)); d.text((W / 2, 10), 'ΠΡΟΧΕΙΡΟ', font=FS, fill=(255, 255, 255, 130), anchor='ma'); return im
def tag(im, cam, a, HEAD, name, way='right'):                         # a name, a thin line to the head
    p = np.array(HEAD) + (0, 0, .06) - cam[:3]; z = p @ cam[9:12]; k = cam[12] * W / w; x, y = W / 2 + p @ cam[3:6] / z * k, HH / 2 - p @ cam[6:9] / z * k; r = .105 / z * k; q = Image.new('RGBA', (W, HH), (0, 0, 0, 0)); d = ImageDraw.Draw(q); c = (250, 246, 238, int(255 * a)); tw = FG.getlength(name) + 11 * 3
    if way == 'up':
        p = np.array(HEAD) + (0, 0, .012) - cam[:3]; z = p @ cam[9:12]; x, y = W / 2 + p @ cam[3:6] / z * k, HH / 2 - p @ cam[6:9] / z * k; y1 = max(y - 40, 92); u = float(np.clip(x - tw / 2, 28, W - 28 - tw)); d.line([(x, y - 4), (x, y1)], fill=c, width=2); d.ellipse((x - 4, y - 8, x + 4, y), fill=c)
        for ch in name: d.text((u, y1 - 10), ch, font=FG, fill=c, anchor='ls'); u += FG.getlength(ch) + 3
        return Image.alpha_composite(im, q)
    x0 = x + r; x1 = min(x0 + 30, W - 24 - tw); y1 = y - 46; d.line([(x0, y), (x1, y1), (x1 + tw, y1)], fill=c, width=2); d.ellipse((x0 - 4, y - 4, x0 + 4, y + 4), fill=c); u = x1 + 4
    for ch in name: d.text((u, y1 - 7), ch, font=FG, fill=c, anchor='ls'); u += FG.getlength(ch) + 3
    return Image.alpha_composite(im, q)
import functools, words, beam
ENV = np.load(os.environ['ENV']) if os.environ.get('ENV') else np.abs(np.random.default_rng(8).normal(0, .1, round(TOTAL / FPS * 100) + 1))      # loudness of the speech, 100 a second (mix.py)
def line(a, b, m=90):                                    # the sound line of a phrase: the real loudness between two moments of the film
    q = np.array_split(ENV[int(a * 100):max(int(b * 100), int(a * 100) + m)], m); q = np.array([x.max() for x in q]); return np.clip((q / (np.percentile(q, 97) + 1e-9)) ** .8, .04, 1)
def spoken(s, NF, f0):                                   # [(from, to, tape?, who, text, said from, said to)] in seconds of the shot: the breaths of times.py; a long breath shares its time by length and stays until the next begins
    tp = s[0] in TAPE; Q = [(a - TAPE[s[0]][1], b - TAPE[s[0]][1], w, x) for a, b, w, x in TAPE[s[0]][4]] if tp else [(a, b, '', x) for a, b, _, x in SAID.get(s[0], ())]; o = []
    for a, b, who, x in Q:
        L = words.phrases(x, 82, True, 860) if tp else words.phrases(x); n = np.cumsum([0] + [len(q) + 2 for q in L]) / sum(len(q) + 2 for q in L); o += [[a + (b - a) * u, 0, tp, who, q, a + (b - a) * u, a + (b - a) * v] for u, v, q in zip(n, n[1:], L)]
    for q, r in zip(o, o[1:] + [None]): q[1] = min(r[0] if r else NF / FPS, q[6] + .45); q[0] = max(0, q[0] - .06); q.append(f0 / FPS)
    return o
@functools.lru_cache(4)
def plate(tp, who, q, said, a, b):
    if not tp: return words.plate(lambda i: words.narr(i, q), W, HH)
    L = words.balance(q, words.font(82, 520, True), 860); return words.plate(lambda i: words.tape(i, L, said / 24, line(a, b), who, y=1590 - 92 * (len(L) - 1)), W, HH)
rng = np.random.default_rng(3); PX, PZ = rng.uniform(-1.6, 1.6, 60000), rng.uniform(.5, 4, 60000); PJ = rng.normal(0, 1, 60000)
SM = np.convolve(ENV, np.ones(12) / 12, 'same'); SM = np.clip(SM / np.percentile(SM, 95), 0, 1.15)
def dust(t, dur, fall, t0):                              # a field of grains that rises with the voice
    im = np.zeros((HH // 2, W // 2), np.float32); v = (.12 + .88 * SM[min(len(SM) - 1, int((t0 + t) * 100))]) * st(0, .2, t) * (1 if not fall else 1 - st(dur * .45, dur * .85, t)); r = np.hypot(PX, PZ - 2.2); y = -.42 + v * .55 * np.exp(-r * .9) * np.cos(r * 9 - t * 11) + .02 * PJ * (1 + 4 * v); x = PX; k = 330
    X, Y = (W / 4 + x / PZ * k).astype(int), (HH / 4 - y / PZ * k - 40).astype(int); m = (X >= 0) & (X < W // 2) & (Y >= 0) & (Y < HH // 2); np.add.at(im, (Y[m], X[m]), 1.1 / PZ[m]); im = np.clip(cv2.GaussianBlur(im, (0, 0), .7), 0, 1); a = cv2.resize(im, (W, HH)); return np.clip(a[..., None] * np.float32((214, 122, 70)), 0, 255)
def dots(t, dur):                                        # 35.000 grains; how many are lit is the number he said
    (_, _, *_), (b, *_), (c_, *_) = SAID['31']; n = 10000 * st(.8, 1.9, t) + 25000 * st(b + .5, b + 1.4, t) - 12000 * st(c_ + 1.4, c_ + 2.3, t)      # on the words
    c = 150; i = np.arange(35000); X = (i % c) * 4 + 62; Y = 230 + (i // c) * 3; a = np.zeros((HH, W), np.float32); m = PJ[:35000].argsort().argsort() < n if t > c_ + 1.2 else i < n; a[Y[m].astype(int), X[m].astype(int)] = 1; a = np.clip(cv2.GaussianBlur(a, (0, 0), .9) * 3.2, 0, 1)
    im = Image.fromarray((a[..., None] * np.float32((214, 122, 70))).astype(np.uint8)); ImageDraw.Draw(im).text((W / 2, 150), f'{int(round(n, -2)):,}'.replace(',', '.'), font=font(76, 600), fill=(250, 246, 238), anchor='mm'); return np.asarray(im).astype(np.float32)
v = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{HH}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'fast', '-crf', '21', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for s, (f0, NF) in zip(SHOTS, T):
    if R and not R[0] <= s[0] <= R[1]: continue
    top = bar(s, f0); d = os.path.join(D, s[0]); p = None; END = os.environ.get('END') if s[0] in ('34', '35') else None; SP = [] if END else spoken(s, NF, f0)
    if END: p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', END, '-vf', f'trim=start_frame={0 if s[0] == "34" else T[-2][1]}:end_frame={T[-2][1] if s[0] == "34" else T[-2][1] + T[-1][1]},setpts=PTS-STARTPTS,scale={W}:{HH}:flags=area:in_color_matrix=bt709:out_range=pc', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    elif s[1] in ('men', 'empty', 'gone', 'gear'):
        for q in os.listdir(d):
            if q[0] == 'k' and q.endswith('.png'): cv2.cvtColor(cv2.imread(f'{d}/{q}'), cv2.COLOR_BGR2RGB).tofile(f'{d}/{q[:-4]}.rgb')
        cam = np.fromfile(d + '/cam.f32', np.float32).reshape(NF, 13); p = subprocess.Popen([WARP, d, str(w), str(h), str(STEP), str(NF), d + '/focus.f32', '.012' if s[1] != 'gear' else '.005'], stdout=subprocess.PIPE, env=dict(os.environ, DEPTH='1'))
    if s[0] in WALL: f_ = words.font(300, 600); w_ = int(f_.getlength(WALL[s[0]][0])) + 40; SG = Image.new('L', (w_, 330), 0); ImageDraw.Draw(SG).text((20, 270), WALL[s[0]][0], font=f_, fill=255, anchor='ls'); SG = np.asarray(SG, np.float32) / 255
    LB = words.plate(lambda i: words.label(i), W, HH) if s[0] == '02' else None
    for f in range(NF):
        t = f / FPS; u = f / max(1, NF - 1)
        if END: a = np.frombuffer(p.stdout.read(W * HH * 3), np.uint8).reshape(HH, W, 3)
        elif p:
            a = np.frombuffer(p.stdout.read(w * h * 3), np.uint8).reshape(h, w, 3); z = np.frombuffer(p.stdout.read(w * h * 4), np.float32).reshape(h, w); a = cv2.resize(a, (W, HH), interpolation=cv2.INTER_CUBIC).astype(np.float32); c_ = cam[f].copy(); c_[12] *= W / w; z = cv2.resize(z, (W, HH), interpolation=cv2.INTER_NEAREST) if s[0] in HAZE or s[0] in STEAM or s[0] in WALL else None
            if s[0] in WALL: x, t0, t1, *pos = WALL[s[0]]; k = float(st(t0, t0 + .5, t) * (1 - st(t1 - .5, t1, t))); a = beam.sign(a, z, c_, SG, *pos, .9 * k) if k > 0 else a
            if s[0] in HAZE: q = HAZE[s[0]]; q = q[0] + (q[1] - q[0]) * u; a = beam.haze(a, z, c_, t, q, n=28, q=4); a = beam.motes(a, z, c_, t, min(1, 1.6 * q))
            for i in STEAM.get(s[0], ()): a = beam.steam(a, z, c_, t + 3, CUPS[i], .65, seed=i)
        else: a = dust(t, NF / FPS, s[0] != '01', f0 / FPS) if s[1] == 'dust' else dots(t, NF / FPS) if s[1] == 'dots' else np.zeros((HH, W, 3))
        a = np.array(a, np.float32)
        for u_, v_, tp, who, q, a_, b_, t_ in SP:
            if u_ <= t < v_: k = float(st(u_, u_ + .1, t) * (1 - st(v_ - .1, v_, t))); a = words.lay(a, plate(tp, who, q, round(24 * min(1, max(0, t - a_) / (b_ - a_) * 1.08)) if tp else 0, t_ + a_, t_ + b_), k)
        if LB: a = words.lay(a, LB, float(st(.3, .8, t) * (1 - st(3.8, 4.4, t))))
        im = Image.alpha_composite(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA'), top)
        for hd, nm, t0, t1, way in TAGS.get(s[0], ()):
            k = float(st(t0, t0 + .4, t) * (1 - st(t1 - .3, t1, t)))
            if k > 0: im = tag(im, cam[f], k, hd, nm, way)
        c = (f0 + f) / FPS; ImageDraw.Draw(im).text((W - 16, 10), '%d:%04.1f' % (c // 60, c % 60), font=FS, fill=(255, 255, 255, 255), anchor='ra'); v.stdin.write(np.asarray(im.convert('RGB')).tobytes())
    if p: p.wait()
    print(s[0], flush=True)
v.stdin.close(); v.wait(); print('done', OUT)
