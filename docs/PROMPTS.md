# Πώς γράφουμε prompts για εικόνες (Nano Banana 2.1 / 3)

Πηγή: ο επίσημος οδηγός της Google, «The ultimate Nano Banana prompting guide» (Google Cloud, Μάρτιος 2026), συν ό,τι μάθαμε στο κανάλι (LESSONS). Γράφτηκε 9/12, επ. 08.

## Κανόνες του οδηγού
1. **Αρχίζουμε με ρήμα** που λέει την ενέργεια: «Draw…», όχι μια λίστα λέξεων.
2. **Αφήγηση, όχι λέξεις-κλειδιά.** Δομή: `[Subject] + [Action] + [Location] + [Composition] + [Lighting] + [Style]`, μία παράγραφος ή γραμμή για το καθένα.
3. **Θετική διατύπωση:** περιγράφουμε αυτό που θέλουμε («every surface is plain and unmarked»), όχι αυτό που δεν θέλουμε («no insignia, no swastika»). Η αναφορά μιας λέξης την «ξυπνά».
4. **Αναφορές με ρόλο και αριθμό:** «Use Image 1 only for the drawing technique… Use Image 2 only for Charlie's face and hair: keep his facial features exactly the same as in Image 2.» Λέμε και τι **δεν** παίρνουμε από την αναφορά («take nothing else from Image 1»).
5. **Ονόματα στους χαρακτήρες** (Charlie, Franz) και το ίδιο όνομα σε όλα τα πλάνα.
6. **Όροι κάμερας και φωτός:** «medium close-up», «low angle», «chiaroscuro with harsh, high contrast».
7. **Υλικά με ακρίβεια:** «worn brown leather A-2 flight jacket», όχι «jacket».

## Συνέπεια προσώπων (δύο βήματα)
1. Πορτρέτο αναφοράς για κάθε πρόσωπο, στο ύφος του καναλιού (αναφορά ύφους = πλάκα επ. 04 `cff7e6ba`). Ο χρήστης το εγκρίνει.
2. Κάθε πλάνο: Image 1 = ύφος, Image 2 (και 3) = πρόσωπα.
- Πραγματικές φωτογραφίες προσώπων δεν χρησιμοποιούμε ως αναφορά. Τα πρόσωπα είναι ερμηνεία, όχι πορτρέτα.

## Τι έμαθε το 08 (Leonardo, nano-banana-2.1, 2K)
- Βάζει **λεπτή γραμμή πλαισίου** στις άκρες, ακόμα και με «edge to edge». Κόβεται στο prep ή στο render (`content_box`).
- **Χρώμα στο αίμα** (κόκκινο) παρά το «monochrome». Γράφουμε ρητά: «the blood is drawn in black ink like everything else».
- Όταν φαίνεται **B-17, βάζει αμερικανικά αστέρια.** Θα σβήνονται στο detext ή θα γράφουμε «the aircraft is bare unpainted aluminium».
- **Σύνθετη σύνθεση = λάθη.** Ζήτησα «canopy frame and long engine cowling in the lower part» και έβαλε δεύτερο αεροπλάνο με δεύτερο πιλότο. Ένα θέμα ανά κάδρο.

## Ρυθμίσεις
- Leonardo `google/nano-banana-2.1`: 1536×2752, `style_ids` = None (`556c1ee5-…`), `prompt_enhance` OFF (υποχρεωτικό με αναφορές). 64 credits ανά εικόνα.
- Higgsfield `nano_banana_3`: `resolution` 2k (1,75 credits) ή 1k (1,25), αναφορές ως `image_references` (ως 14).

## Τι έμαθε το 08 (Higgsfield NB3)
- Ό,τι στην πραγματικότητα έχει γράμματα ή σήματα (αεροπορικός φάκελος, αρχείο, B-17), το NB3 το ζωγραφίζει με γράμματα. Η λύση ήταν πιο **συγκεκριμένη θετική** περιγραφή: «a plain white envelope whose only decoration is a border of diagonal stripes», «plain unlabelled folders», «bare polished aluminium from nose to tail, plain bare metal with only rivet lines».
- «Lower face in deep shadow» → το NB3 βάζει μαύρη μάσκα στο πρόσωπο. Δουλεύει για «κρυμμένο πρόσωπο», αλλά δίνει σκληρό ύφος.
- Όριο 4 ταυτόχρονων εικόνων· οι αναφορές μπορούν να είναι job id προηγούμενης εικόνας.
