// OV-10 Bronco (open source): impostazioni di compilazione.
//
// OV10_DEBUG e' l'unico interruttore della diagnosi: a 1 il modello di volo scrive il registro
//   %USERPROFILE%\Saved Games\DCS.openbeta\Logs\ov10_fm_debug.log   (o DCS\Logs, se la prima cartella non c'e')
// (quota, forze, massa, stato delle ruote). Per una versione pubblica: metterlo a 0 e ricompilare,
// oppure compilare con  fm/build.ps1 -Release  che lo forza a 0.
#pragma once
#ifndef OV10_DEBUG
#define OV10_DEBUG 1
#endif
#define OV10_DEBUG_SECONDS 30.0     // durata del registro dopo ogni partenza
#define OV10_DEBUG_PERIOD  0.25     // intervallo tra due righe, in secondi

// Sterzo del ruotino: 0 = sempre attivo coi pedali; 1 = come l'aereo vero, solo a pulsante STEER tenuto. In volo si cambia col tasto SteerMode.
// Nasce a 0 perche' e' piu' comodo; anche cosi' sopra 25 kt la ruota e' libera (steer_free).
#define NWS_NEEDS_BUTTON 0

// Barra a ritorno di forza: 1 = DCS riceve centro (trim), durezza e tremito, e il trim non si somma piu' alla barra. Nasce a 0: senza una barra vera il trim
// smetterebbe di funzionare, e con la barra non e' mai stato provato.
#ifndef OV10_FFB
#define OV10_FFB 0
#endif
// Conseguenze dei limiti superati (ov10_damage.h): troppi g (Overstress: scricchiolii, ala storta, ala esterna che si stacca), flap estesi oltre la loro velocita' (FlapOver), oltre la
// velocita' limite (Overspeed). 0 = nessun danno da g ne' da velocita'.
#ifndef OV10_OVERSTRESS
#define OV10_OVERSTRESS 1
#endif
// Raffiche distribuite: rollio, beccheggio e imbardata ricavati dalla turbolenza (ov10_gust.h). 0 = il vento e' uguale su tutto l'aereo, come prima.
#ifndef OV10_GUST
#define OV10_GUST 1
#endif
// Con OV10_GUST: vento chiesto a DCS in quattro punti dell'aereo (ed_fm_wind_vector_field_*, API ufficiale). 0 = non si chiede; 1 = si chiede e si scrive solo nel registro (righe VENTO);
// 2 = si usa al posto del modello. Resta a 1 finche' in DCS non si vede che cosa risponde: con valori scorrelati fra i punti (1 m/s) l'aereo rollerebbe a scatti di 0.2 rad/s.
#ifndef OV10_GUST_FIELD
#define OV10_GUST_FIELD 1
#endif
// Semiali non identiche allo stallo e scia staccata (ov10_stall.h). 0 = stallo perfettamente simmetrico.
#ifndef OV10_STALL_ASYM
#define OV10_STALL_ASYM 1
#endif
