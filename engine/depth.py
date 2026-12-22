"""Depth-Anything-V2 (Base) depth for each plate, 0 far .. 1 near.
  depth.py --hd KEYS   plates/{k}.png -> depth_hd/{k}.npy (half size, sharp edges, network at 518x924): for engine/cine.py, from ep11 on
  depth.py KEYS        img/{k}.png -> depth/{k}.npy (softened, paper border flattened): the old Plate.render
Setup in the Higgsfield sandbox (~1 min, gone when it restarts):
  cd /tmp; env -u PYTHONPATH python3 -I -m pip install --target /tmp/py --index-url https://download.pytorch.org/whl/cpu torch
  env -u PYTHONPATH python3 -I -m pip install --target /tmp/py transformers pillow
Run (in the background, ~10 s per plate): PYTHONPATH=/tmp/py HF_HOME=/tmp/hf python3 depth.py --hd S01 S02 ..."""
import sys, os, numpy as np, cv2, torch
from transformers import AutoImageProcessor, AutoModelForDepthEstimation
from PIL import Image
ROOT = os.environ.get('MT_ROOT', '/home/user/ww1')
torch.set_num_threads(os.cpu_count())
name = 'depth-anything/Depth-Anything-V2-Base-hf'
proc = AutoImageProcessor.from_pretrained(name)
model = AutoModelForDepthEstimation.from_pretrained(name).eval()

def infer(img, **kw):
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    with torch.no_grad(): return model(**proc(images=pil, return_tensors='pt', **kw)).predicted_depth

def norm(d):
    lo, hi = np.percentile(d, 1), np.percentile(d, 99.5); return np.clip((d - lo) / (hi - lo + 1e-6), 0, 1).astype(np.float32)

if sys.argv[1:2] == ['--hd']:
    os.makedirs(f'{ROOT}/depth_hd', exist_ok=True)
    for k in sys.argv[2:]:
        img = cv2.imread(f'{ROOT}/plates/{k}.png'); H, W = img.shape[:2]
        d = infer(img, size={'height': 924, 'width': 518})
        d = norm(torch.nn.functional.interpolate(d[None], size=(H // 2, W // 2), mode='bicubic')[0, 0].numpy())
        np.save(f'{ROOT}/depth_hd/{k}.npy', d); cv2.imwrite(f'{ROOT}/depth_hd/{k}.jpg', cv2.resize(d * 255, (300, int(300 * H / W))))
        print('depth_hd', k, flush=True)
    sys.exit()
os.makedirs(f'{ROOT}/depth', exist_ok=True)
for k in sys.argv[1:]:
    img = cv2.imread(f'{ROOT}/img/{k}.png')
    H, W = img.shape[:2]
    d = norm(torch.nn.functional.interpolate(infer(img)[None], size=(H, W), mode='bicubic', align_corners=False)[0, 0].numpy())
    pm = cv2.imread(f'{ROOT}/plates/{k}_paper.png', 0)
    if pm is not None:
        pm = pm.astype(np.float32) / 255
        inner = d[pm < 0.5]
        mid = float(np.median(inner)) if inner.size else 0.5
        d = d * (1 - pm) + mid * pm
    d = cv2.bilateralFilter(d, 9, 0.08, 9)
    d = cv2.GaussianBlur(d, (0, 0), 2.5)
    np.save(f'{ROOT}/depth/{k}.npy', d.astype(np.float16))
    cv2.imwrite(f'{ROOT}/depth/{k}.png', (d * 255).astype(np.uint8))
    print('depth', k, flush=True)
