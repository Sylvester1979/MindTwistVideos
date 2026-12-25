"""Scanned materials from Poly Haven (CC0) -> $EP12/tex/<name>_<map>.jpg, with dims.json (metres) and the light and dark ends of each picture"""
import json, os, subprocess, numpy as np
from concurrent.futures import ThreadPoolExecutor
OUT = os.environ.get('EP12', '/home/user/ep12') + '/tex/'; os.makedirs(OUT, exist_ok=True)
WANT = dict(rosewood_veneer_02='4k', sapele_veneer_02='2k', oak_veneer_01='2k', poly_wool_herringbone='2k', velour_velvet='2k', dirty_carpet='2k', wood_table_001='2k')
HDRI = 'niederwihl_forest'
def get(u): return subprocess.run(['curl', '-sf', '-m', '100', '-A', 'generic-client', u], capture_output=True, check=True).stdout
def one(n):
    f = json.loads(get('https://api.polyhaven.com/files/' + n)); d = json.loads(get('https://api.polyhaven.com/info/' + n))['dimensions']
    for k, s in (('Diffuse', 'col'), ('Rough', 'rough'), ('Displacement', 'disp')):
        p = f'{OUT}{n}_{s}.jpg'
        if not os.path.exists(p): open(p, 'wb').write(get(f[k][WANT[n]]['jpg']['url']))
    from PIL import Image; Image.MAX_IMAGE_PIXELS = None; g = lambda s: np.percentile(np.asarray(Image.open(f'{OUT}{n}_{s}.jpg').convert('RGB').resize((1024, 1024))).astype(float) / 255, (2, 50, 98), axis=(0, 1))
    return n, dict(size=[q / 1000 for q in d], **{s: g(s).round(4).tolist() for s in ('col', 'rough', 'disp')})
if __name__ == '__main__':
    with ThreadPoolExecutor(4) as p: r = dict(p.map(one, WANT))
    json.dump(r, open(OUT + 'dims.json', 'w'), indent=1)
    if not os.path.exists(OUT + 'forest.hdr'): open(OUT + 'forest.hdr', 'wb').write(get(json.loads(get('https://api.polyhaven.com/files/' + HDRI))['hdri']['4k']['hdr']['url']))
    print({k: (v['size'], [round(sum(q) / 3, 2) for q in v['col']]) for k, v in r.items()})
