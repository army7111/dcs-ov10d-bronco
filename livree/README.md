# Dipingere una livrea per l'OV-10D

[English below](#paint-a-livery-for-the-ov-10d) · [Scarica il kit (zip)](https://github.com/army7111/dcs-ov10d-bronco/releases/download/kit-livree-1/OV-10D_Kit_Livree.zip)

![Livrea di esempio del kit, di fantasia (rendering)](immagini/esempio.jpg)

Il kit contiene la vernice dell'aereo divisa in livelli (PSD), il modello 3D da dipingere in Blender e un esempio finito. È un file a parte: non sta nell'updater, che
serve solo a installare e togliere le livree.

**Che cosa serve:** un programma di disegno che apre i PSD a livelli (Photoshop, GIMP, Krita o Photopea, che gira nel browser). Blender 4.5 è facoltativo.

## I 5 passi

1. **Scarica ed estrai** [`OV-10D_Kit_Livree.zip`](https://github.com/army7111/dcs-ov10d-bronco/releases/download/kit-livree-1/OV-10D_Kit_Livree.zip).
2. **Apri i PSD** della cartella `PSD`. Le tavole sono tre: `OV10_Paint` (A: fusoliera), `OV10_Paint_B` (B: ali e piano di coda), `OV10_Paint_C` (C: travi, derive, motori, carrello). Se ne cambi una o due, le altre restano quelle normali.
3. **Dipingi.** La tinta di fondo è il livello 1; tutto il resto va sul livello 3, `IL TUO DISEGNO QUI`. Per orientarti accendi i livelli 9 e 10 (linee e nomi dei pezzi).
4. **Spegni i livelli 9 e 10 ed esporta in PNG**, 4096 × 4096, con gli stessi nomi: `OV10_Paint.png`, `OV10_Paint_B.png`, `OV10_Paint_C.png`. Mettili in una cartella col nome della livrea.
5. **Installa:** apri `OV-10D_Updater.exe`, sezione Livree, e trascina la cartella sulla finestra. In DCS la livrea si sceglie nell'editor di missione o nel menu di riarmo.

### I livelli

| | Livello | All'inizio | A che serve |
|---|---|---|---|
| 10 | Nomi dei pezzi | spento | numeri, nomi e frecce: spegnilo prima di esportare |
| 9 | Linee dei pezzi (UV) | spento | contorni e reticolo: spegnilo prima di esportare |
| 8 | Da non dipingere | acceso | gomme, interni, scarichi, eliche: sta sopra a tutto, così non si rovinano |
| 7 | Insegne e numeri | spento | MARINES, coccarde, matricola, codici dei Marines |
| 6 | Scritte di servizio | acceso | DANGER, PROPELLER e le altre piccole |
| 5 | Usura e pannelli | acceso | giunti, chiodi, sporco; è in «moltiplica» e scurisce i colori di circa il 3-4% |
| 4 | Antiriflesso | acceso | il nero davanti al parabrezza |
| 3 | IL TUO DISEGNO QUI | vuoto | qui |
| 2 | Mimetica dei Marines | spento | la mimetica vera della mod, da tenere o ritoccare |
| 1 | Colore | acceso | tinta piatta: riempila col tuo colore |

Con i livelli da 1 a 8 accesi si ottiene la vernice normale dell'aereo.

## Dove va ogni pezzo

Ogni pezzo ha lo stesso colore e lo stesso numero sull'aereo e sulla tavola. La lettera dice la tavola: A, B o C. Rossi e gialli a sinistra, verdi a destra, blu e viola al centro.
Sinistra e destra sono quelle del pilota. Freccia **gialla** = avanti; freccia **azzurra** = alto, fuori (verso la punta dell'ala) o sinistra, come c'è scritto accanto.

**Nessun pezzo è specchiato o usato due volte:** sinistra e destra si dipingono separatamente e una scritta non viene mai al rovescio. Molti pezzi però sono girati sulla tavola: guarda le frecce.
Le strisce in grigio scuro tratteggiato non vanno dipinte; quelle con scritto `NASCOSTO` non si vedono sull'aereo.

![Fianchi](immagini/aereo_1_fianchi.jpg)

![Da sopra e da sotto](immagini/aereo_2_sopra_sotto.jpg)

![Da dietro: lati interni delle travi e delle derive](immagini/aereo_3_da_dietro.jpg)

### Tavola A: `OV10_Paint`

![Tavola A](immagini/tavola_A_OV10_Paint.jpg)

### Tavola B: `OV10_Paint_B`

![Tavola B](immagini/tavola_B_OV10_Paint_B.jpg)

### Tavola C: `OV10_Paint_C`

![Tavola C](immagini/tavola_C_OV10_Paint_C.jpg)

## Dipingere sul modello, con Blender

È comodo per righe e fasce che passano da un pezzo all'altro.

1. Apri `Blender/OV-10D_livrea.blend` e scegli in alto la linguetta `Texture Paint`: a sinistra la tavola, a destra l'aereo. Lascia le cartelle del kit come sono, perché il modello legge i PNG di `La_mia_livrea`.
2. Dipingi. Il pennello passa da una tavola all'altra da solo.
3. Salva i PNG: nel riquadro della tavola, `Image ▸ Save All Images`. Salvare il `.blend` non basta.
4. Copia la cartella `La_mia_livrea` e dalle il nome della tua livrea.

Il pennello copre anche giunti e scritte. Per riaverli sopra, incolla il disegno nel PSD, sul livello 3. Per altri programmi 3D c'è lo stesso modello in `.glb`.

## Mandarla agli altri

Fai uno zip della cartella con i PNG. Chi lo riceve trascina lo zip, o la cartella, sulla sezione Livree dell'updater. Da lì la può anche togliere.

Facoltativi: `OV10_Paint_RoughMet.png` (lucido e metallo) e `OV10_Paint_Normal.png` (rilievo). Per le altre tavole `OV10_Paint_B_RoughMet.png`, `OV10_Paint_C_Normal.png` e così via.

**A mano, senza updater:** converti i PNG in DDS (BC1/DXT1, con le mipmap), mettili in `Saved Games\DCS\Liveries\OV-10D-Open\<nome>` insieme a [`description.lua`](description.lua), modificato con i tuoi nomi.

## Nel catalogo dell'updater

Se vuoi che la trovino tutti, apri una [segnalazione](https://github.com/army7111/dcs-ov10d-bronco/issues/new) e allega lo zip o un link. Scrivi nome della livrea, autore, anno e una frase. Se è storica, metti da dove vengono colori e insegne. Le livree storiche hanno la precedenza, quelle di fantasia sono indicate come tali.

## Licenza

Il kit è [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), come i modelli e le texture del progetto. Se pubblichi una livrea fatta col kit, cita «OV-10D Bronco open source, github.com/army7111/dcs-ov10d-bronco» e usa la stessa licenza.
Non metterci immagini di altri senza permesso. Il pilota, i seggiolini e gli altri pezzi di terzi non sono nel kit ([elenco](../LICENSE.md)).

Il kit si rifà dalla vernice del progetto con `python -X utf8 tools/kit_livree.py --out CARTELLA`.

---

# Paint a livery for the OV-10D

[Download the kit (zip)](https://github.com/army7111/dcs-ov10d-bronco/releases/download/kit-livree-1/OV-10D_Kit_Livree.zip)

The kit contains the aircraft's paint split into layers (PSD), the 3D model to paint in Blender, and a finished example. It is a separate file: it is not inside the updater, which
only installs and removes liveries.

**What you need:** a drawing program that opens layered PSD files (Photoshop, GIMP, Krita, or Photopea, which runs in the browser). Blender 4.5 is optional.

## The 5 steps

1. **Download and unzip** [`OV-10D_Kit_Livree.zip`](https://github.com/army7111/dcs-ov10d-bronco/releases/download/kit-livree-1/OV-10D_Kit_Livree.zip).
2. **Open the PSD files** in the `PSD` folder. There are three sheets: `OV10_Paint` (A: fuselage), `OV10_Paint_B` (B: wings and tailplane), `OV10_Paint_C` (C: booms, fins, engines, gear). If you change only one or two, the others keep the normal paint.
3. **Paint.** Layer 1 is the base colour; everything else goes on layer 3, `PAINT HERE`. Turn on layers 9 and 10 (part outlines and names) to find your way.
4. **Turn off layers 9 and 10 and export to PNG**, 4096 × 4096, with the same names: `OV10_Paint.png`, `OV10_Paint_B.png`, `OV10_Paint_C.png`. Put them in a folder named after your livery.
5. **Install:** open `OV-10D_Updater.exe`, Liveries section, and drag the folder onto the window. In DCS, pick the livery in the mission editor or in the rearming menu.

### The layers

| | Layer | At first | What it is for |
|---|---|---|---|
| 10 | Part names | off | numbers, names and arrows: turn it off before exporting |
| 9 | UV lines | off | outlines and mesh: turn it off before exporting |
| 8 | Do not paint | on | tyres, interiors, exhausts, propellers: it is on top, so they stay clean |
| 7 | Insignia and numbers | off | the Marines' MARINES, stars, serial and codes |
| 6 | Service stencils | on | DANGER, PROPELLER and the other small ones |
| 5 | Wear and panel lines | on | joints, rivets, dirt; it is set to "multiply" and darkens colours by about 3-4% |
| 4 | Anti-glare | on | the black area ahead of the windscreen |
| 3 | PAINT HERE | empty | your work |
| 2 | USMC camouflage | off | the mod's real camouflage, to keep or retouch |
| 1 | Base colour | on | flat colour: fill it with yours |

With layers 1 to 8 on you get the aircraft's normal paint.

## Where each part goes

Each part has the same colour and number on the aircraft and on the sheet ([pictures above](#dove-va-ogni-pezzo)). The letter tells you the sheet: A, B or C. Reds and yellows are left, greens are right, blues and purples are centre.
Left and right are the pilot's. **Yellow** arrow = forward; **light blue** arrow = up, outboard (towards the wing tip) or left, as written next to it.

**No part is mirrored or used twice:** you paint left and right separately, and text never comes out reversed. Many parts are rotated on the sheet, though: check the arrows.
Do not paint the dark grey hatched strips; those marked `HIDDEN` cannot be seen on the aircraft.

## Painting on the model, with Blender

This is handy for stripes and bands that run across several parts.

1. Open `Blender/OV-10D_livrea.blend` and pick the `Texture Paint` tab at the top: the sheet is on the left, the aircraft on the right. Keep the kit folders as they are, because the model reads the PNG files in `La_mia_livrea`.
2. Paint. The brush moves from one sheet to another by itself.
3. Save the PNG files: in the sheet's pane, `Image ▸ Save All Images`. Saving the `.blend` is not enough.
4. Copy the `La_mia_livrea` folder and give it the name of your livery.

The brush also covers joints and stencils. To get them back on top, paste your drawing into the PSD, on layer 3. For other 3D programs there is the same model as `.glb`.

## Sending it to others

Zip the folder with the PNG files. Whoever gets it drags the zip, or the folder, onto the Liveries section of the updater. They can remove it from there too.

Optional: `OV10_Paint_RoughMet.png` (gloss and metal) and `OV10_Paint_Normal.png` (relief). For the other sheets `OV10_Paint_B_RoughMet.png`, `OV10_Paint_C_Normal.png` and so on.

**By hand, without the updater:** convert the PNG files to DDS (BC1/DXT1, with mipmaps) and put them in `Saved Games\DCS\Liveries\OV-10D-Open\<name>` together with [`description.lua`](description.lua), edited with your names.

## In the updater's catalogue

If you want everyone to find it, open an [issue](https://github.com/army7111/dcs-ov10d-bronco/issues/new) and attach the zip or a link. Give the livery name, author, year and one sentence. If it is historical, say where the colours and markings come from. Historical liveries come first; fictional ones are labelled as such.

## Licence

The kit is [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), like the project's models and textures. If you publish a livery made with it, credit "OV-10D Bronco open source, github.com/army7111/dcs-ov10d-bronco" and use the same licence.
Do not include other people's images without permission. The pilot, the seats and the other third-party parts are not in the kit ([list](../LICENSE.md)).
