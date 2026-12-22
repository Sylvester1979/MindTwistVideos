"""Episode 11 plates. Sources in $MT_ROOT/gen (NB3 originals) and $MT_ROOT/fin (retouch11.py). Fully monochrome: the only colour of
the episode is the red of the two banners (render11.py). The field plates (01, 05, 23, 35, 45b, 48) and the pairs 04/04k, 27/29,
25/47 are never cropped, so that the same frame cuts to itself.
usage: MT_ROOT=/home/user/ep11 python3 prep11.py [keys] -> $MT_ROOT/plates/<k>.png, <k>_paper.png"""
import sys, os, cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'engine'))
from prep import paper_mask, PAPER, INK
ROOT = os.environ.get('MT_ROOT', '/home/user/ep11')
SRC = {'01': 'gen/01_field_v2', '02': 'gen/P1_stockwell', '03': 'gen/P2_sinner', '04': 'gen/4b', '04k': 'gen/04k2', '05': 'gen/05c', '07': 'gen/07',
       '08': 'gen/08', '09': 'gen/09', '10': 'gen/10b', '11': 'gen/R2', '12': 'gen/12b', '13': 'gen/13b', '14': 'fin/14', '15': 'gen/15', '16': 'gen/16b',
       '17': 'gen/17', '18': 'fin/18', '20': 'fin/20', '21': 'gen/21', '22': 'gen/22', '23': 'gen/23b', '24': 'gen/24', '25': 'gen/25', '26': 'gen/26b',
       '27': 'gen/27', '28': 'gen/28', '29': 'gen/29', '31': 'gen/31b', '32': 'gen/32', '33': 'gen/33', '34': 'gen/34', '35': 'gen/35', '36': 'gen/36b',
       '37': 'fin/37', '38': 'gen/38', '39': 'gen/39', '41': 'fin/41', '43': 'gen/43', '44': 'gen/44', '45a': 'gen/45a2', '45b': 'gen/45b', '46': 'gen/46',
       '47': 'gen/47', '48': 'gen/48'}
CROP = {'07': .045, '08': .03, '21': .045, '22': .045, '28': .03, '32': .04, '33': .04, '34': .045, '36': .045, '38': .045, '41': .045, '43': .035}   # drawn frame / ragged paper edge


def tone(img, lo=.03, hi=.95):
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    return np.clip(INK + (PAPER - INK) * np.clip((g - lo) / (hi - lo), 0, 1)[..., None], 0, 255).astype(np.uint8)


def photo(img):
    """the restored photograph: JPEG blocks of the scan smoothed out of the sky only, then the paper tone"""
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); h, w = g.shape; soft = cv2.GaussianBlur(cv2.medianBlur(g, 21), (0, 0), 14).astype(np.float32)
    act = cv2.GaussianBlur(np.abs(g.astype(np.float32) - cv2.GaussianBlur(g, (0, 0), 9)), (0, 0), 7); sky = ((g > 140) & (act < 9)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(sky, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)))
    keep = np.isin(lab, [i for i in range(1, n) if st[i, 1] < 60 and st[i, 4] > 40000]).astype(np.float32); m = cv2.GaussianBlur(keep, (0, 0), 5)
    gr = np.random.default_rng(1).normal(0, 3.0, g.shape).astype(np.float32); o = g * (1 - m) + (soft + cv2.GaussianBlur(gr, (0, 0), .8) * 1.6) * m
    return tone(cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR), .02, 1.0)


if __name__ == '__main__':
    os.makedirs(f'{ROOT}/plates', exist_ok=True)
    for k in sys.argv[1:] or SRC:
        img = cv2.imread(f'{ROOT}/{SRC[k]}.png')
        if k in CROP:
            h, w = img.shape[:2]; c = CROP[k]; img = cv2.resize(img[int(h * c):int(h * (1 - c)), int(w * c):int(w * (1 - c))], (w, h), interpolation=cv2.INTER_LANCZOS4)
        cv2.imwrite(f'{ROOT}/plates/{k}.png', photo(img) if k == '11' else tone(img))
        if k != '11': cv2.imwrite(f'{ROOT}/plates/{k}_paper.png', (paper_mask(img) * 255).astype(np.uint8))
        print('plate', k, img.shape[1], 'x', img.shape[0], flush=True)
