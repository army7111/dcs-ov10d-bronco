// Nucleo fisico del modello di volo dell'OV-10 Bronco, varianti D e A (indipendente da DCS).
//
// Assi interni "aeronautici": x avanti, y a destra, z in basso. Posizioni in metri rispetto
// all'origine del modello 3D (che e' in assetto "a terra": corda alare parallela a x).
//
// Ogni costante porta la sua provenienza:
//   [F1]  North American Rockwell NR70H-570, tabella "OV-10A General Data" (dato del costruttore)
//   [F6]  diagrammi del manuale di volo "data as of 15 June 1969"
//   [MUS] schede dei musei USAF / US Navy
//   [STIMA] valore stimato da me con metodi da manuale di aerodinamica: DA CONFERMARE
//   [TAR]  valore tarato perche' il banco di prova (fm/test) riproduca i dati [F6]/[MUS]
// Vedi reference/flight_data.md per le fonti complete.
#pragma once
#include <cmath>
#include <algorithm>
#include "ov10_reverse.h"

namespace ov10 {

const double PI = 3.14159265358979323846;
const double D2R = PI / 180.0;
const double KT = 0.514444;          // m/s per nodo
const double LB = 0.45359237;        // kg per libbra
const double SHP = 745.69987;        // W per cavallo
const double RHO0 = 1.225;

struct Vec {
    double x = 0, y = 0, z = 0;
    Vec() {}
    Vec(double a, double b, double c) : x(a), y(b), z(c) {}
    Vec operator+(const Vec& o) const { return Vec(x + o.x, y + o.y, z + o.z); }
    Vec operator-(const Vec& o) const { return Vec(x - o.x, y - o.y, z - o.z); }
    Vec operator*(double k) const { return Vec(x * k, y * k, z * k); }
    Vec& operator+=(const Vec& o) { x += o.x; y += o.y; z += o.z; return *this; }
};
inline Vec cross(const Vec& a, const Vec& b) { return Vec(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
inline double clampd(double v, double lo, double hi) { return v < lo ? lo : (v > hi ? hi : v); }
inline double sig(double x) { return 1.0 / (1.0 + std::exp(-clampd(x, -40.0, 40.0))); }
inline double approach(double cur, double target, double rate, double dt) {
    double d = target - cur, m = rate * dt;
    return std::fabs(d) <= m ? target : cur + (d > 0 ? m : -m);
}
inline double lag(double dt, double tau) { return 1.0 - std::exp(-dt / tau); }      // quota recuperata in un passo da un ritardo del primo ordine: esatta a ogni passo

// ------------------------------------------------------------------ geometria
namespace geo {
const double S = 27.03;              // superficie alare, m2 (291 sq ft) [F1]
const double B = 12.19;              // apertura, m (40 ft) [F1]
const double C = 2.216;              // corda costante, m (87.25 in) [F1]
const double AR = 5.51;              // [F1]
const double WING_X = 0.056;         // 25% corda rispetto all'origine del modello (modello 3D)
const double WING_Z = -0.55;         // piano alare 0.55 m sopra l'origine (modello 3D)
const double ST = 6.548;             // piano orizzontale, m2 (70.48 sq ft) [F1]
const double TAIL_DX = -6.20;        // 25% coda rispetto al 25% ala: 241.13 in lungo la linea di riferimento [F1],
const double TAIL_DZ = -1.93;        //   ruotato di 3 gradi negli assi del modello (ala a calettamento +3) [F1]
const double TAIL_INC = -2.0 * D2R;  // calettamento coda (+1) meno calettamento ala (+3) [F1]
const double SV = 3.014;             // ogni deriva, m2 (32.44 sq ft) [F1]
const double FIN_DX = -5.425;        // 25% deriva rispetto al 25% ala [F1], negli assi del modello
const double FIN_DZ = -0.919;
const double FIN_Y = 2.223;          // derive a 87.5 in dalla mezzeria [F1]
const double FIN_WAKE = 0.87;         // quota della deriva nella scia dell'elica dello stesso lato con l'aria in asse: "propeller wash covers nearly the entire span of both vertical stabilizers" all'inizio
                                     // della corsa [ND 4-2; il numero e' STIMA]. La sola geometria (raggio 1.20, deriva da 0.36 a 2.50 m sopra l'asse) ne darebbe meta': vale la fonte
const double FIN_RISE = 3.07;        // quota d'altezza della deriva per ogni m/m di salita della scia verso l'alto dell'aereo: 6.57 m dal disco su 2.14 di deriva [modello 3D]; l'ala abbassa la scia solo negli
                                     // ultimi 5.4 m (0.82). Agli estremi sfuma, come il bordo di un getto [forma STIMA]
const double PROP_D = 2.59;          // diametro elica, m (8 ft 6 in) [F6]
const double PROP_X = 1.20;          // disco elica rispetto all'origine: come il modello 3D (s 3.80, h 1.89). Sui disegni: circa 1.15 (NATOPS OV-10D fig. 1-6)
const double PROP_Z = 0.01;          //   e 1.06 (NR70H-570, stazione 147.28 ruotata di 3 gradi)
const double PROP_Y = 2.223;
const double PROP_RPM = 2000.0;      // [F6]
const double ELEV_UP = 35 * D2R, ELEV_DN = 25 * D2R;   // [F1]
const double AIL_MAX = 25 * D2R;     // [F1]
const double RUD_MAX = 25 * D2R;     // [F1]
const double FLAP_MAX = 40.0;        // gradi [F1]; decollo 20 [F6]
// strisce alari: 6 per semiala, larghe B/12
const int NS = 6;
const double DY = B / 12.0;
// frazione di ogni striscia occupata da: flap (0.50..1.82 e 2.58..3.90 m), alettone (3.90..5.95 m, 79.25 in [F1]),
// diruttori (2.648..3.912 m [F1]), scia dell'elica (disco contratto attorno a y = 2.22 m)
const double F_FLAP[NS] = {0.51, 0.79, 0.46, 0.84, 0.0, 0.0};
const double F_AIL[NS]  = {0.0, 0.0, 0.0, 0.16, 1.0, 0.86};
const double F_SPL[NS]  = {0.0, 0.0, 0.40, 0.85, 0.0, 0.0};
const double F_BLOW[NS] = {0.0, 1.0, 1.0, 0.33, 0.0, 0.0};
// distribuzione del carico lungo l'apertura per ala rettangolare (approssimazione di Schrenk): la radice lavora
// di piu' e stalla per prima, le estremita' con gli alettoni restano attaccate piu' a lungo
const double K_LOAD[NS] = {1.134, 1.116, 1.079, 1.017, 0.921, 0.754};
// confine fra ala interna ed esterna, 2.56 m [reference/dcs/08_danni.md cap. 1]: cade nella striscia 2, che per la frazione OUT_F e' interna
const double OUT_Y = 2.56;
const int OUT_I = 2;
const double OUT_F = (OUT_Y - OUT_I * DY) / DY;
}
// Ala danneggiata, leggi lineari con l'integrita' della cella, tutte STIMA. I fori tolgono portanza (il flusso passa dal ventre al dorso) e soprattutto
// aggiungono resistenza; il pezzo a zero ma ancora attaccato porta la meta'. Stessa legge per piano di coda e derive, che a zero restano al loro posto coi fori
// [08_danni.md cap. 1: si staccano solo equilibratore e timoni]. Staccata l'ala esterna, il bordo libero scarica le strisce accanto
namespace dmg {
const double WING_LIFT = 0.50, WING_DRAG = 0.060;    // quota di portanza persa e CD di sezione aggiunto a cella 0 [STIMA]
const double EDGE[2] = {0.80, 0.95};                 // portanza della striscia 2 e della 1 col bordo libero a 2.56 m [STIMA]
}

// ------------------------------------------------------------------ aerodinamica
namespace aero {
const double A_W = 4.40;             // pendenza di portanza dell'ala, 1/rad: 2*pi*AR/(2+sqrt(4+AR^2)) [STIMA]
const double ALPHA0 = -2.4 * D2R;    // portanza nulla del 64(2)A-315 [STIMA da dati di profilo]
const double CLMAX = 1.502;          // parametro di stallo della sezione pulita [TAR: NATOPS fig. 4-1, 84 KIAS a 10000 lb]
const double CLMIN = -1.00;          // sezione pulita [STIMA]
const double CLMIN_FLAP = 0.445;     // coi flap il minimo si alza di questa quota di FLAP_DCL: a pari carico sul bordo d'attacco lo stallo negativo si sposta di 0.555 volte
                                     // la portanza nulla [profilo sottile, cerniera al 71.5% della corda: (pi-t)/(pi-t+sen t), t = 115.5 gradi; STIMA]
const double CD0_W = 0.0080;         // resistenza di profilo dell'ala [STIMA]
const double OSWALD = 0.840;         // [TAR: autonomia chilometrica a bassa velocita', NATOPS fig. 11-29..31]
const double CM0 = -0.065;           // momento del profilo [STIMA]
// flap a doppia fessura, corda 28.5% [F1]: incrementi di sezione a 20 e 40 gradi [STIMA + TAR]
const double FLAP_DCL[3]    = {0.0, 0.80, 1.45};   // spostamento della curva di portanza
const double FLAP_DCLMAX[3] = {0.0, 0.98, 1.70};   // aumento del massimo [TAR: NATOPS fig. 4-1, 72 e 68 KIAS a 10000 lb]
// Col peso lo stallo a flap estesi cresce piu' in fretta di radice(peso): l'aumento del massimo cala con la velocita' equivalente RIPORTATA A 1 g
// (V/radice(n)), cosi' lo stallo in virata resta proporzionale a radice(n) come nella tabella [forma STIMA; TAR: fig. 4-1, 10000..14000 lb]
const double FLAP_VREF[3] = {75.0, 75.0, 71.4};    // kt, per flap 0, 20, 40
const double FLAP_VK = 0.026, FLAP_GMAX = 0.41;    // calo per nodo, calo massimo
// Carrello esteso: lo stallo a motori al minimo sale di 7-10 kt a flap 0, 3-4 kt a flap 20, nulla a flap 40; con potenza nessuna differenza
// [TAR: ND fig. 4-1 e 11-49]. Tolto alle tre strisce interne di ogni ala, svanisce con la velocita' indotta dell'elica (GEAR_VI, m/s) [STIMA]
const double GEAR_DCLMAX[3] = {0.34, 0.17, 0.0};
const double GEAR_VI = 8.0;
const double FLAP_DCD[3]    = {0.0, 0.030, 0.110};
const double FLAP_DCM[3]    = {0.0, -0.19, -0.32};   // [STIMA]. Piu' negativi (-0.22, -0.38) il trim cambierebbe meno, verso il YOV-10A (7 gradi di equilibratore con flap 30/15,
                                     // CR-2135 fig. 10a e 10b; la nostra stima ne da' 14 sulla sua ala), ma la rotazione e lo stallo a 2 g con flap 40 escono dai dati NATOPS
const double TAU_AIL = 0.36;         // efficacia alettone, corda 15% [F1 geometria, STIMA efficacia]
// Oltre lo stallo: Viterna-Corrigan (NASA CP-2230, 1982) per ala d'allungamento finito. CD a 90 gradi = 1.11 + 0.018 AR; la portanza parte dal valore di stallo
// e cala con cos2/sen. POST_KEEP = quota che resta subito dopo lo stacco: 1 = formula piena, 0 = lastra piana [STIMA, provata sullo stallo NATOPS 3-25 e 4-3]
const double POST_CD90 = 1.21;
const double POST_KEEP = 0.45;
const double USE_STALL = 0.875;      // media di portanza/massimo sulle strisce allo stallo equilibrato (le estremita' sono scariche): porta cl_ratio a 1 [banco]
const double SPL_DCL = 0.45;         // perdita di portanza a diruttore tutto fuori [STIMA]
const double SPL_DCD = 0.045;
const double CD_PER_DI = 1.3e-4;     // resistenza per unita' di indice di resistenza dei carichi esterni, riferita all'ala
                                     // [TAR: NATOPS OV-10D pag. 11-23 (con un motore -85 ft/min ogni 50 punti) e fig. 11-27
                                     //  (tangenza -1000 ft ogni 50 punti). Riscontro: Mk-82 = 5 punti = 0.018 m2]
// Velocita' equivalente oltre la quale lo sforzo di barra limita alettoni e diruttori: la velocita' di rollio smette di crescere [TAR in volo libero, banco comandi]. Ala e comandi sono gli stessi
// ma i due manuali no: la D segue i 128 gradi/s stampati in ND 4-3, l'A gli "oltre 160" e "vicino a 200 a 300 KIAS" di NA 4-3
#ifdef OV10_VARIANT_A
const double V_ROLL = 250.0 * 0.514444;
#else
const double V_ROLL = 168.0 * 0.514444;
#endif
const double A_T = 3.86;             // pendenza del piano di coda (allungamento 3.02 [F1], effetto delle derive) [STIMA]
const double TAU_ELEV = 0.35;        // equilibratore, corda 28%, tolte le alette asservite [F1]: 0.36..0.41 calcolato; 0.33 +-0.02 dalle prove di volo [NASA CR-2135 fig. 10a, 19, 23]
const double K_EPS = 0.76;           // deflessione di scia in coda senza spinta, frazione di 2 CL/(pi AR) [NASA CR-2135 fig. 14a, stima del costruttore; in galleria fino a 1.2]
const double K_EPS_T = 0.60;         // aumento con la spinta, per unita' di T/(T + q*disco) [CR-2135 fig. 14a, stima del costruttore]
const double EPS0 = -0.023;          // deflessione a portanza nulla, rad [CR-2135 fig. 14a, stima del costruttore; con questa l'equilibratore del YOV-10 di serie torna vicino a zero a 150 kt, fig. 10a]
const double EPS_LIN = 0.20, EPS_SAT = 0.12;     // oltre 0.20 rad la deflessione satura verso 0.32 (18 gradi): in volo misurati al piu' 11..12 [CR-2135 fig. 14a; forma STIMA]
const double ETA_T = 0.95;
const double A_V = 2.30;             // pendenza delle derive (allungamento 1.37 [F1], piano in testa) [STIMA; con TAU_RUD da' la velocita' minima di controllo di ND fig. 11-50]
const double TAU_RUD = 0.55;         // timone: 11.16 su 32.44 sq ft [F1 geometria, STIMA efficacia]
const double CD_GEAR = 0.027;        // carrello esteso [TAR: planata OV-10A, 9 miglia pulito e 6 col carrello ogni 5000 ft; dati stimati dal costruttore]
const double CY_BODY = 0.52;         // forza laterale di fusoliera e travi, per rad [CR-2135 fig. 35, banco yov10]
const double CM_BODY = 0.80;         // momento destabilizzante in beccheggio di fusoliera, gondole e travi, per rad [CR-2135 fig. 10a e 23, banco yov10]
const double CM_MUNK = 0.39;         // la parte del solo corpo snello, 2*volume*(k2-k1)/(S*c): fusoliera 7.2 m3, travi 2.7 l'una (sezioni del modello 3D). Il resto di CM_BODY
                                     // nasce dalla corrente deviata dall'ala e cala con le strisce stallate [scomposizione alla Multhopp, forma STIMA]
const double CN_BODY = -0.060;       // momento destabilizzante in imbardata, per rad [STIMA: derapata/timone 0.8 fra 0.5 dell'OV-10A da 30 ft e 1.2 del YOV-10 STOL, CR-2135 fig. 35]
const double CL_BETA = -0.128;       // effetto diedro dell'ala alta, per rad [CR-2135 fig. 35, banco yov10]
const double PROP_CN = 0.30;         // forza normale dell'elica, per rad, riferita al disco [formula di de Young, tre pale a 2000 giri; corda della pala STIMA: 0.26..0.36]
// Corpo di traverso: oltre CROSS_A di angolo dal muso fusoliera e travi frenano fetta per fetta la velocita' traversa del loro punto, rotazione compresa. Senza, la vite viene piatta e lenta
// (alfa 58 e 136 gradi/s). Banco estremi: alfa 42, meno assetto dei 60 gradi di ND 4-6. Coefficiente, misure (dal modello 3D) e soglia STIMA: da 0.7 a 1.2 alfa cambia di 4 gradi
const double CROSS_CD = 0.9, CROSS_A = 25.0 * D2R, CROSS_W = 20.0 * D2R;      // da CROSS_A a CROSS_A + CROSS_W entra il traverso ed esce CY_BODY
const double CROSS[3][5] = {{0, 4.2, -2.8, 1.05, 1.40}, {-geo::PROP_Y, 0.9, -6.4, 0.55, 0.65}, {geo::PROP_Y, 0.9, -6.4, 0.55, 0.65}};      // y, x davanti, x dietro, larghezza, altezza, m
// Resistenza d'onda dell'ala: Korn con 0.87 per la serie 6 a spessore 15%, poi 20 (M - Mcr)^4; Mcr sta 0.108 sotto il Mach di divergenza [Mason, Virginia Tech, eq. 3-51, 3-53, 3-55]. Solo l'ala: gondole
// e fusoliera non contate, STIMA per difetto. Quasi nulla sotto Mach 0.7; portanza e scuotimento transonico restano fuori
const double M_KORN = 0.87 - 0.15 - 0.108, WAVE_MAX = 0.1;
}

// Smorzatore d'imbardata: normalmente ON in volo, escluso a terra, il pilota lo vince coi pedali [ND 1-29]. Guadagno, filtro e autorita' non sono nei
// manuali: STIMA, scelti perche' a 190 KIAS il rollio olandese si spenga entro 1.5 cicli [NA 3-25]
namespace damper {
const double KR = 0.22;              // rad di timone per rad/s, fino a V_REF poi in proporzione a 1/q
const double V_REF = 150.0;          // kt equivalenti
const double WASHOUT = 2.0;          // s: non contrasta le virate stabilizzate
const double LIMIT = 5.0 * D2R;
}
// Pedaliera senza alette ne' servocomando [ND 4-2]: oltre V_RUD la gamba non porta piu' i timoni a fondo corsa e la deflessione cala come 1/q. Con 180 lb a fondo corsa alla velocita' minima
// di controllo, 98.6 kt [massimo di MIL-F-8785C con un motore fermo], i 236 lb di 14 CFR 23.397 ci arrivano a 113 kt e i 300 lb di 14 CFR 25.397 a 127
const double V_RUD = 120.0;          // kt equivalenti [STIMA, campo 113-127]
const double LAT_TAU = 0.15;         // s: alettoni e diruttori dietro la barra: li muovono le alette a molla ("tab-flown", "may appear sluggish" [ND 4-2]) [STIMA, da provare in DCS; riscontro: 55 gradi in 1 s a 200 kt col carico massimo, NA 4-3]
const double RUD_TAU = 0.10;         // s: timoni dietro i pedali [STIMA, come l'equilibratore]
const double SPL_DEAD = 0.10;        // i diruttori a riposo stanno sotto la pelle: 10 gradi su 96 di corsa [ND 1-29]

// ------------------------------------------------------------------ varianti
// Versione principale: OV-10D (T76-G-420/421, 1040 shp). Con /DOV10_VARIANT_A si compila l'OV-10A (T76-G-10/12, 715 shp).
// Ala, coda, carrello e superfici di comando sono gli stessi: cambiano motore, consumo e resistenza del corpo.
// Taratura congiunta del 27/12/2026 (minimi quadrati, D e A insieme): rendimento dell'elica, OSWALD, CD_FEATHER e i sette valori qui sotto di ogni
// variante, su velocita' massima, salita, tangenza, consumi, autonomia, un motore, planata, discesa al minimo e corse di decollo.
// Prima: ETA 0.70 + 0.17*min(J/0.5,1), OSWALD 0.92, CD_FEATHER 0.04;  D: 0.093 1.08 1.146 143 0.95 0.448 0.0205;  A: 0.097 1.05 1.12 133 0.95 0.477 0.0125
// (nell'ordine IDLE, FLAT, LAPSE, FF_IDLE, FF_LAPSE, SFC, CD0_BODY).
//   [ND]  NATOPS NAVAIR 01-OV10D-1 (1 feb. 1982), prove di volo del 15 nov. 1977 -> reference/natops_ov10d_*.md
//   [NA]  NATOPS NAVAIR 01-60GCB-1 (ott. 1980) -> reference/natops_*.md
namespace eng {
#ifdef OV10_VARIANT_A
const char* const VARIANT = "OV-10A";
const double P_MAX = 715.0 * SHP;    // potenza all'albero, W [NA 1-11]
const double IDLE = 0.120;           // potenza al minimo di volo, frazione [TAR: discesa al minimo, NA fig. 11-48]
const double FLAT = 1.055;            // potenza termodinamica al livello del mare / potenza limitata [TAR: salita NA 11-15]
const double LAPSE = 1.088;           // potenza ~ FLAT*(rho/rho0)^LAPSE, limitata a 1 [TAR: tempi di salita e tangenza NA 11-15, 11-24]
const double FF_IDLE = 115.0;        // lb/h per motore a potenza nulla al livello del mare [TAR: NA fig. 11-29, prove di volo]
const double FF_LAPSE = 1.19;        // il consumo a potenza nulla cala come (rho/rho0)^FF_LAPSE [TAR: consumi a potenza militare in quota]
const double SFC = 0.507;            // lb/h per shp, parte proporzionale [TAR: 948 lb/h a potenza militare e curve di autonomia, NA fig. 11-29]
const double CD0_BODY = 0.0125;      // fusoliera, gondole, travi, alette, coda [TAR: velocita' massima 249 kt e autonomia, NA fig. 11-29]
const double BLOW = 1.08;             // frazione della velocita' indotta che investe l'ala [TAR: stallo a potenza militare, NA fig. 4-1]
#else
const char* const VARIANT = "OV-10D";
const double P_MAX = 1040.0 * SHP;   // potenza all'albero, W [ND 1-11]
const double IDLE = 0.0955;           // [TAR: discesa al minimo a 124 KCAS, ND fig. 11-54]
const double FLAT = 1.09;            // [TAR: salita ND fig. 11-17 e consumo a 5000 ft ND fig. 11-32]
const double LAPSE = 1.115;          // [TAR: tempi di salita e tangenza ND fig. 11-17, 11-27]
const double FF_IDLE = 140.5;        // lb/h per motore a potenza nulla [TAR: 1218 lb/h a potenza militare e autonomia, ND fig. 11-32]
const double FF_LAPSE = 1.16;        // [TAR: consumi a potenza militare in quota, ND fig. 11-32..34]
const double SFC = 0.451;            // lb/h per shp [TAR: ND fig. 11-32]
const double CD0_BODY = 0.0200;      // configurazione base = indice di resistenza 50: muso con torretta, scarichi schermati, alette, pilone
                                     // [TAR: velocita' massima 259 kt, ND fig. 11-32]
const double BLOW = 1.00;            // [TAR: stallo a potenza militare, ND fig. 4-1]
#endif
const double TAU = 1.33;             // costante di tempo, s: 95% della coppia in circa 4 s [NA 3-23]
const double REV = 0.44;             // spinta inversa massima, frazione della spinta statica: 5.5 kN per elica nella D [STIMA; riscontro: corse d'atterraggio ND fig. 11-57]
// Rendimento di profilo dell'elica: ETA0 da ferma, cresce con J = V/nD fino a ETA1 a J = ETA_J [TAR: corse di decollo ND fig. 11-6 e 11-7]
const double ETA0 = 0.50, ETA1 = 0.88, ETA_J = 0.66;
// Regimi a terra, con peso sulla gamba principale sinistra [ND 1-16, fig. 1-9: gradi di leva GROUND START 17, GROUND IDLE 30, FLIGHT IDLE 35-36]
const double GI_AXIS = 0.08;         // corsa della manetta fra GROUND IDLE e FLIGHT IDLE [STIMA]
const double GI_THRUST = 0.15;       // spinta a GROUND IDLE rispetto al minimo di volo [STIMA: i manuali non la danno; sotto l'attrito di rotolamento]
const double PITCH_TAU = 0.8;        // ritardo del passo fra i regimi, s [STIMA]
// Toccata terra il fermo si ritira, ma a portare la leva dietro FLIGHT IDLE e' il pilota: "if the power lever is not retarded below the gate, positive thrust will be maintained and the landing roll will be
// increased" [ND 1-19]. Qui la leva ha una corsa sola: dietro il minimo di volo ci va chiedendo l'inversione, o da sola sotto questa velocita' rispetto alla superficie, m/s [STIMA: circa 30 kt, rullaggio]
const double GI_SPEED = 15.0;
// Bandiera: "fully feathered in 2 seconds or less" [NA 3-26, ND 1-15]. Senza potenza e leva avanti l'NTS porta il passo verso la bandiera [ND 1-15, 4-7]
const double FEATHER_TIME = 2.0;     // s: corsa delle pale, non dell'arresto
// Elica che si ferma in bandiera: le pale spazzano l'aria di piatto. Coppia 0.275 w^2 N*m (pala di fig. 1-6, CN 1.2) su 28 kg*m2 (INERTIA in ov10_reverse.h), da 209 rad/s: 2.06 n^2 al secondo.
// In volo si somma il vento lungo l'asse, e sotto lo stallo (pochi giri) la coppia e' lineare. [STIMA: a terra 10% dopo circa 5 s e ferma in una decina, in volo ferma in 3-4]
const double FEA_FLAT = 2.06, FEA_AIR = 5.7e-5, FEA_LIN = 0.045;
const double NTS_FEATHER = 0.70;     // passo raggiunto con il solo NTS, 0 mulinello .. 1 bandiera [STIMA]
const double NTS_RPM_TAU = 20.0;     // s: sotto il 40% entro 30 s [ND 3-28]
const double CD_WINDMILL = 0.10;     // resistenza dell'elica a mulinello, riferita al disco [STIMA]
const double CD_FEATHER = 0.0460;    // in bandiera [TAR: salita e tangenza con un motore, insieme a SWIRL e PFAC; 0.0435 prima di loro]
const double OIL_RPM = 0.10;         // sotto questi giri la pressione dell'olio non tiene piu' il passo [STIMA]
const double SPRING_FEATHER = 0.95;  // dove arrivano le sole molle, "near-feathered" [ND 1-15; il numero e' STIMA]
const double STOP_TAU_REV = 6.0, STOP_RUB = 0.010;       // arresto da FUEL SHUT-OFF: s con le pale in inversione, attriti in giri al secondo [STIMA: circa 15 s, 30 senza inversione]
const double TAU_CUT = 0.3;          // caduta della potenza a motore spento, s [STIMA]
// Avviamento [ND 1-14, 1-15, 1-19, 3-8]: motorino, accensione al 10%, fiamma a 10-12%, motorino e accensione staccati al 50%. Il manuale non da' il tempo
// totale: i ritmi (giri al secondo) sono STIMA, circa 23 s fino al minimo di NORMAL FLIGHT; la fiamma arriva a 3.3 s (limite 15 s [ND 1-59])
const double SPIN_DRY = 0.0333, SPIN_DRY_MAX = 0.20;    // solo motorino
const double SPIN_LIT = 0.026;       // motorino e fiamma
const double SPIN_AIR = 0.028;       // riavviamento in volo, dal mulinello
const double SPIN_FREE = 0.050;      // da solo oltre il 50%
const double SPIN_HANG = 0.20, EGT_HANG = 450.0;        // solo carburante d'avviamento: circa 20% e 400-500 C [ND 1-11]
const double SPIN_COARSE = 0.45, EGT_COARSE = 840.0;     // con l'elica in bandiera: "to avoid hot or hanging starts" [ND 1-19], limite 815 [ND 1-61]. STIMA tutti e due: il 45% e' il punto dove un avviamento si appende per altre cause, "approximately 40 to 50 percent" [NA 3-8]
const double RPM_LIGHT = 0.11, RPM_CUT = 0.50;
// Olio finito: la pressione non tiene piu' il passo e le molle portano l'elica "to a near-feathered position" [ND 1-17], con "uncontrolled rise in temperature" [ND 5-11]
const double DRY_FEATHER = 0.95;     // passo raggiunto [STIMA]
const double DRY_RPM = 0.45;         // calo dei giri con le pale quasi in bandiera e il carburante aperto [STIMA]
const double DRY_TIT = 200.0, DRY_TAU = 10.0;        // C in piu' di quelli della manetta (stesso carburante, meno aria coi giri bassi) e ritardo, s [STIMA]
const double PULSE_RPM = 0.3;        // quota del pendolamento di coppia che passa ai giri [STIMA]
const double SOV_TIME = 40.0;        // s fra EMERGENCY SHUTOFF e arresto [STIMA; ND 1-22: al massimo un minuto]
// Temperature, C. Sotto il 50% lo strumento legge lo scarico (EGT), sopra l'ingresso turbina (TIT) [ND 1-15; esempio 650 -> 850]
const double EGT_PEAK = 700.0;       // picco d'avviamento [STIMA; il limite e' 815 per 1 s, ND 1-61]
const double TIT_CUT = 850.0;        // al passaggio da EGT a TIT
const double TIT_IDLE = 650.0;       // al minimo di volo [STIMA]
const double FRAC_NORM = 0.80;       // potenza massima continua / militare: 1033 contro 1218 lb/h [ND 11-49] nella legge del consumo
#ifdef OV10_VARIANT_A
const double TIT_MIL = 1004.0, TIT_NORM = 961.0;        // [NA 1-59, fig. 1-29/1-30]
#else
const double TIT_MIL = 1108.0, TIT_NORM = 1034.0;       // [ND fig. 1-28]
#endif
const double EGT_UP = 1.5, EGT_DOWN = 4.0, EGT_OFF = 40.0;      // ritardi, s: salita, discesa, raffreddamento a motore spento [STIMA]
inline double tit_target(double frac) {
    return frac >= FRAC_NORM ? TIT_NORM + (TIT_MIL - TIT_NORM) * (frac - FRAC_NORM) / (1 - FRAC_NORM)
                             : TIT_IDLE + (TIT_NORM - TIT_IDLE) * std::max(frac - IDLE, 0.0) / (FRAC_NORM - IDLE);
}
// Pressione dell'olio, psi: minimi del manuale contro i giri [ND 1-62] piu' 10 psi [STIMA: regolata a 105 +-15]
inline double oil_psi(double rpm) {
    static const double R[] = {0, 65, 70, 75, 80, 85, 88, 91}, P[] = {0, 48, 56, 64, 72, 80, 85, 90};
    const double x = rpm * 100;
    double p = P[7];
    for (int i = 1; i < 8; i++) if (x < R[i]) { p = P[i - 1] + (P[i] - P[i - 1]) * std::max(x - R[i - 1], 0.0) / (R[i] - R[i - 1]); break; }
    return p + 10.0 * std::min(x / 65.0, 1.0);
}
// Giri in frazione dei giri militari, secondo la leva di condizione [ND fig. 1-9, 1-16..1-20; NA 1-19, 1-20, 3-23]
const double RPM_IDLE_TOL = 0.96;    // T.O./LAND a bassa potenza e bassa velocita' (regolatore di sottogiri): 94-96%
const double RPM_FLAT_TOL = 0.995;   // T.O./LAND nel resto della corsa: 99-100%
const double RPM_STOP = 1.01;        // leva a fondo corsa
const double RPM_GI_NF = 0.65;       // NORMAL FLIGHT a GROUND IDLE: regolatore di sottogiri, 65% dopo l'avviamento [ND 1-16, 3-9]; dopo l'inversione fra 65 e 71%
// Regolatore di sottogiri dietro GROUND START (17 gradi di leva), contro la corsa verso FULL REVERSE (0 gradi) [ND fig. 1-9, curve 3 e 5]: in NORMAL FLIGHT parte dal 65% e sale solo a leva
// quasi in fondo, in T.O./LAND non scende sotto il 96%. A fondo 100.0-100.5% [ND 1-62]
inline double usg_reverse(bool to_land, double t) {
    static const double X[] = {0, 0.206, 0.265, 0.324, 0.47, 0.588, 0.765, 1.0}, R[] = {0.65, 0.65, 0.70, 0.80, 0.90, 0.96, 1.00, 1.003};
    double g = R[7];
    for (int i = 1; i < 8; i++) if (t < X[i]) { g = R[i - 1] + (R[i] - R[i - 1]) * (t - X[i - 1]) / (X[i] - X[i - 1]); break; }
    return to_land ? std::max(g, 0.96) : g;
}
// Freno delle eliche al minimo di volo in T.O./LAND: turboelica monoalbero, a combustibile minimo i giri alti di elica e compressore si pagano in spinta.
// Potenza assorbita in piu' = P_SPIN * (giri^3 - RPM_NF_MIN^3) * densita' relativa, solo a leva quasi chiusa (SPIN_LEVER) e fra 95 e 120 kt [STIMA attorno ai 95-105 della prova beta, NA 3-25]: piu' piano il regolatore
// di sottogiri aggiunge combustibile e la spinta torna [NA 1-20]. TAR: minimo col 90% di giri, 1200-1400 ft/min a 130 KIAS [NA 3-17]; T.O./LAND, circa 4000 ft/min a 220-230 [NA 6-2]
const double P_SPIN = 270e3, RPM_NF_MIN = 0.79, SPIN_LEVER = 0.25;
inline double spin_drag(double rpm, double t, double veq_kt, double sigma) {      // W
    return P_SPIN * std::max(rpm * rpm * rpm - RPM_NF_MIN * RPM_NF_MIN * RPM_NF_MIN, 0.0) * sigma * clampd(1 - t / SPIN_LEVER, 0, 1) * clampd((veq_kt - 95.0) / 25.0, 0, 1);
}
const double SPIN_TAU = 0.8;         // s: il freno viene e va col carico dell'elica, niente gradino al contatto o girando la leva di condizione [STIMA]
// I giri li tiene il regolatore dell'elica: in NORMAL FLIGHT, aprendo, "will correct rpm first, then absorb the increased power [...] momentary decrease in thrust until rpm reaches the new value; this condition is
// reversed when retarding the power levers" [ND 1-19]. L'energia per salire di giri (rev::INERTIA) la paga l'elica, che scarica le pale; scendendo la restituisce
const double SPINUP_MAX = 0.80;      // quota della potenza del motore che puo' andare nei giri [STIMA]
const double SPINUP_TAU = 0.12;      // s: tempo delle pale a scaricarsi [STIMA]
const double SPIN_METER = 12.0 / 28.0;                   // la coppia si misura fra turbina ed elica: lo strumento sente solo la parte del gruppo turbina (rev::INERTIA: 12 di 28), non quella di pale e mozzo [STIMA]
const double AIR_START_P = 46563.0;  // Pa, 20000 ft: "air starts may be obtained below 20,000 feet" [ND 5-10]; confine netto, semplificazione
// Con un'elica sola [gruppo STIMA, la ripartizione fra le tre cause non e' misurata]. Riscontro debole: le minime di controllo di ND fig. 11-50 e 11-51 sono in pratica lo stallo senza potenza [ND 4-8], qui il pedale
// finisce prima solo a 10000 lb con flap 20 (78 kt contro 71.5, col carrello 77 contro 77). SWIRL oltre 0.35 abbassa la prima ma porta la seconda sotto il manuale.
// La scia gira col verso dell'elica e investe di fianco la deriva, sopra l'asse; con l'aereo in incidenza la pala che scende, verso la fusoliera, tira di piu' e il centro di spinta si sposta in dentro
const double SWIRL = 0.35;           // quota della rotazione della scia, dalla coppia, che arriva alla deriva dopo l'ala [STIMA]
const double PFAC = 0.0102;          // m per ogni m/s di velocita' traversa al disco [conto a elementi di pala, tre quarti del raggio: 0.0100 a 72 kt, 0.0104 a 100; l'incidenza della pala, 0.12 rad, e' STIMA]
const double PROP_I = 16.0;          // kg*m2, tre pale e mozzo: momento giroscopico di ogni elica [STIMA]; con due motori uguali si annulla
const double RPM_TAU = 1.0;          // s [STIMA; il manuale chiede 94-96% entro 3 s togliendo potenza, NA 3-24]
// t: corsa fra FLIGHT IDLE (36 gradi di leva) e militare (60); gi: corsa fra GROUND IDLE e FLIGHT IDLE, 1 in volo
inline double rpm_schedule(bool to_land, bool rev, double t, double gi, double veq_kt) {
    if (rev) return usg_reverse(to_land, t);
    if (to_land) {
        const double k = clampd(std::max(t / 0.25, (veq_kt - 80.0) / 20.0), 0, 1);     // i giri calano sotto circa 95-105 kt [NA 1-20]; quota di leva STIMA
        return RPM_IDLE_TOL + (RPM_FLAT_TOL - RPM_IDLE_TOL) * k + (RPM_STOP - RPM_FLAT_TOL) * clampd((t - 0.9) / 0.1, 0, 1);
    }
    static const double X[] = {0, 0.17, 0.375, 0.58, 0.79, 1.0}, R[] = {0.79, 0.85, 0.92, 0.97, 1.00, 1.01};       // [ND fig. 1-9]
    double g = R[5];
    for (int i = 1; i < 6; i++) if (t < X[i]) { g = R[i - 1] + (R[i] - R[i - 1]) * (t - X[i - 1]) / (X[i] - X[i - 1]); break; }
    return RPM_GI_NF + (g - RPM_GI_NF) * gi;
}
// Potenza massima disponibile ai giri ridotti [ND 1-20]: -300 shp da 100% a 90%, poi -10 shp per ogni punto sotto il 90%.
inline double rpm_power_loss(double rpm) {
    const double pct = rpm * 100.0;
    return (pct >= 90.0 ? 30.0 * std::max(100.0 - pct, 0.0) : 300.0 + 10.0 * (90.0 - pct)) * SHP;
}
// La stessa in transitorio, per l'inversione: sotto il 90% cala fino a zero al 50%, dove il motore senza motorino a stento si regge e il programma d'accelerazione da' poco combustibile
// [STIMA: i 10 shp per punto di pag. 1-20 sono a regime e lascerebbero 490 shp al 65%, con cui l'inversione in NORMAL FLIGHT non si pianterebbe mai, contro "will not support power
// demands during rapid transient acceleration", ND 1-20]
const double RUN_EXP = 1.6;
inline double power_at(double avail, double rpm) {
    const double top = std::max(avail - rpm_power_loss(std::max(rpm, 0.90)) * avail / P_MAX, 0.0);      // in proporzione, come nella marcia diretta
    return rpm >= 0.90 ? top : top * std::pow(clampd((rpm - 0.50) / 0.40, 0, 1), RUN_EXP);
}
}

// Coppia militare contro temperatura e quota di pressione, lb*ft [ND fig. 11-10, letta a +-30; TIT 1108 C]. Oltre 6000 ft il diagramma tace: vale solo il
// rapporto con la temperatura. La potenza propulsiva resta quella tarata su salita e velocita' massima (circa 8% sopra: spinta residua degli scarichi
// e installazione [TAR]); il diagramma da' lo strumento e la variazione col caldo e col freddo.
namespace torque {
const double LIMIT = 3282.0;         // limite di coppia [ND 1-61]
const double CAP = 1250.0 * SHP;     // stessa coppia a 2000 giri
const double H_MAX = 6000.0;
inline double raw(double tc, double h_ft) {
    static const double T[] = {-31, 0, 15, 32, 39, 54}, Q[] = {3282, 2780, 2525, 2200, 2060, 1770};
    int i = 1; while (i < 5 && tc > T[i]) i++;                               // oltre gli estremi prosegue l'ultimo tratto
    return std::max(Q[i - 1] + (Q[i] - Q[i - 1]) * (tc - T[i - 1]) / (T[i] - T[i - 1]) - 0.095 * std::min(h_ft, H_MAX), 300.0);
}
inline double rated(double tc, double h_ft) { return std::min(raw(tc, h_ft), LIMIT); }
}

// Effetto suolo: quota della velocita' indotta (scia e resistenza) che resta con l'ala all'altezza h: 92% a mezza apertura, 71% sulle ruote, 51% a un decimo [curva di Wieselsberger, NACA TM 77, nella formula d'uso comune citata a memoria: STIMA]
inline double ground_effect(double h) { return 1 - std::exp(-2.48 * std::pow(2 * std::max(h, 0.3) / geo::B, 0.768)); }

struct Section { double cl, cd, cm, stall, use; };       // use: portanza attaccata / massimo

// sezione con stallo progressivo e raccordo alla lastra piana oltre lo stallo
inline Section section(double alpha, double a, double alpha0, double clmax, double clmin, double cd0, double kind, double cm0) {
    Section r;
    double lin = a * (alpha - alpha0);
    // la portanza attaccata satura dolcemente a clmax / clmin; lo stacco completo avviene 1.7 gradi oltre [TAR: con POST_KEEP, fig. 4-1]
    const double k = 0.06, w = 1.5 * D2R, d = 1.7 * D2R;
    double att = lin - k * std::log(1 + std::exp(clampd((lin - clmax) / k, -40.0, 40.0))) + k * std::log(1 + std::exp(clampd((clmin - lin) / k, -40.0, 40.0)));
    double s = sig((alpha - (alpha0 + clmax / a) - d) / w) + sig(((alpha0 + clmin / a) - d - alpha) / w);
    s = std::min(s, 1.0);
    double sa = std::sin(alpha), ca = std::cos(alpha);
    double clp = aero::POST_CD90 * sa * ca, cdp = 0.02 + aero::POST_CD90 * sa * sa;
    if (ca > 0) {
        const bool up = alpha > alpha0;
        const double as = up ? alpha0 + clmax / a + d : alpha0 + clmin / a - d;                // incidenza di stacco
        const double ss = std::sin(as), cs = std::cos(as), lim = std::max(std::fabs(ss), 0.1);
        const double kl = ((up ? clmax : clmin) - aero::POST_CD90 * ss * cs) * lim / (cs * cs);
        clp += aero::POST_KEEP * kl * ca * ca / std::max(std::fabs(sa), lim);
    }
    r.cl = (1 - s) * att + s * clp;
    r.cd = cd0 + (1 - s) * kind * att * att + s * cdp;
    const double arm = 0.10 + 0.33 * std::fabs(std::atan2(sa, ca)) / PI;                       // oltre lo stallo il centro di pressione arretra con l'incidenza, da 0.12 a 0.49 corda dietro il quarto [NACA TN 3361 fig. 2b; retta STIMA]
    r.cm = (1 - s) * cm0 - s * arm * (clp * ca + cdp * sa);
    r.stall = s;
    r.use = std::max(att, 0.0) / clmax;
    return r;
}

inline double flap_tab(const double t[3], double deg) {
    deg = clampd(deg, 0.0, 40.0);
    return deg <= 20.0 ? t[0] + (t[1] - t[0]) * deg / 20.0 : t[1] + (t[2] - t[1]) * (deg - 20.0) / 20.0;
}

// Integrita' delle parti, 0..1: la riempie Damage::health() (ov10_damage.h). Indici: 0 sinistra, 1 destra; flap [lato][0 interno, 1 esterno].
// I valori iniziali sono l'aereo intero: ogni legge qui sotto con loro lascia i conti uguali bit per bit
struct Health {
    double wing[2] = {1, 1}, wing_out[2] = {1, 1};   // ala fino a 2.56 m e oltre; l'esterna a 0 non c'e' piu'
    double ail[2] = {1, 1}, flap[2][2] = {{1, 1}, {1, 1}}, fin[2] = {1, 1}, rud[2] = {1, 1}, tail = 1, elev = 1, eng[2] = {1, 1};
    double drag[3] = {0, 0, 0};                      // CD in piu' di gondola e trave sinistra, fusoliera, gondola e trave destra, riferito a geo::S
    double hands = 1;                                // forza del pilota ferito, 0 = comandi abbandonati
    double pulse[2] = {0, 0};                        // pendolamento di coppia e giri, frazione con segno
    bool hyd = true, flap_normal = true;             // impianto idraulico, comando normale dei flap
    bool ail_cable[2] = {true, true};                // cavo di alettone e diruttori
    bool tail_ctl = true;                            // almeno una delle due vie dei comandi di coda [ND FO-4]
    bool feed[2] = {true, true};                     // il carburante arriva al motore
    bool starter[2] = {true, true};                  // motorino non bruciato
    bool oil[2] = {true, true};                      // c'e' pressione per tenere il passo dell'elica
};

// Sforzo di barra in beccheggio. La barra del giocatore vale come FORZA della mano, non come angolo: l'equilibratore cede quanto lo lasciano la pressione dinamica e le
// alette servocomandate, partendo dalla posizione del trim. OV10_STICK_FORCE 0 = angolo proporzionale alla barra, come prima.
// Cedevolezza (gradi per libbra) ricavata dalle due curve del costruttore per l'OV-10A: sforzo per g 20 / 11.2 / 8 / 5.5 / 4.45 / 4.15 / 4.5 / 5.5 lb/g a 120 / 140 / 160 / 180 /
// 200 / 250 / 300 / 350 KEAS e sforzo allo stallo accelerato 25..38 lb da 100 a 200 [MIL-STD-1797A fig. 102 e 103, pag. 323, da Cichy, Rockwell, AFFDL-TR-78-171], divise per i
// gradi per g di questo modello a 9700 lb e 25.5% MAC [peso e baricentro delle figure non sono scritti: STIMA]. Ai due estremi cerniera pura, 1/q [STIMA]
#ifndef OV10_STICK_FORCE
#define OV10_STICK_FORCE 1
#endif
namespace feel {
const double HAND = 42.0;            // lb a fondo corsa: meta' della trazione massima di un braccio, 85 lb, come sforzo d'uso [MIL-STD-1797A tab. XVI e pag. 318]
const double TRIM_LB = 40.0;         // lb per unita' di trim: a fondo corsa (0.5) 20 lb su o giu', misurate sotto 150 KIAS [ND 4-1]; che valgano anche sopra e' STIMA
const double DAMP = 0.10;            // s: smorzatore viscoso dell'equilibratore [ND 1-28, 4-1; il valore e' STIMA]
inline double deg_per_lb(double keas) {
    static const double K[9][2] = {{100, .55}, {120, .53}, {140, .57}, {160, .58}, {180, .62}, {200, .60}, {250, .44}, {300, .29}, {350, .19}};
    if (keas <= K[0][0]) { const double r = K[0][0] / std::max(keas, 20.0); return K[0][1] * r * r; }
    for (int i = 1; i < 9; i++) if (keas <= K[i][0]) return K[i - 1][1] + (K[i][1] - K[i - 1][1]) * (keas - K[i - 1][0]) / (K[i][0] - K[i - 1][0]);
    const double r = K[8][0] / keas; return K[8][1] * r * r;
}
}  // namespace feel

struct Controls {
    double pitch = 0, roll = 0, yaw = 0;            // -1..1: + a cabrare, + a destra, + pedale destro
    double trim_pitch = 0, trim_roll = 0, trim_yaw = 0;
    double stores_di_y = 0;       // somma di indice x distanza laterale, m, + a destra (stessa fonte)
    double stores_di = 0;                           // indice di resistenza dei carichi esterni, oltre i 50 dell'aereo pulito
    double throttle[2] = {0, 0};                     // corsa della leva 0..1; in volo minimo di volo..militare, a terra GROUND IDLE..militare
    bool reverse = false;                            // leve dietro il fermo: throttle 0..1 = GROUND START..FULL REVERSE. Solo con ground
    bool rev_side[2] = {false, false};               // lo stesso per una leva sola: inversione differenziale [ND 3-14, 5-7]
    bool ground = false;                             // peso sulla gamba principale sinistra
    bool condition[2] = {true, true};                // leva di condizione: false = arresto / bandiera
    bool shut[2] = {false, false};                   // con condition false: leva su FUEL SHUT-OFF, il combustibile e' chiuso ma nessuno mette l'elica in bandiera
    bool props[2] = {false, false};                  // qualcuno porta la leva di potenza in inversione al posto del pilota: arresto, bandiera da togliere e sblocco da tasto
    bool to_land[2] = {true, true};                  // leva di condizione su T.O./LAND (true) o su NORMAL FLIGHT (false)
    double flap_target = 0;                          // gradi
    double alt_flap = 0;                             // ALT FLAPS con la maniglia su HOLD: +1 su, -1 giu', 0 fermo [ND 1-31]
    bool trim_in_stick = false;                      // barra a ritorno di forza: il trim e' gia' nella posizione della barra
    bool gear_down = true;
    bool yaw_damper = true;                          // interruttore YAW DAMP e corrente presente
    bool main_bus = true;                            // corrente per motorino e accensione
    bool hyd_power = true;                           // corrente per pompa idraulica e valvole di carrello e flap (barra primaria)
    bool yaw_test = false;                           // YAW DAMP su TEST: lo smorzatore lavora anche a terra
    double bleed_heat = 0;                           // comando TEMP tirato, 0..1, con aria di spillamento [ND 1-37]
    int air_start[2] = {0, 0};                       // AIR START: 1 ON, 0 AUTO, -1 CRANK
    bool fuel_sov[2] = {false, false};               // EMERGENCY SHUTOFF chiusa
};

struct Engine {
    bool running = false;     // acceso, oltre il 50%
    bool starting = false;    // fra il motorino e il 50% (ricavato)
    bool starter = false, ign = false, lit = false, spool = false;       // motorino, accensione, fiamma, accelerazione dopo l'avviamento
    double egt = 15;          // C: scarico sotto il 50% dei giri, ingresso turbina sopra
    double sov_t = 0;         // s da quando la EMERGENCY SHUTOFF e' chiusa
    double torque_ind = 0;    // lb*ft, quella dello strumento
    double frac = 0;          // potenza erogata / potenza disponibile
    double power = 0;         // W
    double thrust = 0;        // N
    double vi = 0;            // velocita' indotta al disco, m/s
    double rpm = 0;           // frazione dei giri nominali
    double fuel_flow = 0;     // kg/s
    double torque = 0;        // N*m all'albero elica
    double phase = 0;         // angolo dell'elica, rad
    double pitch = 1;         // regime dell'elica: 1 volo, GI_THRUST GROUND IDLE, 0 GROUND START, -1 inversione piena
    double feather = 0;       // 0 mulinello .. 1 bandiera
    bool lock = false;        // pale ferme sui blocchi di passo piatto (start locks) [ND 1-19, 1-20]
    bool dyn = false;         // giri dati dall'equilibrio elica-motore: inversione e ripresa dal calo di giri
    double brake = 0;         // freno delle eliche al minimo di volo in T.O./LAND, W (spin_drag, con ritardo)
    double made = 0, spin = 0;        // W: potenza del motore e parte che va nei giri (SPINUP_*)
    double over = 0, use = 0; // eccesso di combustibile e quota della potenza massima a questi giri, solo con dyn
};

struct Env {
    double rho = RHO0;
    double h_wing = 1000.0;   // quota dell'ala sul terreno, m (effetto suolo)
    bool has_fuel = true;
    double n = 1.0;           // fattore di carico (serve al massimo di portanza dei flap)
    double p = 0;             // pressione, Pa; 0 = giorno standard alla densita' rho
    double t = 288.15;        // temperatura, K (vale se p e' data)
    double v_surf = -1;       // velocita' rispetto alla superficie, m/s, che sul ponte di una nave non e' quella rispetto alla Terra; negativa = vale quella all'aria
    Vec gust;                 // raffica distribuita: rotazione equivalente dell'aria attorno all'aereo, rad/s (ov10_gust.h); 0 = vento uguale dappertutto
};

struct Result {
    Vec F, M;                 // forza e momento attorno al baricentro, assi aeronautici
    double alpha = 0, beta = 0, V = 0, CL = 0, CD = 0, stall = 0;
    double cl_ratio = 0;      // portanza dell'ala / massimo, media delle strisce: avviso di stallo e scuotimento
};

class Model {
public:
    Controls c;
    Health h;
    Engine e[2];              // 0 = sinistro, 1 = destro
    double flap = 0;          // gradi
    double gear = 1;          // 0 su, 1 giu'
    double d_elev = 0, d_ail = 0, d_rud = 0;   // rad: + bordo d'uscita in basso / alettone destro in alto / timone a destra
    double spoiler[2] = {0, 0};                // 0..1 sinistro, destro
    bool gate[2] = {false, false};             // una per leva
    bool past_gate = false;                    // leve gia' dietro il fermo: ci restano anche se l'aereo rimbalza. In volo il fermo impedisce solo di entrarci [NA 1-16, ND 1-16]
    bool below[2] = {false, false};            // leva portata dietro FLIGHT IDLE, solo a terra (GI_SPEED)
    double v_roll = 0;                         // m/s: Env::v_surf, o la velocita' all'aria di questo passo
    double yaw_rate = 0, yaw_lp = 0;           // rad/s: velocita' d'imbardata e sua parte lenta (smorzatore)
    bool elev_set = false;
    double stick_r = 0, rud_f = 0;             // comando laterale e timoni dopo il loro ritardo, -1..1
    double keas = 0;                           // velocita' equivalente di questo passo, nodi
    double eps_f = 0;                          // deflessione di scia che investe la coda, rad
    double side_clmax[2] = {0, 0};             // stallo non simmetrico (ov10_stall.h): frazione in piu' del massimo di portanza di ogni semiala
    double wake_cl[2] = {0, 0}, wake_ang[2] = {0, 0};       // scia staccata: Cl sulle strisce stallate; rad in coda, di fianco e in verticale. A zero i conti sono quelli di prima
    Result out;

    void add(const Vec& f, const Vec& pos, const Vec& cg) {
        out.F += f;
        out.M += cross(pos - cg, f);
    }

    // velocita' indotta al disco per una spinta data
    static double induced(double T, double Va, double rho) {
        const double A = PI * geo::PROP_D * geo::PROP_D / 4.0;
        return -Va / 2 + std::sqrt(Va * Va / 4 + std::max(T, 0.0) / (2 * rho * A));
    }
    // spinta di un'elica: disco attuatore con rendimento di profilo
    static double prop_thrust(double P, double Va, double rho, double& vi) {
        Va = std::max(Va, 0.0);
        double J = Va / (geo::PROP_RPM / 60.0 * geo::PROP_D);
        double eta = eng::ETA0 + (eng::ETA1 - eng::ETA0) * std::min(J / eng::ETA_J, 1.0);
        double lo = 0, hi = 40000.0;
        for (int i = 0; i < 40; i++) {
            double T = 0.5 * (lo + hi);
            if (T * (Va + induced(T, Va, rho)) > eta * P) hi = T; else lo = T;
        }
        double T = 0.5 * (lo + hi);
        vi = induced(T, Va, rho);
        return T;
    }
    // aumento del massimo di portanza dovuto ai flap: frazione che resta alla velocita' equivalente riportata a 1 g (raccordi lisci)
    static double flap_fade(double veq_1g_kt, double flap_deg) {
        const double x = aero::FLAP_VK * (veq_1g_kt - flap_tab(aero::FLAP_VREF, flap_deg)), w = 0.03;
        const double lo = w * std::log(1 + std::exp(clampd(x / w, -40.0, 40.0)));
        return 1.0 - aero::FLAP_GMAX + w * std::log(1 + std::exp(clampd((aero::FLAP_GMAX - lo) / w, -40.0, 40.0)));
    }

    // pulsante START: vuole corrente, peso a terra, AIR START su AUTO, un motorino alla volta [ND 1-14]. force: avviamento da tastiera senza abitacolo cliccabile
    bool start(int k, bool force = false) {
        Engine& g = e[k];
        if (g.running || g.rpm >= eng::RPM_CUT || h.eng[k] <= 0 || !h.starter[k]) return false;
        if (!force && (!c.main_bus || !c.ground || c.air_start[k] != 0 || e[1 - k].starter)) return false;
        if (force && c.ground) { g.lock = true; g.feather = g.pitch = 0; }        // senza abitacolo cliccabile la bandiera la toglie lui
        return g.starter = true;
    }
    void abort(int k) { e[k].starter = e[k].ign = false; }                      // il carburante principale lo toglie solo la leva di condizione [ND 3-9]
    void set_running(int k, bool run) {                                        // partenza a caldo o a freddo, gia' a regime
        Engine& g = e[k];
        const double gi = c.ground ? std::min(clampd(c.throttle[k], 0, 1) / eng::GI_AXIS, 1.0) : 1.0;
        const double t = c.ground ? std::max(c.throttle[k] - eng::GI_AXIS, 0.0) / (1 - eng::GI_AXIS) : clampd(c.throttle[k], 0, 1);
        below[k] = c.ground; g.brake = g.spin = 0;
        g.running = g.lit = run; g.starting = g.starter = g.ign = g.spool = false; g.sov_t = 0;
        g.frac = run ? eng::IDLE + (1 - eng::IDLE) * t : 0;
        g.rpm = run ? eng::rpm_schedule(c.to_land[k], false, t, gi, c.ground ? 0 : 200) : 0;
        g.pitch = !run ? 0 : eng::GI_THRUST + (1 - eng::GI_THRUST) * gi;
        g.lock = !run && c.ground; g.dyn = false; g.over = g.use = 0;               // fermo a terra: arresto normale, pale sui blocchi [ND 1-20]
        g.feather = run || g.lock ? 0 : 1;
        g.egt = run ? eng::tit_target(g.frac) : 15;
    }

    void step_engine(int k, const Env& env, double dt) {
        Engine& g = e[k];
        const double veq = out.V * std::sqrt(env.rho / RHO0) / KT;
        const int air = c.air_start[k];
        g.sov_t = c.fuel_sov[k] ? g.sov_t + dt : 0;
        const bool fuel = env.has_fuel && g.sov_t < eng::SOV_TIME && h.eng[k] > 0 && h.feed[k], main_fuel = c.condition[k] && fuel;
        // --- motorino, accensione, fiamma
        if (g.running) g.lit = true;
        if (!c.main_bus || h.eng[k] <= 0 || !h.starter[k]) g.starter = false;
        g.ign = (g.starter && g.rpm >= 0.10 && g.rpm < eng::RPM_CUT) || (air > 0 && c.main_bus);
        if (!g.lit && g.ign && fuel && g.rpm >= eng::RPM_LIGHT && (env.p <= 0 || env.p > eng::AIR_START_P)) g.lit = true;
        if (g.lit && !main_fuel && !(g.ign && fuel)) g.lit = false;
        if (g.lit && !g.running && !g.ign && g.rpm < 0.10) g.lit = false;
        if (!g.lit || !main_fuel) g.running = false;
        if (g.lit && main_fuel && !g.running && g.rpm >= eng::RPM_CUT) { g.running = g.spool = true; g.egt = eng::TIT_CUT; }
        if (g.rpm >= eng::RPM_CUT) g.starter = false;
        g.starting = !g.running && (g.starter || g.lit);

        // --- leva, giri, passo
        const bool rev = ((c.reverse || c.rev_side[k]) && (c.ground || gate[k])) || (c.props[k] && c.ground);
        const double lever = c.props[k] && c.ground ? (g.running ? 0.25 : 1.0) : clampd(c.throttle[k], 0, 1);
        below[k] = c.ground && (below[k] || rev || v_roll < eng::GI_SPEED);
        const bool pull = !c.condition[k] && !c.shut[k], pump = air != 0 && !pull;       // valvola di scarico aperta: bandiera; pompa elettrica di AIR START (ON o CRANK) [ND 1-14]
        const bool full_rev = rev && lever > 0.7 && !g.running;
        double target = 0, pitch_target = 1, set = 1, spin = 0;
        if (!g.running) g.dyn = false;
        else if (rev && !g.lock && !g.spool) g.dyn = true;                         // finche' sale dopo l'avviamento l'inversione aspetta
        if (g.running) {
            // a terra il primo tratto della leva va da GROUND IDLE a FLIGHT IDLE, il resto fino a militare; in volo, e nella corsa finche' la leva non e' passata dietro, parte da FLIGHT IDLE
            const double gi = below[k] && !rev ? std::min(lever / eng::GI_AXIS, 1.0) : 1.0;
            const double t = below[k] && !rev ? std::max(lever - eng::GI_AXIS, 0.0) / (1 - eng::GI_AXIS) : lever;
            if (rev) pitch_target = -lever;
            else if (c.ground) pitch_target = eng::GI_THRUST + (1 - eng::GI_THRUST) * gi;
            target = rev || g.lock ? eng::IDLE : eng::IDLE + (1 - eng::IDLE) * t;
            if (rev && lever > 0.15 && !g.spool) g.lock = false;                                // "retarding the power levers into the reverse range momentarily" [ND 1-19]
            if (g.lock) pitch_target = 0;
            double rt = eng::rpm_schedule(c.to_land[k], rev, t, gi, veq);
            if (!h.oil[k]) rt *= 1 - eng::DRY_RPM * g.feather;
            if (h.pulse[k] != 0) rt *= 1 + eng::PULSE_RPM * h.pulse[k];
            if (g.lock && !rev) rt += (1.04 - rt) * std::min(t / 0.25, 1.0);        // pale bloccate, niente carico: comanda il regolatore di fuorigiri, 103.8-104.3% [ND 1-17]
            if (g.dyn) set = rt;
            else if (g.spool) { g.rpm = approach(g.rpm, rt, eng::SPIN_FREE, dt); g.spool = std::fabs(rt - g.rpm) > 0.01; }
            else {
                const double J = rev::INERTIA * 209.44 * 209.44 * std::max(g.rpm, 0.3);          // W per frazione di giri al secondo
                double dn = (rt - g.rpm) * std::min(dt / eng::RPM_TAU, 1.0);
                if (dt < 1) { dn = std::min(dn, eng::SPINUP_MAX * std::max(g.made, 1.0) / J * dt); spin = J * dn / std::max(dt, 1e-6); }     // passi enormi dei banchi: a regime
                g.rpm += dn;
            }
        } else if (g.lit && !main_fuel) g.rpm = approach(g.rpm, eng::SPIN_HANG, eng::SPIN_LIT, dt);           // fermo a meta': leva di condizione dimenticata
        else if (g.starter && c.ground && g.feather > 0.3) g.rpm = approach(g.rpm, std::max(g.lit ? eng::SPIN_COARSE : eng::SPIN_DRY_MAX, g.rpm), 0.6 * (g.lit ? eng::SPIN_LIT : eng::SPIN_DRY), dt);      // elica in bandiera: troppo carico, resta appeso [ND 1-19]
        else if (g.lit && g.starter) g.rpm += eng::SPIN_LIT * dt;
        else if (g.lit && air > 0) g.rpm += eng::SPIN_AIR * dt;
        else if (g.starter) g.rpm = approach(g.rpm, std::max(eng::SPIN_DRY_MAX, g.rpm), eng::SPIN_DRY, dt);
        else if (pump && !c.ground) g.rpm = approach(g.rpm, std::min(0.25, veq / 400.0), 0.05, dt);         // tolta la bandiera, l'elica trascina il motore [STIMA]
        else if (pull && !g.lock && g.pitch > -0.05) {
            const double V = out.V, flat = eng::FEA_FLAT * g.rpm * g.rpm + eng::FEA_AIR * V * V;
            const double brake = c.ground && V < 15 ? flat : std::min(flat, eng::FEA_LIN * V * g.rpm);
            g.rpm = std::max(g.rpm - dt * (g.feather * env.rho / RHO0 * brake + eng::STOP_RUB), 0.0);
        }
        else if (!c.condition[k] || g.lock) g.rpm = std::max(g.rpm - dt * (g.rpm / (g.pitch < -0.3 ? eng::STOP_TAU_REV : eng::NTS_RPM_TAU) + (c.ground ? eng::STOP_RUB : 0.0)), 0.0);      // FUEL SHUT-OFF: si ferma da solo
        else if (g.lit) g.rpm = approach(g.rpm, 0.0, 0.10, dt);
        else g.rpm -= g.rpm * std::min(dt / eng::NTS_RPM_TAU, 1.0);
        // Motore fermo a terra [ND 1-19, 1-20, 3-16]: con la leva in FULL REVERSE e pressione (motore che gira ancora, o pompa) le pale vanno al passo inverso e ci restano; portando la leva
        // avanti a giri nulli le molle le spingono verso la bandiera e i blocchi le fermano al passo piatto. Senza passare dall'inversione le molle le portano quasi in bandiera
        const bool press = pump || g.rpm > eng::OIL_RPM, held = c.ground && !g.running && !g.starting && !g.lock && (g.pitch < -0.05 || (full_rev && press && !pull));
        if (!g.running) pitch_target = full_rev && !g.lock && (press || g.pitch < -0.5) && !pull ? -1 : g.lock || held ? 0 : 1;
        if (!g.dyn) g.pitch += (pitch_target - g.pitch) * std::min(dt / eng::PITCH_TAU, 1.0);
        if (held && !full_rev && g.pitch > -0.06) { g.pitch = 0; g.lock = !pull && g.rpm < eng::OIL_RPM; }
        const double coast = g.rpm < eng::OIL_RPM ? eng::SPRING_FEATHER : c.ground && veq < 30 ? 0.0 : eng::NTS_FEATHER;       // l'NTS vuole aria che trascina l'elica
        if (g.lock) g.feather = 0;                                                 // "will NOT feather the propeller" [ND 5-4]
        else if (!h.oil[k] && c.condition[k]) g.feather = approach(g.feather, eng::DRY_FEATHER, 1.0 / eng::FEATHER_TIME, dt);       // la messa in bandiera a mano funziona sempre: molle e valvola di scarico
        else g.feather = approach(g.feather, g.running || held ? 0.0 : pull ? 1.0 : g.starting && c.ground ? g.feather : g.starting || pump ? 0.0 : coast, 1.0 / eng::FEATHER_TIME, dt);

        // --- potenza: densita' STANDARD alla quota di pressione, poi il rapporto di coppia con la temperatura
        if (!g.dyn) g.frac += (target - g.frac) * std::min(dt / (g.running ? eng::TAU : eng::TAU_CUT), 1.0);
        const double sigma = env.p > 0 ? std::pow(env.p / 101325.0, 0.809737) : env.rho / RHO0;
        const double lapse = std::min(eng::FLAT * std::pow(sigma, eng::LAPSE), 1.0);
        double avail = eng::P_MAX * lapse, cold = 1.0;
#ifndef OV10_VARIANT_A
        const double th = std::pow(sigma, 0.234969), hft = 145442.0 * (1 - th), tstd = 288.15 * th - 273.15;      // atmosfera standard
        const double tc = env.p > 0 ? env.t - 273.15 : tstd;
        double rated = torque::rated(tc, hft);
        if (env.p > 0) {
            const double full = avail * torque::raw(tc, hft) / torque::raw(tstd, hft);
            avail = std::min(full, torque::CAP); cold = avail / full;           // col freddo comanda il limite di coppia e la turbina resta piu' fresca
        }
        if (hft > torque::H_MAX) rated *= lapse / std::min(eng::FLAT * std::pow(std::pow(1 - torque::H_MAX / 145442.0, 4.2559), eng::LAPSE), 1.0);
#endif
        const double whole = avail;
        avail *= h.eng[k];                                                       // motore danneggiato: meno potenza in proporzione [STIMA]
        g.power = std::min(g.frac * avail, std::max(avail - eng::rpm_power_loss(g.rpm) * avail / eng::P_MAX, 0.0));      // la perdita ND 1-20 e' del motore a livello del mare: in quota in proporzione [STIMA]
        g.made = g.power;
        if (h.pulse[k] != 0) g.power *= 1 + h.pulse[k];
        if (g.dyn) {
            rev::In q; q.pitch_to = pitch_target; q.pitch_tau = g.pitch < 0 || rev ? rev::PITCH_TAU : eng::PITCH_TAU; q.set = set;
            q.avail = std::max(avail, 1.0); q.idle = eng::IDLE * whole; q.ff = eng::FF_IDLE / (eng::SFC * eng::P_MAX / SHP);
            q.full = rev::Q100 * eng::P_MAX / (1040.0 * SHP); q.veq = veq; q.s = env.rho / RHO0;       // l'A ha 715 shp: stessa legge in proporzione [STIMA]
#ifdef OV10_VARIANT_A
            q.unit = eng::P_MAX / (eng::P_MAX / (geo::PROP_RPM * 2 * PI / 60.0) / 1.35582);
#else
            q.unit = whole / rated;
#endif
            const rev::Out o = rev::step(g.pitch, g.rpm, g.frac, q, [&](double n) { return eng::power_at(avail, n); }, dt);
            g.power = o.power; g.over = o.over; g.use = o.use;
            if (g.rpm < rev::DIE) g.running = g.lit = g.dyn = false;                                   // troppo tardi: spento; la potenza cade con TAU_CUT
            else if (!rev && g.pitch >= 0 && g.rpm > set - 0.03) { g.dyn = false; g.frac = std::min(g.frac, o.power / q.avail); }
        }
        const double load = g.power / std::max(avail, 1.0);
#ifdef OV10_VARIANT_A
        const double full_tq = eng::P_MAX / (geo::PROP_RPM * 2 * PI / 60.0) / 1.35582;
#else
        const double full_tq = rated;
#endif
        if (g.running) g.power *= 1 - clampd(c.bleed_heat, 0, 1) * std::min(150.0 / std::max(full_tq, 300.0), 1.0);      // 150 lb*ft a militare [ND 1-37]; in proporzione alla potenza [STIMA]
        g.spin += (spin - g.spin) * std::min(dt / eng::SPINUP_TAU, 1.0);
        const double burn = g.power, shaft = std::max(burn - eng::SPIN_METER * g.spin, 0.0); g.power = std::max(g.power - g.spin, 0.0);
        g.torque = g.power / (std::max(g.rpm, 0.3) * geo::PROP_RPM * 2 * PI / 60.0);
#ifdef OV10_VARIANT_A
        g.torque_ind = shaft / (std::max(g.rpm, 0.3) * geo::PROP_RPM * 2 * PI / 60.0) / 1.35582;
#else
        g.torque_ind = shaft / std::max(avail, 1.0) * rated * h.eng[k] / std::max(g.rpm, 0.3);
#endif
        g.fuel_flow = !g.lit ? 0.0 : !g.running ? eng::FF_IDLE * g.rpm * LB / 3600.0         // in avviamento [STIMA]
            : (eng::FF_IDLE * std::pow(std::min(env.rho / RHO0, 1.2), eng::FF_LAPSE) + eng::SFC * burn / SHP) * LB / 3600.0;
        g.phase = std::fmod(g.phase + g.rpm * geo::PROP_RPM * 2 * PI / 60.0 * dt, 2 * PI);

        // --- temperatura
        double tt = (env.p > 0 ? env.t : 288.15) - 273.15, tau = eng::EGT_OFF;
        if (g.dyn) tt = eng::tit_target(g.use * cold) + rev::OVER_K * g.over;
        else if (g.running) tt = eng::tit_target(load * cold);
        else if (g.lit) tt = !main_fuel ? eng::EGT_HANG : c.ground && g.feather > 0.3 ? eng::EGT_COARSE : g.rpm < 0.35 ? eng::EGT_PEAK : eng::EGT_PEAK - 50.0 * (g.rpm - 0.35) / 0.15;
        if (g.lit) tau = tt > g.egt ? eng::EGT_UP : eng::EGT_DOWN;
        if (g.running && !h.oil[k]) { tt = eng::tit_target(g.frac) + eng::DRY_TIT * g.feather; tau = eng::DRY_TAU; }
        g.egt += (tt - g.egt) * std::min(dt / tau, 1.0);
    }

    void step_systems(const Env& env, double dt) {
        const bool hyd = h.hyd && c.hyd_power;
        for (int k = 0; k < 2; k++) step_engine(k, env, dt);
        if (c.alt_flap != 0) flap = approach(flap, c.alt_flap > 0 ? 0.0 : geo::FLAP_MAX, geo::FLAP_MAX / 60.0, dt);     // motore elettrico, fino a un minuto [ND 1-31, 5-14]
        else if (hyd && h.flap_normal) flap = approach(flap, clampd(c.flap_target, 0, geo::FLAP_MAX), 5.0, dt);     // 40 gradi in circa 8 s [NATOPS 1-30]
        if (hyd) gear = approach(gear, c.gear_down ? 1.0 : 0.0, c.gear_down ? 1.0 / 7.0 : 1.0 / 10.0, dt);   // 7 s giu', 10 s su [NATOPS 1-31]
        else if (c.gear_down && gear < 1) {          // senza idraulica scende per gravita' e si blocca solo sotto circa 120 KIAS [ND 1-32, 5-14]; non rientra. Attesa al 90% e tempo STIMA
            const double ve = out.V * std::sqrt(env.rho / RHO0) / KT;
            gear = approach(gear, ve <= 120.0 ? 1.0 : std::max(gear, 0.9), 1.0 / 7.0, dt);
        }
        const double ts = c.trim_in_stick ? 0.0 : 1.0;
        double p = clampd(c.pitch * h.hands + c.trim_pitch * ts, -1, 1), r = clampd(c.roll * h.hands + c.trim_roll * ts, -1, 1);
        double y = clampd(c.yaw * h.hands + c.trim_yaw * ts, -1, 1);
        if (OV10_STICK_FORCE && !c.trim_in_stick) {
            const double x = clampd(c.pitch, -1, 1), per = feel::TRIM_LB * feel::deg_per_lb(keas) * D2R;      // il trim e' una molla: vale 20 lb, non un angolo; da ferma e a bassa velocita' decide la corsa [ND 4-1]
            const double t0 = clampd(-c.trim_pitch * std::min(per, c.trim_pitch >= 0 ? geo::ELEV_UP : geo::ELEV_DN), -geo::ELEV_UP, geo::ELEV_DN);
            const double arm = feel::HAND * h.hands * feel::deg_per_lb(keas) * D2R;                // quanto cede a tutta forza; oltre c'e' il fermo della corsa
            const double want = x >= 0 ? t0 - x * std::min(arm, geo::ELEV_UP + t0) : t0 - x * std::min(arm, geo::ELEV_DN - t0);
            d_elev += (want - d_elev) * (elev_set ? lag(dt, feel::DAMP) : 1.0);        // al primo passo e' gia' al suo posto
        } else d_elev = p >= 0 ? -p * geo::ELEV_UP : -p * geo::ELEV_DN;
        stick_r += (r - stick_r) * (elev_set ? lag(dt, LAT_TAU) : 1.0); r = stick_r; d_ail = r * geo::AIL_MAX;
        double yd = 0;                       // smorzatore: timone contro la velocita' d'imbardata, solo in volo
        yaw_lp += (yaw_rate - yaw_lp) * lag(dt, damper::WASHOUT);
        if (c.yaw_damper && (!c.ground || c.yaw_test)) {
            const double ve = out.V * std::sqrt(env.rho / RHO0) / KT;
            yd = clampd(-damper::KR * std::min(1.0, damper::V_REF * damper::V_REF / std::max(ve * ve, 1.0)) * (yaw_rate - yaw_lp), -damper::LIMIT, damper::LIMIT);
        }
        const double leg = std::min(1.0, V_RUD * V_RUD / std::max(keas * keas, 1.0));
        rud_f += (y * leg - rud_f) * (elev_set ? lag(dt, RUD_TAU) : 1.0); elev_set = true;
        d_rud = clampd(rud_f * geo::RUD_MAX + yd, -geo::RUD_MAX, geo::RUD_MAX);
        const double sp = clampd((std::fabs(r) - SPL_DEAD) / (1 - SPL_DEAD), 0, 1);       // il trim da solo non li alza [ND 1-29]
        spoiler[0] = r < 0 ? sp : 0;         // barra a sinistra: diruttore sinistro
        spoiler[1] = r > 0 ? sp : 0;
        if (!h.tail_ctl) d_elev = d_rud = 0;                                              // tagliate tutte e due le vie: equilibratore e timoni in scia [STIMA]
        for (int k = 0; k < 2; k++) if (!h.ail_cable[k] || h.wing_out[k] <= 0) spoiler[k] = 0;      // i diruttori li muove l'alettone [ND 1-29]
    }

    // v: velocita' rispetto all'aria negli assi aeronautici; w: (p, q, r); cg: baricentro rispetto all'origine
    const Result& step(const Vec& v, const Vec& w_body, const Vec& cg, const Env& env, double dt) {
        const Vec w = w_body + env.gust;                                            // quello che sentono le superfici; il giroscopio dello smorzatore sente solo l'aereo
        yaw_rate = w_body.z; keas = std::sqrt((v.x * v.x + v.y * v.y + v.z * v.z) * env.rho / RHO0) / KT;
        v_roll = env.v_surf >= 0 ? env.v_surf : std::sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
        step_systems(env, dt); for (int k = 0; k < 2; k++) gate[k] = (c.reverse || c.rev_side[k]) && (c.ground || gate[k]);
        past_gate = gate[0] || gate[1];
        out = Result();
        const double rho = env.rho;
        double V = std::sqrt(v.x * v.x + v.y * v.y + v.z * v.z);
        out.V = V;
        out.alpha = std::atan2(v.z, std::max(v.x, 1e-3));
        out.beta = V > 1.0 ? std::asin(clampd(v.y / V, -1, 1)) : 0.0;
        double q0 = 0.5 * rho * V * V;
        const double ka = std::min(1.0, aero::V_ROLL / std::max(V * std::sqrt(rho / RHO0), 1.0));   // autorita' laterale residua

        // --- eliche
        const double A = PI * geo::PROP_D * geo::PROP_D / 4.0;
        double vslip[2], swirl[2], rev_vi[2];                                                 // velocita' nella scia; rallentamento dell'aria dietro un'elica che frena
        for (int k = 0; k < 2; k++) {
            Engine& g = e[k];
            double sy = k == 0 ? -1.0 : 1.0;
            Vec pos(geo::PROP_X, sy * geo::PROP_Y, geo::PROP_Z);
            Vec vl = v + cross(w, pos - cg);
            double Va = std::max(vl.x, 0.0);
            g.vi = 0; g.thrust = 0;
            if (g.power > 1.0) {
                if (g.pitch >= 0) {
                    g.thrust = prop_thrust(g.power, Va, rho, g.vi);
                    if (g.pitch < 1.0) { g.thrust *= g.pitch; g.vi = induced(g.thrust, Va, rho); }
                } else {
                    static const double still = [] { double x; return prop_thrust(eng::P_MAX, 0.0, RHO0, x); }();
                    g.thrust = -eng::REV * still * rev::thrust(-g.pitch, g.rpm, Va * std::sqrt(rho / RHO0) / KT, rho / RHO0) * (g.running ? 1.0 : clampd(g.frac / eng::IDLE, 0, 1));      // a combustibile chiuso la spinta sfuma con la potenza: niente strappo all'arresto [STIMA]
                }
            }
            const double brake = g.running && (!c.ground || g.pitch >= 0) && c.to_land[k] ? eng::spin_drag(g.rpm, clampd(c.throttle[k], 0, 1), Va * std::sqrt(rho / RHO0) / KT, rho / RHO0) : 0.0;
            g.brake += (brake - g.brake) * std::min(dt / eng::SPIN_TAU, 1.0);
            g.thrust -= g.brake / std::max(Va, 40.0) * (g.running ? 1.0 : clampd(g.frac / eng::IDLE, 0, 1));      // spento il motore lascia il posto al mulinello qui sotto, non ci si somma
            // pale verso la bandiera: tirano meno e frenano di piatto, col motore acceso (olio mancato, e finche' le pale non sono tornate) o spento; senza potenza l'elica e' trascinata, mulinello
            const double drag = eng::CD_FEATHER * g.feather + (g.running && !g.spool ? 0.0 : eng::CD_WINDMILL * (1 - g.feather) * (1 - clampd(g.frac / eng::IDLE, 0, 1)));
            g.thrust = g.thrust * (1 - g.feather) - 0.5 * rho * Va * Va * A * drag; g.vi *= 1 - g.feather;
            add(Vec(g.thrust, 0, 0), pos - Vec(0, g.thrust > 0 ? sy * clampd(eng::PFAC * vl.z, -0.65, 0.65) : 0.0, 0), cg);
            const double H = -sy * eng::PROP_I * 209.44 * g.rpm;                    // giroscopio: conta con un'elica ferma
            out.M.y -= w_body.z * H; out.M.z += w_body.y * H;
            rev_vi[k] = g.thrust < 0 ? Va - std::sqrt(std::max(Va * Va + 2 * g.thrust / (rho * A), 0.0)) : 0.0;      // disco attuatore: in inversione ala dietro le eliche e derive perdono aria [STIMA]
            double qd = 0.5 * rho * (vl.x * vl.x + vl.y * vl.y + vl.z * vl.z);
            if (qd > 1.0) {                                                         // forza normale dell'elica
                const double k = std::sqrt(0.5 * rho * qd) * A * aero::PROP_CN;     // con la velocita' traversa: cosi' vale anche col flusso da dietro, dove un angolo farebbe da timone davanti
                add(Vec(0, -k * vl.y, -k * vl.z), pos, cg);
            }
            // coppia di reazione: elica sinistra oraria, destra antioraria [NATOPS 1-16] -> rollio a sinistra dal motore sinistro
            out.M.x += (k == 0 ? -1.0 : 1.0) * g.torque;
            swirl[k] = clampd(g.pitch / eng::GI_THRUST, 0, 1) * eng::SWIRL * g.torque / (rho * A * std::max(Va + g.vi, 10.0) * 0.86);      // m/s a due terzi del raggio: la da' la coppia, anche a spinta nulla; in inversione niente
            vslip[k] = Va + 1.6 * std::max(g.vi, 0.0);                              // scia all'altezza dell'ala
        }

        // --- ala a strisce
        const double ge = ground_effect(env.h_wing), kind = ge / (PI * aero::OSWALD * geo::AR);
        const double a_w = aero::A_W / (1 - aero::A_W * (1 - ge) / (PI * geo::AR));       // meno incidenza indotta: la stessa ala porta di piu' a pari assetto, circa 8% sulle ruote [linea portante, STIMA]
        const double dcl_f = flap_tab(aero::FLAP_DCL, flap), dclmax_f = flap_tab(aero::FLAP_DCLMAX, flap);
        const double dcd_f = flap_tab(aero::FLAP_DCD, flap), dcm_f = flap_tab(aero::FLAP_DCM, flap);
        const double fade = flap_fade(V * std::sqrt(rho / RHO0) / KT / std::sqrt(std::max(env.n, 1.0)), flap);
        const double dclmax_g = flap_tab(aero::GEAR_DCLMAX, flap) * gear;
        double lift_sum = 0, drag_sum = 0, stall_sum = 0, use_sum = 0;
        const double strips = 2.0 * geo::NS - (geo::NS - 1 - geo::OUT_I) * ((h.wing_out[0] <= 0) + (h.wing_out[1] <= 0));     // strisce ancora al loro posto
        for (int side = 0; side < 2; side++) {
            double sy = side == 0 ? -1.0 : 1.0;
            const double wi = h.wing[side], wo = h.wing_out[side];
            const bool torn = wo <= 0;                                                   // ala esterna staccata: restano le strisce 0, 1 e meta' della 2
            for (int i = 0; i < geo::NS; i++) {
                if (torn && i > geo::OUT_I) continue;
                const bool cut = torn && i == geo::OUT_I;
                const double span = cut ? geo::OUT_Y - geo::OUT_I * geo::DY : geo::DY, ys = cut ? geo::OUT_I * geo::DY + 0.5 * span : (i + 0.5) * geo::DY;
                const double wh = i < geo::OUT_I || cut ? wi : i > geo::OUT_I ? wo : wo + (wi - wo) * geo::OUT_F;
                double keep = 1 - dmg::WING_LIFT * (1 - wh);
                if (torn && i >= geo::OUT_I - 1) keep *= dmg::EDGE[geo::OUT_I - i];
                const double ff = geo::F_FLAP[i] * h.flap[side][i < 2 ? 0 : 1], fs = cut ? 0.0 : geo::F_SPL[i];
                Vec pos(geo::WING_X, sy * ys, geo::WING_Z);
                Vec vl = v + cross(w, pos - cg);
                double ail = -sy * d_ail * ka * geo::F_AIL[i] * (h.ail_cable[side] ? h.ail[side] : 0.0);                           // + = bordo d'uscita in basso
                double a0 = aero::ALPHA0 - (dcl_f * ff) / (aero::A_W * geo::K_LOAD[i]) - aero::TAU_AIL * ail;
                double clmax = aero::CLMAX + dclmax_f * fade * ff;
                const double clmin = aero::CLMIN + aero::CLMIN_FLAP * dcl_f * ff;
                clmax *= 1 + side_clmax[side];
                if (i < 3) clmax -= dclmax_g * (1 - clampd(e[side].vi / aero::GEAR_VI, 0, 1));
                double cd0 = aero::CD0_W + dcd_f * ff + aero::SPL_DCD * spoiler[side] * ka * fs + dmg::WING_DRAG * (1 - wh);
                double cm0 = aero::CM0 + dcm_f * ff;
                double fb = geo::F_BLOW[i];
                for (int part = 0; part < 2; part++) {                              // parte libera e parte nella scia dell'elica
                    double frac = part == 0 ? 1.0 - fb : fb;
                    if (frac <= 0) continue;
                    double u = vl.x, ww = vl.z;
                    if (part == 1) u = vl.x + eng::BLOW * std::max(e[side].vi, 0.0) - (vl.x > 0 ? std::min(rev_vi[side], vl.x) : 0.0);
                    double q = 0.5 * rho * (u * u + ww * ww);
                    if (q < 1e-3) continue;
                    double al = std::atan2(ww, u);
                    Section sc = section(al, a_w * geo::K_LOAD[i], a0, clmax, clmin, cd0, kind, cm0);
                    sc.cl -= aero::SPL_DCL * spoiler[side] * ka * fs * (1 - sc.stall);
                    sc.cl += wake_cl[side] * sc.stall;
                    sc.cl *= keep; sc.cm *= keep;
                    double area = geo::C * span * frac;
                    double L = q * area * sc.cl, D = q * area * sc.cd;
                    double sa = std::sin(al), ca = std::cos(al);
                    add(Vec(-D * ca + L * sa, 0, -D * sa - L * ca), pos, cg);
                    out.M.y += q * area * geo::C * sc.cm;
                    lift_sum += L; drag_sum += D; stall_sum += sc.stall * frac; use_sum += sc.use * frac;
                }
            }
        }
        double CLw = q0 > 1.0 ? lift_sum / (q0 * geo::S) : 0.0;
        if (V > 80) {
            const double a = std::sqrt(1.4 * 287.05 * (env.p > 0 ? env.t : 288.15 * std::pow(std::min(rho / RHO0, 1.0), 0.234969))), dm = std::max(V / a - (aero::M_KORN - 0.1 * std::fabs(CLw)), 0.0);
            const double Dw = q0 * geo::S * std::min(20 * dm * dm * dm * dm, aero::WAVE_MAX);
            add(v * (-Dw / V), Vec(geo::WING_X, 0, geo::WING_Z), cg); drag_sum += Dw;
        }
        out.stall = stall_sum / strips;
        out.cl_ratio = use_sum / strips / aero::USE_STALL;

        // --- piano orizzontale
        {
            Vec pos(geo::WING_X + geo::TAIL_DX, 0, geo::WING_Z + geo::TAIL_DZ);
            Vec vl = v + cross(w, pos - cg);
            double q = 0.5 * rho * (vl.x * vl.x + vl.z * vl.z) * aero::ETA_T;
            if (q > 1e-3) {
                // la scia arriva in coda con il ritardo braccio/velocita'; vicino al suolo si riduce, come la resistenza indotta dell'ala
                const double Tp = std::max(e[0].thrust + e[1].thrust, 0.0), cts = Tp / (Tp + 2 * A * std::max(q0, 1.0));
                double eps = ((aero::K_EPS + aero::K_EPS_T * cts) * 2.0 * CLw / (PI * geo::AR) + aero::EPS0);
                if (eps > aero::EPS_LIN) eps = aero::EPS_LIN + aero::EPS_SAT * std::tanh((eps - aero::EPS_LIN) / aero::EPS_SAT);
                eps *= ground_effect(env.h_wing - geo::TAIL_DZ);
                eps_f += (eps - eps_f) * std::min(dt * std::max(V, 20.0) / -geo::TAIL_DX, 1.0);
                double flow = std::atan2(vl.z, vl.x) - eps_f + wake_ang[1] * out.stall;
                double al = flow + geo::TAIL_INC + aero::TAU_ELEV * d_elev * h.elev;
                const double lim = aero::CLMIN_FLAP * aero::A_T * aero::TAU_ELEV * d_elev * h.elev;     // l'equilibratore sposta anche i due limiti di stallo, come i flap: stessa cerniera al 72% della corda [STIMA]
                Section sc = section(al, aero::A_T, 0, 1.25 + lim, -1.25 + lim, 0.008 + dmg::WING_DRAG * (1 - h.tail), 1.0 / (PI * 0.8 * 4.1), 0);
                double L = q * geo::ST * sc.cl * (1 - dmg::WING_LIFT * (1 - h.tail)), D = q * geo::ST * sc.cd;
                double sa = std::sin(flow), ca = std::cos(flow);
                add(Vec(-D * ca + L * sa, 0, -D * sa - L * ca), pos, cg);
                lift_sum += L; drag_sum += D;
            }
        }
        // --- derive e timoni (in parte nella scia dell'elica dello stesso lato, tanto piu' quanto l'incidenza la fa salire)
        for (int k = 0; k < 2; k++) {
            double sy = k == 0 ? -1.0 : 1.0;
            Vec pos(geo::WING_X + geo::FIN_DX, sy * geo::FIN_Y, geo::WING_Z + geo::FIN_DZ);
            Vec vl = v + cross(w, pos - cg);
            const double wake = sig(std::log(geo::FIN_WAKE / (1 - geo::FIN_WAKE)) + 4 * geo::FIN_RISE * (vl.z - 0.82 * eps_f * vl.x) / std::max(vslip[k], 10.0));
            for (int part = 0; part < 2; part++) {                                  // parte libera e parte nella scia: ognuna col SUO angolo di derapata
                double u = vl.x;
                if (part == 1) {
                    if (vl.x >= 0) u = rev_vi[k] > 0 ? std::max(vl.x - rev_vi[k], 0.0) : std::max(vslip[k], vl.x);
                    else { const double x = clampd((vslip[k] / std::max(-vl.x, 0.1) - 1) / 0.5, 0, 1); u += (vslip[k] - vl.x) * x * x * (3 - 2 * x); }      // vento da dietro: la scia lo vince a poco a poco, senza scatti ne' spigoli [STIMA]
                }
                const double q = (part ? wake : 1 - wake) * 0.5 * rho * (u * u + vl.y * vl.y);
                if (q < 1e-3) continue;
                double flow = std::atan2(vl.y + (part ? sy * swirl[k] : 0.0), u) + wake_ang[0] * out.stall;                           // quattro quadranti, come il piano orizzontale: col flusso da dietro la forza resta contraria a vl.y
                Section sc = section(flow + aero::TAU_RUD * d_rud * h.rud[k], aero::A_V, 0, 1.2, -1.2, 0.008 + dmg::WING_DRAG * (1 - h.fin[k]), 1.0 / (PI * 0.8 * 2.0), 0);
                double Y = q * geo::SV * sc.cl * (1 - dmg::WING_LIFT * (1 - h.fin[k])), D = q * geo::SV * sc.cd;
                double sb = std::sin(flow), cb = std::cos(flow);
                add(Vec(-D * cb + Y * sb, -D * sb - Y * cb, 0), pos, cg);
                drag_sum += D;
            }
        }
        // --- fusoliera, gondole, travi, carrello
        if (V > 0.5) {
            double Db = q0 * geo::S * (eng::CD0_BODY + aero::CD_PER_DI * c.stores_di + aero::CD_GEAR * gear);
            Vec dir = v * (-1.0 / V);
            add(dir * Db, Vec(cg.x, 0, cg.z + 0.25 * gear), cg);
        out.M += cross(Vec(0, 1, 0), dir * (q0 * geo::S * aero::CD_PER_DI * c.stores_di_y));      // carichi diversi sotto le due ali: il muso va verso il lato che frena di piu'
            double sb = v.y / V;
            const double xc = clampd((std::acos(clampd(v.x / V, -1, 1)) - aero::CROSS_A) / aero::CROSS_W, 0, 1), kc = xc * xc * (3 - 2 * xc);
            if (kc > 0) for (const auto& b : aero::CROSS) for (int i = 0; i < 8; i++) {
                const double dx = (b[1] - b[2]) / 8; const Vec pos(b[1] - (i + 0.5) * dx, b[0], cg.z), vl = v + cross(w, pos - cg);
                const double k = kc * 0.5 * rho * aero::CROSS_CD * dx * std::sqrt(vl.y * vl.y + vl.z * vl.z);
                add(Vec(0, -k * b[4] * vl.y, -k * b[3] * vl.z), pos, cg);
            }
            add(Vec(0, -q0 * geo::S * aero::CY_BODY * sb * (1 - kc), 0), Vec(cg.x, 0, cg.z), cg);
            const double st = clampd((out.stall - 0.15) / 0.85, 0, 1), att = 1 - st * st * (3 - 2 * st);     // i primi stacchi non tolgono circolazione: sotto il 15% d'ala stallata resta la taratura CR-2135 [STIMA]
            out.M.y += q0 * geo::S * geo::C * (aero::CM_MUNK + (aero::CM_BODY - aero::CM_MUNK) * att) * v.x * v.z / (V * V);      // corpo snello di Munk: prodotto delle due velocita', nullo a 90 gradi e rovesciato col flusso da dietro
            out.M.z += q0 * geo::S * geo::B * aero::CN_BODY * sb * v.x / V;
            out.M.x += q0 * geo::S * geo::B * aero::CL_BETA * sb;
            drag_sum += Db;
            for (int k = 0; k < 3; k++) if (h.drag[k] > 0) {                     // lamiere squarciate: resistenza dove sta il danno
                const double D = q0 * geo::S * h.drag[k];
                add(dir * D, Vec(cg.x, (k - 1) * geo::PROP_Y, cg.z), cg); drag_sum += D;
            }
        }
        if (q0 > 1.0) {
            out.CL = lift_sum / (q0 * geo::S);
            out.CD = drag_sum / (q0 * geo::S);
        }
        return out;
    }
};

}  // namespace ov10
