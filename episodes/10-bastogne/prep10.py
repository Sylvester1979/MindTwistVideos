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


if __name__ == '__main__':
    keys = sys.argv[1:] or sorted(os.path.basename(p)[:-4] for p in glob.glob(f'{ROOT}/src/*.png'))
    os.makedirs(f'{ROOT}/plates', exist_ok=True)
    for k in keys:
        img = cv2.imread(f'{ROOT}/src/{k}.png')
        if k.startswith('A'):
            cv2.imwrite(f'{ROOT}/plates/{k}.png', tone_archive(img))
        else:
            cv2.imwrite(f'{ROOT}/plates/{k}.png', tone_mono(img))
            cv2.imwrite(f'{ROOT}/plates/{k}_paper.png', (paper_mask(img) * 255).astype(np.uint8))
        print('plate', k, img.shape[1], 'x', img.shape[0], flush=True)
