"""tag.py in.png out.jpg h "ADOLF HITLER" [side]: a name with a thin line to the head, placed from the .json that shot.py writes"""
import sys, json, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
a, out, who, txt = sys.argv[1:5]; side = int(sys.argv[5]) if len(sys.argv) > 5 else 1; im = Image.open(a).convert('RGB'); W, H = im.size; k = 3; x0, y0, x1, y1 = json.load(open(a.replace('.png', '.json')))[who]; u = W * k / 1080
L = Image.new('L', (W * k, H * k), 0); d = ImageDraw.Draw(L); f = ImageFont.truetype('/home/user/ep12/fonts/EBGaramond.ttf', int(46 * u))
try: f.set_variation_by_axes([600])
except Exception: pass
sp = 5.5 * u; tw = sum(d.textlength(c, font=f) + sp for c in txt) - sp; hx = (x1 if side > 0 else x0) * W * k; hy = (y0 + (y1 - y0) * .30) * H * k; p0 = (hx + side * 10 * u, hy); p1 = (p0[0] + side * 52 * u, hy - 70 * u); p2 = (p1[0] + side * (tw + 14 * u), p1[1])
if p2[0] > W * k - 30 * u: q = p2[0] - (W * k - 30 * u); p1 = (p1[0] - q, p1[1]); p2 = (p2[0] - q, p2[1])
d.line([p0, p1, p2], fill=235, width=max(2, int(2.6 * u)), joint='curve'); r = 6.5 * u; d.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=255); x = min(p1[0], p2[0]) + 8 * u
for c in txt: d.text((x, p1[1] - 12 * u), c, font=f, fill=255, anchor='ls'); x += d.textlength(c, font=f) + sp
L = np.asarray(L.resize((W, H), Image.LANCZOS)).astype(np.float32) / 255; S = np.clip(cv2.GaussianBlur(L, (0, 0), W / 130) * 2.0, 0, .75); I = np.asarray(im).astype(np.float32); I = I * (1 - S[..., None]); I += (np.float32((250, 246, 238)) - I) * L[..., None]; Image.fromarray(np.clip(I, 0, 255).astype(np.uint8)).save(out, quality=90)
