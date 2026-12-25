"""The end (shots 34-35) as a finished piece: plates of vanish.py -> vanish.cpp -> the words of the tape -> film grain -> mp4. No sound.
ENV=env.npy python end.py platesdir vanish_binary out.mp4 [first last]"""
import sys, os, subprocess, numpy as np; from PIL import Image; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from words import *; from shots import SHOTS, T, FPS, CUPS, TAPE; import beam
D, BIN, OUT = sys.argv[1:4]; NF = T[-2][1] + T[-1][1]; R = [int(q) for q in sys.argv[4:6]] or [0, NF]; START, DUR = 1.80, 3.3      # he starts to go on the word «φαντάσματα»
for n in 'ab' if not (os.path.exists(D + '/b.rgb') and os.path.getmtime(D + '/b.rgb') > os.path.getmtime(D + '/b.png')) else '': np.asarray(Image.open(f'{D}/{n}.png').convert('RGB')).tofile(f'{D}/{n}.rgb')
p = subprocess.Popen([BIN, D, str(W), str(H), str(R[0]), str(R[1]), str(FPS), str(START), str(DUR)], stdout=subprocess.PIPE)
v = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
ZB = np.fromfile(D + '/zb.f32', np.float32).reshape(H, W); CAM = np.fromfile(D + '/cam.f32', np.float32); rng = np.random.default_rng(4); GR = [cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .8) * 2.2 for _ in range(6)]; st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(float(np.clip((x - a) / (b - a), 0, 1)))
T0 = T[-2][0] / FPS; (a1, b1, *_), (a2, b2, *_) = [(a - TAPE['34'][1], b - TAPE['34'][1]) for a, b, _, _ in TAPE['34'][4]]; ENV = np.load(os.environ['ENV']); q = np.array([x.max() for x in np.array_split(ENV[int((T0 + a1) * 100):int((T0 + b2) * 100)], 90)]); wave = np.clip((q / np.percentile(q, 97)) ** .8, .04, 1)      # his real voice
for f in range(*R):
    t = f / FPS; im = np.frombuffer(p.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3).astype(np.float32); k = st(a1 - .25, a1, t) * (1 - st(3.1, 3.7, t)); said = .5 * np.clip((t - a1) / (b1 - a1), 0, 1) + .5 * np.clip((t - a2) / .85, 0, 1)
    im = beam.steam(im, ZB, CAM, t + 3, CUPS[3], .65, seed=3, blur=2.5)                                    # the only thing that goes on moving when he is gone
    if k > 0: im = tape(im, ['«Είστε τρελός.', 'Βλέπετε φαντάσματα.»'], said, wave, k=k, y=1440)
    lum = im.mean(2, keepdims=True) / 255; im = im + GR[f % 6][..., None] * (.35 + 2.2 * lum * (1 - lum)); v.stdin.write(np.clip(im, 0, 255).astype(np.uint8).tobytes())
v.stdin.close(); v.wait(); p.wait(); print('done', R)
