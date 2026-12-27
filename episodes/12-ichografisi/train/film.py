"""Preview film of the camera move: in-between frames, a light grade, subtitles, the tape as it is (nothing added).
film.py keysdir W H step nframes tape_start out.mp4"""
import sys, subprocess, glob, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
D, w, h, ST, NF, T0, OUT = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6]), sys.argv[7]; E = '/home/user/ep12'; W, H = 1080, 1920
for p in glob.glob(D + '/k????.png'):
    q = p[:-4] + '.rgb'
    if not os.path.exists(q): cv2.cvtColor(cv2.imread(p), cv2.COLOR_BGR2RGB).tofile(q)
cam = np.fromfile(D + '/cam.f32', np.float32).reshape(NF, 13); dist = lambda f, p: float((np.array(p) - cam[f, :3]) @ cam[f, 9:12])
s = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
np.array([(1 - s(.70, .86, f / NF)) * dist(f, (2.2, 1.8, .8)) + s(.70, .86, f / NF) * dist(f, (3.06, 2.36, 1.28)) for f in range(NF)], np.float32).tofile(D + '/focus.f32')
n = 4; cut = [NF * i // n for i in range(n + 1)]
ps = [subprocess.Popen(f'{E}/warp {D} {w} {h} {ST} {NF} {D}/focus.f32 0.017 {cut[i]} {cut[i+1]} > {D}/part{i}.raw', shell=True) for i in range(n)]
for p in ps: assert p.wait() == 0
F = ImageFont.truetype(E + '/fonts/EBGaramond.ttf', 76); FT = ImageFont.truetype(E + '/fonts/EBGaramond.ttf', 34)
try: F.set_variation_by_axes([560]); FT.set_variation_by_axes([600])
except Exception: pass
def text(t, who):
    a = Image.new('L', (W, H), 0); q = ImageDraw.Draw(a)
    if who: q.text((W / 2, 1268), ' '.join(who), font=FT, fill=210, anchor='mm')
    for i, l in enumerate(t.split('\n')): q.text((W / 2, 1350 + i * 88), l, font=F, fill=255, anchor='mm')
    a = np.asarray(a).astype(np.float32) / 255; b = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, H)); return a[1200:1500, :, None], np.clip(b * 2.1, 0, .85)[1200:1500, :, None]
SUB = [(386.0, 389.6, 'ΧΙΤΛΕΡ', '«Αν μου έλεγε κάποιος\nότι ένα κράτος…'), (390.6, 397.6, None, '(ανοίγει μια πόρτα,\nκάποιος μπαίνει)'), (399.2, 402.0, 'ΧΙΤΛΕΡ', 'Αν μου έλεγε κάποιος\nότι ένα κράτος'), (402.1, 404.85, 'ΧΙΤΛΕΡ', 'μπορεί να παρατάξει\n35.000 τανκς,'), (404.95, 407.4, 'ΧΙΤΛΕΡ', 'θα του έλεγα:\nΤρελαθήκατε!»')]
SUB = [(a - T0, b - T0, *text(t, wh)) for a, b, wh, t in SUB]; dur = NF / 30
v = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-ss', str(T0), '-t', str(dur), '-i', E + '/audio/tape_b.mp3', '-map', '0:v', '-map', '1:a', '-af', f'loudnorm=I=-16:TP=-2,afade=t=in:d=0.3,afade=t=out:st={dur-.25}:d=0.25,aformat=channel_layouts=stereo', '-ar', '48000',
    '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', '-t', str(dur), OUT], stdin=subprocess.PIPE)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); vg = (1 - .42 * (((xx - W / 2) / W) ** 2 + ((yy - H * .47) / H) ** 2) * 2.0)[..., None]; rng = np.random.default_rng(1); grain = [cv2.GaussianBlur(rng.normal(0, 5.2, (H, W)).astype(np.float32), (0, 0), .8)[..., None] for _ in range(5)]
f = 0
for i in range(n):
    with open(f'{D}/part{i}.raw', 'rb') as r:
        while True:
            b = r.read(w * h * 3)
            if len(b) < w * h * 3: break
            a = cv2.resize(np.frombuffer(b, np.uint8).reshape(h, w, 3), (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32); u = cv2.resize(cv2.GaussianBlur(cv2.resize(np.clip(a - 185, 0, 70), (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 14), (W, H)); a = (a + u * .75) * vg + grain[f % 5]; t = f / 30
            for x, y, L, S in SUB:
                k = min((t - x + .1) / .15, (y - t) / .15, 1)
                if k > 0: c = a[1200:1500]; c *= 1 - S * k; c += (np.float32((250, 246, 238)) - c) * (L * k)
            a *= min(1, f / 14, max(0, (NF - 1 - f) / 8)); v.stdin.write(np.clip(a, 0, 255).astype(np.uint8).tobytes()); f += 1
v.stdin.close(); v.wait(); print('ok', f)
