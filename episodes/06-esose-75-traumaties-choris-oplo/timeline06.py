"""Episode 6 timeline from the edited narration (voice_edit.wav, 174.8 s: edit_voice06.py).
Word times come from audio/align_edit.json (tools/align.py on voice_edit.wav).
Each shot owns a span of the script; shot t0 = its first word - LEAD. Subtitles are timed on their own words.
After the last word: HOLD on S37, then the end card G38 (4 s, user 29/11), which has no narration.
usage: MT_ROOT=/home/user/ep06 python3 timeline06.py   -> $MT_ROOT/timeline.json"""
import json, os, re, unicodedata, difflib, subprocess
ROOT = os.environ.get('MT_ROOT', '/home/user/ep06')

# (shot, narration it covers): script v4.4 as edited (1/12: «κάθετο βράχο», «Θεέ μου»; pauses capped 0.50 s)
# v4.3: (new «Κανείς δεν ξέρει…», «Οκτώβριος… Λευκός Οίκος» cut)
SEG = [
    ('S01', 'Ο στρατός ήθελε να τον διώξει, επειδή δεν έπαιρνε όπλο.'),
    ('S02', 'Στο τέλος του πολέμου, τον παρασημοφόρησε ο ίδιος ο Πρόεδρος των Ηνωμένων Πολιτειών.'),
    ('S03', 'Ντέσμοντ Ντος. Αντβεντιστής, από τη Βιρτζίνια.'),
    ('S04', 'Το Σάββατο δεν δουλεύει. Είναι η μέρα του Θεού. Και όπλο δεν αγγίζει.'),
    ('S05', 'Το ορκίστηκε τη μέρα που ο πατέρας του, μεθυσμένος, τράβηξε όπλο σε έναν συγγενή.'),
    ('S06', 'Όταν η Αμερική μπαίνει στον πόλεμο, αρνείται την αναβολή που δικαιούται'),
    ('S07', 'και κατατάσσεται ως νοσοκόμος.'),
    ('S08', 'Στον λόχο, τον λένε δειλό.'),
    ('S09', 'Οι αξιωματικοί προσπαθούν να τον απολύσουν ως ψυχικά ασταθή. Εκείνος αρνείται να φύγει.'),
    ('S10', 'Στο Γκουάμ και στις Φιλιππίνες, οι άνδρες που τον κορόιδευαν αρχίζουν να τον σέβονται.'),
    ('G11_map', 'Οκινάουα. Άνοιξη του χίλια εννιακόσια σαράντα πέντε. Η πιο αιματηρή μάχη του Ειρηνικού.'),
    ('S12', 'Μπροστά στον λόχο του, ένα ύψωμα που καταλήγει σε κάθετο βράχο. Οι Αμερικανοί το λένε «Χάκσο Ριτζ».'),
    ('S13', 'Ένα πρωί του Μαΐου, ο λόχος ετοιμάζεται για έφοδο. Είναι Σάββατο.'),
    ('S14', 'Όμως ο Ντος είναι ο μόνος νοσοκόμος που έχει απομείνει. Ο διοικητής τον ρωτά αν θα έρθει μαζί τους. Δέχεται.'),
    ('S15', 'Πριν ξεκινήσουν, λέει στον υπολοχαγό ότι η προσευχή είναι το καλύτερο σωσίβιο.'),
    ('S16', 'Κι ο υπολοχαγός μαζεύει τους άνδρες, να προσευχηθεί ο Ντος μπροστά σε όλον τον λόχο.'),
    ('S17', 'Ανεβαίνουν με δίχτυα. Φτάνουν στην κορυφή.'),
    ('S18', 'Και τότε, η ιαπωνική αντεπίθεση. Όλμοι, πολυβόλα, πυροβολικό. Δίνεται διαταγή υποχώρησης.'),
    ('S19', 'Στην κορυφή μένουν οι τραυματίες. Και ο Ντος.'),
    ('S20', 'Δεν ψάχνει κάλυψη. Κουβαλά τους τραυματίες, έναν έναν, ως την άκρη του γκρεμού.'),
    ('S21', 'Δένει ένα σχοινί με έναν κόμπο που είχε μάθει σε διασώσεις από πλημμύρες.'),
    ('S22', 'Και τους κατεβάζει στα χέρια των συντρόφων τους.'),
    ('S23', 'Ξανά και ξανά, για ώρες.'),
    ('S24', 'Αργότερα θα πει ότι προσευχόταν συνέχεια: «Θεέ μου, σε παρακαλώ, βοήθησέ με να σώσω άλλον έναν.»'),
    ('G25_count', 'Κανείς δεν ξέρει ακριβώς πόσους έσωσε. Ο ίδιος έλεγε πενήντα. Ο λοχαγός του, εκατό. Ο στρατός κατέγραψε επίσημα εβδομήντα πέντε.'),
    ('G26_doc', 'Και το ότι όλα έγιναν εκείνο το Σάββατο, το ξέρουμε από όσους ήταν εκεί.'),
    ('S27', 'Είκοσι μία Μαΐου. Μια χειροβομβίδα τον τραυματίζει στα πόδια.'),
    ('S28', 'Για να μην εκθέσει άλλον νοσοκόμο, περιμένει μόνος πέντε ώρες.'),
    ('S29', 'Όταν τον σηκώνουν με φορείο, βλέπει έναν πιο βαριά χτυπημένο.'),
    ('S30', 'Σέρνεται έξω από το φορείο. Να πάρουν, λέει, πρώτα εκείνον.'),
    ('S31', 'Όσο περιμένει, μια σφαίρα σπάει το χέρι του.'),
    ('S32', 'Το δένει σε ένα κοντάκι τουφεκιού'),
    ('S33', 'και σέρνεται σχεδόν τριακόσια μέτρα.'),
    ('S34', 'Ο Πρόεδρος Τρούμαν απονέμει στον Ντος το Μετάλλιο της Τιμής.'),
    ('S35', 'Είναι ο πρώτος αντιρρησίας συνείδησης που το παίρνει.'),
    ('S36', 'Ο λοχαγός του, που κάποτε ζήτησε να τον μεταθέσουν, θα πει χρόνια αργότερα: «Αποδείχτηκε ένας από τους πιο γενναίους ανθρώπους. Κι εκείνος, στο τέλος, μου έσωσε τη ζωή.»'),
    ('S37', 'Κάποτε τον έλεγαν δειλό.'),
]
KEEP = ['αντιρρησίας συνείδησης', 'Μετάλλιο της Τιμής', 'Χάκσο Ριτζ']
NB = '¦'          # joins the words of a number so it is never split (not whitespace, not a letter)
VOFF = 0.3          # narration starts here in the video (≤ 3:00 with the 4 s end card)
LEAD = 0.35         # cut to a shot this long before its first word
HOLD = 1.0          # hold on S37 after the last word, then the end card
CARD = 4.0          # end card G38 (user 29/11)
DISPLAY = [         # subtitles: digits like the earlier episodes
    ('χίλια εννιακόσια σαράντα πέντε', '1945'), ('εβδομήντα πέντε', '75'), ('πενήντα', '50'), ('εκατό', '100'),
    ('Είκοσι μία Μαΐου', '21 Μαΐου'), ('πέντε ώρες', '5 ώρες'), ('τριακόσια μέτρα', '300 μέτρα'),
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
    p = f'{ROOT}/audio/align_edit.json'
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
    shots.append({'k': 'G38_end', 't0': t_card, 't1': T})
    json.dump({'T': T, 'voff': VOFF, 'src': src, 'shots': shots, 'subs': subs}, open(f'{ROOT}/timeline.json', 'w'),
              ensure_ascii=False, indent=1)
    print('T =', T)
    for s in shots: print(f"{s['t0']:7.2f} {s['t1'] - s['t0']:5.2f}  {s['k']}")
