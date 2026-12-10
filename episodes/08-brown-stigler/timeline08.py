"""Episode 8 timeline from the edited narration (voice_edit.wav: edit_voice08.py, pauses 0.35/0.50 s).
Word times come from audio/whisper_edit.json (faster-whisper small, word timestamps, on voice_edit.wav).
Each shot owns a span of the script; shot t0 = its first word - LEAD. Subtitles are timed on their own words.
After the last word: HOLD on S37 and the video ends (no end card, user 9/12).
Copy of timeline06.py; only the head (SEG, KEEP, DISPLAY, timings) changed.
usage: MT_ROOT=/home/user/ep08 python3 timeline08.py   -> $MT_ROOT/timeline.json"""
import json, os, re, unicodedata, difflib, subprocess
ROOT = os.environ.get('MT_ROOT', '/home/user/ep08')

# (shot, narration it covers): script v2 (9/12) with the user's re-take «Γέρνει το αεροπλάνο του και χάνεται» (one breath)
SEG = [
    ('S01', 'Ο Γερμανός πιλότος μπορούσε να τους σκοτώσει όλους.'),
    ('S02', 'Αντί γι\' αυτό, τους χαιρέτησε.'),
    ('S03', 'Είκοσι Δεκεμβρίου, χίλια εννιακόσια σαράντα τρία. Πέντε μέρες πριν τα Χριστούγεννα.'),
    ('S04', 'Ο Τσάρλι Μπράουν είναι είκοσι ενός χρονών.'),
    ('S05', 'Κυβερνά για πρώτη φορά ένα αμερικανικό βομβαρδιστικό, με δέκα άνδρες μέσα.'),
    ('S06', 'Πάνω από τη Βρέμη, τα αντιαεροπορικά σβήνουν έναν κινητήρα.'),
    ('S07', 'Το βομβαρδιστικό μένει πίσω από τα άλλα. Μόνο του.'),
    ('S08', 'Τότε πέφτουν πάνω του τα καταδιωκτικά. Πάνω από δέκα, για πάνω από δέκα λεπτά.'),
    ('S09', 'Ο ουραίος πολυβολητής σκοτώνεται.'),
    ('S10', 'Άλλοι τρεις είναι τόσο βαριά χτυπημένοι, που δεν μπορούν να πηδήξουν με αλεξίπτωτο.'),
    ('S11', 'Από τα έντεκα πολυβόλα, δουλεύουν μόνο τα τρία.'),
    ('S12', 'Ο Μπράουν λιποθυμά, και το αεροπλάνο αναποδογυρίζει.'),
    ('S13', 'Όταν συνέρχεται, πετά λίγο πάνω από τις κορυφές των δέντρων.'),
    ('S14', 'Και τότε το βλέπει.'),
    ('S15', 'Ένα γερμανικό Μέσερσμιτ πετά δίπλα στο φτερό τους. Τόσο κοντά, που οι δύο πιλότοι βλέπονται πρόσωπο με πρόσωπο.'),
    ('S16', 'Ο Μπράουν περιμένει το τέλος. Όμως ο Γερμανός δεν πυροβολεί.'),
    ('S17', 'Κάνει νοήματα: να προσγειωθούν στη Γερμανία,'),
    ('G18_map', 'ή να στρίψουν για την ουδέτερη Σουηδία. Ο Μπράουν δεν καταλαβαίνει, και συνεχίζει.'),
    ('S19', 'Τότε ο Γερμανός πιλότος χαιρετά στρατιωτικά.'),
    ('S20', 'Γέρνει το αεροπλάνο του και χάνεται.'),
    ('G21_map', 'Διασχίζουν τετρακόσια χιλιόμετρα θάλασσας και φτάνουν στην Αγγλία.'),
    ('S22', 'Εννιά από τους δέκα γυρίζουν ζωντανοί.'),
    ('S23', 'Στην αναφορά του, ο Μπράουν μιλά μόνο για τον Γερμανό που τους άφησε να φύγουν.'),
    ('S24', 'Για χρόνια δεν το λέει ούτε στη γυναίκα του.'),
    ('S25', 'Το χίλια εννιακόσια ογδόντα έξι, το λέει δημόσια για πρώτη φορά. Και αποφασίζει να βρει τον πιλότο.'),
    ('S26', 'Στο τέλος, γράφει σε ένα περιοδικό Γερμανών βετεράνων πιλότων.'),
    ('S27', 'Δεκαοχτώ Ιανουαρίου, χίλια εννιακόσια ενενήντα. Ένα γράμμα από τον Καναδά.'),
    ('G28_letter', '«Αγαπητέ Τσαρλς, όλα αυτά τα χρόνια αναρωτιόμουν τι απέγινε το Μπι-Δεκαεφτά. Τα κατάφερε ή όχι;» Υπογραφή: Φραντς Στίγκλερ.'),
    ('S29', 'Στο τηλέφωνο, ο Στίγκλερ περιγράφει τα νοήματα και τον χαιρετισμό.'),
    ('S30', 'Κανένα γερμανικό έγγραφο δεν δείχνει ότι ήταν εκείνος ο πιλότος. Τον χαιρετισμό τον είδε το πλήρωμα. Το ποιος ήταν, και γιατί το έκανε, το ξέρουμε μόνο από τον Στίγκλερ.'),
    ('S31', 'Ο ίδιος το εξηγούσε πάντα έτσι: Είδε τον πολυβολητή της ουράς μέσα στο αίμα. Θα ήταν, έλεγε, σαν να πυροβολεί άνθρωπο με αλεξίπτωτο.'),
    ('S32', 'Όταν συναντιούνται, ο Στίγκλερ αγκαλιάζει τον Μπράουν τόσο σφιχτά, που παραλίγο να του σπάσει τα πλευρά.'),
    ('S33', 'Γίνονται φίλοι. Ο ένας λέει τον άλλον «αδερφό».'),
    ('S34', 'Ο Στίγκλερ είχε χάσει τον μοναδικό του αδερφό στον πόλεμο.'),
    ('S35', 'Σε ένα βιβλίο που χάρισε στον Μπράουν, έγραψε: «Ο πιλότος, ο Τσάρλι Μπράουν, είναι για μένα τόσο πολύτιμος όσο ήταν ο αδερφός μου.»'),
    ('S36', 'Πεθαίνουν και οι δύο το δύο χιλιάδες οχτώ, με λίγους μήνες διαφορά.'),
    ('S37', 'Συναντήθηκαν ως εχθροί για λίγα λεπτά. Έμειναν αδέρφια για δεκαοχτώ χρόνια.'),
]
KEEP = ['Τσάρλι Μπράουν', 'Φραντς Στίγκλερ', 'Αγαπητέ Τσαρλς']
NB = '¦'          # joins the words of a number so it is never split (not whitespace, not a letter)
# Edges (9/12): no end card (user: «Δεν θα υπάρξει κάρτα τέλους»); the video ends on S37 after HOLD.
VOFF = float(os.environ.get('VOFF', 0.3))    # narration starts here in the video
LEAD = 0.35                                    # cut to a shot this long before its first word
HOLD = float(os.environ.get('HOLD', 3.5))    # after the last word: S37 stays and fades slowly, a farewell (user 9/12)
CARD = float(os.environ.get('CARD', 0.0))    # end card: none (user 9/12)
DISPLAY = [         # subtitles: digits like the earlier episodes (longest first)
    ('Είκοσι Δεκεμβρίου, χίλια εννιακόσια σαράντα τρία', '20 Δεκεμβρίου 1943'),
    ('Δεκαοχτώ Ιανουαρίου, χίλια εννιακόσια ενενήντα', '18 Ιανουαρίου 1990'),
    ('χίλια εννιακόσια ογδόντα έξι', '1986'), ('δύο χιλιάδες οχτώ', '2008'),
    ('είκοσι ενός', '21'), ('δέκα άνδρες', '10 άνδρες'), ('Πάνω από δέκα', 'Πάνω από 10'), ('δέκα λεπτά', '10 λεπτά'),
    ('Άλλοι τρεις', 'Άλλοι 3'), ('έντεκα πολυβόλα', '11 πολυβόλα'), ('μόνο τα τρία', 'μόνο τα 3'),
    ('τετρακόσια χιλιόμετρα', '400 χιλιόμετρα'), ('Εννιά από τους δέκα', '9 από τους 10'),
    ('Μπι-Δεκαεφτά', 'B-17'), ('δεκαοχτώ χρόνια', '18 χρόνια'),
]


def sentences(text):
    return [s.strip() for s in re.split(r'(?<=[.;»:])\s+(?=[«Α-ΩΆ-Ώα-ωά-ώ])', text) if s.strip()]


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
    shots = [{'k': k, 't0': 0.0 if si == 0 else round(first[si] + VOFF - LEAD, 2)} for si, (k, _) in enumerate(SEG)]
    for a, b in zip(shots, shots[1:]): a['t1'] = b['t0']
    t_card = round(times[-1][1] + VOFF + HOLD, 2)
    shots[-1]['t1'] = t_card
    T = round(t_card + CARD, 2)
    if CARD > 0: shots.append({'k': 'G38_end', 't0': t_card, 't1': T})
    json.dump({'T': T, 'voff': VOFF, 'src': src, 'shots': shots, 'subs': subs}, open(f'{ROOT}/timeline.json', 'w'),
              ensure_ascii=False, indent=1)
    print('T =', T)
    for s in shots: print(f"{s['t0']:7.2f} {s['t1'] - s['t0']:5.2f}  {s['k']}")
