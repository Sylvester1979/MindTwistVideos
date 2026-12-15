"""Episode 9 timeline from the edited narration (voice_edit.wav: edit_voice09.py, pauses 0.30/0.45 s, option A 15/12).
Word times come from audio/whisper_edit.json (faster-whisper small, word timestamps, on voice_edit.wav).
Each shot owns a span of the script; shot t0 = its first word - LEAD. Subtitles are timed on their own words.
After the last word: HOLD 3.0 s on S41 and the video ends (no end card).
Copy of timeline08.py; only the head (SEG, KEEP, DISPLAY, timings) changed. Text = data/script_final.txt (396 words).
usage: MT_ROOT=/home/user/ep09 python3 timeline09.py   -> $MT_ROOT/timeline.json"""
import json, os, re, unicodedata, difflib, subprocess
ROOT = os.environ.get('MT_ROOT', '/home/user/ep09')

# (shot, narration it covers): storyboard v1 (data/SHOTS.md, approved 15/12). G = drawn in code (maps).
SEG = [
    ('S01', 'Ο Χίτλερ τον παρασημοφόρησε, επειδή τον θεωρούσε δικό του κατάσκοπο.'),
    ('S02', 'Η Βρετανία τον παρασημοφόρησε, επειδή ήταν δικός της.'),
    ('S03', 'Οι Γερμανοί δεν το κατάλαβαν ποτέ.'),
    ('S04', 'Χίλια εννιακόσια σαράντα ένα. Ένας Ισπανός με δίπλωμα πτηνοτροφίας,'),
    ('S05', 'ο Χουάν Πουχόλ, προσφέρεται να γίνει κατάσκοπος για τους Βρετανούς.'),
    ('S06', 'Τον διώχνουν. Τρεις φορές.'),
    ('S07', 'Πηγαίνει στους Γερμανούς, παριστάνει τον φανατικό ναζί, και τον στρατολογούν.'),
    ('G08', 'Τον στέλνουν στην Αγγλία.'),
    ('G09', 'Εκείνος, αντί για το Λονδίνο, πηγαίνει στη Λισαβόνα.'),
    ('S10', 'Με έναν τουριστικό οδηγό'),
    ('S11', 'και τα επίκαιρα του σινεμά, γράφει «αναφορές από το Λονδίνο».'),
    ('S12', 'Οι Γερμανοί τον πιστεύουν.'),
    ('S13', 'Την άνοιξη του χίλια εννιακόσια σαράντα δύο, οι Βρετανοί τον φέρνουν στο Λονδίνο.'),
    ('S14', 'Για το ταλέντο του στην υποκριτική, τον βαφτίζουν Γκάρμπο.'),
    ('S15', 'Μαζί με τους Βρετανούς, φτιάχνει είκοσι επτά πράκτορες.'),
    ('S16', 'Κανείς τους δεν υπάρχει.'),
    ('S17', 'Και οι Γερμανοί πληρώνουν για όλους.'),
    ('S18', 'Χίλια εννιακόσια σαράντα τέσσερα. Οι Γερμανοί περιμένουν απόβαση στη Γαλλία. Δεν ξέρουν πού.'),
    ('G19', 'Ο Γκάρμπο χτίζει ένα ψέμα: η Απόβαση θα γίνει στο Πα ντε Καλέ.'),
    ('S20', 'Στην Αγγλία, περιμένει, λέει, μια ολόκληρη στρατιά, με επικεφαλής τον Πάτον.'),
    ('S21', 'Η στρατιά αυτή δεν υπάρχει.'),
    ('S22', 'Πέντε Ιουνίου, το βράδυ πριν την Απόβαση. Το σχέδιο των Βρετανών:'),
    ('S23', 'ο Γκάρμπο θα πει στους Γερμανούς την αλήθεια. Αλλά πολύ αργά για να τη χρησιμοποιήσουν.'),
    ('S24', 'Τους ειδοποιεί να περιμένουν επείγον μήνυμα στις τρεις τα ξημερώματα.'),
    ('S25', 'Ο Γερμανός ασυρματιστής όμως, δεν είναι στον ασύρματο την ώρα που είχαν συμφωνήσει.'),
    ('S26', 'Απαντά μόλις στις οχτώ, όταν η Απόβαση έχει ήδη αρχίσει.'),
    ('S27', 'Τώρα οι Γερμανοί πιστεύουν ότι τους προειδοποίησε, κι εκείνοι δεν άκουσαν.'),
    ('S28a', 'Στις εννιά Ιουνίου, τους στέλνει:'),
    ('G28b', 'η Νορμανδία είναι αντιπερισπασμός. Το μεγάλο χτύπημα έρχεται στο Καλέ.'),
    ('S29a', 'Όλο το καλοκαίρι, οι Γερμανοί κρατούν στο Καλέ είκοσι μία μεραρχίες.'),
    ('S29b', 'Περιμένουν μια απόβαση που δεν θα έρθει ποτέ.'),
    ('S30', 'Τον Ιούλιο, ο Χίτλερ, τού απονέμει τον Σιδηρούν Σταυρό, για τις «εξαιρετικές υπηρεσίες» του.'),
    ('S31', 'Τον Δεκέμβριο, η Βρετανία, τού δίνει κι εκείνη παράσημο. Κρυφά. Επειδή ξεγέλασε τον Χίτλερ.'),
    ('S32', 'Μετά τον πόλεμο, φοβάται την εκδίκηση των ναζί που ζουν ελεύθεροι.'),
    ('S33', 'Το χίλια εννιακόσια σαράντα εννιά, σκηνοθετεί τον θάνατό του: ελονοσία, στην Αφρική.'),
    ('S34', 'Τα παιδιά του στην Ισπανία, τον θεωρούν νεκρό.'),
    ('S35', 'Εκείνος ζει στη Βενεζουέλα, όπου δημιουργεί νέα οικογένεια.'),
    ('S36', 'Χίλια εννιακόσια ογδόντα τέσσερα. Ένας Βρετανός ιστορικός τον βρίσκει στο Καράκας.'),
    ('S37', 'Στην επέτειο των σαράντα χρόνων από την Απόβαση, ο Γκάρμπο πηγαίνει στη Νορμανδία.'),
    ('S38', 'Στους τάφους των νεκρών της Απόβασης, κλαίει. Νιώθει ότι δεν έκανε αρκετά.'),
    ('S39', 'Ξαναβρίσκει και τα παιδιά του στην Ισπανία.'),
    ('S40', 'Πεθαίνει στο Καράκας, το χίλια εννιακόσια ογδόντα οχτώ.'),
    ('S41', 'Αυτή τη φορά, στ\' αλήθεια.'),
]
KEEP = ['Χουάν Πουχόλ', 'Πα ντε Καλέ', 'Σιδηρούν Σταυρό', 'τρεις τα ξημερώματα']
NB = '¦'          # joins the words of a number so it is never split (not whitespace, not a letter)
VOFF = float(os.environ.get('VOFF', 0.3))    # narration starts here in the video
LEAD = 0.35                                    # cut to a shot this long before its first word
LEAD_OF = {'S17': -0.30}                       # user 15/12: the money came in before «Κανείς τους δεν υπάρχει» ended
HOLD = float(os.environ.get('HOLD', 3.0))    # after the last word: S41 stays and fades (option A, user 15/12)
CARD = float(os.environ.get('CARD', 0.0))    # end card: none
DISPLAY = [         # subtitles: digits like the earlier episodes (longest first)
    ('Χίλια εννιακόσια σαράντα ένα', '1941'), ('χίλια εννιακόσια σαράντα δύο', '1942'),
    ('Χίλια εννιακόσια σαράντα τέσσερα', '1944'), ('χίλια εννιακόσια σαράντα εννιά', '1949'),
    ('Χίλια εννιακόσια ογδόντα τέσσερα', '1984'), ('χίλια εννιακόσια ογδόντα οχτώ', '1988'),
    ('είκοσι επτά πράκτορες', '27 πράκτορες'), ('είκοσι μία μεραρχίες', '21 μεραρχίες'),
    ('Πέντε Ιουνίου', '5 Ιουνίου'), ('Στις εννιά Ιουνίου', 'Στις 9 Ιουνίου'),
    ('τρεις τα ξημερώματα', '3 τα ξημερώματα'), ('στις οχτώ', 'στις 8'), ('σαράντα χρόνων', '40 χρόνων'),
    ('Τρεις φορές', '3 φορές'),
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
    shots = [{'k': k, 't0': 0.0 if si == 0 else round(first[si] + VOFF - LEAD_OF.get(k, LEAD), 2)} for si, (k, _) in enumerate(SEG)]
    for a, b in zip(shots, shots[1:]): a['t1'] = b['t0']
    t_card = round(times[-1][1] + VOFF + HOLD, 2)
    shots[-1]['t1'] = t_card
    T = round(t_card + CARD, 2)
    if CARD > 0: shots.append({'k': 'G38_end', 't0': t_card, 't1': T})
    json.dump({'T': T, 'voff': VOFF, 'src': src, 'shots': shots, 'subs': subs}, open(f'{ROOT}/timeline.json', 'w'),
              ensure_ascii=False, indent=1)
    print('T =', T)
    for s in shots: print(f"{s['t0']:7.2f} {s['t1'] - s['t0']:5.2f}  {s['k']}")
