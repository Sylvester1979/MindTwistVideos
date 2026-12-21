"""Episode 10 plates (copy of prep09.py). Source images: $MT_ROOT/src/<key>.png (NB3 2k on Leonardo; which
generation is which shot: README of the episode). Differences from ep09:
- tone is fully monochrome (no warm colour kept): the one colour of the episode is the red cross (code, 11 and 35)
- archive plates A03/A32/A38/A46 (real photos/documents) get only a gentle tone, never the NB3 treatment
usage: MT_ROOT=/home/user/ep10 python3 prep10.py [keys]   -> $MT_ROOT/plates/<k>.png, <k>_paper.png"""
import sys, os, glob, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
from prep import paper_mask, PAPER, INK

ROOT = os.environ.get('MT_ROOT', '/home/user/ep10')


def tone_mono(img):
    """warm charcoal BW: grey -> INK..PAPER ramp; every colour (orange flames) goes too."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    g = np.clip((g - 0.03) / 0.92, 0, 1)
    return np.clip(INK + (PAPER - INK) * g[..., None], 0, 255).astype(np.uint8)


def tone_archive(img):
    """real photos/documents: keep their own tones, only pulled a little towards the paper colour."""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    mono = INK + (PAPER - INK) * g[..., None]
    return np.clip(0.75 * mono + 0.25 * img.astype(np.float32), 0, 255).astype(np.uint8)


def fix_s33(img):
    """the church spire: NB3 drew a crescent above the cross. Painted out with the sky around it (+ its grain)."""
    m = np.zeros(img.shape[:2], np.uint8)
    cv2.rectangle(m, (1163, 476), (1199, 504), 255, -1)
    out = cv2.inpaint(img, m, 5, cv2.INPAINT_TELEA)
    a = cv2.GaussianBlur(m, (0, 0), 2)[..., None].astype(np.float32) / 255
    src = img[440:468, 1163:1200].astype(np.float32); g = src - cv2.GaussianBlur(src, (0, 0), 3)
    grain = np.zeros(img.shape, np.float32); grain[476:504, 1163:1200] = g
    img = np.clip(img * (1 - a) + (out + grain) * a, 0, 255).astype(np.uint8)
    h, w = img.shape[:2]                      # NB3 also drew a black frame line ~54 px inside: keep only what is inside it
    x0 = 74; cw = w - 2 * x0; ch = int(cw * h / w); y0 = (h - ch) // 2
    return cv2.resize(img[y0:y0 + ch, x0:x0 + cw], (w, h), interpolation=cv2.INTER_LANCZOS4)


FIX = {'S33': fix_s33}

if __name__ == '__main__':
    keys = sys.argv[1:] or sorted(os.path.basename(p)[:-4] for p in glob.glob(f'{ROOT}/src/*.png'))
    os.makedirs(f'{ROOT}/plates', exist_ok=True)
    for k in keys:
        img = cv2.imread(f'{ROOT}/src/{k}.png')
        if k in FIX: img = FIX[k](img)
        if k.startswith('A'):
            cv2.imwrite(f'{ROOT}/plates/{k}.png', tone_archive(img))
        else:
            cv2.imwrite(f'{ROOT}/plates/{k}.png', tone_mono(img))
            cv2.imwrite(f'{ROOT}/plates/{k}_paper.png', (paper_mask(img) * 255).astype(np.uint8))
        print('plate', k, img.shape[1], 'x', img.shape[0], flush=True)
