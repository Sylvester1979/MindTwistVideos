"""The bow of 04 -> 04k as one real movement (user 23/12, 09:59: the hard swap of the two drawings looked like cheap anime).
The two drawings share their background, so only the men move: each man is cut out, matching points (cap, eye, nose, buttons, belt,
cuffs ...) carry him from pose A to pose B through a thin-plate warp, optical flow closes what is left, and the ink of the two
drawings changes hands in the middle of the movement.
bow(w) -> the plate at w = 0 (standing) .. 1 (bowed), 1530x2720, uint8. usage: MT_ROOT=... python3 bow11.py test out.jpg"""
import os, sys, functools
import cv2, numpy as np
ROOT = os.environ.setdefault('MT_ROOT', '/home/user/ep11')
S = 1530 / 700
a = lambda *p: [(100 + x / .72, 680 + y / .72) for x, y in p]                  # read off a grid picture (0.72, from 100, 680)
b = lambda *p: [(100 + (x - 958) / .72, 680 + y / .72) for x, y in p]
c = lambda *p: [(x * S, y * S) for x, y in p]
MEN = [
    (a((130, 122), (165, 75), (240, 38), (280, 30), (310, 45), (293, 78), (207, 117), (333, 127), (200, 160), (312, 178), (290, 194), (295, 238), (172, 200), (275, 152),
       (165, 205), (258, 262), (185, 318), (300, 250), (60, 300), (110, 262), (293, 385), (293, 418), (345, 350), (360, 470), (225, 450), (236, 563), (240, 682), (310, 497), (312, 542), (314, 580),
       (115, 540), (30, 500), (205, 655), (130, 730), (190, 795), (395, 670), (395, 740)) + c((60, 985), (302, 985), (170, 1005), (235, 1000), (108, 1100), (195, 1155), (285, 1105), (190, 1050), (110, 1150)),
     b((1245, 120), (1270, 103), (1350, 108), (1398, 124), (1425, 150), (1393, 182), (1298, 172), (1403, 240), (1272, 207), (1358, 272), (1328, 275), (1322, 305), (1234, 235), (1340, 235),
       (1225, 210), (1275, 308), (1190, 335), (1335, 312), (1062, 318), (1130, 255), (1287, 422), (1283, 452), (1345, 385), (1340, 490), (1211, 468), (1199, 580), (1187, 697), (1275, 528), (1270, 566), (1265, 605),
       (1080, 560), (1005, 480), (1160, 655), (1085, 720), (1130, 795), (1350, 690), (1335, 760)) + c((40, 985), (290, 985), (165, 1005), (212, 1005), (108, 1100), (195, 1155), (283, 1105), (190, 1050), (110, 1150))),
    (a((700, 22), (688, 48), (686, 83), (657, 128), (760, 38), (850, 105), (805, 62), (822, 140), (727, 102), (768, 112), (782, 160), (667, 180), (700, 239), (687, 206), (703, 150), (803, 190), (815, 205), (728, 250), (835, 262), (880, 288),
       (757, 362), (745, 383), (729, 448), (724, 519), (720, 590), (669, 380), (667, 448), (665, 517), (662, 586), (925, 375), (928, 520), (652, 480), (850, 515), (752, 605), (812, 622), (895, 655), (860, 735), (800, 800), (620, 740), (640, 600))
     + c((437, 970), (642, 965), (545, 995), (468, 1100), (560, 1150), (600, 1080), (520, 1050)),
     b((1480, 125), (1473, 162), (1497, 190), (1494, 243), (1560, 110), (1641, 122), (1622, 101), (1637, 160), (1540, 187), (1583, 172), (1612, 203), (1528, 268), (1582, 306), (1553, 291), (1545, 240), (1643, 205), (1665, 213), (1605, 297), (1712, 265), (1765, 285),
       (1672, 378), (1665, 405), (1668, 470), (1679, 536), (1689, 603), (1587, 415), (1606, 480), (1620, 541), (1631, 606), (1835, 360), (1873, 530), (1590, 500), (1802, 515), (1722, 605), (1765, 620), (1865, 632), (1835, 715), (1775, 805), (1592, 760), (1585, 622))
     + c((448, 970), (660, 960), (545, 995), (468, 1100), (560, 1150), (600, 1080), (520, 1050)))]
MEN = [(np.float64(p), np.float64(q)) for p, q in MEN]
W, H = 1530, 2720; G = 10                                                       # the warps are solved every 10 px and enlarged


def tps(P, Q, lam=60.):
    """backward map: for every pixel x near P the place in Q, as a full-size (H, W, 2) float32"""
    U = lambda r2: r2 * np.log(r2 + 1e-9); n = len(P); sc = 1000.
    p, q = P / sc, Q / sc; K = U(((p[:, None] - p[None]) ** 2).sum(2)) + np.eye(n) * lam * 1e-6; A = np.zeros((n + 3, n + 3)); A[:n, :n] = K; A[:n, n] = 1; A[:n, n + 1:] = p; A[n, :n] = 1; A[n + 1:, :n] = p.T
    w = np.linalg.solve(A, np.vstack([q - p, np.zeros((3, 2))]))
    gx, gy = np.meshgrid((np.arange(W // G + 1) * G) / sc, (np.arange(H // G + 1) * G) / sc); g = np.stack([gx.ravel(), gy.ravel()], 1)
    d = U(((g[:, None] - p[None]) ** 2).sum(2)) @ w[:n] + w[n] + g @ w[n + 1:]
    d = (d * sc).reshape(gx.shape + (2,)).astype(np.float32); X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    f = cv2.remap(d, X / G, Y / G, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); f[..., 0] += X; f[..., 1] += Y; return f


@functools.lru_cache(1)
def data():
    A, B = (cv2.imread(f'{ROOT}/plates/{k}.png') for k in ('04', '04k')); out = []
    XY = np.stack(np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)), 2); ms = []
    for P, Q in MEN:
        m2 = []
        for I, pts, k in ((A, P, '04'), (B, Q, '04k')):
            D = np.load(f'{ROOT}/depth_hd/{k}.npy').astype(np.float32); D = cv2.resize(D, (W, H)); inner = np.median([D[int(min(H - 1, y)), int(min(W - 1, x))] for x, y in pts[15:30]])
            s = 4; w, h = W // s, H // s; g = np.full((h, w), cv2.GC_BGD, np.uint8); hull = cv2.convexHull(np.float32(pts / s)).astype(np.int32)
            z = np.zeros((h, w), np.uint8); cv2.fillConvexPoly(z, hull, 1); big = cv2.dilate(z, np.ones((25, 25), np.uint8)); d = cv2.resize(D, (w, h)); near = np.abs(d - inner) < .10 * (D.max() - D.min())
            g[big > 0] = cv2.GC_PR_BGD; g[(big > 0) & near] = cv2.GC_PR_FGD; g[(cv2.erode(z, np.ones((9, 9), np.uint8)) > 0) & cv2.erode(near.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)] = cv2.GC_FGD
            cv2.grabCut(cv2.resize(I, (w, h), interpolation=cv2.INTER_AREA), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
            m = ((g == 1) | (g == 3)).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(m); m = (lab == 1 + np.argmax(st[1:, 4])).astype(np.float32)
            m2.append(np.clip((cv2.GaussianBlur(cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC), (0, 0), 3) - .28) / .3, 0, 1))
        full = tps(Q, P); Aw = cv2.remap(A, full, None, cv2.INTER_LINEAR); y = lambda I: cv2.GaussianBlur(cv2.cvtColor(I, cv2.COLOR_BGR2GRAY), (0, 0), 2)[::2, ::2]   # what the points missed
        dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); dis.setFinestScale(2); R = dis.calc(y(B), y(Aw), None)
        R = cv2.GaussianBlur(cv2.resize(R, (W, H)) * 2, (0, 0), 9); mag = np.linalg.norm(R, axis=2, keepdims=True); R *= np.minimum(1, 18 / (mag + 1e-3)) * np.clip((np.arange(H, dtype=np.float32) - 950) / 60, 0, 1)[:, None, None]; out.append((P, Q, *m2, R))
    mA = np.maximum(out[0][2], out[1][2]); mB = np.maximum(out[0][3], out[1][3]); k = np.ones((29, 29), np.uint8); f = lambda m: cv2.GaussianBlur(cv2.dilate(m, k), (0, 0), 5)[..., None]
    a_, b_ = f(mA), f(mB); both = ((a_ > .02) & (b_ > .02)).astype(np.uint8)[..., 0]; C = A * (1 - a_) + B * a_                    # the field without them: A's where he is not, else B's ..
    q = cv2.inpaint(cv2.resize(np.uint8(C), (W // 4, H // 4), interpolation=cv2.INTER_AREA), cv2.dilate(cv2.resize(both, (W // 4, H // 4), interpolation=cv2.INTER_NEAREST), np.ones((5, 5), np.uint8)), 5, cv2.INPAINT_TELEA)
    e = cv2.GaussianBlur(cv2.dilate(both, np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 3)[..., None]; C = C * (1 - e) + cv2.resize(q, (W, H), interpolation=cv2.INTER_CUBIC) * e   # .. and painted in where both stand
    BA = A * (1 - a_) + C * a_; BB = B * (1 - b_) + C * b_
    return A, B, BA.astype(np.float32), BB.astype(np.float32), out


@functools.lru_cache(4)
def bow(w):
    A, B, BA, BB, men = data()
    if w <= 0: return A
    if w >= 1: return B
    o = BA * (1 - w) + BB * w; s = min(1., max(0., (w - .30) / .40)); s = s * s * (3 - 2 * s)                 # the ink changes hands in the middle
    for P, Q, ma, mb, R in men:
        X = P + (Q - P) * w; fa, fb = tps(X, P), tps(X, Q); r = cv2.remap(R, fb, None, cv2.INTER_LINEAR); fa = fa + r * w; fb = fb - r * (1 - w)
        g = lambda I, f: cv2.remap(I, f.astype(np.float32), None, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        al = np.clip(g(ma, fa) * (1 - s) + g(mb, fb) * s, 0, 1)[..., None]; o = o * (1 - al) + (g(A, fa) * (1 - s) + g(B, fb) * s) * al
    return np.clip(o, 0, 255).astype(np.uint8)


if __name__ == '__main__':
    ws = [0, .15, .35, .5, .65, .85, 1]; f = lambda I: cv2.resize(I[600:2720, :], (440, 610), interpolation=cv2.INTER_AREA)
    _, _, BA, _, men = data(); m = np.maximum(men[0][2], men[1][2]); mk = np.maximum(men[0][3], men[1][3])
    print('masks', m.mean(), mk.mean()); cv2.imwrite(sys.argv[2], np.vstack([np.hstack([f(bow(w)) for w in ws[:4]]), np.hstack([f(bow(w)) for w in ws[4:6]] + [f(np.uint8(BA)), cv2.cvtColor(f(np.uint8(m * 160 + mk * 90)), cv2.COLOR_GRAY2BGR)])]), [1, 72])
