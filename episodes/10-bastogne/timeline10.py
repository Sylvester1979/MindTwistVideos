"""Episode 10 timeline (Bastogne, «NUTS!») from the edited narration (voice_edit.wav: edit_voice10.py, option B 20/12:
pauses 0.30 s, act boundaries 0.80 s, the first one 1.20 s for the rewind).
Word times: audio/whisper_edit.json (faster-whisper small on the raw take, mapped through the edit; see edit_voice10.py).
Each shot owns a span of the script; shot t0 = its first word - LEAD. Subtitles are timed on their own words.
REW (the fast rewind, 04 -> 01) fills the pause after «…ναι ή όχι.»: hard cuts on both sides, no crossfade.
After the last word: HOLD 3.0 s on A46 (the NARA original) and the video ends.
Copy of timeline09.py; the head (SEG, KEEP, DISPLAY, timings), the rewind and the word list changed. Text = data/script_v12.txt (389 words).
usage: MT_ROOT=/home/user/ep10 python3 timeline10.py   -> $MT_ROOT/timeline.json"""
import json, os, re, unicodedata, difflib, subprocess
ROOT = os.environ.get('MT_ROOT', '/home/user/ep10')

# (shot, narration it covers): storyboard v1 (data/SHOTS.md, approved 19/12).
# S = AI plate, A = archive, C = Wan clip (C26 = clip 1 again, C44 = its last frame), G = drawn in code (fx10/maps10)
SEG = [
    ('S01', 'Είναι Δεκέμβρης του χίλια εννιακόσια σαραντατέσσερα, και οι Γερμανοί έχουν περικυκλώσει τους Αμερικανούς.'),
    ('S02', 'Τους ζητούν να παραδοθούν.'),
    ('A03', 'Ο στρατηγός Άντονι Μακόλιφ απαντά γραπτώς, με μία λέξη.'),
    ('C04', 'Ο Γερμανός ταγματάρχης που παραλαμβάνει την απάντηση, δεν ξέρει αν σημαίνει ναι ή όχι.'),
    ('S05', 'Τρεις μέρες νωρίτερα, οι Γερμανοί έχουν εξαπολύσει μεγάλη επίθεση στα χιονισμένα δάση των Αρδεννών.'),
    ('G06', 'Στον δρόμο τους βρίσκεται η Μπαστόν, μια μικρή βελγική πόλη, κόμβος επτά δρόμων.'),
    ('S07', 'Για να την κρατήσουν, φτάνουν εκεί Αμερικανοί αλεξιπτωτιστές.'),
    ('S08', 'Δεν έχουν αρκετές κουβέρτες, ούτε μπότες για το χιόνι.'),
    ('G09', 'Σε δύο μέρες, ο κλοιός κλείνει γύρω τους.'),
    ('S10', 'Οι Γερμανοί είναι πολύ περισσότεροι.'),
    ('S11', 'Και τα φάρμακα τελειώνουν.'),
    ('S12', 'Τους Αμερικανούς, τους διοικεί ο Μακόλιφ,'),
    ('S13', 'που στη Νορμανδία είχε πηδήξει μαζί τους με αλεξίπτωτο, χωρίς να έχει εκπαιδευτεί ποτέ.'),
    ('S14', 'Στις εικοσιδύο Δεκεμβρίου, τέσσερις Γερμανοί πλησιάζουν με λευκή σημαία.'),
    ('S15', 'Φέρνουν τελεσίγραφο.'),
    ('S16', 'Οι Αμερικανοί έχουν δύο ώρες για «έντιμη παράδοση».'),
    ('S17', 'Αλλιώς, το γερμανικό πυροβολικό θα τους αφανίσει.'),
    ('S18', 'Όταν ο Μακόλιφ το μαθαίνει, αναφωνεί: «Aw, nuts!»'),
    ('G19', 'Στην αμερικανική αργκό, σημαίνει κάτι σαν «ανοησίες!».'),
    ('S20', 'Ενώ συζητά με το επιτελείο του τι να απαντήσει,'),
    ('S21', 'ένας αξιωματικός τον προτρέπει να γράψει ακριβώς αυτό που αναφώνησε.'),
    ('S22', 'Η απάντηση δακτυλογραφείται:'),
    ('G23', '«Προς τον Γερμανό διοικητή. Nuts! Ο Αμερικανός διοικητής.»'),
    ('S24', 'Αυτή είναι η απάντηση που παραλαμβάνει ο Γερμανός ταγματάρχης,'),
    ('S25', 'από τα χέρια του συνταγματάρχη Χάρπερ.'),
    ('C26', 'Τον ρωτά αν είναι θετική ή αρνητική. Αν είναι θετική, λέει, θα διαπραγματευτούν τους όρους.'),
    ('S27', 'Ο Χάρπερ, του εξηγεί ότι, σε απλά αγγλικά, σημαίνει «άντε στον διάολο».'),
    ('S28', 'Οι δύο ώρες περνούν.'),
    ('S29', 'Ο αφανισμός δεν έρχεται.'),
    ('S30', 'Την Παραμονή των Χριστουγέννων, ο Μακόλιφ γράφει στους άντρες του:'),
    ('S31', '«Θα ρωτήσετε τι χαρούμενο έχουν όλα αυτά. Πολεμάμε. Κάνει κρύο. Δεν είμαστε σπίτι.»'),
    ('A32', 'Και πιο κάτω: «Κρατάμε ακόμα τη Μπαστόν.»'),
    ('S33', 'Το ίδιο βράδυ, γερμανική βόμβα πέφτει στον σταθμό πρώτων βοηθειών.'),
    ('S34', 'Σκοτώνει πάνω από είκοσι τραυματίες,'),
    ('C35', 'και τη νοσοκόμα που τους φρόντιζε, τη Ρενέ Λεμέρ.'),
    ('S36', 'Ήταν τριάντα χρονών, από τη Μπαστόν,'),
    ('S37', 'και είχε γυρίσει σπίτι για τα Χριστούγεννα.'),
    ('A38', 'Έμεινε στην ιστορία ως «ο άγγελος της Μπαστόν».'),
    ('S39', 'Τα ξημερώματα των Χριστουγέννων, γερμανικά τανκς διασπούν τη γραμμή άμυνας.'),
    ('S40', 'Ως το μεσημέρι, οι Αμερικανοί τα έχουν καταστρέψει.'),
    ('C41', 'Την επομένη, τα πρώτα τανκς του στρατηγού Πάτον σπάνε τον κλοιό.'),
    ('S42', 'Στις φήμες ότι τους έσωσε ο Πάτον, ο Μακόλιφ απαντά:'),
    ('S43', '«Απορρίπτουμε κάθε υπονοούμενο ότι μας έσωσαν, ή ότι χρειαζόμασταν σωτηρία.»'),
    ('C44', 'Ο Γερμανός ταγματάρχης ρωτούσε αν η λέξη σήμαινε ναι ή όχι.'),
    ('S45', 'Την απάντηση την έδωσε η ίδια η Μπαστόν,'),
    ('A46', 'που δεν παραδόθηκε ποτέ.'),
]
KEEP = ['Άντονι Μακόλιφ', 'Ρενέ Λεμέρ', '«Aw, nuts!»', '«έντιμη παράδοση»', '«άντε στον διάολο»', '«ο άγγελος της Μπαστόν»',
        ]
NB = '¦'          # joins the words of a number so it is never split (not whitespace, not a letter)
VOFF = float(os.environ.get('VOFF', 0.3))    # narration starts here in the video
LEAD = 0.35                                    # cut to a shot this long before its first word
LEAD_OF = {'S05': 0.05}                        # after the rewind: cut on «Τρεις»
REW_AFTER = 'C04'                              # the rewind fills the pause after this shot's last word
REW_GAP = 0.10                                 # s after «όχι» before the rewind starts
HOLD = float(os.environ.get('HOLD', 3.0))    # after the last word: A46 stays and fades
CARD = float(os.environ.get('CARD', 0.0))    # end card: none
DISPLAY = [         # subtitles: digits like the earlier episodes (longest first)
    ('χίλια εννιακόσια σαραντατέσσερα', '1944'), ('εικοσιδύο Δεκεμβρίου', '22 Δεκεμβρίου'),
    ('Τρεις μέρες', '3 μέρες'), ('δύο μέρες', '2 μέρες'), ('τέσσερις Γερμανοί', '4 Γερμανοί'),
    ('δύο ώρες', '2 ώρες'), ('επτά δρόμων', '7 δρόμων'), ('είκοσι τραυματίες', '20 τραυματίες'),
    ('τριάντα χρονών', '30 χρονών'),
]

def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.;»:!])\s+(?=[«A-ZΑ-ΩΆ-Ώα-ωά-ώ])', text) if s.strip()]


def chunks(sent, maxw=6):
    out = []
    for part in re.split(r'(?<=,)\s+', sent):
        w = part.split()
        n = -(-len(w) // maxw)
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
    # the rewind: from just after the last word of REW_AFTER to the first cut of the next shot; hard cuts both sides
    ri = [k for k, _ in SEG].index(REW_AFTER)
    last_word = sum(len([w for w in c.replace(NB, ' ').split() if norm(w)]) for cl in seg_chunks[:ri + 1] for c in cl) - 1
    r0 = round(times[last_word][1] + VOFF + REW_GAP, 2)
    rew = {'k': 'REW', 't0': r0, 't1': shots[ri + 1]['t0'], 'hard': True}
    shots[ri]['t1'] = r0; shots[ri]['hard_out'] = True; shots[ri + 1]['hard_in'] = True
    shots.insert(ri + 1, rew)
    t_card = round(times[-1][1] + VOFF + HOLD, 2)
    shots[-1]['t1'] = t_card
    T = round(t_card + CARD, 2)
    if CARD > 0: shots.append({'k': 'G38_end', 't0': t_card, 't1': T})
    json.dump({'T': T, 'voff': VOFF, 'src': src, 'shots': shots, 'subs': subs, 'words': words}, open(f'{ROOT}/timeline.json', 'w'),
              ensure_ascii=False, indent=1)
    print('T =', T)
    for s in shots: print(f"{s['t0']:7.2f} {s['t1'] - s['t0']:5.2f}  {s['k']}")
