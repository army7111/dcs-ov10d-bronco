# Riferimento DCS per la mod OV-10

Regola: nessuna modifica alla mod senza un fatto di questa cartella (file e riga)
o una misura del registro di diagnosi. Dove le fonti tacciono c'è scritto "NOT FOUND".
I file `01`-`04` **non sono pubblicati**: contengono estratti di file altrui (vedi `../README.md`). `<DCS>` è la cartella del gioco.

| File | Contenuto | Fonti |
|---|---|---|
| `01_ed_api_e_script.md` (non pubblicato) | Interfaccia del modello di volo esterno (tutte le `ed_fm_*`, i parametri, gli eventi), esempio ED, `Damage.lua`, definizione dell'aereo, formato `.lods` | `<DCS>\API`, `Scripts\Aircrafts\_Common`, CoreMods |
| `02_carrello_moduli_ufficiali.md` (non pubblicato) | Ogni campo della sospensione in 13 moduli, valori, legge della molla ricavata dai commenti e verificata sui numeri | `Mods\aircraft\*`, `CoreMods\aircraft\*` |
| `03_a4e_c_esempio_completo.md` (non pubblicato) | Una mod EFM completa e funzionante, dal file d'entrata al sorgente C++ | A-4E-C installato + GitHub `heclak/community-a4e-c` |
| `04_manuale_plugin_edm_testo.txt` (non pubblicato) | Testo del manuale ufficiale dell'esportatore Blender di ED (58 pagine) | `io_scene_edm\manual\EDM_Blender_Plugin_Manual.pdf` |
| `06_pilota_in_abitacolo.md` (non pubblicato) | Come si nasconde il modello esterno nella vista dall'abitacolo: argomento 114, lo scrive DCS | file installati, forum ED |
| `07_contratto.md` | Contratto degli argomenti di animazione, dei comandi e dei parametri: è quello che vale | nostro |
| `08_danni.md` | Modello dei danni: contratto fra DLL, 3D e abitacolo | nostro |

Strumenti: `tools/edm_names.py` (tipi di nodo e nomi in un EDM), `tools/edm_segments.py` (linee di collisione in un EDM).
Altri esempi ufficiali: `io_scene_edm\Learning_Demo\*.blend` (tra cui `Geomerty+Animation+Collision.blend`).

## Il modello di collisione (causa dello sprofondamento del 14/12/2026)

Fatti:

1. Manuale del plugin, pag. 8-9: *"There are two types: Shell for surface collision and Line for line collision (e.g., used
   for aircraft landing gear collision)."* e *"Create a Collision layer in the scene containing all collision objects, each
   with its own dummies replicating the model's animations."*
2. `f-5e3_collision.edm` (ED): per OGNI cella di danno esistono sia un guscio sia delle LINEE con lo stesso nome (contorno
   della parte); `WHEEL_L` e `WHEEL_R` sono linee di UN segmento lungo la gamba (circa 1.56 m), dentro un nodo animato.
3. `A-4E-collision.EDM`: 42 gusci = 42 voci di `Damage`; linee `Line_MAIN` (54 segmenti, sagoma in pianta) e `Line008`
   (46, sagoma laterale); una linea di un segmento per gamba (`FRONT_WHEEL`, `LEFT_WHEEL`, `RIGHT_WHEEL`) dal perno al punto
   di contatto della ruota, figlia di un nodo animato con l'argomento della gamba (0, 5, 3); gusci `WHEEL_F/L/R` figli degli
   stessi nodi. La definizione dell'aereo NON ha `nose_gear_pos`/`main_gear_pos` (sono commentati).
4. Il nostro `ov10d_open-collision.edm` aveva SOLO gusci: nessuna linea, nessun nodo animato.
5. 10 moduli su 13 usano `damage_element = 83/84/85` (celle `WHEEL_F/L/R` di `Damage.lua:478-486`), e quei gusci esistono
   in tutti i loro modelli di collisione.

Conclusione (deduzione dai fatti 1-5, non scritta da ED in modo esplicito): il contatto col terreno passa dalle LINEE di
collisione. Senza linee la cellula attraversa il suolo, e le gambe non hanno la loro linea.

Cosa deve contenere il nostro modello di collisione:
- gusci con i nomi delle celle di `Damage.lua`, uno a uno con le voci della tabella `Damage`;
- gusci `WHEEL_F`, `WHEEL_L`, `WHEEL_R` e, in `Damage`, le celle 83/84/85; in `Suspension.lua` `damage_element` 83/84/85;
- per ogni gamba una linea di un segmento dal perno al punto di contatto della ruota;
- linee di contorno della cellula (pianta e profilo, oppure per cella come fa ED);
- le parti mobili (gambe almeno) sotto nodi animati con gli stessi argomenti del modello visibile.

## Il carrello

- Legge della molla (`02`, sez. 2; commenti in `C130J\Entry\suspension_30.lua:50-55`, `F-4E\Entry\Config.lua:90`):
  x = `amortizer_basic_length` − lunghezza attuale; F = `amortizer_static_force` + k·x^esponente, moltiplicata per
  x/`amortizer_reduce_length` finché x < `reduce_length`; più gli smorzatori. È una DEDUZIONE verificata sui numeri di più moduli.
- `struct_compression` di `ed_fm_suspension_feedback`: frazione della corsa, 0..1 (misurato col registro del 14/12).
- Altezza di comparsa = −`*_gear_pos`.y − |`*_amortizer_normal_weight_stroke`| (misurato: 1.806 con −1.90/−0.10, 1.45 con −1.672/−0.228).
- `GEAR_POST_STATE`, `UP_LOCK`, `DOWN_LOCK`: l'A-4E-C restituisce per tutti e tre la posizione 0..1 (`Scooter.cpp:894-905`);
  l'esempio ED restituisce solo `GEAR_POST_STATE`.
- Criterio con cui DCS dichiara rotta una gamba: NOT FOUND.

## Esito della prova in DCS del 14/12/2026
Con gusci delle ruote sotto nodi animati, una linea per gamba, contorni per cella, celle 83/84/85 e
`collision_shell_name`, l'aereo resta fermo sulle ruote: 30 s a 1.803 m dal suolo, forze 8.4 / 17.7 / 17.7 kN
(calcolate con la legge della molla: 8.7 / 17.5), nessuna riga `[DANNO]`.
`integrity_factor` di `ed_fm_suspension_feedback` vale 0.00 anche con le gambe sane e cariche: NON e' un indice di
gamba rotta.
