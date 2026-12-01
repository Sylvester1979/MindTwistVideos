"""Episode 6, v4.4 word times (1/12). Whisper on the v4.4 voice skipped two passages («Ντέσμοντ Ντος. Αντβεντιστής…»,
«Ξανά και ξανά, για ώρες. Αργότερα θα πει ότι»), so: the v4.3 alignment (good, 92%) is carried through the edit map,
and only the two new phrases (A, B) take their words from the v4.4 whisper.
  in : audio/align_edit_v43.json, audio/align_v44_whisper.json, audio/voice_map_v44.json (edit_voice06b.py)
  out: audio/align_edit.json
usage: MT_ROOT=/home/user/ep06 python3 align_merge06.py"""
import json, os
ROOT = os.environ.get('MT_ROOT', '/home/user/ep06')
M = json.load(open(f'{ROOT}/audio/voice_map_v44.json'))


def to1(t):                                    # v4.3 time -> stage-1 time (None inside a replaced phrase)
    for p in M['parts']:
        if p['src'] == 'v' and p['src_t0'] <= t < p['src_t0'] + p['len']:
            return p['st1'] + (t - p['src_t0'])
    return None


def to2(t1):                                   # stage-1 -> v4.4 (a time inside a cut pause goes to the cut point)
    best = None
    for k in M['keep']:
        if t1 >= k['t1']: best = k
    return best['st2'] + min(t1 - best['t1'], best['len'])


old = [w for s in json.load(open(f'{ROOT}/audio/align_edit_v43.json')) for w in s['words']]
new = [w for s in json.load(open(f'{ROOT}/audio/align_v44_whisper.json')) for w in s['words']]
words = []
for w in old:
    a, b = to1(w['s']), to1(w['e'])
    if a is None or b is None: continue
    words.append({**w, 's': round(to2(a), 3), 'e': round(to2(b), 3)})
spans = []
for p in M['parts']:
    if p['src'] in ('A', 'B'):
        spans.append((to2(p['st1']), to2(p['st1'] + p['len'])))
for w in new:                                  # a word belongs to a new phrase if it starts inside it (whisper lets the
    for a, b in spans:                         # last word run on into the pause: its end is clamped to the phrase)
        if a - 0.05 <= w['s'] < b:
            words.append({**w, 'e': min(w['e'], b)})
words.sort(key=lambda w: w['s'])
json.dump([{'words': words}], open(f'{ROOT}/audio/align_edit.json', 'w'), ensure_ascii=False, indent=0)
print(f'{len(words)} words: {len(old)} from v4.3 (minus the replaced phrases), new A/B spans {[(round(a, 2), round(b, 2)) for a, b in spans]}')
