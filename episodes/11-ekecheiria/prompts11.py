"""Prompts εικόνων του επ. 11 (NB3, 9:16, 2k) → data/prompts.json. Κανόνες: docs/PROMPTS.md."""
import json, os
STYLE='cff7e6ba-efc5-497b-a3ec-fb832bb6a392'; P1='f223905d-c8cd-4b30-b444-1b2e9d214d2b'; P2='179b1f58-812e-493f-bbf3-024584adf37c'; FIELD='36bad598-0e8d-480f-a9e5-45ed016361ee'
COAT='ebde476e-9bbc-4e80-8dec-85ce8cbdc47d'  # πλάνο 09: το παλτό κατσίκας όπως το κλειδώσαμε (μαλλί απ' έξω)
COATP='Clifton\'s long goatskin coat is covered on the outside, sleeves included, with thick, long, shaggy pale goat hair, exactly like the coat in Image {n}.'
TECH='Use Image 1 only for the drawing technique (black ink linework, charcoal shading, cross-hatching, warm cream paper) and take nothing else from it.'
END=('Style: a hand-drawn graphic-novel illustration in pure black ink and charcoal on warm cream paper, bold confident ink lines, dense cross-hatching, completely monochrome. '
     'The drawing runs edge to edge, and every surface is free of writing.')
CL='Clifton (a British captain, exactly the face, moustache, soft peaked cap and long shaggy goatskin coat of the man in Image {n})'
MX='Maximilian (a German captain, exactly the lean clean-shaven face, peaked officer\'s cap and long grey double-breasted greatcoat of the man in Image {n})'
BR='British soldiers of December 1914 in soft cloth peaked caps, khaki greatcoats and puttees'
GE='German soldiers of December 1914 in round, soft, peakless field-grey cloth caps, field-grey tunics and tall boots'
PLACE='Flat frozen fields at Frelinghien, northern France, December 1914, hoar frost, thin winter mist'
def new(head, body, comp, light, refs=()):
    return dict(refs=[STYLE,*refs], prompt=f'{head} {TECH}\n\n{body}\nComposition: {comp}\nLighting: {light}\n{END}')
def edit(src, text): return dict(refs=[src], use_case='edit', prompt=text+'\n\nEverything else stays identical to Image 1. Hand-drawn graphic-novel illustration in pure black ink and charcoal on warm cream paper, completely monochrome, edge to edge, every surface free of writing.')
P={}
P['04']=new('Draw two enemy captains facing each other in the open between their trenches.',
 f'Subject: on the left {CL.format(n=2)}; on the right {MX.format(n=3)}. They are the only two people in the picture.\nAction: both stand upright and still, about three metres apart, full-length, in exact profile, looking at each other, arms straight down at their sides, hands empty.\nLocation: {PLACE}. Bare frosty ground, far behind them the broken brewery with one tall chimney.',
 'tall vertical view at eye level, both men the same height, heads at the middle of the frame, a clear gap of empty ground between them, much pale sky above.','pale low dawn light from behind, soft long shadows.',(P1,P2))
P['05']=edit(FIELD,'Edit Image 1. Remove both men and their shadows completely, so that the strip of ground between the two trenches is empty, with the same frosty earth continuing where they stood. Keep the same drawing, camera, trenches, ground, buildings and sky.')
P['07']=new('Draw a ruined French village at daybreak in thick winter fog.',
 f'Subject: Frelinghien on Christmas morning 1914: a narrow, slow river in the foreground with bare willows on its bank, a small footbridge of planks, behind it a ruined brick brewery with one tall chimney and a terrace of low brick workers\' houses, and the stump of a shell-broken church tower. The place is empty and silent.\nLocation: {PLACE}.',
 'tall vertical wide view, water in the lower third, buildings in layers that fade one behind the other into the fog, large pale sky.','first grey light, the fog swallows the distance.')
P['08']=new('Draw British soldiers standing in a flooded front-line trench.',
 f'Subject: three {BR}, separate complete figures with correct anatomy, tired and cold, standing in dark still water up to their knees between walls of wet earth held by a few planks. One carries a bucket, one leans on the trench wall with his hands under his armpits, one looks towards us.\nLocation: a simple, narrow early-war trench, a plank floating on the water, ice at the edges.',
 'tall vertical view along the trench from inside it, slightly low, the water fills the lower third and reflects the sky.','flat cold winter daylight from above.')
P['09']=new('Draw a British captain walking his line inside the trench.',
 f'Subject: {CL.format(n=2)}, seen from the waist up, standing inside a trench, looking along the row of his men with a serious face, one hand resting on the earth wall. Behind him, smaller and softer, four {BR} stand in a row against the trench wall.\nLocation: a simple early-war trench of wet earth and a few planks, December 1914.',
 'tall vertical medium shot, Clifton in the right half, the trench runs away to the left with the men.','cold side light from the upper left, deep ink shadows in the trench.',(P1,))
P['10']=new('Draw a row of riflemen waiting at the parapet, seen from behind.',
 f'Subject: five {BR}, seen from behind, standing side by side in a trench, leaning on the earth parapet, each holding one short Lee-Enfield rifle that points forward over the parapet into the mist. Each man has two arms and one rifle.\nLocation: {PLACE}. In front of the parapet only white mist and a few wire stakes.',
 'tall vertical view from behind and slightly above, the row of caps and shoulders crosses the lower half, the empty mist fills the upper half.','diffuse grey light coming from the mist.')
P['12']=new('Draw unarmed German soldiers rolling a barrel of beer across open ground.',
 f'Subject: three {GE}, unarmed, friendly, bending down to roll one large wooden beer barrel on its side towards us with their hands. Two more unarmed soldiers stand behind them on the bank of earth in front of their trench, one of them calling out with a hand beside his mouth. Separate complete figures with correct anatomy, each with two arms and two legs.\nLocation: {PLACE}. Behind them, close, the ruined brick brewery with its tall chimney.',
 'tall vertical view at eye level, the barrel in the lower centre is the largest object, the brewery rises behind.','pale midday winter light through lifting fog.')
P['13']=new('Draw a British captain climbing out of his trench.',
 f'Subject: {CL.format(n=2)}, climbing up over the earth parapet of his trench: his left foot is already on top of the bank, his left hand pushes down on his left knee, his right hand presses on the earth beside him, his body leans forward, his face is determined and looks ahead over us. Below and behind him, in the trench, three {BR} look up at him in surprise, holding their rifles.\nLocation: a simple early-war trench, a few wire stakes, December 1914.',
 'tall vertical low-angle view from the ground in front of the trench, Clifton large against the pale sky.','cold bright sky behind him, his face still clearly visible.',(P1,))
P['14']=new('Draw a British captain alone in no man\'s land, calling to the enemy line.',
 f'Subject: {CL.format(n=2)}, seen from behind, full-length, standing alone on open ground, his right hand raised beside his mouth as he calls out, his left arm hanging at his side. Far in front of him, small, a line of about eight unarmed {GE} stand on the bank of their trench and look at him.\nLocation: {PLACE}, the ruined brewery with one chimney behind the German line.',
 'tall vertical wide view from behind him, he stands in the lower centre, a wide empty stretch of frosty ground lies between him and the others.','pale midday winter light, light mist.',(P1,))
P['15']=new('Draw a German captain walking out to meet his enemy.',
 f'Subject: {MX.format(n=2)}, walking calmly towards us across open ground, upright, arms at his sides, hands empty, gloved. Several steps behind him, smaller and softer, five German officers in peaked caps and long grey greatcoats follow in a loose group. All are separate complete figures.\nLocation: {PLACE}. Behind them the low bank of the German trench and mist.',
 'tall vertical full-length view at eye level, Maximilian in the centre, sharp and dark, the five others pale in the mist.','soft light from behind, mist glowing around the figures.',(P2,))
P['16']=new('Draw two enemy captains saluting each other.',
 f'Subject: on the left {CL.format(n=2)}; on the right {MX.format(n=3)}. A wooden beer barrel stands on the ground between and a little behind them.\nAction: both stand upright, about two metres apart, turned towards each other. Each man salutes with his own right hand: the upper arm level, the elbow bent, the flat hand touching the edge of his cap peak. The left arm of each hangs straight down.\nLocation: {PLACE}.',
 'tall vertical view at eye level, both men visible from the knees up, three-quarter profile, faces clear.','cold clear winter light from the upper left.',(P1,P2))
P['17']=new('Draw a close-up of a British captain speaking to a German officer.',
 f'Subject: {CL.format(n=2)}, close-up, speaking calmly, his mouth slightly open, his eyes on the man in front of him: he is embarrassed and honest. In the near foreground at the right edge, out of focus and dark, the shoulder and the back of the cap of a German officer.\nLocation: open frosty ground, soft mist.',
 'tall vertical over-the-shoulder close-up, Clifton\'s eyes at the upper third.','cold soft light from the left, clear modelling of the face.',(P1,))
P['18']=new('Draw a close-up of a German captain answering a British officer.',
 f'Subject: {MX.format(n=2)}, close-up, speaking quietly with a faint, courteous smile, his eyes on the man in front of him. In the near foreground at the left edge, out of focus and dark, the shoulder of a man in a long shaggy goatskin coat, and the back of his soft cap.\nLocation: open frosty ground, soft mist, the faint outline of a ruined brewery.',
 'tall vertical over-the-shoulder close-up, Maximilian\'s eyes at the upper third.','cold soft light from the right, clear modelling of the face.',(P2,))
P['20']=new('Draw a British captain glancing back at his own trench.',
 f'Subject: {CL.format(n=2)}, seen from the chest up, his body turned towards us and his head turned to look back over his left shoulder, thoughtful, torn between duty and good sense. Behind him in the distance, small, the British parapet with a row of soft caps and rifle barrels above it.\nLocation: {PLACE}.',
 'tall vertical medium close-up, Clifton in the left half, the distant parapet in the right half.','cold low light from the side.',(P1,))
P['21']=new('Draw German soldiers walking back to their trench.',
 f'Subject: seven unarmed {GE}, seen from behind, walking away from us in a loose, relaxed group towards the low bank of their own trench. One looks back over his shoulder with a smile. Separate complete figures, each with two arms and two legs.\nLocation: {PLACE}, the ruined brewery with one chimney ahead of them in the mist.',
 'tall vertical view from behind at eye level, the group in the middle of the frame, frosty ground with footprints in the foreground.','pale afternoon winter light, long faint shadows.')
P['22']=new('Draw rifles left to rest in a quiet trench.',
 'Subject: four short Lee-Enfield rifles leaning side by side against the earth wall of a trench, butts on a plank, muzzles up, covered with a thin layer of hoar frost. A tin mug stands on a ledge cut in the earth. The place is still.\nLocation: a simple early-war British trench, December 1914.',
 'tall vertical still life, the rifles in the centre, a strip of pale sky at the top.','cold soft light from above, sparkling frost.')
P['23']=new('Draw a small group of enemy officers talking in the middle of no man\'s land, seen from far away.',
 f'Use Image 2 only for the place: the same strip of frozen ground between two trenches, the same ruined brewery and terrace of houses.\nSubject: seven small figures stand together in the middle of the open ground: one British captain in a shaggy goatskin coat and six German officers in long grey greatcoats, with one wooden barrel beside them. Along the left trench a row of soft peaked caps looks on, along the right trench a row of round peakless caps looks on.\nLocation: {PLACE}.',
 'tall vertical wide view from a raised point, the group small in the centre, the two trenches like two lines on either side.','pale afternoon winter light, much empty sky.',(FIELD,))
P['24']=new('Draw a tray of beer being offered in no man\'s land.',
 'Subject: a German soldier\'s two hands in field-grey sleeves hold a simple wooden tray at chest height. On the tray stand exactly six small plain beer glasses and exactly two dark, plain, unlabelled beer bottles. Behind the tray, out of focus, a wooden barrel on the frosty ground and the lower half of a long grey officer\'s greatcoat.\nLocation: open frozen field, December 1914.',
 'tall vertical close view, the tray fills the middle of the frame, both hands complete with five fingers each.','cold clear light from the upper left, bright highlights on the glass.')
P['25']=new('Draw a Christmas pudding offered with both hands.',
 'Subject: a round, dark, steaming English plum pudding sits on a dented tin plate, held out towards us by two bare hands, one on each side of the plate, complete with five fingers each. The sleeves are the shaggy long-haired goatskin of a British officer\'s coat. Steam rises from the pudding into the cold air.\nLocation: open frozen field, December 1914, soft mist behind.',
 'tall vertical close view, the pudding exactly in the centre of the frame, the arms come in from the lower left and lower right corners.','cold light from the upper left, the steam glows.')
P['26']=new('Draw enemy officers drinking together while both armies cheer.',
 f'Subject: in the foreground {CL.format(n=2)} and {MX.format(n=3)} each raise one small beer glass in the right hand and look at each other; two other German officers in peaked caps stand beside Maximilian with raised glasses. Far behind them, small dark silhouettes of soldiers standing on the banks of the trenches wave their caps in the air.\nLocation: {PLACE}.',
 'tall vertical view at eye level, the officers from the waist up in the lower two thirds, the cheering silhouettes along the horizon.','pale bright winter light, cheerful and clear.',(P1,P2))
P['27']=new('Draw British soldiers watching from their trench, seen from behind.',
 f'Subject: a row of eight {BR}, seen from behind, crowded shoulder to shoulder in their trench, looking over the parapet. Far away in the middle of the open field, tiny, a small group of officers stands around a barrel.\nLocation: {PLACE}, the ruined brewery with one chimney on the horizon.',
 'tall vertical view from behind and slightly above the trench: the trench and the row of backs fill the lower third, the open field the middle, the pale sky the top.','pale winter daylight.')
P['28']=new('Draw a portrait of Frank, a British private soldier in the trenches.',
 'Subject: Frank is 31, a former coal miner from Wales, wiry, clean-shaven, with a thin lively face, prominent ears, a slightly crooked nose and bright, mocking eyes: he smiles with one corner of his mouth as if he knows a better version of the story. He wears a soft cloth peaked cap pushed a little back, a muddy khaki greatcoat with the collar up and a knitted scarf. An ordinary face, not a film-star face.\nLocation: a trench wall of wet earth behind him.',
 'tall vertical chest-up portrait, turned slightly to the left, eyes at the upper third.','cold light from the upper right, clear modelling of the face.')
COATE=('Edit Image 1. Change only the British captain\'s coat: make it the long goatskin coat of Image 2, its whole outside, sleeves included, covered with thick, long, shaggy pale goat hair instead of smooth leather. '
       'Keep his face, cap, pose, hands, uniform and belt, and keep the camera, the other figures and the background.')
def coat(src): d=edit(src,COATE); d['refs']=[src,COAT]; return d
P['4b']=coat('3481511b-9459-4b45-bbbb-08538f0a1934')
P['13b']=coat('c6bcf6f4-06a3-4608-8c64-adb06937e943')
P['10b']=new('Draw riflemen on watch at the parapet of a trench, seen from behind.',
 f'Subject: four {BR}, seen from behind, standing side by side at the front wall of their trench. Each man rests one short Lee-Enfield rifle flat on top of the sandbags in front of him; the rifles lie level, parallel to each other, and point straight away from us into the mist, so that only the butts and the backs of the rifles are visible. Each man has two arms and one rifle, plain webbing straps on his back.\nLocation: {PLACE}. In front of the sandbags only white mist and a few wire stakes.',
 'tall vertical view from directly behind the men, slightly above; caps and shoulders cross the lower half, the empty mist fills the upper half.','diffuse grey light coming from the mist.')
for k in ('20','25','26'):
    P[k]['refs'].append(COAT); P[k]['prompt']=P[k]['prompt'].replace('\nComposition:','\n'+COATP.format(n=len(P[k]['refs']))+'\nComposition:')
P['25']['prompt']=P['25']['prompt'].replace("Clifton's long goatskin coat is","The coat is")
d=coat('bee85dc8-66a3-4d4e-8da8-08afc0b22808'); d['prompt']=d['prompt'].replace("Change only the British captain\'s coat: make it","Change only what the British captain on the left wears over his uniform: replace his short sleeveless fur vest with")
d['prompt']=d['prompt'].replace('instead of smooth leather.','. The coat has full-length sleeves down to the wrists and reaches below his knees.').replace('goat hair . ','goat hair. '); P['16b']=d
P['23b']=edit('e31b25bb-62f3-46cd-a174-674607315332','Edit Image 1. In the group standing around the barrel, remove only the man at the far left, the one in the pale fur coat who stands sideways with his arms down. Where he stood there is now empty frosty ground. The other man in the shaggy fur coat, seen from behind with his hand out, stays, and so do the officers in long grey greatcoats, the barrel, the trenches, the buildings and the sky.')
P['26b']=edit('41aee02b-83af-4ead-8c12-c4c5f43e8bf1','Edit Image 1. Change only the small cheering soldiers in the distance along the horizon. Every one of them wears a soft cloth cap or is bareheaded while waving his cloth cap in the air: the soldiers on the left wear soft peaked cloth caps, the soldiers on the right wear round, soft, peakless cloth caps. Their hands hold only caps; none of them carries a rifle. The four officers in front, their glasses, the ground and the sky stay exactly as they are.')
json.dump(P,open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'data/prompts.json'),'w'),ensure_ascii=False,indent=1)
print(len(P),'prompts',list(P))
