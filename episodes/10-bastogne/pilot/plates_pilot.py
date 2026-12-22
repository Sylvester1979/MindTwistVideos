"""Plates of the pilot (22/12): writes plates/<key>_c.png (used by cine.Scene) and the layers of S33. Needs depth_hd/ (engine/depth.py --hd).
S28, S29: drawn flakes out of the skies · S31: the soldier holds the REAL Christmas message (A32, NARA/Wheeler copy) instead of AI gibberish
S33: the bomber as its own layer, a clean sky under it, and the town before the bomb (explosion and smoke removed)
usage: MT_ROOT=/home/user/ep10 python3 plates_pilot.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'engine'))
from cine import *
N = f'{ROOT}/plates'; load = lambda k: cv2.imread(f'{N}/{k}.png'); save = lambda k, i: cv2.imwrite(f'{N}/{k}.png', np.clip(i, 0, 255).astype(np.uint8))
def dep(k, s): return cv2.resize(np.load(f'{ROOT}/depth_hd/{k}.npy'), s)
K = lambda n: np.ones((n, n), np.uint8); G = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)

for k, far, low in (('S28', .05, .40), ('S29', .03, .25)):
    a = load(k); h, w = a.shape[:2]; yy = np.mgrid[0:h, 0:w][0]
    save(k + '_c', deflake(a, (cv2.dilate(dep(k, (w, h)), np.ones((25, 25))) < far) & (yy < h * low)))

# ---- S31: the letter. quad = the sheet's corners; hands = polygons that stay in front of it (px of the crop at 150,1580)
a = load('S31'); h, w = a.shape[:2]
quad = np.float32([[222, 1622], [728, 1655], [915, 2208], [495, 2152]])
m = np.zeros((h, w), np.uint8); cv2.fillPoly(m, [quad.astype(int)], 255); m = cv2.erode(m, K(37)); hand = np.zeros((h, w), np.uint8)
for pts in ([(100,235),(185,225),(250,255),(305,285),(312,318),(365,325),(375,365),(365,395),(368,410),(335,415),(320,435),(300,470),(230,480),(120,430),(100,330)],
            [(850,235),(680,240),(650,268),(560,290),(540,315),(550,345),(540,372),(585,395),(615,440),(640,490),(700,520),(850,560)]):
    cv2.fillPoly(hand, [np.int32([(x + 150, y + 1580) for x, y in pts])], 255)
m[hand > 0] = 0; m = G(m, 1.5).astype(np.float32)[..., None] / 255
blank = G(cv2.morphologyEx(a, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19))), 7).astype(np.float32)      # the paper without its letters
sheet = blank * .985 + G(np.random.default_rng(1).normal(0, 1, (h, w)).astype(np.float32), 1.1)[..., None] * 9
doc = cv2.cvtColor(load('A32'), cv2.COLOR_BGR2GRAY).astype(np.float32); bg = G(cv2.morphologyEx(doc, cv2.MORPH_CLOSE, K(21)), 9)
ink = np.clip((bg - doc) / bg * 2.6 - .12, 0, 1); ink[:, -14:] = 0; ink = ink[:1745]; H0, W0 = ink.shape
M = cv2.getPerspectiveTransform(np.float32([[-75, -150], [W0 + 75, -150], [W0 + 75, H0 + 130], [-75, H0 + 130]]), quad * 2)
ink = np.clip(cv2.resize(cv2.warpPerspective(G(ink, .8), M, (w * 2, h * 2)), (w, h), interpolation=cv2.INTER_AREA) * 1.25, 0, 1)[..., None] * .86
save('S31_c', a.astype(np.float32) * (1 - m) + (sheet * (1 - ink) + INK * ink) * m)

# ---- S33
a = load('S33'); h, w = a.shape[:2]; d = dep('S33', (w, h)); yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); rad = np.hypot(xx - 663, yy - 1505)
a = deflake(a, (cv2.dilate(d, np.ones((21, 21))) < .05) & (yy < h * .5) & (rad > 480), 21, 26)
pm = cv2.dilate(cv2.morphologyEx(((d > .25) & (yy < h * .262) & (xx < w * .72)).astype(np.uint8), cv2.MORPH_CLOSE, K(9)), K(7))
disc = np.zeros((h, w), np.uint8)                                               # the propeller discs belong to the plane
for c, r in (((581, 288), (92, 100)), ((905, 490), (62, 108))): cv2.ellipse(disc, c, r, 0, 0, 360, 1, -1)
after = cloudfill(a, cv2.dilate(np.maximum(pm, disc), K(25)), 71)
save('S33_plane', a); save('S33_matte', np.maximum(G(pm.astype(np.float32), 1.5), G(disc.astype(np.float32), 10) * .85) * 255); save('S33_after', after)
pg = np.zeros((h, w), np.uint8); cv2.fillPoly(pg, [np.int32(np.array([(118,585),(150,530),(115,470),(180,395),(200,405),(225,330),(240,285),(330,235),(450,150),(600,120),(600,600),(330,600),(250,612),(200,605)]) * 2.55)], 1)
hb = (pg > 0) & (cv2.dilate((d > .055).astype(np.uint8), K(5)) == 0)
bf = cloudfill(after.astype(np.uint8), hb.astype(np.uint8), 73); cap = G(hb.astype(np.float32), 9)[..., None]
bf = np.where(cap > 0, bf - cap * np.clip(G(bf, 60) - np.array([60, 63, 66]), 0, 200), bf)
save('S33_before', bf * (1 - .45 * np.exp(-(rad / 420) ** 2)[..., None] * (1 - cap)))              # the roofs were lit by the blast
print('plates ok')
