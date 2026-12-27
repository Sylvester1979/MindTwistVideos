"""Pilot "Rust": text over the rendered dust world, then the sound. Usage: rust_text.py in.mp4 out.mp4 seconds"""
import sys, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/user/ep12'); from tl12 import *
inp, out, secs = sys.argv[1], sys.argv[2], float(sys.argv[3]); W, H = 1080, 1920; N = int(round(secs * 30))
def font(s, w=500):
    f = ImageFont.truetype('/home/user/ep12/fonts/EBGaramond.ttf', s)
    try: f.set_variation_by_axes([w])
    except Exception: pass
    return f
F, FT, FC = font(76, 560), font(34, 600), font(150, 600)
def layer(draw):                                       # premultiplied-style: alpha of the letters and of a soft shadow
    a = Image.new('L', (W, H), 0); draw(ImageDraw.Draw(a)); a = np.asarray(a).astype(np.float32) / 255
    s = cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 5), (W, H))
    s = np.clip(s * 1.9, 0, .80); ys = np.where(s.max(1) > .003)[0]; y0, y1 = ys[0], ys[-1] + 1
    return y0, y1, a[y0:y1, :, None], s[y0:y1, :, None]
def text(lines, who):
    def d(q):
        y = 1330
        if who: q.text((W / 2, y - 62), ' '.join(who), font=FT, fill=200, anchor='mm')
        for i, l in enumerate(lines): q.text((W / 2, y + 20 + i * 88), l, font=F, fill=255, anchor='mm')
    return layer(d)
ev = [(at(n, a), at(n, b), text(t.split('\n'), w), (255, 246, 232) if w is None else (236, 242, 255)) for n, a, b, w, t in SUB if at(n, a) < secs]
ev += [(at(n, a), at(n, b), text(t.split('\n'), None), (255, 250, 242)) for n, a, b, t in NAR if at(n, a) < secs]
cnt = [int(l.split()[1]) for l in subprocess.run(['./rust', 'count', '0', str(N)], capture_output=True, text=True).stdout.splitlines()]
dig = {}
def counter(n):
    if n not in dig: dig[n] = layer(lambda q: q.text((W / 2, 300), f'{n:,}'.replace(',', '.'), font=FC, fill=255, anchor='mm', features=['tnum', 'lnum']))
    return dig[n]
r = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', inp, '-vf', 'scale=in_color_matrix=bt709', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '30', '-i', '-', '-i', '/home/user/ep12/audio/mix12.wav',
    '-filter_complex', f'[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];[1:a]atrim=0:{secs},afade=t=out:st={secs-.35}:d=0.35[a]', '-map', '[v]', '-map', '[a]',
    '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-maxrate', '24M', '-bufsize', '30M', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
    '-c:a', 'aac', '-b:a', '320k', '-movflags', '+faststart', '-t', str(secs), out], stdin=subprocess.PIPE)
def put(f, L, k, c):
    y0, y1, a, s = L; p = f[y0:y1].astype(np.float32); p *= 1 - s * k; p += (np.float32(c) - p) * (a * k); f[y0:y1] = np.clip(p, 0, 255).astype(np.uint8)
for i in range(N):
    b = r.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    f = np.frombuffer(b, np.uint8).reshape(H, W, 3).copy(); t = i / 30
    for a, z, L, c in ev:
        k = min((t - a + .10) / .10, (z - t) / .10, 1)
        if k > 0: put(f, L, k, c)
    a, z = at('tanks', 402.9), 31.9                      # the tanks that stand on the plain in this frame, counted
    k = min((t - a) / .3, (z - t) / .5, 1)
    if k > 0: put(f, counter(cnt[i]), k * .96, (255, 244, 224))
    k = min(t / .01 + 1, (N / 30 - t) / .3, 1)
    if k < 1: f = cv2.convertScaleAbs(f, alpha=max(k, 0))
    w.stdin.write(f.tobytes())
w.stdin.close(); w.wait(); print('ok', i + 1)
