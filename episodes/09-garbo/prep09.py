"""Episode 9 plates (copy of prep08.py, without the envelope work). Source images: $MT_ROOT/src/<key>.png
(NB3 2k; which generation is which shot: README of the episode). Code fixes made before this step:
S04 pen scrawls behind the fence removed (detext04.py), S34 TV antenna removed (deant34.py).
- warm charcoal tone (engine prep.tone), paper mask for the camera limits
- S15e: S15 with blank cards (NB3 edit of S15, aligned within ~1 px); S15_lab: one label per card, for S16
  «Κανείς τους δεν υπάρχει», where the silhouettes fade card by card
usage: MT_ROOT=/home/user/ep09 python3 prep09.py [keys]   -> $MT_ROOT/plates/<k>.png, <k>_paper.png"""
import sys, os, glob, json, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
from prep import tone, paper_mask

ROOT = os.environ.get('MT_ROOT', '/home/user/ep09')


def card_labels(a, b):
    """the cards where S15 and S15e (NB3 edit of S15, blank cards, job 77d9ed2c) differ: one label per card,
    numbered in reading order (row by row, left to right). Outside the cards S15 is kept (the smoke differs)."""
    ga, gb = [cv2.GaussianBlur(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (0, 0), 4).astype(np.float32) for x in (a, b)]
    d = (np.abs(ga - gb) > 22).astype(np.uint8)
    d = cv2.morphologyEx(d, cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    d = cv2.morphologyEx(d, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(d, 8)
    h, w = d.shape
    keep = [i for i in range(1, n) if st[i, 4] > 2500 and cen[i][1] < 0.70 * h]
    keep.sort(key=lambda i: (int(cen[i][1] // (0.06 * h)), cen[i][0]))
    out = np.zeros((h, w), np.uint8)
    for j, i in enumerate(keep):
        out[cv2.dilate((lab == i).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0] = j + 1
    return out, len(keep)


keys = sys.argv[1:] or sorted(os.path.basename(p)[:-4] for p in glob.glob(f'{ROOT}/src/S*.png'))
os.makedirs(f'{ROOT}/plates', exist_ok=True); os.makedirs(f'{ROOT}/test', exist_ok=True)
for k in keys:
    img = cv2.imread(f'{ROOT}/src/{k}.png')
    toned, _ = tone(img)
    cv2.imwrite(f'{ROOT}/plates/{k}.png', toned)
    cv2.imwrite(f'{ROOT}/plates/{k}_paper.png', (paper_mask(img) * 255).astype(np.uint8))
    if k == 'S15':
        b = cv2.imread(f'{ROOT}/src/S15e.png')
        lab, n = card_labels(img, b)
        cv2.imwrite(f'{ROOT}/plates/S15_lab.png', lab)
        cv2.imwrite(f'{ROOT}/plates/S15e.png', tone(b)[0])
        cv2.imwrite(f'{ROOT}/plates/S15e_paper.png', (paper_mask(img) * 255).astype(np.uint8))
        print('S15 cards:', n, flush=True)
    print('plate', k, img.shape[1], 'x', img.shape[0], flush=True)
