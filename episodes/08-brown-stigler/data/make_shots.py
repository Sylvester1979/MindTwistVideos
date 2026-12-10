# Φτιάχνει το shots.json (prompts NB3) για το επ. 08, κατά docs/PROMPTS.md.
import json
STYLE_REF = "cff7e6ba-efc5-497b-a3ec-fb832bb6a392"
CHARLIE = "2e1c5a71-731e-4c7c-8eef-a34a55875bd8"
FRANZ = "dae64f9e-6a1b-4bc0-be4b-914cf5b6ef5d"
REF1 = "Use Image 1 only for the drawing technique (black ink linework, charcoal shading, cross-hatching, warm cream paper) and take nothing else from it."
FACE = "Use Image 2 only for {n}'s face and hair: keep his facial features exactly the same as in Image 2."
STYLE = ("Style: a hand-drawn graphic-novel illustration in pure black ink and charcoal on warm cream paper, "
         "bold confident ink lines, dense cross-hatching, deep solid ink blacks, completely monochrome. "
         "The drawing runs edge to edge with no frame line.")
B17 = "a four-engine B-17 Flying Fortress bomber of bare unpainted aluminium, its surfaces plain and unmarked"
ME = "a single-engine Messerschmitt Bf 109 fighter with a long narrow nose, mottled grey with plain unmarked surfaces"
HIDDEN = ("His face stays hidden: dark flying goggles down over his eyes and the lower face in deep shadow, "
          "so that he cannot be recognised.")

def p(verb, subject, action, location, comp, light, extra="", face=None):
    parts = [verb, REF1]
    if face: parts.append(FACE.format(n=face))
    body = "\n".join(x for x in [f"Subject: {subject}", f"Action: {action}" if action else "",
            f"Location: {location}" if location else "", f"Composition: {comp}", f"Lighting: {light}", extra] if x)
    return " ".join(parts) + "\n\n" + body + "\n" + STYLE

S = {}
S["P_C90"] = (p("Draw a character reference portrait of Charlie in 1990, aged 67.",
    "Charlie is the same man as in Image 2, now 67 years old: same facial structure, nose, eyes and hairline, with grey thinning hair, lines on the forehead and around the eyes, a slightly fuller face. He wears a plain cardigan over an open-collared shirt.",
    "", "", "head-and-shoulders portrait, centred, facing three-quarters to the left, eyes at the upper third of the vertical frame, plain softly shaded paper background.",
    "chiaroscuro, a single hard light from the upper left.", face="Charlie"), [CHARLIE])
S["P_F90"] = (p("Draw a character reference portrait of Franz in 1990, aged 74.",
    "Franz is the same man as in Image 2, now 74 years old: same angular face, cheekbones, jaw and deep-set eyes, with white hair combed straight back, deep lines in the face, a calm and dignified expression. He wears a plain dark jacket over a light shirt and tie.",
    "", "", "head-and-shoulders portrait, centred, facing three-quarters to the right, eyes at the upper third of the vertical frame, plain softly shaded paper background.",
    "chiaroscuro, a single hard light from the upper right.", face="Franz"), [FRANZ])
S["S01"] = (p("Draw a German fighter pilot alone in his cockpit, December 1943.",
    f"a German fighter pilot in a leather flying helmet and a plain dark leather flying jacket, in the narrow cockpit of {ME}. {HIDDEN}",
    "one gloved hand rests on the control stick; he turns his head and looks sideways, out of the canopy, at something beside him.",
    "seen from just outside the framed canopy; winter sky and grey cloud behind him.",
    "close-up at eye level, the pilot's head and shoulders in the upper half of the vertical frame, the canopy frame crossing the lower part.",
    "chiaroscuro with harsh, high contrast; flat grey winter light, deep ink-black shadow inside the cockpit."), [])
S["S02"] = (p("Draw a German fighter pilot saluting from his cockpit, December 1943.",
    f"a German fighter pilot in a leather flying helmet and a plain dark leather flying jacket, in the narrow cockpit of {ME}. {HIDDEN}",
    "he raises his right hand to the edge of his helmet in a slow, formal military salute: an open flat hand, five fingers together.",
    "seen through the open side of his framed canopy; behind him only open winter sky and soft grey clouds.",
    "close-up at eye level, the saluting hand and the hidden face fill the upper two thirds of the vertical frame; the metal canopy frame crosses the lower third.",
    "chiaroscuro with harsh, high contrast; flat grey winter light, deep ink-black shadow inside the cockpit."), [])
S["S03"] = (p("Draw an English bomber airfield at dawn on 20 December 1943.",
    f"a long row of parked bombers, each {B17}, on a frost-covered airfield.",
    "ground crew in heavy coats move between the aircraft as small dark silhouettes; breath and engine exhaust hang in the cold air.",
    "a flat English airfield with a control tower and bare winter trees in the distance.",
    "wide shot, low angle along the line of bombers receding into the mist, vertical frame.",
    "pale dawn light low on the horizon, long shadows, deep ink-black shapes against a grey sky."), [])
S["S05"] = (p("Draw a bomber crew of ten men standing in front of their aircraft, December 1943.",
    f"ten young airmen in sheepskin flight jackets and flying helmets, shown as small dark silhouettes in a line, in front of the nose of {B17}.",
    "they stand waiting in the cold; one at the front looks up at the aircraft.",
    "a frosty airfield at dawn.",
    "wide shot from low behind the men, the huge bomber filling the upper part of the vertical frame, the ten small figures at the bottom.",
    "pale dawn backlight, the men and the aircraft as dark ink shapes against a light sky."), [])
S["S06"] = (p("Draw a formation of bombers flying through anti-aircraft fire over a German city, December 1943.",
    f"a formation of bombers, each {B17}; on the nearest one, the inner left engine trails thick black smoke.",
    "black bursts of anti-aircraft fire explode all around them; one burst flashes close to the nearest bomber.",
    "high above a snow-covered city of roofs, river and smoke far below.",
    "medium-wide shot from slightly behind and above the nearest bomber, vertical frame, the formation stretching away to the top.",
    "hard winter sunlight above the clouds, deep black flak bursts and smoke."), [])
S["S07"] = (p("Draw a single damaged bomber left behind by its formation, December 1943.",
    f"one {B17}, one propeller stopped, flying alone; far ahead, the rest of the formation is a cluster of tiny dark shapes vanishing into the distance.",
    "", "an immense empty winter sky above a floor of clouds.",
    "very wide shot, the lone bomber small in the lower third of the vertical frame, a huge empty sky above it.",
    "cold flat light, a heavy charcoal sky, the bomber a dark shape."), [])
S["S08"] = (p("Draw enemy fighter planes diving on a lone damaged bomber, December 1943.",
    f"several small single-engine fighters, dark silhouettes, diving from above out of the sun towards {B17} below them.",
    "streaks of tracer lines and black smoke trails cut across the sky.",
    "high winter sky above clouds.",
    "dramatic low angle from below the bomber's tail, looking up at the diving fighters, vertical frame.",
    "glaring sun behind the fighters, chiaroscuro with harsh, high contrast."), [])
S["S09"] = (p("Draw the shattered tail gun position of a B-17 bomber, December 1943.",
    "the tail of the bomber seen from outside and slightly behind: the small glazed tail-gunner's position with its glass shattered and twin gun barrels pointing uselessly downward; ragged holes torn in the bare aluminium skin around it.",
    "", "the cold sky around it, a few wisps of smoke.",
    "close-up, the tail position in the centre of the vertical frame; inside it there is only darkness.",
    "cold side light, the interior in solid ink black."), [])
S["S10"] = (p("Draw the inside of a damaged bomber fuselage, December 1943.",
    "the narrow metal interior of a B-17 fuselage, ribs and cables; two wounded airmen in sheepskin jackets lie against the wall in shadow, a third crewman kneels beside them and presses a bandage on one man's leg.",
    "", "light pours through ragged holes in the metal skin in thin beams; frost on the ribs.",
    "medium shot down the length of the fuselage, vertical frame; faces are turned away or in shadow.",
    "shafts of hard white light through the holes, everything else in deep ink-black shadow."), [])
S["S11"] = (p("Draw a frozen machine gun inside a bomber, December 1943.",
    "a heavy waist machine gun in its mount, coated in white frost and small icicles, a thick leather gloved hand gripping its handle uselessly.",
    "", "the open waist window behind it, cold sky and cloud beyond.",
    "extreme close-up on the frosted gun and the glove, vertical frame.",
    "cold white light from the window, deep shadows."), [])
S["S12"] = (p("Draw a damaged bomber rolling over out of control above the clouds, December 1943.",
    f"{B17}, one propeller stopped, banked steeply over on its back, the horizon tilted at a sharp angle.",
    "it falls out of the sky, a thin trail of black smoke spiralling behind it.",
    "high above a white floor of clouds.",
    "medium-wide shot, the bomber in the centre of the vertical frame.",
    "hard cold light, deep blacks."), [])
S["S13"] = (p("Draw a damaged bomber flying very low over a snowy pine forest, December 1943.",
    f"{B17}, one propeller stopped, the glass nose shattered, holes in the fuselage, flying just above the treetops.",
    "snow blows off the pine branches in its wake.",
    "a northern German forest under snow, low grey cloud.",
    "low angle from among the trees, the bomber crossing the upper half of the vertical frame, dark pines in the foreground.",
    "flat grey winter light, the pines and the bomber as deep ink shapes."), [])
S["S15"] = (p("Draw a German fighter flying wingtip to wingtip with a crippled bomber, December 1943.",
    f"{ME} flying level just off the left wingtip of {B17}, so close that the two cockpits are side by side. The fighter pilot's face is hidden behind dark goggles. The bomber has one propeller stopped and holes torn in its skin.",
    "", "low over a grey winter landscape, cloud above.",
    "side view from slightly behind, both cockpits at the same height in the middle of the vertical frame.",
    "cold flat light, chiaroscuro, deep blacks."), [])
S["S16"] = (p("Draw a German fighter pilot holding his fire, December 1943.",
    f"a German fighter pilot in the cockpit of {ME}. {HIDDEN}",
    "his gloved right hand has moved away from the gun trigger on the control stick and rests open on his knee.",
    "inside the narrow cockpit, a simple instrument panel with plain round dials.",
    "close-up on the open gloved hand beside the control stick, his hidden face above it at the top of the vertical frame.",
    "chiaroscuro with harsh, high contrast."), [])
S["S17"] = (p("Draw a German fighter pilot signalling with his hand from his cockpit, December 1943.",
    f"a German fighter pilot in the cockpit of {ME}. {HIDDEN}",
    "he points firmly downward with his gloved hand, signalling to someone beside him.",
    "seen through the open side of the framed canopy, winter sky behind him.",
    "close-up at eye level, the pointing hand in the upper third of the vertical frame.",
    "chiaroscuro with harsh, high contrast; flat grey winter light."), [])
S["S20"] = (p("Draw a German fighter peeling away from a lone bomber over the sea, December 1943.",
    f"{ME} banking steeply away and climbing; below it, {B17}, one propeller stopped, flies on alone.",
    "", "above the grey North Sea, low cloud, the dark line of the coast far behind.",
    "wide shot, the fighter small in the upper part of the vertical frame, the bomber lower down over the water.",
    "cold flat light over the sea, deep charcoal tones."), [])
S["S22"] = (p("Draw a crippled bomber after landing on an English airfield, December 1943.",
    f"{B17}, battered, one propeller stopped, holes in its skin, standing on a runway.",
    "small dark figures of ground crew and medics run towards it; an ambulance approaches.",
    "a flat English airfield in winter, bare trees.",
    "wide shot at ground level, the bomber filling the upper half of the vertical frame, the running figures in front.",
    "late grey afternoon light, deep blacks."), [])
S["S23"] = (p("Draw Charlie at his debriefing after the mission, December 1943.",
    "Charlie, 21, in his sheepskin flight jacket, a bandage on his shoulder, sits exhausted at a wooden table; across the table an officer is seen only from behind, writing.",
    "Charlie leans forward and speaks earnestly, one hand raised as if describing something in the air.",
    "a bare Nissen-hut briefing room, a single hanging lamp, a map board behind him.",
    "medium shot over the officer's shoulder, Charlie in the upper half of the vertical frame.",
    "a single hanging lamp, chiaroscuro with harsh, high contrast.", face="Charlie"), [CHARLIE])
S["S24"] = (p("Draw a man standing alone at a window at night, in the 1950s.",
    "a middle-aged man in a white shirt with rolled sleeves, seen only from behind, standing at a dark window.",
    "he looks out into the night, one hand resting on the window frame.",
    "a quiet suburban living room in shadow; outside, a single streetlamp.",
    "medium shot from behind, the man in the centre of the vertical frame, the window filling the upper part.",
    "the room in deep ink-black shadow, faint light from the streetlamp on his shoulders."), [])
S["S26"] = (p("Draw a hand writing a letter, 1989.",
    "a man's hand holding a fountain pen, writing on a sheet of plain paper; the writing itself is only faint illegible scribbled lines. A plain envelope lies beside the paper.",
    "", "a wooden desk, a desk lamp.",
    "close-up from above, the hand and paper in the centre of the vertical frame.",
    "warm desk-lamp light from the left, deep shadows."), [])
S["S27"] = (p("Draw an airmail envelope lying on a kitchen table, January 1990.",
    "a single airmail envelope lying on a small kitchen table: a border of short diagonal stripes runs all around its edge; the address on it is only faint illegible scribbled lines. A cup of coffee beside it.",
    "", "a quiet kitchen in morning light, window blinds casting stripes of light across the table.",
    "close-up from slightly above, the envelope in the centre of the vertical frame.",
    "soft morning light through the blinds, chiaroscuro."), [])
S["S30"] = (p("Draw a German military archive.",
    "long rows of tall metal shelves stacked with grey archive boxes and folders, receding into darkness; on a small table in the foreground lies a single open, empty folder.",
    "", "a dim archive basement.",
    "low wide shot down the aisle, the empty folder in the foreground at the bottom of the vertical frame.",
    "a single dim lamp, the aisle fading into ink-black darkness."), [])
S["S33"] = (p("Draw two old friends fishing together in a small boat, 1990s.",
    "two men in their seventies, seen only from behind, sitting side by side in a small wooden fishing boat, each holding a fishing rod; one has his hand on the other's shoulder.",
    "", "a calm wide lake or bay, low sun, distant pine shore.",
    "wide shot from behind, the boat small in the lower third of the vertical frame, the open water and sky above.",
    "low evening sun ahead of them, the two figures as dark silhouettes."), [])
S["S35"] = (p("Draw an open book lying on a table, its first page blank.",
    "an open hardback book, its left page blank, the right page also blank; a fountain pen lies across it; at the edge of the frame, an airmail envelope with a border of short diagonal stripes.",
    "", "a wooden table.",
    "close-up from directly above, the open book filling the vertical frame.",
    "soft warm light, gentle shadows."), [])
S["S36"] = (p("Draw two empty chairs on a wooden pier.",
    "two empty wooden chairs side by side at the end of a wooden pier, two fishing rods leaning against them.",
    "", "a calm lake at dusk, mist over the water.",
    "medium-wide shot from behind the chairs, the chairs in the lower third of the vertical frame, wide water and sky above.",
    "fading dusk light, the chairs as dark shapes."), [])
S["S37"] = (p("Draw a German fighter and an American bomber flying side by side over the sea, 1943.",
    f"{ME} and {B17} flying side by side, wingtip to wingtip, both very small.",
    "", "above a vast grey North Sea under a huge winter sky.",
    "very wide shot, the two aircraft small in the middle of the vertical frame, immense sky and sea around them.",
    "soft low winter light breaking through the clouds onto the sea."), [])

req=[]
for i,(k,(prompt,faces)) in enumerate(S.items()):
    medias=[{"value":STYLE_REF,"role":"image_references"}]+[{"value":f,"role":"image_references"} for f in faces]
    req.append({"index":i,"key":k,"params":{"model":"nano_banana_3","aspect_ratio":"9:16","resolution":"2k","medias":medias,"prompt":prompt}})
json.dump({"requests":req},open("shots.json","w"),ensure_ascii=False,indent=1)
print(len(req), [r["key"] for r in req])

C90 = "8f1f8717-f7a5-4b1e-b515-a3fbcdf1cc36"  # job id, πορτρέτο Charlie 67
F90 = "c7740093-6e6d-4bfd-863b-8721cef1caf9"  # job id, πορτρέτο Franz 74
S2 = {}
S2["S25"] = (p("Draw Charlie telling his story in public for the first time, 1986.",
    "Charlie, now 63, in a plain dark suit and tie, stands at a simple wooden lectern.",
    "he grips the lectern with both hands and looks out over the audience, about to speak, moved and serious.",
    "a dim hall; the audience of veteran pilots is a row of dark heads and shoulders in the foreground.",
    "medium shot from behind the audience, Charlie in the upper half of the vertical frame.",
    "a single spotlight on Charlie, the hall in deep ink-black shadow.", face="Charlie"), [C90])
S2["S29"] = (p("Draw Charlie on the telephone in his kitchen, January 1990.",
    "Charlie, 67, in a plain cardigan, sits at a small kitchen table holding the receiver of a wall telephone to his ear; its cord hangs down.",
    "he listens intently, his free hand pressed to his mouth, eyes wide and wet.",
    "a quiet kitchen, window blinds, morning light; an opened envelope on the table.",
    "medium close-up, Charlie in the centre of the vertical frame.",
    "soft morning light through the blinds, chiaroscuro.", face="Charlie"), [C90])
S2["S31"] = (p("Draw Franz in 1990, an old man remembering.",
    "Franz, 74, in a plain dark jacket, sits by a window in half-darkness.",
    "he looks down at his own open hands resting on his knees, lost in memory, calm and grave.",
    "a quiet living room, dusk.",
    "medium close-up, Franz in the centre of the vertical frame, half of his face in shadow.",
    "the last light of dusk from the window, chiaroscuro with harsh, high contrast.", face="Franz"), [F90])
S2["S32"] = (p("Draw two old men embracing for the first time in a hotel lobby, 1990.",
    "Use Image 2 only for Charlie's face and Image 3 only for Franz's face, keeping both men's features exactly the same. Charlie, 67, in a plain cardigan, and Franz, 74, in a dark jacket and tie, hold each other in a strong bear hug.",
    "Franz grips Charlie tightly, eyes closed; Charlie's face, over Franz's shoulder, is overcome with emotion.",
    "a modest hotel lobby, a few armchairs, a reception desk in the background, people as soft shapes.",
    "medium shot, the two men in the centre of the vertical frame.",
    "warm interior light, chiaroscuro.", face=None), [C90, F90])
S2["S34"] = (p("Draw Franz writing a dedication in a book, 1990s.",
    "Franz, 74, in a plain dark jacket, sits at a wooden table, an open hardback book in front of him, a fountain pen in his hand.",
    "he writes slowly on the first page, his head bowed; the writing is only faint illegible lines.",
    "a quiet room, a desk lamp.",
    "medium close-up from the side, Franz and the book in the centre of the vertical frame.",
    "warm desk-lamp light, deep shadows.", face="Franz"), [F90])
req2=[]
for i,(k,(prompt,faces)) in enumerate(S2.items(), start=28):
    medias=[{"value":STYLE_REF,"role":"image_references"}]+[{"value":f,"role":"image_references"} for f in faces]
    req2.append({"index":i,"key":k,"params":{"model":"nano_banana_3","aspect_ratio":"9:16","resolution":"2k","medias":medias,"prompt":prompt}})
json.dump({"requests":[{"index":x["index"],"params":x["params"]} for x in req2]},open("batch4.json","w"),ensure_ascii=False)
d=json.load(open("shots.json")); d["requests"]+=req2; json.dump(d,open("shots.json","w"),ensure_ascii=False,indent=1)
print([r["key"] for r in req2])

# v2 για όσα έβγαλαν γράμματα ή σήματα (9/12)
S3 = {}
S3["S06b"] = (p("Draw a formation of bombers flying through anti-aircraft fire over a German city, December 1943.",
    "a formation of four-engine B-17 bombers, every one of them bare polished aluminium from nose to tail, the wings and fuselage plain bare metal with only rivet lines on them; on the nearest one, the inner left engine trails thick black smoke.",
    "black bursts of anti-aircraft fire explode all around them; one burst flashes close to the nearest bomber.",
    "high above a snow-covered city of roofs, river and smoke far below.",
    "medium-wide shot from slightly behind and above the nearest bomber, vertical frame, the formation stretching away to the top.",
    "hard winter sunlight above the clouds, deep black flak bursts and smoke."), [])
S3["S27b"] = (p("Draw an airmail envelope lying on a kitchen table, January 1990.",
    "a single plain white envelope lying face down on a small kitchen table, its flap closed; its only decoration is a border of short diagonal stripes running all around its edge. A cup of coffee beside it.",
    "", "a quiet kitchen in morning light, window blinds casting stripes of light across the table.",
    "close-up from slightly above, the envelope in the centre of the vertical frame.",
    "soft morning light through the blinds, chiaroscuro."), [])
S3["S30b"] = (p("Draw a military archive.",
    "long rows of tall metal shelves stacked with plain grey cardboard boxes and plain unlabelled folders, receding into darkness; on a small table in the foreground lies a single open folder with blank empty pages.",
    "", "a dim archive basement.",
    "low wide shot down the aisle, the empty folder in the foreground at the bottom of the vertical frame.",
    "a single dim hanging lamp, the aisle fading into ink-black darkness."), [])
req3=[]
for i,(k,(prompt,faces)) in enumerate(S3.items(), start=33):
    medias=[{"value":STYLE_REF,"role":"image_references"}]+[{"value":f,"role":"image_references"} for f in faces]
    req3.append({"index":i,"key":k,"params":{"model":"nano_banana_3","aspect_ratio":"9:16","resolution":"2k","medias":medias,"prompt":prompt}})
json.dump({"requests":[{"index":x["index"],"params":x["params"]} for x in req3]},open("batch5.json","w"),ensure_ascii=False)
d=json.load(open("shots.json")); d["requests"]+=req3; json.dump(d,open("shots.json","w"),ensure_ascii=False,indent=1)
print([r["key"] for r in req3])

# v3, αποφάσεις χρήστη 9/12 18:28: ο Γερμανός με κασκόλ στο μισό πρόσωπο, μάτια ορατά (πρόσωπο Franz)
SCARF = ("A dark knitted scarf is wrapped over his nose and mouth, covering the lower half of his face; "
         "his goggles are pushed up on his leather helmet, so his eyes are clearly visible.")
S4 = {}
S4["S01c"] = (p("Draw Franz alone in his fighter cockpit, December 1943.",
    f"Franz, 28, a German fighter pilot in a leather flying helmet and a plain dark leather flying jacket, in the narrow cockpit of {ME}. {SCARF}",
    "one gloved hand rests on the control stick; he turns his head and looks sideways, out of the canopy, at something beside him.",
    "seen from just outside the framed canopy; winter sky and grey cloud behind him.",
    "close-up at eye level, his head and shoulders in the upper half of the vertical frame, the canopy frame crossing the lower part.",
    "chiaroscuro with harsh, high contrast; flat grey winter light, deep ink-black shadow inside the cockpit.", face="Franz"), [FRANZ])
S4["S02c"] = (p("Draw Franz saluting from his fighter cockpit, December 1943.",
    f"Franz, 28, a German fighter pilot in a leather flying helmet and a plain dark leather flying jacket, in the narrow cockpit of {ME}. {SCARF}",
    "he raises his right hand to the edge of his helmet in a slow, formal military salute: an open flat hand, five fingers together. His eyes are calm and solemn.",
    "seen through the open side of his framed canopy; behind him only open winter sky and soft grey clouds.",
    "close-up at eye level, the saluting hand and his eyes in the upper two thirds of the vertical frame; the metal canopy frame crosses the lower third.",
    "chiaroscuro with harsh, high contrast; flat grey winter light.", face="Franz"), [FRANZ])
S4["S16c"] = (p("Draw Franz holding his fire beside the crippled bomber, December 1943.",
    f"Franz, 28, a German fighter pilot in the cockpit of {ME}. {SCARF}",
    "his gloved right hand has moved away from the trigger on the control stick and rests open on his knee; he stares out of the side of the canopy.",
    "through the side of the canopy, very close, the long bare aluminium wing and two engines of the B-17 bomber flying beside him, one propeller stopped, ragged holes in the metal.",
    "medium close-up from inside the cockpit behind his shoulder, his open hand in the lower part and the bomber's wing filling the canopy glass above.",
    "chiaroscuro with harsh, high contrast.", face="Franz"), [FRANZ])
S4["S17c"] = (p("Draw Franz signalling with his hand from his cockpit, December 1943.",
    f"Franz, 28, a German fighter pilot in the cockpit of {ME}. {SCARF}",
    "he points firmly downward with his gloved hand, signalling to someone flying beside him; his eyes are urgent.",
    "seen through the open side of the framed canopy, winter sky behind him.",
    "close-up at eye level, the pointing hand and his eyes in the upper half of the vertical frame.",
    "chiaroscuro with harsh, high contrast; flat grey winter light.", face="Franz"), [FRANZ])
S4["S12c"] = (p("Draw a crippled bomber turned completely upside down above the clouds, December 1943.",
    "a four-engine B-17 bomber of bare polished aluminium, flipped fully onto its back: its belly and wheel wells face the sky and its cockpit points down towards the clouds. One propeller is stopped; a thin ribbon of grey smoke trails from that engine.",
    "it hangs inverted for a moment before falling.",
    "high above a white floor of clouds, a pale winter sky.",
    "medium-wide shot, the inverted bomber in the centre of the vertical frame, the horizon tilted.",
    "hard cold light, deep blacks."), [])
S4["S05c"] = (p("Draw a bomber crew of exactly ten men standing in front of their aircraft, December 1943.",
    "exactly ten young airmen, no more and no fewer, in sheepskin flight jackets and flying helmets, standing in one single neat row with a clear gap between each man, seen as dark silhouettes, in front of the nose of a four-engine B-17 bomber of bare polished aluminium.",
    "they stand waiting in the cold.",
    "a frosty airfield at dawn.",
    "wide shot from low behind the row of men, the bomber filling the upper part of the vertical frame, the ten figures spread evenly across the bottom.",
    "pale dawn backlight, the men and the aircraft as dark ink shapes against a light sky."), [])
S4["S04c"] = (p("Draw a portrait of Charlie, a young American bomber pilot, December 1943.",
    "Charlie, 21, a West Virginia farm boy turned pilot, in a worn leather flight jacket with a sheepskin collar turned up over a plain khaki shirt and tie, standing in front of a blurred dark bomber on a frosty airfield.",
    "he looks out of the frame to the left, earnest and slightly tense.",
    "",
    "head-and-shoulders portrait, eyes at the upper third of the vertical frame.",
    "chiaroscuro, a single hard light from the upper left, deep ink-black shadows.", face="Charlie"), [CHARLIE])
req4=[]
for i,(k,(prompt,faces)) in enumerate(S4.items(), start=40):
    medias=[{"value":STYLE_REF,"role":"image_references"}]+[{"value":f,"role":"image_references"} for f in faces]
    req4.append({"index":i,"key":k,"params":{"model":"nano_banana_3","aspect_ratio":"9:16","resolution":"2k","medias":medias,"prompt":prompt}})
json.dump({"requests":[{"index":x["index"],"params":x["params"]} for x in req4[:4]]},open("batch6a.json","w"),ensure_ascii=False)
json.dump({"requests":[{"index":x["index"],"params":x["params"]} for x in req4[4:]]},open("batch6b.json","w"),ensure_ascii=False)
d=json.load(open("shots.json")); d["requests"]+=req4; json.dump(d,open("shots.json","w"),ensure_ascii=False,indent=1)
print([(r["index"],r["key"]) for r in req4])
