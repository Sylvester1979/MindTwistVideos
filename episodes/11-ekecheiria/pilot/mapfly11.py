"""Map flight, pilot of 26/12/2026 (approved by the user as a tool for the next episodes): Europe -> Frelinghien -> plate 05 («the field»).
NOT in the published episode 11. Template for the next config: copy it and change what is below. Widths are Mercator units (km here x 1,580)."""
from geo import ZUIDERZEE

PLACE = (2.9323, 50.7122); K_LAT = 50.7                       # Frelinghien
START, AIM = (6.3, 49.6), (2.9335, 50.7115)                   # what the camera looks at: at first, on arrival
W0, W1 = 2646e3, 13.6e3                                       # frame width there: Europe, 8.6 km
DUR = 10.4
KEYS = [(0, 2720e3, 13), (.7, 2600e3, 14.5), (5.9, 16.0e3, 51), (8.05, 13.2e3, 56), (9.55, 900, 80.4), (DUR, 640, 80.4)]      # seconds, width, tilt
# down between the two trench lines, looking north; the horizon lands on the horizon of the painting
DIVE = dict(t=7.45, foot=(2.92745, 50.6985), heading=-1.6); PLANKS = (0, -1500)
PAINT = 'plates/05.png'; PAINT_HORIZON = .35; DISSOLVE = (8.95, 9.85)

MID_BBOX = (1.4, 49.75, 4.6, 51.6); NEAR_BBOX = (2.52, 50.47, 3.22, 50.91)          # W, S, E, N
MAIN_RIVER = lambda n: ('Lys' in n and 'Vieille' not in n) or 'Leie' in n
BORDERS = [('France', 'Belgium')]                             # only borders that were the same then
SEA_PATCH = [ZUIDERZEE]

# FRONT_NEAR = the line of maps11.py (hamlets named in the sources, good to a few hundred metres).
FRONT_NEAR = [(2.965, 50.905), (2.975, 50.875), (2.962, 50.846), (2.930, 50.824), (2.885, 50.813), (2.868, 50.800), (2.862, 50.785), (2.868, 50.768),
              (2.886, 50.757), (2.902, 50.746), (2.914, 50.7375), (2.9185, 50.7295), (2.9215, 50.720), (2.9268, 50.7115), (2.9275, 50.700),
              (2.938, 50.690), (2.940, 50.682), (2.928, 50.668), (2.905, 50.652), (2.881, 50.639), (2.862, 50.627), (2.847, 50.6185), (2.826, 50.612),
              (2.806, 50.605), (2.792, 50.598), (2.776, 50.590), (2.771, 50.582), (2.768, 50.575), (2.760, 50.563), (2.757, 50.548), (2.765, 50.532),
              (2.760, 50.517), (2.756, 50.470)]
# !! NOT FACT-CHECKED: the rest of the Western Front (sea to Switzerland, December 1914) was put in FROM MEMORY for the pilot, town by town.
# !! Check it against a source (FACTCHECK.md) before it goes into any video.
FRONT_FAR = [(2.70, 51.165), (2.72, 51.14), (2.78, 51.09), (2.855, 51.035), (2.87, 50.98), (2.88, 50.94), (2.93, 50.915), (2.965, 50.905)] + FRONT_NEAR[1:] + [
    (2.75, 50.43), (2.74, 50.39), (2.80, 50.31), (2.76, 50.22), (2.65, 50.17), (2.63, 50.12), (2.66, 50.08), (2.68, 50.04), (2.71, 50.00), (2.78, 49.97),
    (2.80, 49.87), (2.76, 49.70), (2.83, 49.59), (2.93, 49.52), (3.12, 49.44), (3.33, 49.40), (3.52, 49.41), (3.70, 49.43), (3.90, 49.40), (4.08, 49.30),
    (4.28, 49.20), (4.55, 49.19), (4.75, 49.19), (4.90, 49.19), (5.07, 49.21), (5.20, 49.28), (5.38, 49.31), (5.47, 49.25), (5.58, 49.18), (5.60, 49.06),
    (5.54, 48.89), (5.64, 48.85), (5.85, 48.88), (6.05, 48.93), (6.23, 48.88), (6.53, 48.72), (6.80, 48.58), (6.90, 48.50), (6.98, 48.39), (7.05, 48.29),
    (7.08, 48.17), (7.05, 48.03), (7.15, 47.86), (7.12, 47.78), (7.17, 47.62), (7.17, 47.50)]


def labels(f, img, s):
    """f = fly.py. flat = letters lying on the map, sign = upright with a dot. fade(s, a, b, c, d): seen while the frame is a>b>c>d units wide,
    so that a name is gone before it reaches the edge."""
    t = s['t']; e1 = lambda a, d: f.ease(f.clamp01((t - a) / d)); A = f.fade(s, 1e9, 9e8, 1.75e6, 1.05e6)
    for ll, tx, sz in (((1.3, 46.9), 'ΓΑΛΛΙΑ', 88e3), ((10.2, 51.6), 'ΓΕΡΜΑΝΙΑ', 88e3), ((-1.6, 52.75), 'ΒΡΕΤΑΝΙΑ', 74e3)): img = f.flat(img, s, ll, tx, sz, A, 20)
    img = f.flat(img, s, (5.05, 50.62), 'ΒΕΛΓΙΟ', 30e3, f.fade(s, 2.2e6, 1.3e6, 6.6e5, 4.3e5), 14)
    for ll, tx in (((2.349, 48.857), 'Παρίσι'), ((4.352, 50.847), 'Βρυξέλλες')): img = f.sign(img, s, ll, tx, 46, f.fade(s, 2.1e6, 1.4e6, 3.2e5, 1.9e5), dy=-38, dotr=6)
    for ll, tx, sz in (((2.8846, 50.8522), 'Υπρ', 52), ((3.0635, 50.6366), 'Λιλ', 60), ((2.8822, 50.6867), 'Αρμαντιέρ', 46)):
        img = f.sign(img, s, ll, tx, sz, f.fade(s, 2.2e5, 1.2e5, 2.6e4, 1.75e4), dy=-46, dotr=8)
    n = e1(5.35, .8) * (1 - e1(7.85, .42))
    img = f.flat(img, s, (2.9640, 50.6925), 'ΓΑΛΛΙΑ', 760, n * .95, 16, stretch=1.35); img = f.flat(img, s, (2.9375, 50.7655), 'ΒΕΛΓΙΟ', 1250, n * .95, 16, stretch=1.35)
    n = e1(5.9, .6) * (1 - e1(8.0, .42))
    img = f.sign(img, s, (2.8975, 50.7270), 'Βρετανοί', 58, n, wg=520); img = f.sign(img, s, (2.9560, 50.7270), 'Γερμανοί', 58, n, wg=520)
    e = 1 - e1(8.0, .42)
    return f.sign(img, s, PLACE, 'Φρελινγκιέν', 88, e1(4.6, .5) * e, dx=292, dy=6, wg=680, dotr=f.lerp(8, 17, e1(4.6, 1.4)), ring=True, ta=e1(5.75, .5) * e)
