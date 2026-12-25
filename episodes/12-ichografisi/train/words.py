"""The words on the picture (1080x1920, RGB arrays). Two voices, two looks:
narr: the narrator, upright serif, white, quiet, at the bottom · tape: what is heard on the recording, italic, the colour of the tape, word by word, with the line of the sound above it
wall: a few words that stand in the room, behind him (needs the mask of what is in front) · label: small, top left · old: the look of the earlier episodes (render11.subtitles), to compare"""
import os, functools, numpy as np, cv2; from PIL import Image, ImageDraw, ImageFont
FD = os.environ.get('EP12', '/home/user/ep12') + '/fonts/'; W, H = 1080, 1920; PAPER, TAPE = (252, 248, 240), (255, 206, 150)
@functools.lru_cache(None)
def font(size, wght=500, it=False):
    f = ImageFont.truetype(FD + ('EBGaramond-Italic.ttf' if it else 'EBGaramond.ttf'), size); f.set_variation_by_axes([wght]); return f
def layer(fn): im = Image.new('L', (W, H), 0); fn(ImageDraw.Draw(im)); return np.asarray(im, np.float32) / 255
REC = None                                              # when a list: ink() only notes its layers there (see plate)
def deepen(img, s):                                      # the shade under the letters is stronger where the picture is bright: cups, the lit table, a white sleeve
    h, w = img.shape[:2]; l = cv2.resize(img.mean(2).astype(np.float32), (max(1, w // 12), max(1, h // 12)), interpolation=cv2.INTER_AREA); l = cv2.resize(cv2.GaussianBlur(l, (0, 0), 3), (w, h)) / 255; t = np.clip((l - .28) / .40, 0, 1); return (1 - s) ** (.85 + 1.7 * t * t * (3 - 2 * t))
def ink(img, a, col, k=1., dark=.62, soft=26):           # letters over a soft shade that follows them: no bar across the picture
    r = np.nonzero(a.any(1))[0]
    if not len(r): return img
    y0, y1 = max(0, r[0] - 90), min(H, r[-1] + 90); a = a[y0:y1]; s = np.clip(cv2.GaussianBlur(a, (0, 0), soft) * 2.6, 0, 1) * dark + cv2.GaussianBlur(a, (0, 0), 3) * .5; s = np.clip(s, 0, .85) * k; a = a * k
    if REC is not None: REC.append((y0, y1, s, a, np.float32(col))); return img
    img = np.array(img, np.float32); q = img[y0:y1]; q = q * deepen(q, s)[..., None]; img[y0:y1] = q * (1 - a[..., None]) + np.float32(col) * a[..., None]; return img
def spaced(d, x, y, t, f, sp, anchor='ls'):
    for ch in t: d.text((x, y), ch, font=f, fill=255, anchor=anchor); x += f.getlength(ch) + sp
    return x
SMALL = set('ο η το οι τα τον την τη του της των και να θα σε με για από ότι πως που στο στη στην στον στα στους στις ένα μια έναν δεν μην ως κι'.split())
def seam(a, b):                                          # how bad it is to part two words (in pixels of unevenness)
    return -150 if a[-1] in '.,!;:' else 400 if a.lower() in SMALL else 300 if a[-1].isdigit() or (a[0].isupper() and b[0].isupper()) else 0
def balance(t, f, width):                                # one line, or two of nearly equal length; never breaks after an article or a small word, never wider than width
    if f.getlength(t) <= width: return [t]
    w = t.split(); C = [([' '.join(w[:i]), ' '.join(w[i:])], seam(w[i - 1], w[i])) for i in range(1, len(w))]; C = [(m + bad, q) for q, bad in C if (m := max(f.getlength(z) for z in q)) <= width]
    if not C: raise ValueError('too long for two lines, split the phrase: ' + t)
    return min(C)[1]
def narr(img, t, k=1., y=1590, size=58):
    f = font(size, 520); L = balance(t, f, 800); return ink(img, layer(lambda d: [d.text((W / 2, y - (len(L) - 1 - i) * size * 1.22), l, font=f, fill=255, anchor='ms') for i, l in enumerate(L)]), PAPER, k)
def tape(img, lines, said=1., wave=None, who='ΧΙΤΛΕΡ', k=1., x=96, y=1480, size=82):      # said: how much has been spoken (0..1)
    f = font(size, 520, True); words = [(i, w) for i, l in enumerate(lines) for w in l.split()]; n = len(words); img = np.asarray(img, np.float32)
    def head(d): spaced(d, x + 4, y - size * 1.42, who, font(34, 650), 7)
    img = ink(img, layer(head), TAPE, k, dark=.95, soft=16)
    if wave is not None:
        m = len(wave); x0 = x + 4 + sum(font(34, 650).getlength(c) + 7 for c in who) + 26; X = np.linspace(x0, 930, m)
        def line(d): [d.line((X[i], y - size * 1.42 - 10 - 26 * wave[i], X[i], y - size * 1.42 - 10 + 26 * wave[i] + 1), fill=255 if i / m <= said else 90, width=3) for i in range(m)]
        img = ink(img, layer(line), TAPE, k * .9, dark=.3)
    cx, row = x, 0; vis = {}
    for j, (i, w) in enumerate(words):
        if i != row: cx, row = x, i
        a = float(np.clip((said * n - j) * 2.5, 0, 1)); vis.setdefault(round(a, 2), []).append((cx, y + i * size * 1.12, w)); cx += f.getlength(w + ' ')
    for a, q in vis.items():
        if a > 0: img = ink(img, layer(lambda d: [d.text((u, v), w, font=f, fill=255, anchor='ls') for u, v, w in q]), PAPER, a * k)
    return img
def wall(img, front, t, y, size=150, k=1., light=None):  # front: 1 where something stands before the wall; light: the wall itself, so that the lamps fall on the letters too
    L = t if isinstance(t, list) else [t]; size = int(min(size, size * 900 / max(font(size, 600).getlength(l) for l in L))); f = font(size, 600); a = layer(lambda d: [d.text((W / 2, y + i * size * 1.02), l, font=f, fill=255, anchor='ms') for i, l in enumerate(L)]) * (1 - front); sh = cv2.warpAffine(a, np.float32([[1, 0, 3], [0, 1, 7]]), (W, H)); img = img * (1 - .55 * (cv2.GaussianBlur(sh, (0, 0), 5) * (1 - a) * (1 - front))[..., None] * k)
    c = np.float32((244, 222, 190)); lum = cv2.GaussianBlur(np.asarray(light if light is not None else img, np.float32).mean(2), (0, 0), 30)[..., None] / 105; a = a[..., None] * k * .92; return img * (1 - a) + np.clip(c * np.clip(.35 + .75 * lum, 0, 1.05), 0, 255) * a
def old(img, t):
    f = font(58, 500); m = np.zeros((H, 1), np.float32); Y = np.arange(H); m[:, 0] = np.clip(np.minimum((Y - (1610 - 118)) / 70, ((1610 + 118) - Y) / 70), 0, 1); m = m * m * (3 - 2 * m); img = img * (1 - .62 * m[:, None]); return ink(img, layer(lambda d: d.text((W / 2, 1610), t, font=f, fill=255, anchor='mm')), (255, 255, 255), dark=0)

NUM = {'τριανταπέντε χιλιάδες': '35.000', 'δέκα χιλιάδες': '10.000', 'γύρω στις εικοσιτρείς': 'γύρω στις 23.000', 'εβδομηνταπέντε χρονών': '75 χρονών', 'Έντεκα λεπτά': '11 λεπτά'}      # numbers are written with digits, the voice says them in words
def phrases(t, size=58, it=False, width=800):           # a spoken text -> pieces of one or two lines that end where the voice breathes
    for a, b in NUM.items(): t = t.replace(a, b)
    w, f, n = t.split(), font(size, 520, it), len(t.split()); best = [(0, [])] + [(1e9, None)] * n
    for j in range(1, n + 1):
        for i in range(j):
            q = ' '.join(w[i:j])
            try: balance(q, f, width)
            except ValueError: continue
            end = w[j - 1].rstrip('»'); c = best[i][0] + 2 + (0 if end[-1] in '.!;:–' else .8 if end[-1] == ',' else 14 if end.lower() in SMALL or (j < n and seam(w[j - 1], w[j]) > 0) else 5) + (4 if len(q) < 16 else 0) + 6 * sum(x[-1] in '.!;:' for x in w[i:j - 1] if len(x) > 2)
            if c < best[j][0]: best[j] = (c, best[i][1] + [q])
    return best[n][1]
def plate(fn, w=W, h=H):                                # any of the looks as a layer, drawn once and laid on many frames: rows from-to, shade, letters, colour of the letters
    global REC; REC = []; fn(np.zeros((H, W, 3), np.float32)); L, REC = REC, None; S, A, C = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W, 3), np.float32)
    for y0, y1, s, a, c in L: S[y0:y1] = 1 - (1 - S[y0:y1]) * (1 - s); A[y0:y1] = 1 - (1 - A[y0:y1]) * (1 - a); C[y0:y1] = C[y0:y1] * (1 - a[..., None]) + c * a[..., None]
    y0, y1 = int(min(l[0] for l in L) * h / H), int(np.ceil(max(l[1] for l in L) * h / H)); S, A, C = (cv2.resize(q, (w, h), interpolation=cv2.INTER_AREA)[y0:y1] for q in (S, A, C)); return y0, y1, S, A, C
def lay(img, P, k=1.):
    y0, y1, S, A, C = P; q = img[y0:y1]; q = q * deepen(q, S * k)[..., None]; img[y0:y1] = q * (1 - A[..., None] * k) + C * k; return img
def label(img, t='ΑΝΑΠΑΡΑΣΤΑΣΗ', k=1.): return ink(img, layer(lambda d: spaced(d, 60, 190, t, font(30, 600), 7)), PAPER, k * .9, dark=.5, soft=16)
