"""Shared geometry of a map flight, and the episode's settings (MAPFLY_CFG = path of its config module, see README.md).
Units: Web-Mercator metres relative to CFG.PLACE (1 real metre = K units there)."""
import importlib.util, math, os
import numpy as np

# The Netherlands before the Afsluitdijk (1932) and the polders (1930-68): put it in CFG.SEA_PATCH for anything earlier
ZUIDERZEE = [(5.02, 52.93), (5.08, 52.86), (5.12, 52.76), (5.24, 52.75), (5.29, 52.69), (5.17, 52.64), (5.05, 52.64), (5.04, 52.57), (5.10, 52.49),
             (5.08, 52.42), (5.03, 52.38), (5.12, 52.33), (5.24, 52.31), (5.40, 52.28), (5.50, 52.29), (5.55, 52.34), (5.72, 52.42), (5.83, 52.50),
             (5.86, 52.56), (5.93, 52.62), (5.95, 52.70), (5.86, 52.78), (5.72, 52.83), (5.58, 52.84), (5.42, 52.85), (5.38, 52.92), (5.40, 53.05),
             (5.41, 53.15), (5.25, 53.12), (5.05, 53.0)]

_s = importlib.util.spec_from_file_location('mapfly_cfg', os.environ['MAPFLY_CFG'])
CFG = importlib.util.module_from_spec(_s); _s.loader.exec_module(CFG)
R = 6378137.0


def merc(lon, lat):
    lon = np.asarray(lon, float); lat = np.asarray(lat, float)
    return R * np.radians(lon), R * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


PLACE = CFG.PLACE
FX, FY = map(float, merc(*PLACE))


def rel(lon, lat):
    x, y = merc(lon, lat); return x - FX, y - FY


K = 1 / math.cos(math.radians(getattr(CFG, 'K_LAT', PLACE[1])))
W0, W1 = CFG.W0, CFG.W1                                   # frame width in units: the wide view and the arrival
START = tuple(map(float, rel(*CFG.START)))                # what the camera looks at in the wide view
DEST = tuple(map(float, rel(*CFG.AIM)))                   # ... and on arrival
DIVE = getattr(CFG, 'DIVE', None)                         # the last part: down to eye level (None = the flight stops on the map)
G = [2446.0 / 2 ** k for k in range(13)]; N = 4096        # 13 drawings of the same ground, each twice as fine; units per texel


def center(w):
    u = np.clip((w - W1) / (W0 - W1), 0, None); return DEST[0] + (START[0] - DEST[0]) * u, DEST[1] + (START[1] - DEST[1]) * u


def lvl(k):
    """(west edge, north edge, units per texel) of drawing k: centred where the camera looks when it needs it"""
    g = G[k]; cx, cy = center(max(W1, g * 1080 * 1.5)); cy += g * N * (.06 if k < 5 else .16)
    if k >= 10 and DIVE:
        cx, cy = rel(*DIVE['foot']); cx = float(cx); cy = float(cy) + g * N * .36
    return cx - g * N / 2, cy + g * N / 2, g
