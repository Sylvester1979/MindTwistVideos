#!/usr/bin/env python3
"""Αυτόματος έλεγχος σεναρίου (επίπεδο α του docs/SCRIPT.md).

Χρήση:  python3 tools/script_check.py episodes/NN-…/data/script_vX.txt [--facts episodes/NN-…/facts.md]

Πιάνει μόνο ό,τι μετριέται χωρίς κρίση. ΔΕΝ αντικαθιστά τον έλεγχο αρτιότητας
(επίπεδο β) ούτε τον ανεξάρτητο αναγνώστη (επίπεδο γ). Κάθε εύρημα είναι
«κοίτα εδώ», όχι απόφαση: ορισμένα κόμματα μένουν σκόπιμα για τη φωνή.
"""
import re
import sys
import unicodedata

WORD_LIMIT = 390          # επ. 09: 396 λέξεις → 2:59,4
LONG_PAUSE_RANGE = (4, 5)  # απόφαση χρήστη 17/12

TENS = r"(είκοσι|τριάντα|σαράντα|πενήντα|εξήντα|εβδομήντα|ογδόντα|ενενήντα)"
UNITS = r"(ένα|μία|μια|δύο|τρία|τρεις|τέσσερα|τέσσερις|πέντε|έξι|επτά|εφτά|οκτώ|οχτώ|εννιά|εννέα)"
# λέξεις που δεν μετράνε ως επανάληψη
STOP = set("""ο η το οι τα του της των τον την τη στο στη στον στην στα στους στις και να με σε
για από που ότι αν τι δεν δε θα ένα μια μία ένας είναι έχει έχουν ως πιο όλα αυτά αυτή αυτό
τους τις μας σας τον μου σου ή κι μετά ακόμα όταν""".split())
STOP = {unicodedata.normalize("NFD", w) for w in STOP}
CLITIC_VERB = re.compile(r"\b([Α-ΩΆΈΉΊΌΎΏα-ωάέήίόύώϊϋΐΰ]{4,})\s+(του|της|τους|μου|σου)\s+([α-ωάέήίόύώϊϋΐΰ]{3,}(ει|ουν|ζει|νει|ίζει|ά|άει|ούν|εί))\b")
VERB_HINT = re.compile(r"(ει|ουν|ούν|ά|άει|άνε|ώ|ούμε|ετε|ίζει|εται|ονται|ούνται|ησε|ησαν|ηκε|ηκαν|ισε|ισαν|εψε|αψε|ασε|ασαν|ουσε|ουσαν|ταν|όταν|ήταν|είναι|έχει|έχουν|ξει|ψει|σει|θεί|θούν)\b")


def strip_tags(s):
    return re.sub(r"\[[^\]]*\]", "", s)


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return "".join(c for c in w if unicodedata.category(c) != "Mn")


def norm_keep(w):
    return norm(w)


def sentences(text):
    t = strip_tags(text).replace("\n", " ")
    parts = re.split(r"(?<=[.!;…»])\s+", t)
    return [p.strip() for p in parts if p.strip()]


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    path = sys.argv[1]
    facts = None
    if "--facts" in sys.argv:
        facts = open(sys.argv[sys.argv.index("--facts") + 1], encoding="utf-8").read()
    raw = open(path, encoding="utf-8").read()
    plain = strip_tags(raw)
    findings = []

    def add(kind, msg):
        findings.append((kind, msg))

    # 1. Λέξεις
    n = len(plain.split())
    add("OK" if n <= WORD_LIMIT else "ΛΑΘΟΣ", f"Λέξεις: {n} (όριο {WORD_LIMIT})")

    # 2. Μεγάλες παύσεις
    lp = raw.count("[long pause]")
    lo, hi = LONG_PAUSE_RANGE
    add("OK" if lo <= lp <= hi else "ΛΑΘΟΣ", f"[long pause]: {lp} (στόχος {lo}–{hi})")

    # 3. Αριθμοί σε δύο λέξεις
    for m in re.finditer(TENS + r"\s+" + UNITS, plain):
        add("ΛΑΘΟΣ", f"Αριθμός σε δύο λέξεις: «{m.group(0)}» → μία λέξη")

    # 4. Ψηφία (η φωνή θέλει ολογράφως)
    for m in re.finditer(r"\d+", plain):
        add("ΛΑΘΟΣ", f"Ψηφία στο κείμενο φωνής: «{m.group(0)}» → ολογράφως")

    # 5. Ερωτηματικά (η φωνή δεν τα αποδίδει καλά)
    for s in sentences(raw):
        if ";" in s or "?" in s:
            add("ΠΡΟΣΟΧΗ", f"Ερώτηση: «{s}» → πλάγιος λόγος ή καταφατική σύνταξη")

    # 6. Κόμμα πριν από τι / αν / ότι
    for m in re.finditer(r"[^,\s]+,\s+(τι|αν|ότι)\b[^.]{0,40}", plain):
        add("ΠΡΟΣΟΧΗ", f"Κόμμα πριν από «{m.group(1)}»: «…{m.group(0)}…» (σκόπιμο για τη φωνή; πες το)")

    # 7. Ουσιαστικό + κλιτικό + ρήμα χωρίς κόμμα
    for m in CLITIC_VERB.finditer(plain):
        add("ΠΡΟΣΟΧΗ", f"Ουσιαστικό + «{m.group(2)}» + ρήμα: «{m.group(0)}» → κόμμα ή αναδιάταξη")

    # Προτάσεις εκτός παραθεμάτων (τα παραθέματα επιτρέπεται να είναι ελλειπτικά)
    narr = []  # (πρόταση αφήγησης χωρίς τα παραθέματα, αρχική πρόταση)
    depth = 0
    for sent in sentences(raw):
        starts_inside = depth > 0
        depth += sent.count("«") - sent.count("»")
        if starts_inside:
            continue
        narr.append((re.sub(r"«[^»]*»?", "", sent).strip(), sent))

    # 8. Φράσεις χωρίς ρήμα (πιθανή ελλειπτική)
    # καταλήξεις ρημάτων, χωρίς τόνους (μετά το norm), και τονισμένο -ά (ρωτά, απαντά)
    VERB_END = re.compile(r"(ει|ουν|ω|αμε|ετε|ται|νται|ε|αν|ειναι|εστε|ουμε)$")
    for core, sent in narr:
        words = [w.strip(",:.!·") for w in core.split() if w.strip(",:.!·")]
        if not words:
            continue
        if not any(VERB_END.search(norm_keep(w)) or w.endswith("ά") for w in words):
            add("ΠΡΟΣΟΧΗ", f"Φράση χωρίς ρήμα (ελλειπτική;): «{sent}»")

    # 9. Ίδια λέξη (πεζή, ≥5 γράμματα) σε συνεχόμενες προτάσεις αφήγησης
    for (a, _), (b, sb) in zip(narr, narr[1:]):
        stopn = {norm(w) for w in STOP}
        wa = {norm(w) for w in re.findall(r"\b[α-ωάέήίόύώϊϋΐΰ]+", a)} - stopn
        wb = {norm(w) for w in re.findall(r"\b[α-ωάέήίόύώϊϋΐΰ]+", b)} - stopn
        common = {w for w in wa & wb if len(w) >= 5}
        if common:
            add("ΠΡΟΣΟΧΗ", f"Επανάληψη σε συνεχόμενες προτάσεις: {', '.join(sorted(common))} · «{sb[:70]}»")

    # 10. Ονόματα (κεφαλαίο ΟΧΙ στην αρχή πρότασης): στον πίνακα γεγονότων; συστήθηκαν;
    COMMON = {norm(w) for w in """Γερμανοί Γερμανός Γερμανό Γερμανούς Αμερικανοί Αμερικανός Αμερικανούς Αμερικανό
        Σύμμαχοι Βρετανοί Ιταλοί Έλληνες Δεκέμβρης Δεκεμβρίου Ιανουαρίου Χριστούγεννα Χριστουγέννων Παραμονή""".split()}
    ROLES = r"(στρατηγ|συνταγματάρχ|ταγματάρχ|λοχαγ|υπολοχαγ|νοσοκόμ|πιλότ|διοικητ|πρόξεν|πράκτορ|κατάσκοπ|γιατρ|ταξίαρχ|ιερέ|δήμαρχ|πόλη|χωριό|νησί|πρωτεύουσα)"
    seen = set()
    factsn = norm(facts) if facts else None
    for m in re.finditer(r"(?<=[α-ωάέήίόύώϊϋΐΰ,] )([Α-ΩΆΈΉΊΌΎΏ][α-ωάέήίόύώϊϋΐΰΑ-ΩΆΈΉΊΌΎΏ]{2,})", plain):
        name = m.group(1)
        key = norm(name)
        if key in seen or key in COMMON:
            continue
        seen.add(key)
        if factsn is not None and key[:6] not in factsn:
            add("ΠΡΟΣΟΧΗ", f"Όνομα «{name}» δεν βρέθηκε στον πίνακα γεγονότων")
        ctx = plain[max(0, m.start() - 50): m.end() + 50]
        if not re.search(ROLES, ctx):
            add("ΕΛΕΓΧΟΣ", f"Πρώτη εμφάνιση «{name}» χωρίς ιδιότητα κοντά: συστήθηκε; «…{' '.join(ctx.split())}…»")

    order = {"ΛΑΘΟΣ": 0, "ΠΡΟΣΟΧΗ": 1, "ΕΛΕΓΧΟΣ": 2, "OK": 3}
    findings.sort(key=lambda f: order[f[0]])
    print(f"# Αυτόματος έλεγχος: {path}")
    for kind, msg in findings:
        print(f"[{kind}] {msg}")
    errors = sum(1 for k, _ in findings if k == "ΛΑΘΟΣ")
    print(f"\nΛάθη: {errors} · Προσοχή: {sum(1 for k,_ in findings if k=='ΠΡΟΣΟΧΗ')} · Έλεγχος: {sum(1 for k,_ in findings if k=='ΕΛΕΓΧΟΣ')}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
