"""The sun in the air of the carriage, added after the render from the depth of every pixel: march along each ray and gather the light where the sun comes through the panes.
haze(rgb, z, cam, t) : rgb float 0-255, z metres, cam = 13 numbers of cam.f32 (scaled to this width). t moves the dust."""
import numpy as np, cv2
SUN = np.float32((.42, -.80, -.42)); WY, PANES, ROWS = 2.88, ((.565, 1.335), (2.545, 3.315)), ((.94, 1.31), (1.37, 1.70))
def st(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def sun(x, y, z):                                       # how much of the sun reaches a point: 0..1, the edge softer the farther from the glass
    t = (WY - y) / -SUN[1]; X, Z = x - SUN[0] * t, z - SUN[2] * t; e = .012 + .02 * np.maximum(t, 0); box = lambda q, a, b: st(a - e, a + e, q) * (1 - st(b - e, b + e, q)); return sum(box(Z, *r) for r in ROWS) * sum(box(X, *p) for p in PANES) * (t > 0)
def haze(img, z, cam, t=0., amount=1., n=44, q=3, seed=5):
    H, W = z.shape; h, w = H // q, W // q; zz = cv2.resize(z, (w, h), interpolation=cv2.INTER_NEAREST); o, r, u, f, k = cam[:3], cam[3:6], cam[6:9], cam[9:12], cam[12]; X, Y = np.meshgrid((np.arange(w) + .5) * q - W / 2, H / 2 - (np.arange(h) + .5) * q); d = f + (X / k)[..., None] * r + (Y / k)[..., None] * u; ln = np.linalg.norm(d, axis=2)
    acc = np.zeros((h, w), np.float32); far = np.minimum(zz, 5.); rng = np.random.default_rng(seed); j = rng.random((h, w)).astype(np.float32)
    for i in range(n):
        s = far * (i + j) / n; p = o + d * s[..., None]; a = sun(p[..., 0], p[..., 1], p[..., 2]); c = p * 4.2 + (0, .10 * t, .05 * t); m = .72 + .28 * np.sin(c[..., 0] * 1.9 + 2 * np.sin(c[..., 2] + .3 * t)) * np.sin(c[..., 1] * 1.3 + 1.7 * np.sin(c[..., 0] * .8 - .2 * t)); acc += (a * m * far * ln / n).astype(np.float32)
    acc = cv2.GaussianBlur(acc, (0, 0), 2.2); acc = cv2.resize(acc, (W, H), interpolation=cv2.INTER_CUBIC); lin = (np.clip(img, 0, 255) / 255) ** 2.2; lin = lin + acc[..., None] * np.float32((1., .80, .56)) * .085 * amount; return np.clip(lin / (1 + .12 * lin), 0, 1) ** (1 / 2.2) * 255
