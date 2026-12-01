"""Episode 6 plates: warm charcoal tone. The only colour is the medic's red cross: tone() keeps saturated pixels,
so the plates are toned from the original (not from a grey copy as in ep 05). nano-banana-2.1 2K PNGs from Replicate.
usage: MT_ROOT=/home/user/ep06 python3 prep06.py [keys]"""
import sys, os, glob, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
from prep import tone, remove_marks, paper_mask

ROOT = os.environ.get('MT_ROOT', '/home/user/ep06')
MARKS = {'S09': [[0.625, 0.162, 0.725, 0.192]]}  # (l, t, r, b) fractions: pseudo-text in the framed certificate on the wall


def src(k):
    for ext in ('png', 'jpg'):
        p = f'{ROOT}/img/{k}.{ext}'
        if os.path.exists(p): return p
    raise FileNotFoundError(k)


keys = sys.argv[1:] or sorted({os.path.basename(p)[:3] for p in glob.glob(f'{ROOT}/img/S??.*')})
os.makedirs(f'{ROOT}/plates', exist_ok=True)
for k in keys:
    img = cv2.imread(src(k))
    if not os.path.exists(f'{ROOT}/img/{k}.png'):
        cv2.imwrite(f'{ROOT}/img/{k}.png', img)
    if k in MARKS:
        img = remove_marks(img, MARKS[k])
    toned, _ = tone(img)
    cv2.imwrite(f'{ROOT}/plates/{k}.png', toned)
    cv2.imwrite(f'{ROOT}/plates/{k}_paper.png', (paper_mask(img) * 255).astype(np.uint8))
    print('plate', k, img.shape[1], 'x', img.shape[0], flush=True)
