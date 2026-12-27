# swap.py OLD.pkl NEW.pkl OUT.pkl: the jacket and shirt of a newly built figure into an approved one; collar, clay fills, head and hands stay as they are
import pickle, sys, numpy as np
A, B = [pickle.load(open(p, 'rb')) for p in sys.argv[1:3]]; B = {n: (v, f) for n, _, v, f in B if n in ('jacket', 'shirt')}; o = []
for n, m, v, f in A:
    if n in B: assert len(v) == len(B[n][0]) and len(f) == len(B[n][1]); d = np.linalg.norm(v - B[n][0], axis=1) * 1000; print(n, 'max mm', d.max().round(1), 'share > 1 mm', (d > 1).mean().round(3)); v = B[n][0]
    o.append((n, m, v, f))
pickle.dump(o, open(sys.argv[3], 'wb'))
