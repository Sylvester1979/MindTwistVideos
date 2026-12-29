"""Downloads what a flight needs into ./dem and ./data (skips what is there). Free sources, no keys:
heights = AWS Terrain Tiles (terrarium), coasts/rivers/lakes/borders = Natural Earth 10m, local detail = OpenStreetMap (Overpass)."""
import math, os, subprocess, sys
from geo import *

os.makedirs('dem', exist_ok=True); os.makedirs('data', exist_ok=True)
S = 2 * math.pi * R; L = []
for k in range(6):
    z = 6 + k; x0, y1, g = lvl(k); n = 2 ** z; t = S / n
    a = int((x0 + FX + S / 2) / t); b = int((x0 + FX + g * N + S / 2) / t); c = int((S / 2 - (y1 + FY)) / t); d = int((S / 2 - (y1 + FY - g * N)) / t)
    for x in range(a, b + 1):
        for y in range(max(0, c), min(n - 1, d) + 1):
            f = f'dem/{z}_{x}_{y}.png'
            if not os.path.exists(f):
                L.append(f'url = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x % n}/{y}.png"\noutput = "{f}"\n')
if L:
    open('tiles.cfg', 'w').write(''.join(L)); subprocess.run('curl -sS -Z --parallel-max 40 --retry 3 -K tiles.cfg 2>/dev/null', shell=True)
print('tiles', len(os.listdir('dem')))

NE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/'
for f in ('land', 'minor_islands', 'lakes', 'rivers_lake_centerlines', 'rivers_europe', 'admin_0_boundary_lines_land'):
    if not os.path.exists(f'data/ne_10m_{f}.geojson'):
        subprocess.run(['curl', '-sfSL', '-o', f'data/ne_10m_{f}.geojson', f'{NE}ne_10m_{f}.geojson'], check=True)


def overpass(out, bbox, body):
    if os.path.exists(out): return
    w, s, e, n = bbox; q = f'[out:json][timeout:100][bbox:{s},{w},{n},{e}];({body});out geom;'
    subprocess.run(['curl', '-sS', '-f', '-m', '115', '-A', 'MindTwistGR-mapfly/1.0', '-o', out + '.part', '--data-urlencode', 'data=' + q,
                    'https://overpass-api.de/api/interpreter'], check=True)          # without a User-Agent it answers 406
    os.rename(out + '.part', out)


overpass('data/mid.json', CFG.MID_BBOX, 'way[waterway=river];way[highway~"^(trunk|primary)$"];')
overpass('data/near.json', CFG.NEAR_BBOX, 'way[waterway=river];way[waterway=canal][name];way[natural=wood](if:length()>900);way[landuse=forest](if:length()>900);'
         'way[highway~"^(primary|secondary|tertiary)$"];way[boundary=administrative][admin_level=2];')
print('data ok')
