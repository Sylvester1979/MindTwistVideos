"""Episode 11 timeline (Christmas truce 1914) from the edited narration (voice_edit.wav: edit_voice11.py, option B 23/12).
Copy of timeline10.py without the rewind. SEG = the 48 shots of shots11.py (approved storyboard), with the shots that
change picture inside one phrase split: 04 (stand/bow), 40 (01, 04, bow, 05), 43 (Richards, the field), 45 (order, 1918, portraits).
After the last word: HOLD 3.0 s on 48.   usage: MT_ROOT=/home/user/ep11 python3 timeline11.py -> $MT_ROOT/timeline.json"""
import json, os, re, unicodedata, difflib, subprocess, ast
ROOT = os.environ.get('MT_ROOT', '/home/user/ep11')
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'shots11.py')).read()
S = ast.literal_eval(_src[_src.index('S = [') + 4:_src.index('\n]\n') + 2])
SPLIT = {
    '04': [('04', 'στέκονται έξω από τα χαρακώματά τους, ο ένας απέναντι στον άλλον.'), ('04k', 'Υποκλίνονται.')],
    '40': [('40a', 'Οι λοχαγοί βγαίνουν από τα χαρακώματα,'), ('40b', 'υποκλίνονται,'), ('40c', 'χαιρετιούνται'), ('40d', 'και ξανακατεβαίνουν.')],
    '43': [('43', 'Κι όμως, κατά τον στρατιώτη Ρίτσαρντς, την υπόλοιπη μέρα δεν πυροβόλησε κανείς.'), ('43b', 'Κάθε πλευρά περίμενε να αρχίσει η άλλη.')],
    '45': [('45a', 'Οι στρατηγοί απαγόρευσαν νέες εκεχειρίες.'), ('45b', 'Ο πόλεμος κράτησε σχεδόν τέσσερα χρόνια ακόμα.'), ('45c', 'Οι λοχαγοί επέζησαν.')],
}
SEG = []
for row in S:
    if row[0] == '#': continue
    parts = SPLIT.get(row[0], [(row[0], row[1])])
    assert ' '.join(p[1] for p in parts) == row[1], row[0]
    SEG += parts
KEEP = ['φον Ζίνερ', 'Κλίφτον Στόκγουελ', 'Φρανκ Ρίτσαρντς', '«Merry Christmas»', '«Thank you»', '«Κύριος ποιμαίνει με»']
NB = '¦'          # joins the words of a number so it is never split (not whitespace, not a letter)
VOFF = float(os.environ.get('VOFF', 0.3))    # narration starts here in the video
LEAD = 0.12                                    # CINE: cuts sit on the words, not in the pause before them
LEAD_OF = {}
HOLD = float(os.environ.get('HOLD', 3.0))    # after the last word: 48 stays and fades
CARD = 0.0
DISPLAY = [         # subtitles: digits like the earlier episodes (longest first)
    ('εικοσιέξι Δεκεμβρίου του χίλια εννιακόσια δεκατέσσερα', '26 Δεκεμβρίου του 1914'), ('τρεις πυροβολισμοί', '3 πυροβολισμοί'),
    ('δύο πυροβολισμούς', '2 πυροβολισμούς'), ('τέσσερα χρόνια', '4 χρόνια'),
]

def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.;»:!])\s+(?=[«A-ZΑ-ΩΆ-Ώα-ωά-ώ])', text) if s.strip()]


def chunks(sent, maxw=6):
    out = []
    for part in re.split(r'(?<=,)\s+', sent):
        w = part.split()
        n = max(-(-len(w) // maxw), -(-len(part) // 46))        # ep11: long words, a line never shrinks below size 48
        size = -(-len(w) // n)
        out += [' '.join(w[i:i + size]) for i in range(0, len(w), size)]
    WEAK = {'τα', 'το', 'η', 'ο', 'οι', 'την', 'τη', 'τον', 'της', 'των', 'του', 'τους', 'από', 'σε', 'για', 'με',
            'και', 'να', 'ένα', 'ένας', 'μια', 'στο', 'στη', 'στην', 'στα', 'στον', 'στους', 'προς', 'που', 'κι', 'ότι'}
    for i in range(len(out) - 1):
        w = out[i].split()
        while len(w) > 1 and w[-1].lower() in WEAK:
            out[i + 1] = w.pop() + ' ' + out[i + 1]
        out[i] = ' '.join(w)
    out = [c for c in out if c]
    i = 0
    while i < len(out) - 1:                     # never a lone word on screen: merge it forward if the line stays ≤ 7 words
        if len(out[i].split()) == 1 and len((out[i] + ' ' + out[i + 1]).split()) <= 7:
            out[i:i + 2] = [out[i] + ' ' + out[i + 1]]
        else:
            i += 1
    return out


def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^\w]', '', w)


def words_from_beats():
    """no ASR yet: spread each beat's words over its span by letter count (+1 per word for the gap)."""
    out = []
    for b in json.load(open(f'{ROOT}/audio/beats_edit.json')):
        ws = b['text'].split()
        L = [len(norm(w)) + 1 for w in ws]; tot = sum(L); t = b['t0']; span = b['t1'] - b['t0']
        for w, l in zip(ws, L):
            d = span * l / tot
            out.append({'w': w, 's': t, 'e': t + d * 0.92}); t += d
    return out


if __name__ == '__main__':
    p = f'{ROOT}/audio/whisper_edit.json'
    if os.path.exists(p):
        ww = [w for s in json.load(open(p)) for w in s['words']]; src = 'whisper'
    else:
        ww = words_from_beats(); src = 'beats (draft)'
    print('word times from', src)
    wn = [norm(w['w']) for w in ww]
    script, seg_chunks = [], []
    for si, (k, text) in enumerate(SEG):
        for a, _ in DISPLAY: text = text.replace(a, a.replace(' ', NB))      # a number is never split across subtitles
        for a in KEEP: text = text.replace(a, a.replace(' ', NB))             # nor a fixed term
        cl = [c for s in sentences(text) for c in chunks(s)]
        seg_chunks.append(cl)
        for c in cl:
            for w in c.replace(NB, ' ').split():
                if norm(w): script.append((si, norm(w), w))
    sn = [x[1] for x in script]
    sm = difflib.SequenceMatcher(a=sn, b=wn, autojunk=False)
    m, rep = {}, []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1): m[i1 + k] = j1 + k
        elif tag == 'replace': rep.append((i1, i2, j1, j2))    # misheard (Ζάκινθος) or a number heard as digits (1943)
    print(f'matched {len(m)}/{len(sn)} script words ({len(m) / len(sn):.0%})')
    print('heard differently:', ['/'.join(x[2] for x in script[i1:i2]) + ' = ' + '/'.join(w['w'].strip() for w in ww[j1:j2])
                                 for i1, i2, j1, j2 in rep])
    inrep = {i for i1, i2, _, _ in rep for i in range(i1, i2)}
    print('script words not heard:', [script[i][2] for i in range(len(sn)) if i not in m and i not in inrep])

    SIL = []
    if src == 'whisper':
        log = subprocess.run(['ffmpeg', '-i', f'{ROOT}/audio/voice_edit.wav', '-af', 'silencedetect=n=-42dB:d=0.18', '-f', 'null', '-'],
                             capture_output=True, text=True).stderr
        SIL = list(zip([float(v) for v in re.findall(r'silence_start: ([0-9.]+)', log)],
                       [float(v) for v in re.findall(r'silence_end: ([0-9.]+)', log)]))

    def snap(s, e):
        for a, b in SIL:
            if s >= a - 0.02 and e <= b + 0.02:      # whisper put the whole word inside a pause: it was said just before it
                return max(a - (e - s), 0.0), a
        for a, b in SIL:
            if a - 0.02 <= s < b: s = b
            if a < e <= b + 0.02: e = a
        return s, max(e, s + 0.1)

    times = [None] * len(sn)
    for i, j in m.items(): times[i] = snap(ww[j]['s'], ww[j]['e'])
    for i1, i2, j1, j2 in rep:                       # share the heard span among the script words by letters
        s0, e0 = snap(ww[j1]['s'], ww[j1]['e'])[0], snap(ww[j2 - 1]['s'], ww[j2 - 1]['e'])[1]
        L = [len(script[i][1]) + 1 for i in range(i1, i2)]; t = s0
        for i, l in zip(range(i1, i2), L):
            d = (e0 - s0) * l / sum(L); times[i] = (t, t + d); t += d
    known = [i for i in range(len(sn)) if times[i]]
    for i in range(len(sn)):
        if times[i] is None:
            lo = max([k for k in known if k < i], default=None); hi = min([k for k in known if k > i], default=None)
            if lo is None: times[i] = (times[hi][0],) * 2
            elif hi is None: times[i] = (times[lo][1],) * 2
            else:
                t = times[lo][1] + (i - lo) / (hi - lo) * (times[hi][0] - times[lo][1]); times[i] = (t, t)
    subs, first, idx = [], {}, 0
    for si, cl in enumerate(seg_chunks):
        for c in cl:
            n = len([w for w in c.replace(NB, ' ').split() if norm(w)])
            s0, s1 = times[idx][0], times[idx + n - 1][1]
            txt = c.replace(NB, ' ')
            for a, b in DISPLAY: txt = txt.replace(a, b)
            subs.append({'t0': round(s0 + VOFF, 2), 't1': round(s1 + VOFF + 0.15, 2), 'text': txt, 'k': SEG[si][0]})
            first.setdefault(si, s0)
            idx += n
    for a, b in zip(subs, subs[1:]): a['t1'] = min(a['t1'], b['t0'] - 0.02)
    shots = [{'k': k, 't0': 0.0 if si == 0 else round(first[si] + VOFF - LEAD_OF.get(k, LEAD), 2)} for si, (k, _) in enumerate(SEG)]
    for a, b in zip(shots, shots[1:]): a['t1'] = b['t0']
    words = [{'w': script[i][2], 'k': SEG[script[i][0]][0], 't0': round(times[i][0] + VOFF, 3), 't1': round(times[i][1] + VOFF, 3)}
             for i in range(len(sn))]
    t_card = round(times[-1][1] + VOFF + HOLD, 2)
    shots[-1]['t1'] = t_card
    T = round(t_card + CARD, 2)
    json.dump({'T': T, 'voff': VOFF, 'src': src, 'shots': shots, 'subs': subs, 'words': words}, open(f'{ROOT}/timeline.json', 'w'),
              ensure_ascii=False, indent=1)
    print('T =', T)
    for s in shots: print(f"{s['t0']:7.2f} {s['t1'] - s['t0']:5.2f}  {s['k']}")
