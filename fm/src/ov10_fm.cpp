// OV-10D Bronco - modello di volo esterno (EFM) per DCS World.
// Questo file e' solo il collegamento con DCS: tutta la fisica sta in ov10_core.h.
//
// Assi di DCS: x avanti, y in alto, z a destra. Assi del nucleo: x avanti, y a destra, z in basso.
// NON VERIFICATO IN DCS: segno degli assi di beccheggio/pedaliera/freni, tabella delle sospensioni,
// versi delle animazioni. Vedi fm/README.md.
#define EXPORT_ED_FM_PHYSICS_IMP extern "C" __declspec(dllexport)
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <cstdarg>
#include <cstdio>
#include "FM/wHumanCustomPhysicsAPI_ImplementationDeclare.h"
#include "ov10_config.h"
#include "ov10_core.h"
#include "ov10_lights.h"
#include "ov10_dials.h"
#include "ov10_airdata.h"
#include "ov10_ground.h"
#include "ov10_cues.h"
#include "ov10_damage.h"
#include "ov10_crash.h"
#include "ov10_heat.h"
#include "ov10_tanks.h"
#include "ov10_electric.h"
#include "ov10_exterior.h"
#include "ov10_wiper.h"
#include "ov10_panel.h"
#include "ov10_systems.h"
#include "ov10_compass.h"
#include "ov10_radio.h"
#include "ov10_gust.h"
#include "ov10_stall.h"
#include "ov10_vibration.h"
#include "ov10_negg.h"

// scale degli strumenti motore che dipendono dalla variante
#ifdef OV10_VARIANT_A
static const double TQ_DIAL = 2500.0;     // NATOPS OV-10A fig. 1-29/1-30
#else
static const double TQ_DIAL = 3500.0;     // NATOPS OV-10D fig. 1-27
#endif

using namespace ov10;

namespace {

// ---- comandi di DCS (codici letti dai file dei moduli installati) e comandi nostri (Input/*.lua)
enum Cmd {
    PlaneGear = 68, PlaneFlaps = 72, WheelBrakeOn = 74, WheelBrakeOff = 75,
    TrimLeft = 93, TrimRight = 94, TrimUp = 95, TrimDown = 96, TrimLeftRudder = 98, TrimRightRudder = 99, TrimStop = 215,
    FlapsOn = 145, FlapsOff = 146, EnginesStart = 309, EnginesStop = 310,
    LeftEngineStart = 311, RightEngineStart = 312, LeftEngineStop = 313, RightEngineStop = 314,
    GearUp = 430, GearDown = 431,
    KeyUp = 193, KeyDown = 195, KeyLeft = 197, KeyRight = 199, KeyLeftRud = 201, KeyRightRud = 203,      // frecce e pedali da tastiera; il numero dopo = tasto rilasciato
    AxisPitch = 2001, AxisRoll = 2002, AxisRudder = 2003, AxisThrust = 2004, AxisThrustLeft = 2005, AxisThrustRight = 2006,
    AxisBrake = 2101, AxisBrakeLeft = 2112, AxisBrakeRight = 2113,
    // nostri
    OvThrottleUp = 10001, OvThrottleDown = 10002, OvReverseOn = 10003, OvReverseOff = 10004, OvReverseOnL = 10094, OvReverseOnR = 10095, OvReverseOffL = 10096, OvReverseOffR = 10097,
    OvSteerOn = 10062, OvSteerOff = 10063, OvSteerMode = 10085, OvCanopy = 10074, OvCargoDoor = 10089, OvCargoDoorOff = 10107,
    OvTrimReset = 10005, OvFlaps0 = 10006, OvFlaps20 = 10007, OvFlaps40 = 10008,
    OvTriggerOn = 10021, OvTriggerOff = 10022, OvPickleOn = 10023, OvPickleOff = 10024,
    OvCondTOL = 10057, OvCondNormal = 10058, OvCondToggle = 10059, OvLightsTestOn = 10060, OvLightsTestOff = 10061,     // leve di condizione: T.O./LAND, NORMAL FLIGHT
};

Model model;
Env env;
Vec cg(0.032, 0.0, -0.045);      // baricentro negli assi del nucleo, aggiornato da DCS
Vec v_air, omega;                // velocita' rispetto all'aria e velocita' angolare, assi del nucleo
Vec force, moment;               // risultato, assi del nucleo
double mass = 4500, pos_y = 0, surface_h = 0;
double pitch_ang = 0, roll_ang = 0, yaw_ang = 0, vs_world = 0, ny = 1;
double vel[3] = {0, 0, 0}, ground_n[3] = {0, 1, 0};      // velocita' e normale del suolo, assi terra di DCS (y in alto)
double atm_p = 101325, atm_t = 288.15;
double fuel = 0;
const int EXT_N = 16;
double ext_fuel[EXT_N] = {}, ext_given[EXT_N] = {};
double ext_pos[EXT_N][3] = {};           // assi di DCS
// Massa del carburante: DCS non la aggiunge da solo (registro del 15/12: 4471 kg a serbatoi pieni). Come l'A-4E-C (Scooter.cpp:766-796): a ogni giro si comunica
// la differenza da quanto DCS sa gia', un serbatoio per volta; prev parte da 0, cosi' il primo giro aggiunge tutto il carico. Indice 0 interno, 1.. stazioni
const int MASS_N = EXT_N + 1 + 4 + 2;    // in coda: carburante in piu' da un lato (serbatoio interno ed esterno, sinistra e destra) e ali esterne perse
double mass_prev[MASS_N] = {}, mass_sum = 0;
int mass_it = 0;
bool mass_ready = false;                 // solo dopo la funzione di partenza: prima di allora prev verrebbe azzerato a carico gia' comunicato
int n_int_set = 0, n_ext_set = 0;        // chiamate di DCS, per il registro
double wing_pylons = 0;
double turret_az = -1.0, turret_el = 15.0 / 90.0;     // torretta del sensore a riposo: tutta a sinistra e in alto
double thr_axis[2] = {0, 0};     // 0..1
double brake[2] = {0, 0};
bool reverse = false, rev_side[2] = {false, false}, unlimited_fuel = false;
const double FUEL_MAX = 735.9;   // kg: 1622.3 lb di JP-5 utilizzabili (238.67 gal) nei cinque serbatoi alari [NATOPS 1-21]
// 38.1% della corda: dal baricentro di NR70H-570 tab. A4-4, 27.0% a 10547 lb e 26.1% a 9755 lb (+-1.3%); altezza nei serbatoi alari. Assi del nucleo
const Vec FUEL_POS(-0.23, 0.0, -0.50);

double susp_v[3], susp_f[3][3], susp_c[3], susp_n[3], susp_i[3], susp_cmax[3], susp_fmax[3];     // da ed_fm_suspension_feedback: 0 muso, 1 sinistra, 2 destra
WeightOnWheel wow;               // gamba principale sinistra
double ny_f = 1;                 // fattore di carico filtrato, per il massimo di portanza dei flap
double pressure_ft() { return 145442.0 * (1.0 - std::pow(clampd(atm_p / 101325.0, 0.01, 1.3), 0.190263)); }
double indicated_kt() { return ias_from_cas(cas_from_eas(model.out.V * std::sqrt(env.rho / RHO0) / KT, atm_p)); }      // con errore di posizione [ND fig. 11-3]

// ---- interruttori dell'abitacolo (contratto, cap. 3): valgono solo se il dispositivo SYSTEMS e' vivo (OV10_SW_ALIVE), altrimenti posizioni "a caldo"
enum { S_ALIVE, S_START_L, S_START_R, S_AIR_L, S_AIR_R, S_COND_L, S_COND_R, S_SOV_L, S_SOV_R, S_XFER_L, S_XFER_C, S_XFER_R, S_YAW, S_PARK, S_RUD, S_ALT_ELEV, S_ALT_AIL,
       S_ALT_RUD, S_TRIM_SEL, S_TANK_L, S_TANK_C, S_TANK_R,
       S_BATT, S_GEN_L, S_GEN_R, S_INST, S_ARM, S_EXT, S_ANTI, S_FORM, S_WT, S_FLAP, S_ALTF,
       S_CONSOLES, S_INSTRUMENTS, S_FLT_INSTR, S_FLOOD, S_HIGH_INT, S_R_CONSOLES, S_R_INSTR, S_STBY_COMP, S_INDEXER, S_RALT_KNOB, S_GAGE_SEL, S_GAGE_TEST, S_AM_SEL, S_G_RESET, S_GYRO_ERECT, S_LTS_TEST, S_R_LTS_TEST, S_PTT_PUMP, S_PTT_HYDP, S_PTT_TRIM_R, S_PTT_TRIM_A,
       S_GEAR, S_BLEED_L, S_BLEED_R, S_TEMP, S_PITOT,
       S_COMP_SLAVE, S_COMP_SET, S_MAG_OK, S_MAG_VAR, S_MAG_DIP, S_MAG_LAT, S_PROPS_L, S_PROPS_R,      // bussola: tutti di navcom.lua, che scrive S_MAG_OK = 1; gradi
       S_LOCK_FR, S_LOCK_FL, S_LOCK_RR, S_LOCK_RL, S_WIPER, S_WIPER_FAST, S_RALT_TEST, S_DOOR_PROP, S_JUMP, S_DOOR_STA, S_COUNT };      // DOOR_PROP: casella CargoDoorRemoved dell'editor, riletta da systems.lua; JUMP: luce di lancio, weapon_system.lua
const char* SWNAME[S_COUNT] = {"OV10_SW_ALIVE", "OV10_SW_START_L", "OV10_SW_START_R", "OV10_SW_AIR_START_L", "OV10_SW_AIR_START_R", "OV10_SW_COND_L", "OV10_SW_COND_R",
       "OV10_SW_FUEL_SOV_L", "OV10_SW_FUEL_SOV_R", "OV10_SW_XFER_L", "OV10_SW_XFER_C", "OV10_SW_XFER_R", "OV10_SW_YAW_DAMP", "OV10_SW_PARK", "OV10_SW_RUD_TRIM", "OV10_SW_ALT_ELEV",
       "OV10_SW_ALT_AIL", "OV10_SW_ALT_RUD", "OV10_SW_TRIM_SEL", "OV10_TANK_L", "OV10_TANK_C", "OV10_TANK_R",
       "OV10_SW_BATTERY", "OV10_SW_GEN_L", "OV10_SW_GEN_R", "OV10_SW_INST_PWR", "OV10_SW_MASTER_ARM", "OV10_SW_EXT_MASTER", "OV10_SW_ANTI_COLL", "OV10_SW_FORM", "OV10_SW_WING_TAIL",
       "OV10_SW_FLAP", "OV10_SW_ALT_FLAPS",
       "OV10_SW_CONSOLES", "OV10_SW_INSTRUMENTS", "OV10_SW_FLT_INSTR", "OV10_SW_FLOOD", "OV10_SW_HIGH_INT", "OV10_SW_R_CONSOLES", "OV10_SW_R_INSTR", "OV10_SW_STBY_COMP", "OV10_SW_INDEXER", "OV10_SW_RALT_KNOB", "OV10_SW_GAGE_SEL", "OV10_SW_GAGE_TEST", "OV10_SW_AM_SEL", "OV10_SW_G_RESET", "OV10_SW_GYRO_ERECT", "OV10_SW_LTS_TEST", "OV10_SW_R_LTS_TEST", "OV10_SW_PTT_PUMP", "OV10_SW_PTT_HYDP", "OV10_SW_PTT_TRIM_R", "OV10_SW_PTT_TRIM_A",
       "OV10_SW_GEAR", "OV10_SW_BLEED_L", "OV10_SW_BLEED_R", "OV10_SW_TEMP", "OV10_SW_PITOT_HEAT",
       "OV10_SW_COMP_SLAVE", "OV10_SW_COMP_SET", "OV10_MAG_OK", "OV10_MAG_VAR", "OV10_MAG_DIP", "OV10_MAG_LAT", "OV10_SW_PROPS_L", "OV10_SW_PROPS_R",     // PROPS: systems.lua porta la leva di potenza in inversione da se' (blocchi di passo piatto)
       "OV10_SW_LOCK_FR", "OV10_SW_LOCK_FL", "OV10_SW_LOCK_RR", "OV10_SW_LOCK_RL", "OV10_SW_WIPER", "OV10_SW_WIPER_FAST", "OV10_SW_RALT_TEST", "OV10_PROP_DOOR_OFF", "OV10_JUMP", "OV10_STA_DOOR"};
double sw[S_COUNT] = {};
bool sw_alive = false;
// parametro dell'abitacolo: un valore non finito vale come non letto
bool finite(double v) { return std::isfinite(v); }
template <class... T> bool finite(double v, T... rest) { return std::isfinite(v) && finite(rest...); }
double swv(int i, double hot) { return sw_alive ? sw[i] : hot; }       // colonna "caldo" senza SYSTEMS
double start_was[2] = {0, 0}, tank_was[3] = {0, 0, 0};
bool air_key[2] = {false, false};        // riavviamento in volo chiesto da tastiera
bool steer_button = false, steer_real = NWS_NEEDS_BUTTON != 0, nose_free = false;      // nose_free: ruotino lasciato libero in corsa (steer_free)
Trim trim_e(0.5), trim_a(0.10), trim_r(0.3);     // laterale: il trim non alza i diruttori [ND 1-29] e toglie circa 5 lb [ND 4-2]: 0.10 [STIMA]
ParkBrake park;
SteerJack steer_jack; double nose_air = 9;      // da quanti secondi la gamba sinistra e' scarica
StallWarning stall_warn;
double shake_t = 0;
Damage damage;
Crash crash;                             // urto col suolo e distruzione
FlameTrail trail;
PropSmear smear[2];
Tanks tanks;                             // carburante interno per serbatoio: conta solo con una perdita da un lato
PitotFault pitot;
Topple topple;
AoaVane aoa_vane;                        // sonda dell'angolo d'attacco; colpita, resta dov'e'
double seen[K_COUNT] = {};               // guasti gia' scritti nel registro
// Ala oltre 2.56 m: 7.8 m2 a circa 15 kg/m2 con alettone e flap esterno, baricentro a meta' semiala esterna e meta' corda. STIMA: nessun manuale da' il peso dell'ala
const double WOUT_KG = 120.0, WOUT_POS[3] = {-0.50, 0.55, 4.33};       // assi di DCS
bool immortal = false;                   // opzione di DCS: resta fra una missione e l'altra finche' DCS non la cambia
Overstress overstress;
FlapOver flap_over;                      // flap estesi oltre la loro velocita' limite
Overspeed overspeed;                     // aereo oltre la velocita' limite
double axis_v[3] = {}, key_dir[3] = {}, key_pos[3] = {};      // barra e pedali: asse, freccia premuta, corsa data dalla tastiera
int cracks = 0;                          // colpi di lamiera, per il suono
Electric elec;
AuxFuel aux_fuel;
Gauges gauges;
StarterDuty duty[2];
Brake wheel_brake[2];                    // 0 sinistra, 1 destra
HotSection hot_section[2];
StarterHeat starter_heat[2];
void heat_fresh() { for (int k = 0; k < 2; k++) { hot_section[k] = HotSection(); starter_heat[k] = StarterHeat(); wheel_brake[k] = Brake(); if (env.t > 200) wheel_brake[k].t = env.t - 273.15; } }
bool sov[2] = {false, false};            // valvole EMERGENCY SHUTOFF: si muovono solo con la barra principale [ND FO-2]
bool born_hot = true;                    // partenza a caldo o in volo
bool handle_down() { return sw_alive ? sw[S_GEAR] > 0.5 : model.c.gear_down; }      // maniglia: a terra puo' stare su col carrello giu'
ExtLights ext_lights;
Doors canopy;
Wiper wiper;
CargoDoor cargo;
CargoOpen cargo_open;
bool door_sta = false;                               // stazione 8 all'ultimo passo: 'portellone smontato' scelto nella finestra di riarmo
bool door_prop = false, door_prop_done = false;      // portellone smontato gia' alla partenza: chiesto nell'editor, gia' fatto
double mass_dcs = 0;     // ultima massa totale detta da DCS; 0 = non ancora
double ground_speed = 0;                  // m/s rispetto alla Terra
double surf_speed = 0;                    // m/s rispetto alla superficie: sul ponte di una nave in moto non e' la stessa (Deck)
double ground_h = 0;                      // terreno o mare sotto l'aereo, senza oggetti, m
Deck deck;
NegG neg_g;                              // olio e carburante in volo rovescio o a g nulli
bool ffb_asked = false;                  // DCS ha chiesto il centro della barra: c'e' una barra a ritorno di forza
bool shaker_on = false;
GearTouch gear_touch;
Vibration vib;
RainFeed rain;                           // precipitazione da DCS, 0 finche' non arriva un dato valido
double rain_told = -1; int rain_lines = 0;      // per il registro

void engine_start(int k) {
    Engine& g = model.e[k];
    model.c.condition[k] = true; model.c.shut[k] = false;
    if (g.running || !(fuel > 1.0 || unlimited_fuel)) return;
    if (wow.on || (pos_y - surface_h < WeightOnWheel::AGL && model.out.V < 20.0)) model.start(k, true); else air_key[k] = true;    // la seconda condizione se manca il segnale delle gambe
}
void engine_stop(int k) { model.c.condition[k] = false; model.c.shut[k] = wow.on; model.abort(k); air_key[k] = false; }      // a terra FUEL SHUT-OFF, in volo bandiera [ND 3-16, 5-9]
void engines_running(bool run) {
    for (int k = 0; k < 2; k++) {
        model.c.condition[k] = run; model.c.shut[k] = !run; model.c.to_land[k] = true; model.c.throttle[k] = thr_axis[k]; air_key[k] = false;
        model.set_running(k, run);
    }
}
void flap_step(int d) {
    double t = model.c.flap_target;
    int i = t < 10 ? 0 : (t < 30 ? 1 : 2);
    i = std::max(0, std::min(2, i + d));
    model.c.flap_target = i * 20.0;
}

// ---- parametri dell'abitacolo (pilotano gli argomenti del modello tramite mainpanel_init.lua)
typedef void* (*PFN_GET_HANDLE)(const char*);
typedef void (*PFN_UPDATE_NUMBER)(void*, double);
PFN_GET_HANDLE get_handle = nullptr;
PFN_UPDATE_NUMBER update_number = nullptr;
bool cockpit_tried = false;
const char* PNAME[] = {"OV10_ASI", "OV10_ALT100", "OV10_ALT1000", "OV10_VSI", "OV10_ADI_PITCH", "OV10_ADI_BANK", "OV10_HSI", "OV10_RALT",
                       "OV10_TQ_L", "OV10_TQ_R", "OV10_RPM_L", "OV10_RPM_R", "OV10_EGT_L", "OV10_EGT_R", "OV10_AOA", "OV10_TRIM_E",
                       "OV10_OIL_L", "OV10_OIL_R", "OV10_FUEL", "OV10_TURN", "OV10_G", "OV10_FLAPS", "OV10_GEAR_LEVER",
                       "OV10_STICK_PITCH", "OV10_STICK_ROLL", "OV10_THROTTLE_L", "OV10_THROTTLE_R", "OV10_COND_L", "OV10_COND_R", "OV10_PEDALS",
                       "OV10_TRIGGER", "OV10_PICKLE", "OV10_HAT_PITCH", "OV10_HAT_ROLL", "OV10_BRAKE_L", "OV10_BRAKE_R",
                       "OV10_ALT10K", "OV10_RPM1_L", "OV10_RPM1_R", "OV10_GEAR_IND", "OV10_WOW", "OV10_AOA_UNITS", "OV10_NWS", "OV10_SHAKER", "OV10_PARK_SET",
                       "OV10_GEAR_POS", "OV10_CANOPY", "OV10_VOLT", "OV10_TONE_TIT", "OV10_BUS_BAT", "OV10_BUS_MAIN", "OV10_BUS_PRI", "OV10_BUS_SEC", "OV10_BUS_MON", "OV10_BUS_ARM", "OV10_BUS_ACP", "OV10_BUS_ACM",
                       "OV10_SLIP", "OV10_OAT", "OV10_GMAX", "OV10_GMIN", "OV10_AMP", "OV10_STBY_COMP", "OV10_RALT_BUG", "OV10_L_RALT", "OV10_RALT_FLAG", "OV10_ADI_FLAG", "OV10_AOA_FLAG", "OV10_IDX_SLOW", "OV10_IDX_ON", "OV10_IDX_FAST", "OV10_LT_CONS", "OV10_LT_INST", "OV10_LT_FLT", "OV10_LT_FLOOD", "OV10_LT_HIGH", "OV10_LT_RCONS", "OV10_LT_RINST", "OV10_LT_SCOMP", "OV10_LT_DIM", "OV10_FM_SYS", "OV10_CREAK", "OV10_CRACK", "OV10_COMP_ANN", "OV10_PROP_L", "OV10_PROP_R", "OV10_DOOR_FR", "OV10_DOOR_FL", "OV10_DOOR_RR", "OV10_DOOR_RL", "OV10_ALT_FLAG", "OV10_DOOR_OFF", "OV10_DOOR_GROUND"};
enum { P_ASI, P_ALT100, P_ALT1000, P_VSI, P_ADI_PITCH, P_ADI_BANK, P_HSI, P_RALT, P_TQ_L, P_TQ_R, P_RPM_L, P_RPM_R, P_EGT_L, P_EGT_R,
       P_AOA, P_TRIM_E, P_OIL_L, P_OIL_R, P_FUEL, P_TURN, P_G, P_FLAPS, P_GEAR_LEVER, P_STICK_PITCH, P_STICK_ROLL,
       P_THROTTLE_L, P_THROTTLE_R, P_COND_L, P_COND_R, P_PEDALS, P_TRIGGER, P_PICKLE, P_HAT_PITCH, P_HAT_ROLL, P_BRAKE_L, P_BRAKE_R, P_ALT10K, P_RPM1_L, P_RPM1_R, P_GEAR_IND, P_WOW, P_AOA_UNITS, P_NWS, P_SHAKER, P_PARK_SET,
       P_GEAR_POS, P_CANOPY, P_VOLT, P_TONE_TIT, P_BUS, P_SLIP = P_BUS + 8, P_OAT, P_GMAX, P_GMIN, P_AMP, P_STBY_COMP, P_RALT_BUG, P_L_RALT, P_RALT_FLAG, P_ADI_FLAG, P_AOA_FLAG, P_IDX_SLOW, P_IDX_ON, P_IDX_FAST, P_LT_CONS, P_LT_INST, P_LT_FLT, P_LT_FLOOD, P_LT_HIGH, P_LT_RCONS, P_LT_RINST, P_LT_SCOMP, P_LT_DIM, P_FM_SYS, P_CREAK, P_CRACK, P_COMP_ANN, P_PROP_L, P_PROP_R, P_DOOR_FR, P_DOOR_FL, P_DOOR_RR, P_DOOR_RL, P_ALT_FLAG, P_DOOR_OFF, P_DOOR_GROUND, P_COUNT };
// tasti dell'impugnatura (solo aspetto): i comandi li eseguono weapon_system.lua e il trim qui sotto
double grip_trigger = 0, grip_pickle = 0;
Panel panel;
Compass compass;
WetCompass wet;
Gust gust;                               // raffiche distribuite e stallo non simmetrico: logica in ov10_gust.h e ov10_stall.h
GustIn gust_in;
StallAsym asym;
Variometer vario;
wind_vector_field_component wind_pt[4] = {};
bool wind_ok = false; int wind_said = 0; double wind_body[3] = {};
double f_right = 0, f_fwd = 0;           // forza specifica verso destra e in avanti, g
void* handle[P_COUNT] = {};
// suoni e vibrazioni: scritti per sound_system.lua, gli ultimi due letti da weapon_system.lua
const char* SNAME[] = {"OV10_SND_ROLL", "OV10_SND_TOUCH", "OV10_SND_TOUCH_V", "OV10_SND_START_L", "OV10_SND_START_R", "OV10_SND_IGN_L", "OV10_SND_IGN_R", "OV10_SND_LIT_L", "OV10_SND_LIT_R",
                       "OV10_SND_BUFFET", "OV10_SND_RAIN", "OV10_SND_GUNS", "OV10_SND_ROCKETS"};
enum { N_ROLL, N_TOUCH, N_TOUCH_V, N_START, N_IGN = N_START + 2, N_LIT = N_IGN + 2, N_BUFFET = N_LIT + 2, N_RAIN, N_GUNS, N_ROCKETS, N_COUNT };
void* h_snd[N_COUNT] = {};
typedef bool (*PFN_READ_NUMBER)(const void* handle, double& res, bool interpolated);
PFN_READ_NUMBER read_raw = nullptr;
bool read_number(void* h, double& v, bool interp) { double x = 0; if (!h || !read_raw || !read_raw(h, x, interp) || !finite(x)) return false; v = x; return true; }
void* h_sw[S_COUNT] = {};
void *h_stores_di = nullptr, *h_stores_di_y = nullptr;
const int D_COUNT = 19;
const char* DNAME[D_COUNT] = {"OV10_DMG_PITOT", "OV10_DMG_AOA", "OV10_DMG_GYRO", "OV10_DMG_FLIR", "OV10_DMG_UHF", "OV10_DMG_TACAN", "OV10_DMG_COMPASS", "OV10_DMG_INV3", "OV10_DMG_OXY", "OV10_DMG_LAMP",
                         "OV10_DMG_GUN_L", "OV10_DMG_GUN_R", "OV10_DMG_PILOT", "OV10_DMG_OBS", "OV10_DMG_SMOKE",
                         "OV10_DMG_FM1", "OV10_DMG_FM2", "OV10_DMG_HF", "OV10_DMG_IFF"};      // gli ultimi quattro nell'ordine di K_FM1..K_IFF
const Part DPART[10] = {K_PITOT, K_AOA, K_GYRO, K_FLIR, K_UHF, K_TACAN, K_COMPASS, K_INV3, K_OXY, K_LAMP};
void* h_dmg[D_COUNT] = {};
void* h_baro = nullptr;
void* h_wing_pylons = nullptr;
void* h_flir_az = nullptr;
void* h_flir_el = nullptr;
void* h_flir_mode = nullptr;
void *h_lamp[L_COUNT] = {}, *h_flir_plt = nullptr, *h_flir_lasing = nullptr, *h_flir_inhib = nullptr, *h_iff_caut = nullptr;
Lights lights;
bool lights_test = false;
const int AUX_ST[3] = {5, 2, 6};     // stazioni dei serbatoi sinistro, centrale, destro: piloni 6, 3, 7 di OV-10D.lua contati da 0, come nell'A-4E-C

void cockpit_init() {
    cockpit_tried = true;
    HMODULE h = GetModuleHandleA("CockpitBase.dll");
    if (!h) return;
    get_handle = (PFN_GET_HANDLE)GetProcAddress(h, "ed_cockpit_get_parameter_handle");
    update_number = (PFN_UPDATE_NUMBER)GetProcAddress(h, "ed_cockpit_update_parameter_with_number");
    if (!get_handle || !update_number) { get_handle = nullptr; return; }
    for (int i = 0; i < P_COUNT; i++) handle[i] = get_handle(PNAME[i]);
    // indice di resistenza dei carichi, scritto da Cockpit/Scripts/Systems/weapon_system.lua
    read_raw = (PFN_READ_NUMBER)GetProcAddress(h, "ed_cockpit_parameter_value_to_number");
    h_stores_di = get_handle("OV10_STORES_DI"); h_stores_di_y = get_handle("OV10_STORES_DI_Y");
    for (int i = 0; i < D_COUNT; i++) h_dmg[i] = get_handle(DNAME[i]);
    for (int i = 0; i < S_COUNT; i++) h_sw[i] = get_handle(SWNAME[i]);
    for (int i = 0; i < N_COUNT; i++) h_snd[i] = get_handle(SNAME[i]);
    if (h_sw[S_ALIVE]) update_number(h_sw[S_ALIVE], 0);         // resta dalla missione di prima: lo riscrive SYSTEMS a ogni update() [contratto 1.5]
    if (h_sw[S_MAG_OK]) update_number(h_sw[S_MAG_OK], 0);       // idem: lo riscrive NAVCOM
    h_wing_pylons = get_handle("OV10_WING_PYLONS"); h_baro = get_handle("OV10_BARO");
    h_flir_az = get_handle("OV10_FLIR_AZ_N");
    h_flir_el = get_handle("OV10_FLIR_EL_N"); h_flir_mode = get_handle("OV10_SW_FLIR_MODE");
    h_flir_plt = get_handle("OV10_FLIR_PLT"); h_flir_lasing = get_handle("OV10_FLIR_LASING"); h_flir_inhib = get_handle("OV10_FLIR_INHIB");
    h_iff_caut = get_handle("OV10_IFF_CAUT");                   // scritto da Systems/iff_panel.lua
    int n = 0;
#define X(name) h_lamp[n++] = get_handle("OV10_L_" #name);
    OV10_LAMPS(X)
#undef X
}
void put(int i, double v) { if (handle[i]) update_number(handle[i], v); }

// spie: raccoglie lo stato, la logica sta in ov10_lights.h
void lamps_update(double dt) {
    LightsIn i;
    i.door = cargo.pos > 0;
    for (int k = 0; k < 2; k++) {
        const Engine& g = model.e[k];
        i.to_land[k] = model.c.to_land[k]; i.condition[k] = model.c.condition[k]; i.ign[k] = g.ign; i.gen[k] = elec.gen[k];
        i.throttle[k] = thr_axis[k]; i.rpm[k] = g.rpm; i.tit[k] = gauges.tit[k]; i.torque_lbft[k] = g.torque_ind;
    }
    i.gear = model.gear; i.gear_down = handle_down(); i.ground = wow.on; i.flap = model.flap; i.flap_target = model.c.flap_target;
    i.fuel_lb = unlimited_fuel ? 1600.0 : fuel / 0.45359237; i.trim_roll = model.c.trim_roll; i.trim_yaw = model.c.trim_yaw;
    for (int k = 0; k < 3; k++) i.aux[k] = aux_fuel.lamp[k];
    i.main = elec.main; i.pri = elec.pri; i.bat = elec.bat; i.acp = elec.acp;
    auto flag = [](void* h) { double v = 0; return read_number(h, v, false) && v > 0.5; };
    i.flir_pilot = flag(h_flir_plt); i.lasing = flag(h_flir_lasing); i.inhib = flag(h_flir_inhib); i.iff = flag(h_iff_caut);
    for (int k = 0; k < 2; k++) { i.fire[k] = damage.fire_lamp(k); i.chip[k] = damage.wear[k] > 0.1; }      // metallo nell'olio dopo qualche secondo a secco [STIMA]
    i.boost_fail = damage.boost_fail; i.hyd_fail = damage.hyd_out(); i.steer = steer_button;
    i.test = lights_test || (sw_alive && (sw[S_LTS_TEST] > 0.5 || sw[S_R_LTS_TEST] > 0.5));        // la prova posteriore accende anche le spie davanti: hanno lo stesso argomento
    lights.step(i, dt);
    // spie da premere [ND 1-31, 3-8] e prova FIRE DET; quelle gialle e verdi si attenuano con la manopola INSTRUMENTS accesa [ND 1-35]
    if (sw_alive) {
        const int ptt[4] = {L_PUMP, L_HYDP, L_TRIM_R, L_TRIM_A};
        for (int k = 0; k < 4; k++) if (sw[S_PTT_PUMP + k] > 0.5 && elec.pri) lights.out[ptt[k]] = 1;
        if (sw[S_LTS_TEST] < -0.5 && elec.main) lights.out[L_FIRE_L] = lights.out[L_FIRE_R] = 1;
    }
    for (int k = 0; k < L_COUNT; k++) {
        const bool red = k == L_WHEELS || k == L_TIT_L || k == L_TIT_R || k == L_FIRE_L || k == L_FIRE_R || k == L_FEED || k == L_GEAR;   // come i vetri di cockpit_front.py
        if (h_lamp[k]) update_number(h_lamp[k], lights.out[k] * (red ? 1.0 : panel.dim));
    }
}

// strumenti minori e luci interne: la logica sta in ov10_panel.h
void panel_update(double dt, double au) {
    PanelIn i;
    if (sw_alive) {
        i.consoles = sw[S_CONSOLES]; i.instruments = sw[S_INSTRUMENTS]; i.flt = sw[S_FLT_INSTR]; i.flood = sw[S_FLOOD]; i.high = sw[S_HIGH_INT];
        i.r_consoles = sw[S_R_CONSOLES]; i.r_instr = sw[S_R_INSTR]; i.scomp = sw[S_STBY_COMP]; i.indexer = sw[S_INDEXER]; i.ralt_knob = sw[S_RALT_KNOB];
        i.gage_sel = sw[S_GAGE_SEL]; i.am_sel = sw[S_AM_SEL]; i.gage_test = sw[S_GAGE_TEST] > 0.5; i.g_reset = sw[S_G_RESET] > 0.5; i.ralt_test = sw[S_RALT_TEST] > 0.5; i.gyro_erect = sw[S_GYRO_ERECT] > 0.5;
    }
    i.main = elec.main; i.pri = elec.pri; i.acp = elec.acp; i.gen[0] = elec.gen[0]; i.gen[1] = elec.gen[1]; i.charge = elec.charge; i.surge = elec.surge;
    i.pitot = swv(S_PITOT, 0) > 0.5 && !wow.on && elec.pri; i.ralt_warm = born_hot;
    i.temp_c = atm_t - 273.15; i.ny = ny; i.f_right = f_right; i.f_up = ny; i.aoa = au;
    i.ralt_ft = (pos_y - surface_h - 1.9) / 0.3048;
    i.fuel_lb = fuel / 0.45359237; i.ctr_ext_lb = ext_fuel[AUX_ST[1]] / 0.45359237;
    i.gear_locked = model.gear > 0.999; i.wow = wow.on; i.hyd_pump = lights.out[L_PUMP] > 0;
    double v = 0; i.flir = read_number(h_flir_mode, v, false) && v > 0.1;
    panel.step(i, dt);
    const Panel& p = panel;
    put(P_SLIP, p.slip); put(P_OAT, p.oat); put(P_GMAX, Panel::g_dial(p.gmax)); put(P_GMIN, Panel::g_dial(p.gmin)); put(P_AMP, p.amp);
    put(P_RALT, p.ralt); put(P_RALT_BUG, p.bug); put(P_L_RALT, p.ralt_low); put(P_RALT_FLAG, p.ralt_flag); put(P_ADI_FLAG, p.adi_flag); put(P_AOA_FLAG, p.aoa_flag);
    for (int k = 0; k < 3; k++) put(P_IDX_SLOW + k, p.idx[k]);
    const double lt[9] = {p.cons, p.inst, p.flt, p.flood, p.high, p.rcons, p.rinst, p.scomp, p.dim};
    for (int k = 0; k < 9; k++) put(P_LT_CONS + k, lt[k]);
    put(P_FUEL, clampd(p.fuel / 1800.0, 0, 1));                            // quadrante 0..18 x 100 lb
}

void switches_read() {
    if (get_handle && read_raw)
        for (int i = 0; i < S_COUNT; i++) { double v = 0; if (read_number(h_sw[i], v, false)) sw[i] = v; }
    sw_alive = sw[S_ALIVE] >= 0.5;
}
// traduce gli interruttori in comandi del nucleo, con le barre di questo passo
void switches_apply() {
    Controls& c = model.c;
    c.main_bus = elec.main; c.hyd_power = elec.pri;
    for (int k = 0; k < 3; k++) {        // serbatoio sganciato: il parametro passa da 1 a 0. DCS toglie da solo la massa del carico [DA VERIFICARE col registro]
        const double now = sw[S_TANK_L + k];
        const int st = AUX_ST[k];
        if (tank_was[k] > 0.5 && now < 0.5) ext_fuel[st] = ext_given[st] = mass_prev[st + 1] = 0;
        tank_was[k] = now;
    }
    for (int k = 0; k < 2; k++) {
        if (model.e[k].running) air_key[k] = false;
        c.air_start[k] = air_key[k] ? 1 : 0; c.fuel_sov[k] = false;
        c.props[k] = sw_alive ? sw[S_PROPS_L + k] > 0.5 : model.e[k].running ? model.e[k].lock : !c.condition[k] && model.e[k].rpm > 0.002;      // senza abitacolo cliccabile lo fa la DLL
        if (!sw_alive) { sov[k] = false; continue; }
        const double cond = sw[S_COND_L + k], st = sw[S_START_L + k];
        c.condition[k] = cond > 0.5; c.to_land[k] = cond > 0.83; c.shut[k] = cond > 0.17 && cond <= 0.5;      // .333 FUEL SHUT-OFF, 0 FEATHER & FUEL SHUT-OFF
        if (elec.main && sw[S_AIR_L + k] > 0.5) c.air_start[k] = 1; else if (elec.main && sw[S_AIR_L + k] < -0.5) c.air_start[k] = -1;
        if (elec.main) sov[k] = sw[S_SOV_L + k] > 0.5;
        c.fuel_sov[k] = sov[k];
        if (st > 0.5 && start_was[k] <= 0.5) model.start(k);
        if (st < -0.5) model.abort(k);
        start_was[k] = st;
    }
    c.yaw_test = sw_alive && sw[S_YAW] < -0.5;
    c.yaw_damper = (swv(S_YAW, 1) > 0.5 || c.yaw_test) && elec.mon && elec.acm;                  // barre monitor in c.c. e in c.a. [ND FO-2]
    c.alt_flap = 0;
    c.bleed_heat = sw_alive && (sw[S_BLEED_L] > 0.5 || sw[S_BLEED_R] > 0.5) ? sw[S_TEMP] : 0;
    if (sw_alive) {
        c.gear_down = gear_command(sw[S_GEAR] > 0.5, wow.on, model.gear);
        c.flap_target = flap_command(sw[S_FLAP], elec.pri, model.flap);
        if (elec.pri && sw[S_FLAP] > 0.2 && sw[S_FLAP] < 0.5 && std::fabs(sw[S_ALTF]) > 0.5) c.alt_flap = sw[S_ALTF];      // ALT FLAPS vale solo con la leva su HOLD [ND 1-31]
    }
    if (sw_alive && elec.pri) {
        const bool norm = sw[S_TRIM_SEL] > 0.5;                                  // TRIM SELECT: NORM cloche e interruttore 215, ALT leve 216, 217, 220
        if (norm) { if (std::fabs(sw[S_RUD]) > 0.5) trim_r.press(sw[S_RUD]); }
        else {
            if (std::fabs(sw[S_ALT_ELEV]) > 0.5) trim_e.press(-sw[S_ALT_ELEV]);  // +1 = muso giu'
            if (std::fabs(sw[S_ALT_AIL]) > 0.5) trim_a.press(sw[S_ALT_AIL]);
            if (std::fabs(sw[S_ALT_RUD]) > 0.5) trim_r.press(sw[S_ALT_RUD]);
        }
    }
}

void electric_update(double dt) {
    ElecIn i;
    i.battery = swv(S_BATT, 0); i.inst = swv(S_INST, 1); i.master_arm = sw[S_ARM] > 0.5; i.handle_down = handle_down(); i.ground = wow.on;
    for (int k = 0; k < 2; k++) { i.gen[k] = swv(S_GEN_L + k, 0); i.air[k] = sw_alive ? sw[S_AIR_L + k] : 0; i.rpm[k] = model.e[k].rpm; i.starter[k] = model.e[k].starter; }
    for (int k = 0; k < 2; k++) { i.gen_ok[k] = !damage.bad(K_GEN_L + k); i.inv_ok[k] = !damage.bad(K_INV1 + k); i.cell_ok[k] = !damage.bad(K_BATT_L + k); }
    elec.step(i, dt);
    if (sw_alive) return;
    // senza il dispositivo SYSTEMS tutto e' alimentato: il tasto d'avviamento funziona sempre [contratto 1.5]
    elec.bat = elec.main = elec.pri = elec.sec = elec.mon = true; elec.acp = i.inv_ok[0]; elec.acm = i.inv_ok[1];
    elec.arm = i.master_arm && !i.handle_down;
    if (elec.volt < 1) elec.volt = 24;
}
// angolo d'attacco mostrato: la sonda colpita (ND fig. 1-1 n. 24) si incastra dov'e'. L'avviso di stallo ha un rilevatore suo sull'ala [ND 1-35] e continua
double aoa_seen() { return aoa_vane.units(); }
// strumenti che dipendono dalle barre: la logica sta in ov10_systems.h
void gauges_update(double dt) {
    GaugeIn i;
    i.bat = elec.bat; i.pri = elec.pri; i.acp = elec.acp; i.gyro_erect = sw_alive && sw[S_GYRO_ERECT] > 0.5;
    for (int k = 0; k < 2; k++) { const Engine& g = model.e[k]; i.running[k] = g.running; i.air_on[k] = model.c.air_start[k] > 0; i.tit[k] = g.egt; i.oil[k] = damage.oil_psi(k, g.rpm) * neg_g.oil(k); i.tq[k] = g.torque_ind; }
    i.aoa = aoa_seen(); i.turn = clampd(omega.z / (6.0 * D2R), -1, 1); i.trim = model.c.trim_pitch; i.flaps = model.flap; i.gear = model.gear;
    i.pitch = pitch_ang; i.bank = roll_ang;
    if (damage.bad(K_GYRO)) { i.pitch = clampd(i.pitch + topple.pitch, -PI / 2, PI / 2); i.bank = std::remainder(i.bank + topple.bank, 2 * PI); }
    gauges.step(i, dt);
}
// rosa della BDHI e bussola di riserva: la logica sta in ov10_compass.h. Senza la declinazione di navcom.lua segnano la prua della griglia
void compass_update(double dt) {
    CompassIn i;
    i.known = sw[S_MAG_OK] > 0.5; i.grid = -yaw_ang; i.var = sw[S_MAG_VAR] * D2R; i.lat = sw[S_MAG_LAT] * D2R;
    i.power = elec.acp; i.ok = !damage.bad(K_COMPASS); i.slaved = !i.known || sw[S_COMP_SLAVE] > 0.5; i.set = i.known ? sw[S_COMP_SET] : 0;
    compass.step(i, dt);
    WetIn w;
    w.mag = i.grid - (i.known ? i.var : 0); w.pitch = pitch_ang; w.bank = roll_ang; w.dip = i.known ? sw[S_MAG_DIP] * D2R : 0; w.fx = f_fwd; w.fy = f_right; w.fz = ny;
    wet.step(w, dt);
    put(P_HSI, compass.hdg / (2 * PI)); put(P_COMP_ANN, compass.ann); put(P_STBY_COMP, wet.hdg / (2 * PI));
}

// barra disegnata: segue l'equilibratore, trim compreso ("including the stick" [ND 1-28]); a cavi tagliati segue la mano
double stick_pos() {
    if (!model.h.tail_ctl || !OV10_STICK_FORCE) return model.c.pitch;
    return model.d_elev < 0 ? -model.d_elev / geo::ELEV_UP : -model.d_elev / geo::ELEV_DN;
}
void cockpit_update(double dt) {
    if (!get_handle) return;
    const double ias = indicated_kt();
    gauges_update(dt); compass_update(dt);
    const Gauges& n = gauges;
    double inhg = 0; read_number(h_baro, inhg, false);          // regolazione scritta da navcom.lua
    const double alt_ft = baro_alt_ft(atm_p, inhg);
    put(P_ASI, clampd((pitot.step(ias, atm_p, damage.hurt[K_PITOT], dt) - 40.0) / 360.0, 0, 1));                      // scala reale 40..400 kt [NATOPS 1-29]
    const AltDrums ad = alt_drums(alt_ft);
    put(P_ALT_FLAG, elec.acp ? 0.0 : 1.0);                                  // "code OFF": encoder senza corrente alternata [ND 7-15]. Barra PRIMARIA: STIMA, FO-2 e i fusibili non lo nominano
    put(P_ALT100, ad.hundreds); put(P_ALT1000, ad.thousands); put(P_ALT10K, ad.ten_thousands);
    put(P_VSI, clampd(vario.step(pressure_alt_ft(atm_p), atm_p, dt) / 6000.0, -1, 1));
    put(P_ADI_PITCH, clampd(n.pitch / (PI / 2), -1, 1));
    put(P_ADI_BANK, clampd(n.bank / PI, -1, 1));
    if (read_raw && h_stores_di) {
        double di = 0;
        if (read_number(h_stores_di, di, false)) model.c.stores_di = clampd(di, 0, 400);
        if (h_stores_di_y && read_number(h_stores_di_y, di, false)) model.c.stores_di_y = clampd(di, -2000, 2000);     // indice x m, + a destra
        if (h_wing_pylons && read_number(h_wing_pylons, di, false)) wing_pylons = di;
        if (h_flir_az && read_number(h_flir_az, di, false)) turret_az = clampd(di, -1, 1);     // scritti da Systems/flir.lua
        if (h_flir_el && read_number(h_flir_el, di, false)) turret_el = clampd(di, -1, 1);
    }
    for (int k = 0; k < 2; k++) {
        const Engine& g = model.e[k];
        put(P_TQ_L + k, clampd(n.tq[k] / TQ_DIAL, 0, 1));                  // quadrante: A 0..2500 lb*ft, D 0..3500 lb*ft
        put(P_RPM_L + k, clampd(g.rpm / 1.2, 0, 1));                          // quadrante 0..120 %
        put(P_RPM1_L + k, std::fmod(std::max(g.rpm, 0.0) * 10.0, 1.0));         // quadrantino: un giro ogni 10 %
        put(P_EGT_L + k, clampd(n.tit[k] / 1200.0, 0, 1));                       // scarico sotto il 50% dei giri, ingresso turbina sopra, 0..1200 C
        put(P_OIL_L + k, clampd(n.oil[k] / 200.0, 0, 1));          // scala 0..200 psi
        put(P_THROTTLE_L + k, thr_axis[k]);
        put(P_PROP_L + k, model.e[k].lock ? 1.0 : !model.e[k].running && model.e[k].feather > 0.3 ? 2.0 : 0.0);      // 1 sui blocchi di passo piatto, 2 in bandiera a motore spento
        put(P_COND_L + k, !model.c.condition[k] ? 0.0 : model.c.to_land[k] ? 1.0 : 0.5);   // 1 T.O./LAND, 0.5 NORMAL FLIGHT, 0 arresto
    }
    put(P_TURN, n.turn);
    put(P_G, clampd((ny + 4.0) / 14.0, 0, 1));                             // scala -4..10 g
    const double au = aoa_seen();
    put(P_AOA, n.aoa / 30.0); put(P_AOA_UNITS, au);
    put(P_NWS, steer_button ? 1.0 : 0.0);
    put(P_SHAKER, shaker_on ? 1.0 : 0.0);
    put(P_PARK_SET, park.held > 0 ? 1.0 : 0.0);
    put(P_TRIM_E, clampd(n.trim / 0.5, -1, 1));
    put(P_FLAPS, n.flaps / geo::FLAP_MAX);
    put(P_GEAR_IND, n.gear);                                               // finestrelle: UP, tratteggio in corsa o senza corrente, DN
    put(P_WOW, wow.on ? 1.0 : 0.0); put(P_CREAK, overstress.creak); put(P_CRACK, cracks);
    put(P_GEAR_LEVER, handle_down() ? 1.0 : 0.0); put(P_FM_SYS, 1.0);
    put(P_STICK_PITCH, stick_pos());
    put(P_STICK_ROLL, model.c.roll);
    put(P_PEDALS, clampd(model.c.yaw + (shaker_on ? 0.03 * std::sin(shake_t * 2 * PI * 12) : 0), -1, 1));     // scuotitore dei pedali, 12 Hz e 3% [STIMA]
    put(P_BRAKE_L, brake[0]); put(P_BRAKE_R, brake[1]);
    put(P_GEAR_POS, model.gear); put(P_CANOPY, canopy.pos()); for (int k = 0; k < 4; k++) put(P_DOOR_FR + k, canopy.d[k].pos); put(P_DOOR_OFF, cargo.removed ? 1.0 : 0.0); put(P_DOOR_GROUND, door_ground(wow.on, pos_y - surface_h, surf_speed) ? 1.0 : 0.0); put(P_VOLT, elec.volt / 30.0);
    const bool bus[8] = {elec.bat, elec.main, elec.pri, elec.sec, elec.mon, elec.arm, elec.acp, elec.acm};
    for (int k = 0; k < 8; k++) put(P_BUS + k, bus[k] ? 1.0 : 0.0);
    put(P_TRIGGER, grip_trigger);
    put(P_PICKLE, grip_pickle);
    put(P_HAT_PITCH, trim_e.active());
    put(P_HAT_ROLL, trim_a.active());
    for (int k = 0; k < D_COUNT; k++) if (h_dmg[k]) {                           // contratto dei danni, cap. 3; stesso ordine di DNAME
        const double x = k < 10 ? (damage.bad(DPART[k]) ? 1.0 : 0.0) : k < 12 ? (damage.bad(K_GUN_L + k - 10) ? 1.0 : 0.0) : k < 14 ? damage.wound(k - 12) : k < 15 ? damage.smoke : damage.bad(K_FM1 + k - 15) ? 1.0 : 0.0;
        update_number(h_dmg[k], x);
    }
    lamps_update(dt);
    panel_update(dt, au);
    put(P_TONE_TIT, elec.main && (lights.out[L_TIT_L] > 0 || lights.out[L_TIT_R] > 0) ? 1.0 : 0.0);     // anche in prova luci [ND 1-15]
}

}  // namespace

// ------------------------------------------------------------------ forze
void ed_fm_add_local_force(double& x, double& y, double& z, double& pos_x, double& pos_y_, double& pos_z) {
    x = force.x; y = -force.z; z = force.y;
    pos_x = cg.x; pos_y_ = -cg.z; pos_z = cg.y;
}
void ed_fm_add_global_force(double&, double&, double&, double&, double&, double&) {}
void ed_fm_add_local_moment(double& x, double& y, double& z) { x = moment.x; y = -moment.z; z = moment.y; }
void ed_fm_add_global_moment(double&, double&, double&) {}

static void dbg_step(double dt);
static void dbg_input(int command, float value);
static void dbg_state(double dt);
static void dbg_event(const char* fmt, ...);
// Un NaN di DCS o di un asse resterebbe nei filtri per tutto il volo: all'ingresso si scarta e vale l'ultimo valore buono
static int n_bad = 0;                                                      // righe nel registro, al massimo 20 per missione
template <class... T> static bool reject(const char* who, T... v) {
    if (finite((double)v...)) return false;
    if (n_bad++ < 20) dbg_event("VALORE NON FINITO scartato: %s", who);
    return true;
}
static bool model_finite(const Model& m) {
    const Result& o = m.out;
    bool ok = finite(o.F.x, o.F.y, o.F.z, o.M.x, o.M.y, o.M.z) && finite(o.alpha, o.beta, o.V, o.CL, o.CD, o.stall, o.cl_ratio)
        && finite(m.flap, m.gear, m.d_elev, m.d_ail, m.d_rud, m.spoiler[0], m.spoiler[1], m.yaw_rate, m.yaw_lp, m.eps_f, m.stick_r, m.rud_f);
    for (const Engine& g : m.e) ok = ok && finite(g.egt, g.sov_t, g.torque_ind, g.frac, g.power, g.thrust, g.vi, g.rpm, g.fuel_flow, g.torque, g.phase, g.pitch, g.feather, g.over, g.use, g.brake, g.made, g.spin);
    return ok;
}
static const double FIRE_SCALE = 1.5;                                      // [STIMA]
// Seme dei guasti: diverso a ogni missione; le prove lo fissano con la variabile d'ambiente OV10_DMG_SEED
static unsigned long long damage_seed() {
    char s[32]; const DWORD n = GetEnvironmentVariableA("OV10_DMG_SEED", s, sizeof s);
    if (n > 0 && n < sizeof s) return strtoull(s, nullptr, 10);
    LARGE_INTEGER t; QueryPerformanceCounter(&t); return (unsigned long long)t.QuadPart;
}
// quel che gira attorno a Damage torna nuovo: riparazione e missione nuova
static void damage_fresh() {
    overstress.reset(); flap_over = FlapOver(); overspeed = Overspeed(); crash = Crash(); trail.own = 1; cracks = 0; pitot = PitotFault(); topple = Topple(); aoa_vane = AoaVane(); tanks.gone[0] = tanks.gone[1] = false;
    for (double& x : seen) x = 0;
}
// guasti e incendi di questo passo; vale lo stato dei motori del passo prima
static void damage_update(double dt) {
    DamageIn i;
    for (int k = 0; k < 2; k++) {
        const Engine& g = model.e[k];
        i.running[k] = g.running; i.lit[k] = g.lit; i.sov[k] = model.c.fuel_sov[k]; i.rpm[k] = g.rpm; i.egt[k] = g.egt; i.bleed[k] = swv(S_BLEED_L + k, 1) > 0.5;
    }
    i.gear = model.gear; i.has_fuel = env.has_fuel; i.immortal = immortal;
    for (int k = 0; k < 2; k++) for (int j = 0; j < 2; j++) i.wet[k][j] = tanks.q[k][j] > 0.1;
    damage.step(i, dt);
    topple.step(damage.bad(K_GYRO), dt);
    if (!damage.bad(K_AOA)) aoa_vane.step(model.out.alpha / D2R, v_air.x / KT, dt);
    for (int p = 0; p < K_COUNT; p++) if (damage.hurt[p] > seen[p]) { seen[p] = damage.hurt[p]; dbg_event("GUASTO %s gravita' %.2f", PART_NAME[p], seen[p]); }
    for (int k = 0; k < 2; k++) if (damage.torn(k) && !tanks.gone[k]) {   // con l'ala esterna se ne vanno il suo serbatoio e quello appeso sotto
        const double x = tanks.drop(k); if (!unlimited_fuel) fuel -= x;
        ext_fuel[AUX_ST[2 * k]] = 0;
        dbg_event("ALA ESTERNA %s persa: %.0f kg di carburante", k ? "destra" : "sinistra", x);
    }
}
// raffica distribuita e differenza fra le semiali per questo passo
static void air_update(double dt) {
#if OV10_GUST
    // il vento chiesto a DCS nei quattro punti vale solo se al centro coincide con quello che DCS da' per l'aereo: altrimenti unita' o assi non sono quelli scritti nell'API
    double e = 0; for (int k = 0; k < 3; k++) e = std::max(e, std::fabs(wind_pt[0].wind[k] - wind_body[k]));
    gust_in.field = wind_ok && finite(e) && e < 2.0;
    for (int j = 0; j < 4; j++) for (int k = 0; k < 3; k++) { gust_in.at[j][k] = wind_pt[j].wind[k]; if (!finite(wind_pt[j].wind[k])) gust_in.field = false; }
    gust_in.use = OV10_GUST_FIELD > 1;
    if (wind_ok && !wind_said) { wind_said = 1; dbg_event("VENTO in quattro punti: DCS risponde, scarto al centro %.2f m/s, %s", e, !gust_in.field ? "SCARTATO" : gust_in.use ? "usato" : "solo misurato"); }
    if (gust_in.field && gust.seen_f > 0.2 * gust.seen_t && gust.seen_f > 1e-4 && wind_said < 2) { wind_said = 2; dbg_event("VENTO diverso da punto a punto: scarto fra i punti %.3f m/s, nel tempo %.3f", std::sqrt(gust.seen_f), std::sqrt(gust.seen_t)); }
    wind_ok = false;
    gust_in.V = model.out.V; gust_in.agl = pos_y - surface_h; gust_in.yaw = yaw_ang; gust_in.pitch = pitch_ang; gust_in.roll = roll_ang;
    env.gust = gust.step(gust_in, dt);
#endif
#if OV10_STALL_ASYM
    asym.step(model.out.stall, dt); asym.apply(model);
#endif
}
static double air_shake();
// appoggi, armi e parametri OV10_SND_* [contratto, cap. 5]; la logica sta in ov10_vibration.h
static double snd_guns = 0;
static void sound_update(double dt) {
    const double hit = gear_touch.step(susp_c, pos_y - surface_h, -vs_world, dt);
    if (hit > 0) dbg_event("APPOGGIO %d: %.2f m/s, forza %.2f", gear_touch.count, -vs_world, hit);
    double shots = 0; snd_guns = 0;
    if (get_handle) { read_number(h_snd[N_GUNS], snd_guns, false); read_number(h_snd[N_ROCKETS], shots, false); }
    vib.step(hit, shots, dt);
    if (!get_handle) return;
    auto say = [](int i, double v) { if (h_snd[i]) update_number(h_snd[i], v); };
    say(N_ROLL, gear_touch.any() ? surf_speed / KT / 100.0 : 0.0); say(N_TOUCH, gear_touch.count); say(N_TOUCH_V, gear_touch.force);
    for (int k = 0; k < 2; k++) { const Engine& g = model.e[k]; say(N_START + k, g.starter); say(N_IGN + k, g.ign); say(N_LIT + k, g.lit); }
    say(N_BUFFET, clampd(air_shake() / 0.4, 0, 1));                        // 0.4 = buffet pieno in ov10_cues.h
    say(N_RAIN, rain_on_glass(rain.step(dt), atm_t - 273.15));
}
// Casella "Cargo Door Removed" dell'editor (AddPropAircraft di OV-10D.lua). Due strade, perche' nessun file di DCS dice quali nomi arrivino a ed_fm_set_property_numeric:
// quella e systems.lua (OV10_PROP_DOOR_OFF). Vale una volta per missione: poi il portellone si puo' rimontare
static void door_prop_apply() {
    // stazione 8, finestra di riarmo: conta solo il cambio, cosi' il tasto e la casella restano padroni. In volo non si rimonta niente
    if (const bool s = sw_alive && sw[S_DOOR_STA] > 0.5; sw_alive && s != door_sta && (s || wow.on)) {
        door_sta = s; if (s) cargo.strip(); else cargo.refit();
        dbg_event("PORTELLONE %s dalla finestra di riarmo", s ? "smontato" : "rimontato");
    }
    if (door_prop_done || !(door_prop || (sw_alive && sw[S_DOOR_PROP] > 0.5))) return;
    door_prop_done = true; cargo.strip(); dbg_event("PORTELLONE smontato dall'editor (%s)", door_prop ? "ed_fm_set_property_numeric" : "systems.lua");
}
#if OV10_DEBUG
static char prova[80] = "";      // OV10_PROVA_EVENTI, riletta a ogni partenza da test_event
#endif
// urto col suolo: la logica sta in ov10_crash.h. Le celle rotte arrivano a DCS nello stesso passo, da ed_fm_pop_simulation_event
static void crash_update(double dt) {
    CrashIn i;
    i.agl = pos_y - surface_h; i.yaw = yaw_ang; i.pitch = pitch_ang; i.roll = roll_ang; i.gear = model.gear; i.immortal = immortal; i.wheels = gear_touch.down[1] || gear_touch.down[2];
    for (int k = 0; k < 3; k++) { i.v[k] = vel[k]; i.n[k] = ground_n[k]; }
    for (int k = 0; k < 2; k++) i.rpm[k] = model.e[k].rpm;
#if OV10_DEBUG
    if (!strcmp(prova, "no")) i.immortal = true;      // OV10_PROVA_EVENTI=no: gli urti si scrivono e basta, per vedere che cosa fa DCS da solo (scenari k_schianto_*)
#endif
    const double was = crash.since; const bool stuck[2] = {damage.seized[0], damage.seized[1]};
    const int e = crash.step(i, damage, dt);
    for (int k = 0; k < 2; k++) if (damage.seized[k] && !stuck[k]) { model.e[k].rpm = 0; dbg_event("ELICA %d nel terreno: motore fermo", k + 1); }
    const double v[3] = {v_air.x, -v_air.z, v_air.y};
    for (int k = 0; k < 2; k++) smear[k].step(model.e[k].rpm * geo::PROP_RPM, prop_pitch_arg(model.e[k].pitch, model.e[k].feather), dt);
    trail.step(v, pitch_ang, roll_ang, damage.cell[C_FUSE] <= 0.2, dt);      // a danno 0.8 il fuoco lo mette DCS [g_eventi, 27/12]
#if OV10_DEBUG
    // forza che non viene dall'aria, in g: suolo e ostacoli. MAI VERIFICATA in DCS, per ora solo nel registro
    static double knock = 0, quiet = 0;
    const double w = std::max(mass, 1.0) * 9.80665, gx = f_fwd - force.x / w, gy = ny + force.z / w, gz = f_right - force.y / w, g = std::sqrt(gx * gx + gy * gy + gz * gz);
    knock += (g * 9.80665 - knock / 0.1) * std::min(dt, 0.1); quiet -= dt;      // m/s presi negli ultimi 0.1 s
    if (e == Crash::NONE && knock > 8.6 && quiet <= 0) { quiet = 1; dbg_event("COLPO %.1f m/s in 0.1 s, %.1f g esterni", knock, g); }
    const char* what = e == Crash::TOUCH ? "URTO" : e == Crash::WRECKED ? "DISTRUTTO" : e == Crash::AGAIN ? "DISTRUTTO ma DCS chiama ancora" : crash.since < 5 && std::floor(crash.since * 2) > std::floor(was * 2) ? "DOPO L'URTO" : nullptr;
    if (what) dbg_event("%s%s%s: %s, contro il suolo %.2f m/s, S %.2f, velocita' %.1f, quota %.2f luce %.2f, assetto %.1f %.1f, normale %.2f %.2f %.2f, ruote %d %d, %.1f g esterni", what, crash.why ? " per " : "", crash.why ? crash.why : "",
        crash.hull ? "cellula" : "ruote", std::max(crash.sink, crash.peak), crash.s, crash.speed, i.agl, crash.low, pitch_ang / D2R, roll_ang / D2R, ground_n[0], ground_n[1], ground_n[2], (int)gear_touch.down[1], (int)gear_touch.down[2], g);
#endif
}
void ed_fm_set_property_numeric(const char* name, float value) {
    dbg_event("PROPRIETA' %s = %.3f", name ? name : "?", value);
    if (name && !strcmp(name, "CargoDoorRemoved")) door_prop = value > 0.5f;
}
// ruota orientabile e non comandata: sterzo idraulico senza pressione o corrente [ND 1-28], pulsante rilasciato nel modo vero [ND 1-33], corsa veloce nel modo facile
static bool nose_loose() { return damage.nws_out() || !elec.pri || (steer_real && !steer_button) || nose_free; }

void ed_fm_simulate(double dt) {
    if (reject("dt", dt)) return;
    env.h_wing = std::max(pos_y - surface_h + 0.55, 0.3);
    env.has_fuel = fuel > 0.5 || unlimited_fuel;
    ny_f += (clampd(ny, 0.2, 8.0) - ny_f) * std::min(dt / 0.3, 1.0);       // sotto 0.2 g il flap non cambia piu' [STIMA]
    env.n = ny_f;
    model.c.ground = wow.step(susp_c[1], pos_y - surface_h, dt);
    deck.step(wow.on, surface_h - ground_h, vel[0], vel[2], std::max({brake[0], brake[1], park.held}) > 0.3, dt);
    surf_speed = deck.v[0] == 0 && deck.v[1] == 0 ? ground_speed : deck.speed(vel[0], vel[1], vel[2]);
    env.v_surf = surf_speed; nose_air = wow.on ? 0 : nose_air + dt; nose_free = !steer_real && steer_free(surf_speed / KT, nose_free, nose_air < 2);      // un rimbalzo non lo raddrizza di colpo
    steer_jack.step(steer_deg(model.c.yaw, surf_speed / KT, steer_real, steer_button, wow.on, elec.pri, model.gear), nose_loose(), dt);
    env.p = atm_p; env.t = atm_t;
    if (!cockpit_tried) cockpit_init();
    if (int r = radio_step(dt)) dbg_event("RADIO %s %s", radio_name(), r == 1 ? "accesa" : r == 2 ? "spenta" : r == -1 ? "errore dentro DCS, non riprovo" : "funzioni di DCS non trovate");
    damage_update(dt);
    model.h = damage.health();
    neg_g.step(!wow.on && !immortal, ny, dt);
    for (int k = 0; k < 2; k++) {
        const bool was = model.h.oil[k]; model.h.oil[k] = was && neg_g.oil(k) > 0.05; if (!neg_g.fuel(k) && !unlimited_fuel) model.h.feed[k] = false;
        if (was && !model.h.oil[k] && model.e[k].running && model.e[k].feather <= 0) dbg_event("G NEGATIVI da %.0f s: motore %d senza pressione dell'olio", neg_g.t, k + 1);
    }
    for (int k = 0; k < 2; k++) { model.h.eng[k] *= hot_section[k].left(); model.h.starter[k] = !starter_heat[k].burnt; }
    for (int k = 0; k < 2; k++) { model.h.wing[k] *= 1 - overstress.bent[k]; model.h.wing_out[k] *= 1 - overstress.bent[k]; }      // ala storta: porta meno, l'aereo tira da quella parte
    for (int k = 0; k < 3; k++) if (key_dir[k] != 0 || key_pos[k] != 0) {      // frecce della tastiera: a fondo in 1.5 s, al centro in 0.3 [STIMA]
        key_pos[k] = approach(key_pos[k], key_dir[k], key_dir[k] != 0 ? 1 / 1.5 : 1 / 0.3, dt);
        (k == 0 ? model.c.pitch : k == 1 ? model.c.roll : model.c.yaw) = clampd(axis_v[k] + key_pos[k], -1, 1);
    }
    model.c.trim_in_stick = OV10_FFB && ffb_asked;
    switches_read();
    electric_update(dt);
    switches_apply();
    for (int k = 0; k < 2; k++) {
        const int d = duty[k].step(model.e[k].starter, model.e[k].lit, dt);
        if (d) dbg_event(d == 1 ? "MOTORINO %d: oltre 15 s senza accensione, prova %d" : "MOTORINO %d: pausa troppo corta prima della prova %d", k + 1, duty[k].tries);
    }
    if (sw_alive) canopy.handles({sw[S_LOCK_FR], sw[S_LOCK_FL], sw[S_LOCK_RR], sw[S_LOCK_RL]}, door_ground(wow.on, pos_y - surface_h, surf_speed), indicated_kt());
    wiper.step(swv(S_WIPER, 0), swv(S_WIPER_FAST, 0) > 0.5, elec.pri, dt);
    canopy.step(dt); door_prop_apply();
    { const bool was = cargo.removed; cargo.step(wow.on, surf_speed, dt); if (was != cargo.removed) dbg_event("PORTELLONE %s", cargo.removed ? "smontato" : "rimontato"); }
    if (elec.pri) { trim_e.step(model.c.trim_pitch, dt); trim_a.step(model.c.trim_roll, dt); trim_r.step(model.c.trim_yaw, dt); }      // attuatori sulla barra primaria [ND FO-2]
    park.step(sw_alive ? sw[S_PARK] > 0.5 : park.last, brake[0], brake[1]);
    for (int k = 0; k < 2; k++) {
        Engine& g = model.e[k];
        model.c.rev_side[k] = rev_side[k];
        if (!immortal) {
            if (damage.oil[k] > Damage::OIL_DRY && hot_section[k].step(g.egt, g.running, g.lit && g.starter, dt)) dbg_event("TURBINA %d: %.0f C, dose %.1f, potenza %.2f", k + 1, g.egt, hot_section[k].dose, hot_section[k].left());      // senz'olio ci pensa gia' il grippaggio; col motorino: un riavviamento in volo trova la turbina ancora calda e non e' un avviamento caldo
            if (starter_heat[k].step(g.starter, dt)) dbg_event("MOTORINO %d bruciato", k + 1);
        }
        wheel_brake[k].step(std::max(brake[k], park.held) * damage.brake(k), wow.on ? std::fabs(susp_f[1 + k][1]) : 0, surf_speed, env.t - 273.15, dt, susp_f[1 + k][0]);
        if (!wheel_brake[k].told && wheel_brake[k].fade() < 0.95) { wheel_brake[k].told = true; dbg_event("FRENO %d: %.0f C, efficacia %.2f", k + 1, wheel_brake[k].t, wheel_brake[k].fade()); }
    }
    model.c.reverse = reverse;                                            // il fermo delle leve si toglie solo a terra: past_gate nel nucleo
    for (int k = 0; k < 2; k++) model.c.throttle[k] = thr_axis[k];
    air_update(dt);
    const Model good = model;
    model.step(v_air, omega, cg, env, dt);
    if (!model_finite(model)) { reject("modello", NAN); model = good; model.out.F = model.out.M = Vec(); }     // mai passare NaN a DCS: stato del passo prima, forze nulle solo per questo
    const Result& r = model.out;
    force = r.F; moment = r.M;
    moment += Vec(0, 0, cargo_open.yaw(cargo.leaf(), wow.on, 0.5 * env.rho * r.V * r.V * geo::S * geo::B, dt));       // portellone aperto in volo [ND 5-14]; smontato non c'e' niente che sbatta
    if (cargo_open.strike(cargo.leaf(), wow.on, model.flap, [] { return damage.dice.roll(); }) && !immortal) {
        const double left = 0.3 + 0.4 * damage.dice.roll();                // integrita' che resta [STIMA]
        damage.lower(C_FLAP_L, left); dbg_event("PORTELLONE aperto e flap giu' in volo: flap interno sinistro a %.2f", left);
    }
    double used = (model.e[0].fuel_flow + model.e[1].fuel_flow) * dt;
    for (int k = 0; k < 2; k++) if (!model.c.fuel_sov[k]) used += damage.line_leak(k) * dt;     // tubo del motore colpito: lo chiude la EMERGENCY SHUTOFF
    used += damage.tank_leak(K_FEED) * dt;
    if (!unlimited_fuel) {
        used = std::min(used, fuel); fuel -= used;
        for (int k = 0; k < 2; k++) for (int j = 0; j < 2; j++) if (const double w = damage.tank_leak((j ? K_TOUT_L : K_TANK_L) + k); w > 0) fuel -= tanks.lose(k, j, w * dt);
        fuel = std::max(fuel, 0.0);
    }
    // travaso dai serbatoi esterni [ND 1-22]; senza SYSTEMS e' automatico a motori accesi. Le altre stazioni travasano da sole
    const bool pumps = model.e[0].running || model.e[1].running;
    bool on[3], tank[3]; double qty[3];
    for (int k = 0; k < 3; k++) { on[k] = sw_alive ? sw[S_XFER_L + k] > 0.5 : pumps; qty[k] = ext_fuel[AUX_ST[k]]; tank[k] = sw[S_TANK_L + k] > 0.5 || qty[k] > 0; }
    aux_fuel.step(on, tank, qty, unlimited_fuel ? 0 : FUEL_MAX - tanks.missing() - fuel, elec.pri, !sw_alive || unlimited_fuel, dt);
    for (int k = 0; k < 3; k++) { ext_fuel[AUX_ST[k]] -= aux_fuel.moved[k]; fuel += aux_fuel.moved[k]; }
    for (int i = 0; i < EXT_N && pumps && elec.pri; i++) {
        if (i == AUX_ST[0] || i == AUX_ST[1] || i == AUX_ST[2]) continue;
        const double x = std::min(std::min(AuxFuel::RATE * dt, ext_fuel[i]), FUEL_MAX - tanks.missing() - fuel);
        if (x > 0) { ext_fuel[i] -= x; fuel += x; }
    }
    tanks.level(fuel);
    ext_lights.step(swv(S_EXT, 0), swv(S_ANTI, 1), swv(S_FORM, 0), swv(S_WT, 1), elec.sec, elec.pri, model.gear > 0.999, wow.on, aoa_seen(), dt);
    if (damage.bad(K_LAMP)) ext_lights.landing = 0;
#if OV10_OVERSTRESS
    OverIn o; o.n = -r.F.z / (std::max(mass, 1.0) * 9.80665); o.mass = mass; o.p = omega.x; o.ail = model.d_ail; o.air = !wow.on; o.immortal = immortal;
    for (int k = 0; k < 2; k++) { o.wing[k] = std::min(damage.cell[C_WING_L + k], damage.torn(k) ? 1.0 : damage.cell[C_WOUT_L + k]); o.torn[k] = damage.torn(k); }
    const double was = std::max(overstress.bent[0], overstress.bent[1]);
    const int snap = overstress.step(o, damage.dice, dt);
    const double now = std::max(overstress.bent[0], overstress.bent[1]);
    if (std::floor(now / 0.04) > std::floor(was / 0.04)) { cracks++; dbg_event("SOVRACCARICO n %.2f carico %.2f storta %.2f %.2f", overstress.n, overstress.load, overstress.bent[0], overstress.bent[1]); }
    if (snap >= 0) { cracks++; damage.lower(C_WOUT_L + snap, 0); dbg_event("SOVRACCARICO n %.2f: ala esterna %s staccata", overstress.n, snap ? "destra" : "sinistra"); }
    const double ias = indicated_kt(), flaps[2] = {damage.cell[C_FLAP_L_OUT], damage.cell[C_FLAP_R_OUT]}; const int gone = flap_over.step(ias, model.flap, flaps, immortal, damage.dice, dt);
    if (gone >= 0) { cracks++; damage.lower(C_FLAP_L_OUT + gone, 0); dbg_event("FLAP a %.0f gradi e %.0f KIAS: flap esterno %s staccato", model.flap, ias, gone ? "destro" : "sinistro"); }
    const double frail[3] = {damage.cell[C_WOUT_L], damage.cell[C_WOUT_R], damage.cell[C_TAIL]}, fast = ias / vne(pressure_ft()); bool worn;
    const int lost = overspeed.step(fast, frail, immortal, damage.dice, dt, worn);
    if (worn) { cracks++; for (int c : Overspeed::PIECE) if (damage.cell[c] > Overspeed::FLOOR) damage.lower(c, std::max(damage.cell[c] - Overspeed::STEP, Overspeed::FLOOR)); dbg_event("VELOCITA' %.0f KIAS, %.2f volte il limite: usura %.2f", ias, fast, overspeed.wear); }
    if (lost >= 0) { cracks++; damage.lower(Overspeed::PIECE[lost], 0); dbg_event("VELOCITA' %.0f KIAS: %s", ias, lost == 2 ? "piano di coda distrutto" : lost ? "ala esterna destra staccata" : "ala esterna sinistra staccata"); }
#endif
    stall_warn.step(r.cl_ratio, wow.on, elec.pri); shaker_on = stall_warn.on || ((lights_test || (sw_alive && sw[S_LTS_TEST] > 0.5)) && elec.pri);     // con la prova luci anche a terra [ND 1-35]
    shake_t = std::fmod(shake_t + dt, 1.0);
    cockpit_update(dt);
    sound_update(dt);
    crash_update(dt);
    dbg_step(dt);
    dbg_state(dt);
}

// ------------------------------------------------------------------ stato
void ed_fm_set_atmosphere(double h, double t, double a, double ro, double p, double wind_vx, double wind_vy, double wind_vz) {
    if (reject("atmosfera", t, ro, p)) return;
    env.rho = ro > 0.01 ? ro : RHO0; atm_p = p; atm_t = t;
    if (finite(wind_vx, wind_vy, wind_vz)) { gust_in.wind[0] = wind_vx; gust_in.wind[1] = wind_vy; gust_in.wind[2] = wind_vz; }      // assi terra, turbolenza compresa [API]
}
#if OV10_GUST && (OV10_GUST_FIELD > 1 || (OV10_GUST_FIELD && OV10_DEBUG))      // senza registro e senza usarlo non serve chiederlo
// DCS riempie il vento nei punti chiesti (API: wHumanCustomPhysicsAPI.h, prima di ogni passo). Assi corpo: x avanti, y in alto, z a destra
void ed_fm_wind_vector_field_update_request(wind_vector_field& q) {
    const double P[4][3] = {{geo::WING_X, -geo::WING_Z, 0}, {geo::WING_X, -geo::WING_Z, -Gust::PT_Y}, {geo::WING_X, -geo::WING_Z, Gust::PT_Y}, {geo::WING_X + Gust::PT_X, -geo::WING_Z - geo::FIN_DZ, 0}};
    for (int j = 0; j < 4; j++) for (int k = 0; k < 3; k++) { wind_pt[j].pos[k] = P[j][k]; wind_pt[j].wind[k] = 0; }
    q.field = wind_pt; q.field_points_count = 4; q.field_point_size_in_bytes = sizeof(wind_vector_field_component); q.space = WNDVF_SPACE::IN_BODY_SPACE;
}
void ed_fm_wind_vector_field_done() { wind_ok = true; }
#endif
// Pioggia nel punto dell'aereo, con qualche fotogramma di ritardo [wHumanCustomPhysicsAPI.h, atmo_clouds_and_precipation]. Unita' non documentata: il registro tiene i valori visti
void ed_fm_set_clouds_density(const atmo_clouds_and_precipation& info) {
    if (!rain.say(info.precipation)) return;
    if (std::fabs(rain.value - rain_told) > 0.1 && rain_lines++ < 40) { rain_told = rain.value; dbg_event("PIOGGIA %.3f nuvola %.3f a %.1f C", rain.value, (double)info.density, atm_t - 273.15); }
}
void ed_fm_set_surface(double h, double h_obj, unsigned surface_type, double nx, double ny_, double nz) {
    if (reject("suolo", h_obj)) return;
    surface_h = h_obj; ground_h = finite(h) ? h : h_obj; const bool good = finite(nx, ny_, nz); ground_n[0] = good ? nx : 0; ground_n[1] = good ? ny_ : 1; ground_n[2] = good ? nz : 0;
}
void ed_fm_set_current_mass_state(double m, double cx, double cy, double cz, double ix, double iy, double iz) {
    if (reject("massa", m, cx, cy, cz)) return;
    if (mass_dcs > 0 && std::fabs(m - mass_dcs) > 50) dbg_event("MASSA di colpo %.0f -> %.0f kg, cg x %.3f -> %.3f y %.3f -> %.3f", mass_dcs, m, cg.x, cx, -cg.z, cy);      // truppe, carico, sganci: serve a vedere se DCS le mette nel totale
#if OV10_DEBUG
    // Le inerzie che DCS passa: se cambiano coi carichi le conta lui, se restano ferme vanno date in ed_fm_change_mass. DA LEGGERE a serbatoi pieni e quasi vuoti, con e senza bombe sotto l'ala
    static double told[4]; const double now[4] = {m, ix, iy, iz}; bool news = mass_dcs <= 0 || std::fabs(m - told[0]) > 200;
    for (int k = 1; k < 4; k++) news = news || std::fabs(now[k] - told[k]) > 0.03 * std::fabs(told[k]);
    if (news) { std::copy(now, now + 4, told); dbg_event("INERZIE di DCS: massa %.0f kg, ix %.0f iy %.0f iz %.0f, cg x %.3f y %.3f z %.3f", m, ix, iy, iz, cx, cy, cz); }
#endif
    mass_dcs = mass = m; cg = Vec(cx, cz, -cy);                            // totali di DCS, carico compreso: qui non si aggiunge altro
}
void ed_fm_set_current_state(double ax, double ay, double az, double vx, double vy, double vz, double px, double py, double pz,
                             double odx, double ody, double odz, double ox, double oy, double oz,
                             double qx, double qy, double qz, double qw) {
    if (reject("posizione", py, vy)) return;
    pos_y = py; vs_world = vy; vel[1] = vy; if (finite(vx, vz)) { vel[0] = vx; vel[2] = vz; }
}
void ed_fm_set_current_state_body_axis(double ax, double ay, double az, double vx, double vy, double vz,
                                       double wind_vx, double wind_vy, double wind_vz,
                                       double odx, double ody, double odz, double ox, double oy, double oz,
                                       double yaw, double pitch, double roll, double aoa, double aos) {
    if (reject("stato", ax, ay, az, vx, vy, vz, wind_vx, wind_vy, wind_vz, ox, oy, oz, yaw, pitch, roll)) return;
    ground_speed = std::sqrt(vx * vx + vy * vy + vz * vz);
    v_air = Vec(vx - wind_vx, vz - wind_vz, -(vy - wind_vy)); wind_body[0] = wind_vx; wind_body[1] = wind_vy; wind_body[2] = wind_vz;
    omega = Vec(ox, oz, -oy);
    yaw_ang = yaw; pitch_ang = pitch; roll_ang = roll;
    ny = ay / 9.80665 + std::cos(pitch) * std::cos(roll);
    f_fwd = ax / 9.80665 + std::sin(pitch); f_right = az / 9.80665 - std::cos(pitch) * std::sin(roll);            // rollio positivo a destra, come OV10_ADI_BANK
}

// ------------------------------------------------------------------ comandi
// Con OV10_FM_SYS = 1 e SYSTEMS vivo questi tasti li ascolta systems.lua, che muove le leve; senza SYSTEMS li esegue la DLL [contratto 4.1]
static bool lua_key(int c) {
    return c == PlaneGear || c == GearUp || c == GearDown || c == PlaneFlaps || c == FlapsOn || c == FlapsOff || (c >= OvFlaps0 && c <= OvFlaps40)
        || c == OvCanopy || (c >= OvCondTOL && c <= OvLightsTestOff) || (c >= EnginesStart && c <= RightEngineStop);
}
void ed_fm_set_command(int command, float value) {
    if (reject("comando", value)) return;
    dbg_input(command, value);
    if (sw_alive && lua_key(command)) return;
    Controls& c = model.c;
    switch (command) {
    case AxisPitch: axis_v[0] = value; c.pitch = clampd(value + key_pos[0], -1, 1); break;       // + = barra indietro [visto in DCS]
    case AxisRoll: axis_v[1] = value; c.roll = clampd(value + key_pos[1], -1, 1); break;         // + = barra a destra
    case AxisRudder: axis_v[2] = value; c.yaw = clampd(value + key_pos[2], -1, 1); break;        // + = pedale destro
    case KeyUp: key_dir[0] = -1; break;                                   // "Up" di DCS = Aircraft Pitch Down (base_keyboard_binding.lua)
    case KeyDown: key_dir[0] = 1; break;
    case KeyLeft: key_dir[1] = -1; break;
    case KeyRight: key_dir[1] = 1; break;
    case KeyLeftRud: key_dir[2] = -1; break;
    case KeyRightRud: key_dir[2] = 1; break;
    case KeyUp + 1: case KeyLeft + 1: case KeyLeftRud + 1: { double& k = key_dir[(command - KeyUp) / 4]; if (k < 0) k = 0; break; }      // lasciare un tasto non annulla l'opposto ancora premuto
    case KeyDown + 1: case KeyRight + 1: case KeyRightRud + 1: { double& k = key_dir[(command - KeyDown) / 4]; if (k > 0) k = 0; break; }
    case AxisThrust: thr_axis[0] = thr_axis[1] = clampd(0.5 * (1.0 - value), 0, 1); break;
    case AxisThrustLeft: thr_axis[0] = clampd(0.5 * (1.0 - value), 0, 1); break;
    case AxisThrustRight: thr_axis[1] = clampd(0.5 * (1.0 - value), 0, 1); break;
    case AxisBrake: brake[0] = brake[1] = brake_pedal(value); break;
    case AxisBrakeLeft: brake[0] = brake_pedal(value); break;
    case AxisBrakeRight: brake[1] = brake_pedal(value); break;
    case WheelBrakeOn: brake[0] = brake[1] = 1; break;
    case WheelBrakeOff: brake[0] = brake[1] = 0; break;
    case OvThrottleUp: for (int k = 0; k < 2; k++) thr_axis[k] = clampd(thr_axis[k] + 0.01, 0, 1); break;
    case OvThrottleDown: for (int k = 0; k < 2; k++) thr_axis[k] = clampd(thr_axis[k] - 0.01, 0, 1); break;
    case OvReverseOn: reverse = true; break;
    case OvReverseOff: reverse = false; break;
    case OvReverseOnL: case OvReverseOnR: rev_side[command - OvReverseOnL] = true; break;
    case OvReverseOffL: case OvReverseOffR: rev_side[command - OvReverseOffL] = false; break;
    case PlaneGear: if (c.gear_down) { if (!wow.on) c.gear_down = false; } else c.gear_down = true; break;
    case GearUp: if (!wow.on) c.gear_down = false; break;
    case GearDown: c.gear_down = true; break;
    case PlaneFlaps: c.flap_target = c.flap_target >= 39 ? 0 : c.flap_target + 20; break;
    case FlapsOn: flap_step(+1); break;
    case FlapsOff: flap_step(-1); break;
    case OvCondTOL: c.to_land[0] = c.to_land[1] = true; break;
    case OvCondNormal: c.to_land[0] = c.to_land[1] = false; break;
    case OvCondToggle: c.to_land[0] = c.to_land[1] = !c.to_land[0]; break;
    case OvLightsTestOn: lights_test = true; break;
    case OvLightsTestOff: lights_test = false; break;
    case OvFlaps0: c.flap_target = 0; break;
    case OvFlaps20: c.flap_target = 20; break;
    case OvFlaps40: c.flap_target = 40; break;
    // a TRIM SELECT su ALT il trim della cloche e' escluso
    case TrimUp: case TrimDown: case TrimLeft: case TrimRight: case TrimLeftRudder: case TrimRightRudder:
        if (sw_alive && sw[S_TRIM_SEL] < 0.5) break;
        if (command == TrimUp) trim_e.press(1);
        else if (command == TrimDown) trim_e.press(-1);
        else if (command == TrimLeft) trim_a.press(-1);
        else if (command == TrimRight) trim_a.press(1);
        else trim_r.press(command == TrimLeftRudder ? -1 : 1);
        break;
    case TrimStop: trim_e.stop(); trim_a.stop(); trim_r.stop(); break;
    case OvSteerOn: steer_button = true; break;
    case OvSteerOff: steer_button = false; break;
    case OvCanopy: canopy.toggle(door_ground(wow.on, pos_y - surface_h, surf_speed), indicated_kt()); break;
    case OvCargoDoor: cargo.toggle(wow.on, surf_speed); break;
    case OvCargoDoorOff: cargo.remove(wow.on, surf_speed); break;
    case OvSteerMode: steer_real = !steer_real; break;
    case OvTrimReset: c.trim_pitch = c.trim_roll = c.trim_yaw = 0; break;
    case OvTriggerOn: grip_trigger = 1; break;
    case OvTriggerOff: grip_trigger = 0; break;
    case OvPickleOn: grip_pickle = 1; break;
    case OvPickleOff: grip_pickle = 0; break;
    case EnginesStart: engine_start(0); engine_start(1); break;
    case EnginesStop: engine_stop(0); engine_stop(1); break;
    case LeftEngineStart: engine_start(0); break;
    case RightEngineStart: engine_start(1); break;
    case LeftEngineStop: engine_stop(0); break;
    case RightEngineStop: engine_stop(1); break;
    default: break;
    }
}

// ------------------------------------------------------------------ massa e carburante
bool ed_fm_change_mass(double& delta_mass, double& x, double& y, double& z, double& ix, double& iy, double& iz) {
    while (mass_ready && mass_it < MASS_N) {
        const int i = mass_it++, n = i - EXT_N - 1;                       // n: 0..3 carburante in piu' da un lato (interno sx, dx, esterno sx, dx), 4 e 5 ali esterne perse
        const double now = i == 0 ? fuel - tanks.skew() : n < 0 ? ext_fuel[i - 1] : n < 4 ? tanks.heavy(n & 1, n >> 1) : tanks.gone[n - 4] ? -WOUT_KG : 0.0, d = now - mass_prev[i];
        if (std::fabs(d) < 1e-4) continue;
        delta_mass = d; mass_prev[i] = now; mass_sum += d;
        if (i == 0) { x = FUEL_POS.x; y = -FUEL_POS.z; z = FUEL_POS.y; }
        else if (n >= 4) { x = WOUT_POS[0]; y = WOUT_POS[1]; z = n == 4 ? -WOUT_POS[2] : WOUT_POS[2]; }
        else if (n >= 0) { x = FUEL_POS.x; y = -FUEL_POS.z; z = (n & 1 ? 1 : -1) * Tanks::Y[n >> 1]; }
        else { x = ext_pos[i - 1][0]; y = ext_pos[i - 1][1]; z = ext_pos[i - 1][2]; }
        ix = iy = iz = 0;                                                 // segno e convenzione non documentati (reference/dcs/05 B2)
        return true;
    }
    mass_it = 0;                                                          // il giro finisce sempre: DCS chiama finche' riceve true
    return false;
}
void ed_fm_set_internal_fuel(double f) {
    if (reject("carburante interno", f)) return;
    if (n_int_set++ < 20 || std::fabs(f - fuel) > 1) dbg_event("set_internal_fuel %.1f kg (era %.1f)", f, fuel);
    const double was = fuel;
    fuel = clampd(f, 0, FUEL_MAX - tanks.missing());
    if (std::fabs(fuel - was) > 0.01) tanks.fill(fuel);      // rifornimento; lo stesso valore ripetuto non ridistribuisce
}
double ed_fm_get_internal_fuel() { return fuel; }
// Serbatoi esterni: DCS comunica il carburante di ogni stazione; da qui in poi lo gestisce il modello.
// Un valore ripetuto uguale viene ignorato in volo, cosi' un richiamo periodico di DCS non annulla il travaso; a terra a motori spenti e' un rifornimento.
void ed_fm_set_external_fuel(int station, double f, double x, double y, double z) {
    if (station < 0 || station >= EXT_N || reject("carburante esterno", f, x, y, z)) return;
    if (n_ext_set++ < 40 || f != ext_given[station]) dbg_event("set_external_fuel stazione %d %.1f kg a %.2f %.2f %.2f (erano %.1f)", station, f, x, y, z, ext_fuel[station]);
    ext_pos[station][0] = x; ext_pos[station][1] = y; ext_pos[station][2] = z;
    const bool parked = wow.on && !model.e[0].running && !model.e[1].running;
    if (f != ext_given[station] || parked) { ext_given[station] = f; ext_fuel[station] = std::max(f, 0.0); }
}
double ed_fm_get_external_fuel() { double t = 0; for (int i = 0; i < EXT_N; i++) t += ext_fuel[i]; return t; }
EXPORT_ED_FM_PHYSICS_IMP void ed_fm_unlimited_fuel(bool value) { dbg_event("unlimited_fuel %d", (int)value); unlimited_fuel = value; }

// ------------------------------------------------------------------ modello esterno
void ed_fm_set_draw_args_v2(float* a, size_t size) {
    auto set = [&](size_t i, double v) { if (i < size) a[i] = (float)v; };
    // Gli argomenti 0, 3, 5 (gambe) NON si scrivono qui: li anima DCS con arg_post di Suspension.lua e la posizione
    // che gli diamo in ED_FM_SUSPENSION_n_GEAR_POST_STATE (come i moduli ED; l'A-4E-C non li scrive nemmeno lui).
    set(9, model.flap / geo::FLAP_MAX); set(10, model.flap / geo::FLAP_MAX);
    const double ail = model.d_ail / geo::AIL_MAX;
    set(11, damage.bad(K_ACAB_R) ? 0 : ail); set(12, damage.bad(K_ACAB_L) ? 0 : -ail);                                   // +1 = bordo d'uscita in alto
    set(15, !model.h.tail_ctl ? 0 : model.d_elev < 0 ? -model.d_elev / geo::ELEV_UP : -model.d_elev / geo::ELEV_DN);
    const double rud = model.d_rud / geo::RUD_MAX;
    set(17, rud); set(18, rud);                                    // verso verificato in DCS il 14/12
    set(407, model.e[0].phase / (2 * PI)); set(408, model.e[1].phase / (2 * PI));
    set(120, model.spoiler[1]); set(123, model.spoiler[0]);         // diruttori, 120 destri e 123 sinistri: 1 = tutti fuori
    for (int k = 0; k < 2; k++) set(475 + k, clampd((model.e[k].rpm * geo::PROP_RPM - 300) / 400, 0, 1));     // pale sotto 300 giri, disco da 700 [STIMA]
    for (int k = 0; k < 2; k++) set(413 + k, prop_pitch_arg(model.e[k].pitch, model.e[k].feather));
    // 407, 408, 413, 414, 475 e 476 li scrive ogni tanto anche DCS (pale che saltavano a eliche ferme): il modello le usa solo per gli aerei dell'IA. Queste sono le nostre
    for (int k = 0; k < 2; k++) {
        set(490 + k, model.e[k].phase / (2 * PI)); set(492 + k, prop_pitch_arg(model.e[k].pitch, model.e[k].feather));
        set(494 + k, smear[k].n); set(496 + k, smear[k].f);
    }
    set(498, 1);
    set(38, canopy.d[0].pos); set(87, canopy.d[1].pos);            // porte davanti, destra e sinistra, 0..0.9
    set(426, canopy.d[2].pos); set(427, canopy.d[3].pos);          // porte dietro, destra e sinistra
    set(428, wiper.pos());                                         // tergicristallo, 0 a riposo a destra .. 1
    set(86, cargo.pos);                                            // portellone di carico, 0..1; smontato resta a 1
    // luce di lancio: 0 spenta, 0.5 ambra, 1 verde. La leggono gli script di missione, anche sul server: Missions/OV10_troops.lua. Il modello non ha niente sul 438: che DCS lo dia lo stesso
    // alla missione e' DA PROVARE, percio' con la verde anche il 437 passa da 1 a 0.75 (il portellone resta nascosto: soglia 0.5). Quello dei due che non serve va tolto dopo la prova
    const double jump = sw_alive ? clampd(sw[S_JUMP], 0, 1) : 0;
    set(438, jump);
    set(437, !cargo.removed ? 0.0 : jump > 0.9 ? 0.75 : 1.0);      // portellone smontato: il modello lo nasconde
    // luci esterne: vetro, alone e luce vera del modello seguono lo stesso argomento (blender/scripts/exterior_lights.py); con l'ala staccata si spegne la sua
    for (int k = 0; k < 3; k++) { set(190 + k, k < 2 && damage.torn(k) ? 0.0 : ext_lights.nav); set(195 + k, ext_lights.app[k]); }
    for (int k = 0; k < 2; k++) set(193 + k, ext_lights.beacon(k));      // anticollisione: il lampo lo da' la DLL
    set(200, ext_lights.form); set(208, ext_lights.landing);
    set(421, turret_az); set(422, turret_el);                      // torretta: azimut / 200 gradi, elevazione / 90 gradi
    set(420, wing_pylons > 0.5 ? 0.0 : 1.0);                       // 1 = piloni alari nascosti (scarichi)
    // fiamme del modello (blender/scripts/fire.py): DCS non disegna ED_FM_EVENT_FIRE. Grandezza 0..1 e fotogramma, 16 al secondo
    for (int k = 0; k < 2; k++) { set(480 + k, damage.fire[k] * trail.own); set(482 + k, damage.wfire[k] * trail.own); }
    set(484, std::floor(std::fmod(shake_t * 2, 1.0) * 8) / 8);
    set(485, trail.angle()); set(486, trail.plane()); set(487, trail.pull); set(488, trail.puff);      // direzione della scia e fase del fumo: FlameTrail
}

// ------------------------------------------------------------------ parametri letti da DCS
double ed_fm_get_param(unsigned index) {
    if (index >= ED_FM_ENGINE_1_RPM && index < ED_FM_ENGINE_1_RPM + 200) {
        const int k = (index - ED_FM_ENGINE_1_RPM) / 100;
        const Engine& g = model.e[k];
        switch (ED_FM_ENGINE_1_RPM + (index - ED_FM_ENGINE_1_RPM) % 100) {
        case ED_FM_ENGINE_1_RPM: return g.rpm * geo::PROP_RPM;
        case ED_FM_ENGINE_1_RELATED_RPM: return g.rpm;
        case ED_FM_ENGINE_1_CORE_RPM: return g.rpm * 41730.0;
        case ED_FM_ENGINE_1_CORE_RELATED_RPM: return g.rpm;
        case ED_FM_ENGINE_1_THRUST: return g.thrust;
        case ED_FM_ENGINE_1_RELATED_THRUST: return clampd(g.thrust / 12000.0, -1, 1);
        case ED_FM_PROPELLER_1_RPM: return g.rpm * geo::PROP_RPM;
        case ED_FM_PROPELLER_1_PITCH: return prop_pitch_arg(g.pitch, g.feather);      // unita' non scritte nell'API: lo stesso valore degli argomenti 413/414, cosi' DCS e DLL non si contraddicono
        case ED_FM_PROPELLER_1_INTEGRITY_FACTOR: return damage.cell[C_ENG_L + k];
        case ED_FM_ENGINE_1_TEMPERATURE: return g.egt;
        case ED_FM_ENGINE_1_OIL_PRESSURE: return damage.oil_psi(k, g.rpm) * neg_g.oil(k) * 6894.76;
        case ED_FM_ENGINE_1_FUEL_FLOW: return g.fuel_flow;
        case ED_FM_ENGINE_1_COMBUSTION: return g.lit ? 1.0 : 0.0;
        case ED_FM_ENGINE_1_TORQUE: return g.torque;
        case ED_FM_ENGINE_1_RELATIVE_TORQUE: return g.torque / (eng::P_MAX / (geo::PROP_RPM * 2 * PI / 60.0));
        case ED_FM_ENGINE_1_FAN_PHASE: return g.phase;
        case ED_FM_ENGINE_1_FLOW_SPEED: return std::max(v_air.x, 0.0) + 2.0 * g.vi;
        default: return 0;
        }
    }
    switch (index) {
    // Come nell'EFM dell'A-4E-C (Scooter.cpp, ed_fm_get_param): posizione della gamba, 0..1, anche per i due blocchi.
    case ED_FM_SUSPENSION_0_GEAR_POST_STATE: case ED_FM_SUSPENSION_0_DOWN_LOCK: case ED_FM_SUSPENSION_0_UP_LOCK:
    case ED_FM_SUSPENSION_1_GEAR_POST_STATE: case ED_FM_SUSPENSION_1_DOWN_LOCK: case ED_FM_SUSPENSION_1_UP_LOCK:
    case ED_FM_SUSPENSION_2_GEAR_POST_STATE: case ED_FM_SUSPENSION_2_DOWN_LOCK: case ED_FM_SUSPENSION_2_UP_LOCK:
        return model.gear;
    case ED_FM_SUSPENSION_0_RELATIVE_BRAKE_MOMENT: return 0.0;
    case ED_FM_SUSPENSION_1_RELATIVE_BRAKE_MOMENT: return std::max(brake[0], park.held) * damage.brake(0) * wheel_brake[0].fade();     // ruota 1 = sinistra, 2 = destra (vedi OV-10D.lua)
    case ED_FM_SUSPENSION_2_RELATIVE_BRAKE_MOMENT: return std::max(brake[1], park.held) * damage.brake(1) * wheel_brake[1].fade();
    case ED_FM_SUSPENSION_0_WHEEL_YAW:
        return -steer_jack.deg * D2R;
    // ruota libera a pulsante rilasciato, come l'A-4E-C; nel modo facile in corsa
    case ED_FM_SUSPENSION_0_WHEEL_SELF_ATTITUDE: return nose_loose() ? 1.0 : 0.0;
    case ED_FM_FUEL_INTERNAL_FUEL: return fuel;
    case ED_FM_FUEL_TOTAL_FUEL: return fuel + ed_fm_get_external_fuel();
    case ED_FM_FUEL_LOW_SIGNAL: return fuel < 99.8 ? 1.0 : 0.0;       // 220 lb [ND 5-2]
    case ED_FM_FLOW_VELOCITY: return std::max(v_air.x, 0.0) + 2.0 * std::max(model.e[0].vi, model.e[1].vi);
#if OV10_FFB
    // Barra a ritorno di forza: dal momento in cui DCS chiede il centro il trim non si somma piu' alla barra (Controls::trim_in_stick)
    case ED_FM_STICK_FORCE_CENTRAL_PITCH: ffb_asked = true; return model.c.trim_pitch;
    case ED_FM_STICK_FORCE_CENTRAL_ROLL: return model.c.trim_roll;
    case ED_FM_PEDALS_FORCE_CENTRAL: return model.c.trim_yaw;
    case ED_FM_STICK_FORCE_FACTOR_PITCH: case ED_FM_STICK_FORCE_FACTOR_ROLL: case ED_FM_PEDALS_FORCE_FACTOR: return ffb_factor(model.out.V * std::sqrt(env.rho / RHO0) / KT);
    case ED_FM_STICK_FORCE_SHAKE_AMPLITUDE_PITCH: case ED_FM_STICK_FORCE_SHAKE_AMPLITUDE_ROLL: return wow.on ? 0.0 : 0.3 * std::min(2.0 * model.out.stall, 1.0);     // [STIMA]
    case ED_FM_PEDALS_FORCE_SHAKE_AMPLITUDE: return shaker_on ? 0.3 : 0.0;                          // lo scuotitore e' sui pedali [ND 1-35]
    case ED_FM_STICK_FORCE_SHAKE_FREQUENCY_PITCH: case ED_FM_STICK_FORCE_SHAKE_FREQUENCY_ROLL: case ED_FM_PEDALS_FORCE_SHAKE_FREQUENCY: return 12.0;     // Hz [STIMA]
#endif
    case ED_FM_ANTI_SKID_ENABLE: return 0.0;
    case ED_FM_FC3_GEAR_HANDLE_POS: return handle_down() ? 1.0 : 0.0;
    case ED_FM_FC3_FLAPS_HANDLE_POS: return model.c.flap_target / geo::FLAP_MAX;
    case ED_FM_FC3_STICK_PITCH: return model.c.pitch;
    case ED_FM_FC3_STICK_ROLL: return model.c.roll;
    case ED_FM_FC3_RUDDER_PEDALS: return model.c.yaw;
    case ED_FM_FC3_THROTTLE_LEFT: return thr_axis[0];
    case ED_FM_FC3_THROTTLE_RIGHT: return thr_axis[1];
    default: return 0;
    }
}

// ------------------------------------------------------------------ avvio
// ------------------------------------------------------------------ registro di diagnosi: si spegne con OV10_DEBUG 0 (ov10_config.h)
// Scrive ov10_fm_debug.log in %USERPROFILE%\Saved Games\DCS.openbeta\Logs, o in DCS\Logs se la prima cartella non c'e'
static FILE* dbg = nullptr; static double dbg_t = 0, dbg_next = 0;
#if OV10_DEBUG
static FILE* open_log(const char* name) {                  // cartella della versione beta, poi quella della versione stabile
    const char* up = getenv("USERPROFILE"); char path[600]; FILE* f = nullptr;
    for (const char* dir : {"DCS.openbeta", "DCS"}) if (!f) { snprintf(path, sizeof path, "%s\\Saved Games\\%s\\Logs\\%s", up ? up : ".", dir, name); f = fopen(path, "w"); }
    return f;
}
#endif
static void dbg_open(const char* how) {
#if OV10_DEBUG
    if (dbg) fclose(dbg);
    dbg = open_log("ov10_fm_debug.log"); dbg_t = 0; dbg_next = 0;
    if (dbg) { fprintf(dbg, "start %s\n", how); fflush(dbg); }
#endif
}
// Registro dei comandi (tutta la missione, al massimo IN_MAX righe): i comandi ricevuti da DCS e, ogni 5 s, lo stato
// di manette, freni e motori. Il volo di 47 minuti del 28/12 ne dava 6000 e si fermava: ora sono 2200, due ore stanno in 6000. File: Saved Games\DCS.openbeta\Logs\ov10_fm_input.log
static FILE* dbg_in = nullptr; static double in_t = 0, in_next = 0; static int in_lines = 0;
static const int IN_MAX = 40000;
static float in_last[4096]; static double in_when[4096]; static bool in_seen[4096];
static char dbg_pre[4000]; static size_t dbg_pre_n = 0;       // eventi arrivati prima della partenza: DCS comunica il carburante a registro ancora chiuso
static void dbg_event(const char* fmt, ...) {
#if OV10_DEBUG
    char s[300]; va_list a; va_start(a, fmt); vsnprintf(s, sizeof s, fmt, a); va_end(a);
    if (dbg_in && mass_ready) { if (in_lines <= IN_MAX) { fprintf(dbg_in, "t %.2f EVENTO %s\n", in_t, s); fflush(dbg_in); in_lines++; } }
    else { const int n = snprintf(dbg_pre + dbg_pre_n, sizeof dbg_pre - dbg_pre_n, "prima della partenza: %s\n", s); if (n > 0 && dbg_pre_n + n < sizeof dbg_pre) dbg_pre_n += n; }
#endif
}
static void dbg_input_open() {
#if OV10_DEBUG
    if (dbg_in) fclose(dbg_in);
    dbg_in = open_log("ov10_fm_input.log"); in_t = 0; in_next = 0; in_lines = 0;
    for (int k = 0; k < 4096; k++) in_seen[k] = false;
    dbg_pre[dbg_pre_n] = 0; if (dbg_in) fputs(dbg_pre, dbg_in);
    dbg_pre_n = 0;
#endif
}
static void dbg_input(int command, float value) {
    if (!dbg_in || in_lines > IN_MAX) return;
    if ((command >= 2007 && command < 2200 && command != AxisBrake && command != AxisBrakeLeft && command != AxisBrakeRight) || (command >= 2600 && command < 2700)) return;   // visuale e mouse: in DCS riempivano il registro in 4 minuti
    const int slot = command >= 0 && command < 4096 ? command : (command >= 10000 && command < 10200 ? 3800 + command - 10000 : 4095);
    // assi: una riga solo se il valore e' cambiato di almeno 0.05 dall'ultima riga scritta, e al piu' 4 al secondo salvo i salti
    const bool lua_axis = (command >= 10090 && command <= 10092) || command == 10114 || command == 10115;      // leve di condizione e mira del FLIR: dispositivo + 0.25 + x/8
    const bool axis = (command >= 2000 && command < 3000) || lua_axis;
    const float jump = std::fabs(value - in_last[slot]) * (lua_axis ? 8 : 1);
    if (axis && in_seen[slot] && (jump < 0.05f || (jump < 0.5f && in_t - in_when[slot] < 0.25))) return;
    // trim: DCS lo ripete a ogni fotogramma finche' e' premuto. Si scrive la prima volta, poi il rilascio (215)
    const bool held = command >= TrimLeft && command <= TrimRightRudder && in_seen[slot] && in_t - in_when[slot] < 0.3;
    in_when[slot] = in_t; if (held) return;
    in_seen[slot] = true; in_last[slot] = value;
    fprintf(dbg_in, "t %.2f comando %d valore %.3f\n", in_t, command, value); fflush(dbg_in); in_lines++;
}
static void dbg_state(double dt) {
    in_t += dt;
#if OV10_DEBUG
    // da capire in DCS: unita' e segno di wheel_speed_X, forza lungo la ruota in frenata, velocita' del ponte
    static double next = 0; if (in_t < next - 5) next = 0;
    if (wow.on && ground_speed > 1 && in_t >= next) {
        next = in_t + 0.5;
        dbg_event("RUOTE Terra %.2f superficie %.2f m/s, ponte %.2f %.2f, sotto %.1f m | wheel_speed_X %.2f %.2f %.2f | lungo %.0f %.0f %.0f N | lato %.0f %.0f %.0f N | peso %.0f %.0f %.0f N | sterzo %.1f | freni %.2f %.2f, %.0f %.0f C", ground_speed, surf_speed, deck.v[0], deck.v[1], surface_h - ground_h,
            susp_v[0], susp_v[1], susp_v[2], susp_f[0][0], susp_f[1][0], susp_f[2][0], susp_f[0][2], susp_f[1][2], susp_f[2][2], susp_f[0][1], susp_f[1][1], susp_f[2][1],
            steer_jack.deg, brake[0], brake[1], wheel_brake[0].t, wheel_brake[1].t);
    }
#endif
    if (!dbg_in || in_t < in_next || in_lines > IN_MAX) return;
    in_next += 5.0;
    fprintf(dbg_in, "t %.2f STATO manette %.2f %.2f TO/LAND %d inversione %d freni %.2f %.2f | motore sx: acceso %d giri %.2f frazione %.2f potenza %.0f W spinta %.0f N | dx: acceso %d giri %.2f frazione %.2f spinta %.0f N | carrello %.2f a terra %d\n",
            in_t, thr_axis[0], thr_axis[1], (int)model.c.to_land[0], (int)reverse, brake[0], brake[1],
            (int)model.e[0].running, model.e[0].rpm, model.e[0].frac, model.e[0].power, model.e[0].thrust,
            (int)model.e[1].running, model.e[1].rpm, model.e[1].frac, model.e[1].thrust, model.gear, (int)wow.on);
    fprintf(dbg_in, "t %.2f MASSA dcs %.0f carburante interno %.1f esterno %.1f somma comunicata %.1f cg x %.3f | chiamate set interno %d esterno %d | serbatoi %.0f %.0f %.0f | sospensioni %.3f %.3f %.3f | giri EGT %.0f %.0f avviamento %d %d | volt %.1f batteria %.2f\n",
            in_t, mass, fuel, ed_fm_get_external_fuel(), mass_sum, cg.x, n_int_set, n_ext_set, sw[S_TANK_L], sw[S_TANK_C], sw[S_TANK_R], susp_c[0], susp_c[1], susp_c[2],
            model.e[0].egt, model.e[1].egt, (int)model.e[0].starting, (int)model.e[1].starting, elec.volt, elec.charge);
    fflush(dbg_in); in_lines += 2;
}
static void dbg_step(double dt) {
    if (!dbg) return;
    dbg_t += dt;
    if (dbg_t < dbg_next) return;
    dbg_next += OV10_DEBUG_PERIOD;
    fprintf(dbg, "t %.2f y %.3f surf %.3f agl %.3f vs %.2f mass %.0f gear %.2f F(dcs) %.0f %.0f %.0f M %.0f %.0f %.0f cg %.2f %.2f %.2f pitch %.3f roll %.3f\n",
            dbg_t, pos_y, surface_h, pos_y - surface_h, vs_world, mass, model.gear, force.x, -force.z, force.y,
            moment.x, -moment.z, moment.y, cg.x, -cg.z, cg.y, pitch_ang, roll_ang);
    for (int i = 0; i < 3; i++)
        fprintf(dbg, "   ruota %d: chiamate %.0f forza %.0f %.0f %.0f compressione %.3f (max %.3f) integrita' %.2f forza max %.0f\n", i, susp_n[i], susp_f[i][0], susp_f[i][1], susp_f[i][2], susp_c[i], susp_cmax[i], susp_i[i], susp_fmax[i]);
    fflush(dbg);
    if (dbg_t > OV10_DEBUG_SECONDS) { fclose(dbg); dbg = nullptr; }
}
// DCS avvisa quando una cella di danno perde integrita': nel registro si vede quale e quando.
void ed_fm_on_damage(int element, double integrity) {
    if (reject("danno", integrity)) return;
    if (dbg) { fprintf(dbg, "      [DANNO t %.3f] cella %d integrita' %.3f\n", dbg_t, element, integrity); fflush(dbg); }
    const bool taken = !immortal && damage.hit(element, integrity);
    dbg_event("DANNO cella %d integrita' %.3f%s", element, integrity, taken ? "" : " (ignorato)");
}
void ed_fm_on_planned_failure(const char* id) { dbg_event("AVARIA %s%s", id ? id : "?", damage.fail(id) ? "" : " (sconosciuta)"); }
// anche i serbatoi tornano pari: lo sbilanciamento lasciato da una perdita o dall'ala persa non resta
void ed_fm_repair() { damage.repair(); damage_fresh(); heat_fresh();
    for (Engine& g : model.e) if (wow.on && !g.running) { g.lock = true; g.feather = g.pitch = 0; }      // la squadra a terra rimette le pale sui blocchi
    cargo_open.hit = false; tanks.fill(fuel); dbg_event("RIPARAZIONE"); }
bool ed_fm_need_to_be_repaired() { return damage.need_repair() || hot_section[0].dose > 1 || hot_section[1].dose > 1 || starter_heat[0].burnt || starter_heat[1].burnt || overstress.bent[0] > 0.01 || overstress.bent[1] > 0.01 || overspeed.wear > 0.01; }
void ed_fm_set_immortal(bool value) { dbg_event("immortal %d", (int)value); immortal = value; }
#if OV10_DEBUG
// Prova di misura degli eventi: con la variabile d'ambiente OV10_PROVA_EVENTI la DLL manda a DCS fiamme in fila (z -10..10, 2 m sopra) e danni noti,
// per vedere in foto e dall'eco come DCS legge i numeri. Scenario g_eventi in tools/dcs_test. In volo normale non fa niente.
// Con un elenco di celle ("82", "0,3,9") le porta tutte a danno 1 a 8 s dalla partenza: scenari k_schianto_1*, 8.
struct TestEvent { double t; int kind; float p[9]; };                      // kind 3 = fuoco: indice, x y z, direzione, velocita', scala; 2 = danno: cella, numero
static bool test_event(ed_fm_simulation_event& out) {
    static size_t next = 0;
    if (in_t < 1) { const DWORD n = GetEnvironmentVariableA("OV10_PROVA_EVENTI", prova, sizeof prova); if (n == 0 || n >= sizeof prova) prova[0] = 0; }
    static const TestEvent T[] = {
        // 27/12, primo giro (tolto): 15 fiamme con scale 0.3-12, velocita' 0-30, 5 direzioni, indici 0-23: nessuna disegnata. Danni: DCS legge
        // il danno TOTALE della cella (1 - integrita') e tiene il massimo (0.2 e 0.2: resta 0.80; 0.3 poi 0.5: 0.50; 0 non fa niente).
        // Secondo giro: con messaggio e ripetute a ogni passo (vedi sotto), poi celle rovinate per vedere se il fuoco lo mette DCS
        {8, 3, {1, 0, 2, -8, -1, 0, 0, 5, 3}}, {8, 3, {2, 0, 2, 0, -1, 0, 0, 5, 3}}, {8, 3, {3, 0, 2, 8, -1, 0, 0, 5, 3}},
        {22, 3, {1}}, {22, 3, {2}}, {22, 3, {3}},
        {24, 2, {11, .6f}}, {28, 2, {11, 1}}, {34, 2, {36, .6f}}, {40, 2, {82, .8f}}, {46, 2, {35, .8f}}, {50, 2, {56, .8f}},
    };
    if (!prova[0] || !strcmp(prova, "no")) return false;
    if (in_t < 1) next = 0;
    if (strcmp(prova, "1")) {                                               // celle da distruggere, una per chiamata
        if (in_t < 8 || next >= strlen(prova)) return false;
        const int c = atoi(prova + next); next += strcspn(prova + next, ","); next += prova[next] == ',';
        for (float& p : out.event_params) p = 0;
        out.event_type = ED_FM_EVENT_STRUCTURE_DAMAGE; out.event_message[0] = 0; out.event_params[0] = (float)c; out.event_params[1] = 1;
        dbg_event("PROVA cella %d a danno 1", c); return true;
    }
    static int again = 0; static double last = 0;
    if (in_t > 10 && in_t < 21 && (last != in_t || again)) {                // ripetute a ogni passo
        if (last != in_t) { last = in_t; again = 3; }
        const TestEvent& e = T[3 - again]; again--;
        out.event_type = ED_FM_EVENT_FIRE; strcpy_s(out.event_message, "engine fire");
        for (int k = 0; k < 16; k++) out.event_params[k] = k < 9 ? e.p[k] : 0;
        return true;
    }
    if (next >= sizeof T / sizeof *T || in_t < T[next].t) return false;
    const TestEvent& e = T[next++];
    out.event_type = e.kind == 3 ? ED_FM_EVENT_FIRE : ED_FM_EVENT_STRUCTURE_DAMAGE; strcpy_s(out.event_message, "engine fire");
    for (int k = 0; k < 16; k++) out.event_params[k] = k < 9 ? e.p[k] : 0;
    dbg_event("PROVA tipo %d: %.0f %.2f | scala %.2f", e.kind, e.p[0], e.p[1], e.p[8]);
    return true;
}
#endif
// Danni decisi dal modello (incendio, gomma, sovraccarico) e fuochi: DCS ne fa vedere l'effetto. Se DCS rimanda indietro la cella con ed_fm_on_damage il valore
// e' quello che abbiamo gia' e Damage::hit non fa niente
bool ed_fm_pop_simulation_event(ed_fm_simulation_event& out) {
#if OV10_DEBUG
    if (test_event(out)) return true;
#endif
    DamageEvent e;
    if (!damage.next_event(e)) return false;                              // il giro finisce sempre
    out.event_message[0] = 0;
    for (float& p : out.event_params) p = 0;
    float* p = out.event_params;
    p[0] = (float)e.index;
    if (!e.fire) { out.event_type = ED_FM_EVENT_STRUCTURE_DAMAGE; p[1] = (float)(1 - e.value); dbg_event("EVENTO danno cella %d integrita' %.2f", e.index, e.value); return true; }
    out.event_type = ED_FM_EVENT_FIRE;
    for (int k = 0; k < 3; k++) p[1 + k] = (float)e.pos[k];
    p[4] = -1; p[5] = 0; p[6] = 0;                                        // la fiamma corre verso la coda
    p[7] = (float)(5.0 + 0.3 * model.out.V); p[8] = (float)(FIRE_SCALE * e.value);       // velocita' delle particelle e scala: STIMA, DA VEDERE IN DCS
    dbg_event("EVENTO fuoco %d scala %.2f", e.index, FIRE_SCALE * e.value);
    return true;
}
void ed_fm_suspension_feedback(int idx, const ed_fm_suspension_info* info) {
    if (idx < 0 || idx > 2 || !info || reject("sospensione", info->struct_compression)) return;
    if (dbg && susp_n[idx] < 40)      // le prime chiamate una per una: e' li' che si vede quando e perche' cede
        fprintf(dbg, "      [ruota %d #%.0f t %.3f] forza %.0f %.0f %.0f punto %.2f %.2f %.2f compr %.3f integrita' %.2f vel %.2f\n", idx, susp_n[idx], dbg_t,
                info->acting_force[0], info->acting_force[1], info->acting_force[2], info->acting_force_point[0], info->acting_force_point[1],
                info->acting_force_point[2], info->struct_compression, info->integrity_factor, info->wheel_speed_X);
    gear_touch.called(idx);
    susp_n[idx] += 1; susp_c[idx] = info->struct_compression; susp_i[idx] = info->integrity_factor;
    susp_cmax[idx] = std::max(susp_cmax[idx], info->struct_compression);
    susp_fmax[idx] = std::max(susp_fmax[idx], std::fabs(info->acting_force[1]));
    for (int k = 0; k < 3; k++) susp_f[idx][k] = info->acting_force[k];
    susp_v[idx] = info->wheel_speed_X;                                     // unita' e segno non documentati: per ora solo nel registro
}
static void reset_common(bool ground) {
    for (int i = 0; i < 3; i++) { susp_c[i] = susp_n[i] = susp_cmax[i] = susp_fmax[i] = 0; susp_i[i] = -1; for (int k = 0; k < 3; k++) susp_f[i][k] = 0; }
    wow.reset(ground); ny_f = ny = 1;
    for (int k = 0; k < 3; k++) axis_v[k] = key_dir[k] = key_pos[k] = 0; grip_trigger = grip_pickle = 0;
    model = Model(); model.c.ground = ground; reverse = rev_side[0] = rev_side[1] = false; heat_fresh(); brake[0] = brake[1] = 0; force = Vec(); moment = Vec();
    for (double& p : mass_prev) p = 0;
    mass_sum = 0; mass_it = 0; mass_ready = true;
    for (double& s : sw) s = 0;
    gear_touch = GearTouch(); vib = Vibration(); rain = RainFeed(); rain_told = -1; rain_lines = 0;
    sw_alive = false; start_was[0] = start_was[1] = 0; tank_was[0] = tank_was[1] = tank_was[2] = 0;
    { const unsigned long long sd = damage_seed(); asym.restart(sd * 3 + 1); gust.restart(sd * 3 + 2); }      // un altro esemplare a ogni missione; OV10_DMG_SEED li fissa
    env.gust = Vec(); gust_in.field = false; vario = Variometer(); wind_ok = false; wind_said = 0;
    damage.restart(damage_seed()); damage_fresh(); trail = FlameTrail(); for (double& x : vel) x = 0; tanks.fill(fuel); elec = Electric(); panel = Panel(); compass = Compass(); wet = WetCompass(); aux_fuel = AuxFuel(); wiper = Wiper(); gauges = Gauges(); sov[0] = sov[1] = lights_test = false; for (StarterDuty& d : duty) d = StarterDuty(); f_right = f_fwd = 0; ext_lights = ExtLights(); canopy.set(false); cargo = CargoDoor(); cargo_open = CargoOpen(); door_prop_done = false; mass_dcs = 0; ground_speed = surf_speed = 0; deck.restart(ground); neg_g = NegG(); ffb_asked = shaker_on = false;
    steer_button = false; nose_free = false; steer_jack = SteerJack(); nose_air = 9; steer_real = NWS_NEEDS_BUTTON != 0; n_bad = 0; stall_warn.on = false; trim_e.stop(); trim_a.stop(); trim_r.stop();
    cockpit_tried = false; get_handle = nullptr;
    for (auto& h : handle) h = nullptr;
    for (auto& h : h_sw) h = nullptr;
    for (auto& h : h_dmg) h = nullptr;
    for (auto& h : h_snd) h = nullptr;
}
void ed_fm_cold_start() {
    reset_common(true); born_hot = false; thr_axis[0] = thr_axis[1] = 0; engines_running(false); dbg_open("cold"); dbg_input_open();
    model.c.gear_down = true; model.gear = 1; park.set(true); canopy.set(true);      // a freddo porte aperte, a caldo e in volo chiuse
}
void ed_fm_hot_start() {
    reset_common(true); born_hot = true; thr_axis[0] = thr_axis[1] = 0; engines_running(true); dbg_open("hot"); dbg_input_open();
    model.c.gear_down = true; model.gear = 1; park.set(false);
}
void ed_fm_hot_start_in_air() {
    reset_common(false); born_hot = true; thr_axis[0] = thr_axis[1] = 0.6; engines_running(true); dbg_open("air"); dbg_input_open();
    model.c.gear_down = false; model.gear = 0; park.set(false);
}
void ed_fm_release() {
    radio_release();
    get_handle = nullptr; cockpit_tried = false; read_raw = nullptr; h_baro = h_stores_di = h_stores_di_y = h_wing_pylons = h_flir_az = h_flir_el = nullptr;
    for (int i = 0; i < EXT_N; i++) { ext_fuel[i] = 0; ext_given[i] = 0; }
    damage.restart(1); damage_fresh();                                     // DCS da' il carburante PRIMA della partenza: un'ala persa nella missione di prima non deve ridurre la capienza
    for (double& p : mass_prev) p = 0;
    mass_sum = 0; mass_it = 0; mass_ready = false; n_int_set = n_ext_set = 0;      // la prossima missione riparte dai valori di DCS
    door_prop = door_sta = false; wing_pylons = 0; model.c.stores_di = model.c.stores_di_y = 0; mass_dcs = 0;
    unlimited_fuel = false;                                                // lo ridice DCS alla partenza [DA VERIFICARE col registro, righe unlimited_fuel]
}
bool ed_fm_enable_debug_info() { return false; }
// scia, velocita' oltre i limiti, porte e portellone: solo l'aria
static double air_shake() {
    if (wow.on) return 0;
    const double alt_ft = pressure_ft(), ias = indicated_kt();
    const double b = buffet(model.out.cl_ratio, ny_f, model.out.stall, 0.5 * (model.e[0].frac + model.e[1].frac)) * clampd(model.out.V / 40.0, 0, 1);
    const double door = canopy.pos() > 0.05 ? 0.08 * clampd((ias - 90.0) / 30.0, 0, 1) : 0;       // tettuccio aperto in volo: ridurre a 90 KIAS [ND 5-14]; ampiezza STIMA
    const double bay = CargoOpen::shake(cargo.leaf(), wow.on, ias);       // smontato niente scuotimento fino a 300 KIAS: il manuale non ne parla
    return door + bay + std::max(b, limit_shake(ias, alt_ft, model.gear, model.flap, cargo.removed));
}
static double shake_amplitude() {
    const double turn[2] = {model.e[0].rpm, model.e[1].rpm}, hurt = damage.shake(indicated_kt(), turn);
    double props = 0;
    for (int k = 0; k < 2; k++) props += Vibration::engine(turn[k], model.e[k].power / eng::P_MAX, damage.cell[C_ENG_L + k]);
    const double more = hurt + vib.total(props, snd_guns);
    if (wow.on) return clampd(ground_shake(surf_speed / KT, model.past_gate ? std::max(-model.e[0].pitch * std::min(turn[0], 1.0), -model.e[1].pitch * std::min(turn[1], 1.0)) : 0) + more, 0, 0.5);
    return clampd(std::max(air_shake(), stall_warn.on ? 0.06 : 0.0) + more + overstress.shake(indicated_kt()), 0, 0.5);       // 0.06 scuotitore [STIMA]
}
double ed_fm_get_shake_amplitude() { const double a = shake_amplitude(); return finite(a) ? a : 0.0; }

EXPORT_ED_FM_PHYSICS_IMP size_t ed_fm_debug_watch(int level, char* buffer, size_t maxlen) {
    return (size_t)sprintf_s(buffer, maxlen, "OV-10 IAS %.0f kt  alpha %.1f  CL %.2f  flap %.0f  TQ %.0f/%.0f lb*ft  fuel %.0f kg",
                             indicated_kt(), model.out.alpha / D2R, model.out.CL, model.flap,
                             model.e[0].torque_ind, model.e[1].torque_ind, fuel);
}
