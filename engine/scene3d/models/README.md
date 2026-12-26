# Μοντέλα

| Αρχείο | Τι είναι | Άδεια | Τι γράφουμε στην περιγραφή του βίντεο |
|---|---|---|---|
| `car.glb` | «Car Concept», Eric Chadwick, Darmstadt Graphics Group, από τα [glTF Sample Assets](https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept) της Khronos, αυτούσιο | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Η άδεια **δεν** καλύπτει τα λογότυπα της Khronos: η σκηνή τα κρύβει (πινακίδα, τιμόνι, λάστιχα) | «Car Concept», Eric Chadwick / Darmstadt Graphics Group, CC BY 4.0, με αλλαγές |
| `wasp.glb` | «Vespa Crabro Germana», Nobilis the Palaeovespa ([@nobilishornet](https://sketchfab.com/nobilishornet)), από το [Sketchfab](https://sketchfab.com/3d-models/vespa-crabro-germana-0932f5655e554910a8eed74ad70f062b). **Με αλλαγές:** μόνο το έντομο (χωρίς δύο μικρά αντικείμενα που είχε δίπλα του το αρχείο), μικρότερες υφές, αριθμημένα μέρη για να κινείται (`tools/wasp.py`) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) (το είδαμε στη σελίδα του, 27/12) | «Vespa Crabro Germana», Nobilis the Palaeovespa (Sketchfab), CC BY 4.0, με αλλαγές |

**Το `wasp.glb` ξαναφτιάχνεται** από το αρχικό αρχείο του Sketchfab (`source/germana.glb` μέσα στο zip): `python3 -I tools/wasp.py <germana.glb> models/wasp.glb`.

**Έτοιμη γραμμή για την περιγραφή, όταν ένα βίντεο δείχνει και τα δύο:**

```
3D μοντέλα (CC BY 4.0, με αλλαγές):
«Vespa Crabro Germana», Nobilis the Palaeovespa: https://sketchfab.com/3d-models/vespa-crabro-germana-0932f5655e554910a8eed74ad70f062b
«Car Concept», Eric Chadwick / Darmstadt Graphics Group: https://github.com/KhronosGroup/glTF-Sample-Assets/tree/main/Models/CarConcept
Άδεια: https://creativecommons.org/licenses/by/4.0/
```

**Σελίδα Sketchfab:** το WebFetch τη βλέπει άδεια· ανοίγει με τον browser (`remote-browser`). Εκεί γράφει δημιουργό και άδεια.

**Πριν μπει μοντέλο εδώ:** το repo είναι δημόσιο, άρα ανεβαίνει μόνο ό,τι η άδειά του επιτρέπει να το μοιράζουμε. Κοιτάζω και τα ονόματα μέσα στο αρχείο: το Pontiac που δοκιμάσαμε (27/12) έγραφε παντού «FM7», πιθανότατα από το παιχνίδι Forza Motorsport 7, και δεν το χρησιμοποιήσαμε.
