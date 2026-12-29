"""The words on the picture (1080x1920, RGB arrays). Two voices, two looks:
Roboto (user, 26/12). narr: the narrator, upright · tape: what Hitler says on the recordings, italic, word by word, with the line of the sound above it · bold (BOLD, and every number) where the sentence leans
The words that stand in the room are beam.write with the list WALL of shots.py · label: small, top left"""
import os, functools, numpy as np, cv2; from PIL import Image, ImageDraw, ImageFont
FD = os.environ.get('EP12', '/home/user/ep12') + '/fonts/'; W, H = 1080, 1920; PAPER, TAPE = (252, 248, 240), (255, 206, 150)
@functools.lru_cache(None)
def font(size, wght=500, it=False):
    f = ImageFont.truetype(FD + ('Roboto-Italic.ttf' if it else 'Roboto.ttf'), size); f.set_variation_by_axes([wght, 100]); return f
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
BOLD = set('Μάνερχαϊμ Κάιτελ Φινλανδία Ελλάδα ηχογραφούν Τορ Ντάμεν Κάλε Λέχμους Μπερντ Βέγκνερ κρυφά ράφι ψεύτικη κόβεται ποτέ τίποτα κανείς συντριβεί πουθενά έτοιμος χιλιάδες τανκς λεπτά χρονών Τρελαθήκατε καλοκαιρία συμφορά τρελός φαντάσματα ίδια πιστέψει Έλληνες γιορτή ευχές αντίλαλο'.split()); NEAR = set('χιλιάδες τανκς λεπτά χρονών'.split())      # NEAR: only beside a number
def heavy(ws):                                          # which words of a line are bold
    c = [w.strip('«».,!;:…–') for w in ws]; n = [q[:1].isdigit() for q in c]; return [n[i] or (q in BOLD and (q not in NEAR or (i > 0 and n[i - 1]))) for i, q in enumerate(c)]
def runs(d, x, y, t, size, it=False, w=(400, 800)):     # a line with its bold words, from x to the right on the base line y; without d only its width
    ws = t.split(); sp = font(size, w[0], it).getlength(' ')
    for q, b in zip(ws, heavy(ws)):
        f = font(size, w[b], it)
        if d: d.text((x, y), q, font=f, fill=255, anchor='ls')
        x += f.getlength(q) + sp
    return x - sp
def narr(img, t, k=1., y=1590, size=54):
    L = balance(t, font(size, 470), 820); return ink(img, layer(lambda d: [runs(d, W / 2 - runs(None, 0, 0, l, size) / 2, y - (len(L) - 1 - i) * size * 1.26, l, size) for i, l in enumerate(L)]), PAPER, k)
def tape(img, lines, said=1., wave=None, who='ΧΙΤΛΕΡ', k=1., x=96, y=1480, size=70):      # said: how much has been spoken (0..1)
    words = [(i, w, font(size, 800 if b else 400, True)) for i, l in enumerate(lines) for w, b in zip(l.split(), heavy(l.split()))]; sp = font(size, 400, True).getlength(' '); n = len(words); img = np.asarray(img, np.float32)
    def head(d): spaced(d, x + 4, y - size * 1.42, who, font(32, 700), 7)
    img = ink(img, layer(head), TAPE, k, dark=.95, soft=16)
    if wave is not None:
        m = len(wave); x0 = x + 4 + sum(font(32, 700).getlength(c) + 7 for c in who) + 26; X = np.linspace(x0, 930, m)
        def line(d): [d.line((X[i], y - size * 1.42 - 10 - 26 * wave[i], X[i], y - size * 1.42 - 10 + 26 * wave[i] + 1), fill=255 if i / m <= said else 90, width=3) for i in range(m)]
        img = ink(img, layer(line), TAPE, k * .9, dark=.3)
    cx, row = x, 0; vis = {}
    for j, (i, w, f) in enumerate(words):
        if i != row: cx, row = x, i
        a = float(np.clip((said * n - j) * 2.5, 0, 1)); vis.setdefault(round(a, 2), []).append((cx, y + i * size * 1.2, w, f)); cx += f.getlength(w) + sp
    for a, q in vis.items():
        if a > 0: img = ink(img, layer(lambda d: [d.text((u, v), w, font=f, fill=255, anchor='ls') for u, v, w, f in q]), PAPER, a * k)
    return img

def note(img, t, k=1., x=98, y=1594): return ink(img, layer(lambda d: d.text((x, y), t, font=font(52, 470), fill=255, anchor='ls')), TAPE, k, dark=.8)      # what we add to his words
LAST = ['Ο πόλεμός του σκότωσε', 'δεκάδες εκατομμύρια', 'ανθρώπους.']      # over the empty chair and on into the black: three minutes of a calm man may not end without what he did (user, 29/12)
def closing(img, k=1.): return ink(img, layer(lambda d: [d.text((W / 2, 470 + i * 92), l, font=font(72, 800 if i == 1 else 500), fill=255, anchor='ms') for i, l in enumerate(LAST)]), PAPER, k, dark=.7, soft=30)
NUM = {'τριανταπέντε χιλιάδες': '35.000', 'δέκα χιλιάδες': '10.000', 'γύρω στις εικοσιτρείς': 'γύρω στις 23.000', 'εβδομηνταπέντε χρονών': '75 χρονών', 'Έντεκα λεπτά': '11 λεπτά'}      # numbers are written with digits, the voice says them in words
def phrases(t, size=54, it=False, width=820):           # a spoken text -> pieces of one or two lines that end where the voice breathes
    for a, b in NUM.items(): t = t.replace(a, b)
    if t.startswith('Στην πραγματικότητα,'): return ['Στην πραγματικότητα,', t[21:]]      # the number must not be read before the tanks have gone
    w, f, n = t.split(), font(size, 470, it), len(t.split()); best = [(0, [])] + [(1e9, None)] * n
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
def label(img, t='ΑΝΑΠΑΡΑΣΤΑΣΗ', k=1.): return ink(img, layer(lambda d: spaced(d, 60, 190, t, font(28, 600), 7)), PAPER, k * .9, dark=.5, soft=16)
def etched(t, aspect, px=300):                          # one line for the window: letters of one height, spread evenly so that the line is so many times wider than high
    f = font(px, 900); B = []
    for c in t: x0, y0, x1, y1 = f.getbbox(c, anchor='ls'); B.append((c, x0, x1))
    top, bot = min(f.getbbox(c, anchor='ls')[1] for c in t if c != 'Φ'), 0; h = bot - top; w = round(h * aspect); gap = (w - sum(b - a for _, a, b in B)) / max(1, len(t) - 1); assert gap > 0, (t, 'does not fit'); im = Image.new('L', (w + 2, h + 24), 0); d = ImageDraw.Draw(im); x = 0
    for c, a, b in B: d.text((x - a + 1, 12 - top), c, font=f, fill=255, anchor='ls'); x += b - a + gap
    return np.pad(np.asarray(im, np.float32) / 255, ((0, 0), (12, 12)))
def mask(lines, it=False, px=260):                      # the words of a wall, 0-1: every line as wide as the widest, like a poster
    B = []
    for l in lines:
        f = font(px, 900, it); x0, y0, x1, y1 = f.getbbox(l, anchor='ls'); im = Image.new('L', (x1 - x0, y1 - y0), 0); ImageDraw.Draw(im).text((-x0, -y0), l, font=f, fill=255, anchor='ls'); B.append(np.asarray(im, np.float32) / 255)
    w = 1400; R = [cv2.resize(b, (w, max(1, round(b.shape[0] * w / b.shape[1]))), interpolation=cv2.INTER_AREA if b.shape[1] > w else cv2.INTER_CUBIC) for b in B]; g = np.zeros((70, w), np.float32); o = [np.zeros((12, w), np.float32)]
    for r in R: o += [r, g]
    m = np.vstack(o[:-1] + [o[0]]); return np.clip(np.pad(m, ((0, 0), (12, 12))), 0, 1)
def number(img, n, y=1330, size=215):                   # the counter over the sand tanks: digits of one width, so that it does not tremble
    t, f = f'{n:,}'.replace(',', '.'), font(size, 900); w = f.getlength('0'); W_ = [w if c != '.' else f.getlength('.') for c in t]
    def d(q):
        x = W / 2 - sum(W_) / 2
        for c, a in zip(t, W_): q.text((x + a / 2, y), c, font=f, fill=255, anchor='ms'); x += a
    return ink(img, layer(d), PAPER, dark=.75, soft=30)
