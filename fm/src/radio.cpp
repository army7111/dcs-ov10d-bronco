// Corrente alle radio di DCS: UHF AN/ARC-51, VHF-FM n. 1 e n. 2, HF. I dispositivi sono classi di DCS (avUHF_ARC_164 la UHF, avDefaultLuaRadio le altre), le manopole le leggono
// Systems/uhf_panel.lua, fm_hf_panel.lua e ics_panel.lua: da Lua pero' alla UHF la corrente non si puo' dare, e senza corrente il comunicatore resta spento e la torre non risponde (provato in DCS il 28/12/2026).
// Qui si chiamano per nome le funzioni pubbliche di CockpitBase.dll. Se una manca, o qualcosa va storto, non si fa niente: il resto dell'aereo vola lo stesso, e una radio che cade non ferma le altre.
// Parametri letti, <R> = UHF, FM1, FM2, HF: OV10_<R>_DEV = numero del dispositivo (0 = radio vera spenta in controls.lua), OV10_<R>_ON = 1 accesa e alimentata, OV10_<R>_VOL = volume 0..1,
// OV10_<R>_SQ = 1 silenziamento inserito (nemmeno questi si possono dare da Lua). Per tutte: OV10_UHF_ELEC = numero dell'impianto elettrico, OV10_RADIO_SEL = dispositivo scelto con ICS_XMIT, 0 = nessuno.
// Le radio generiche (avDefaultLuaRadio) corrente e volume li prendono da ics_panel.lua: qui si da' il silenziamento, che nasce assente, e si sceglie quale trasmette.
// Senza il collegamento alla barra la corrente data da setElecPower si perde subito (provato in DCS).
#include <windows.h>
#include <cstdio>
#include "ov10_radio.h"

// Solo i nomi: servono a dynamic_cast per trovare le parti dell'oggetto di DCS, che in CockpitBase.dll si chiamano cosi'.
namespace cockpit {
class avDevice { public: virtual ~avDevice() {} };
class avBaseRadio { public: virtual ~avBaseRadio() {} };
class avBasicElectric { public: virtual ~avBasicElectric() {} };
class avIntercom { public: virtual ~avIntercom() {} };
class avUHF_ARC_164 { public: virtual ~avUHF_ARC_164() {} };
class avDefaultLuaRadio { public: virtual ~avDefaultLuaRadio() {} };
class avSimpleElectricSystem { public: virtual ~avSimpleElectricSystem() {} };
}
using namespace cockpit;

namespace {
bool looked = false, missing = false;
double wait = 0;
char* contexts = nullptr;                                            // il primo e' l'abitacolo del giocatore
void* (*get_handle)(const char*) = nullptr;
bool (*read_raw)(const void*, double&, bool) = nullptr;
avDevice* (*get_device)(void*, unsigned) = nullptr;
void* (*get_communicator)(void*) = nullptr;
bool (*has_power)(const void*) = nullptr;
void (*set_power)(void*, bool) = nullptr;
void (*set_current)(void*) = nullptr;
void (*reset_current)() = nullptr;                                   // nessuna radio scelta; se manca, girando ICS_XMIT su INT resta scelta l'ultima
void (*connect_164)(void*, void*) = nullptr;
void (*squelch_present)(void*, bool) = nullptr;                      // queste due solo per le radio generiche: se mancano il fruscio resta com'e'
void (*squelch_on)(void*, bool) = nullptr;
void* (*get_dc_bus)(void*, int) = nullptr;
float (*get_volume)(const void*) = nullptr;
void (*set_volume)(void*, float) = nullptr;
bool (*get_squelch)(const void*) = nullptr;
void (*set_squelch)(void*, bool) = nullptr;

struct Set {
    const char* name;                                                // parametri OV10_<name>_*
    void *h_dev = nullptr, *h_on = nullptr, *h_vol = nullptr, *h_sq = nullptr;
    avDevice* linked = nullptr;                                      // radio gia' collegata alla barra
    bool dead = false, was_on = false;
    int was_sq = -1;                                                 // -1 = mai dato
    int event = 0;                                                   // da raccontare, uno per chiamata di radio_step
};
Set sets[] = {{"UHF"}, {"FM1"}, {"FM2"}, {"HF"}};
void *h_elec = nullptr, *h_sel = nullptr;
int current = 0;                                                     // numero del dispositivo che trasmette, dato da noi; 0 = nessuno
bool select_dead = false;
const char* said = "";

template <class T> bool find(HMODULE m, T& f, const char* name) { f = reinterpret_cast<T>(GetProcAddress(m, name)); return f != nullptr; }
bool look() {
    HMODULE m = GetModuleHandleA("CockpitBase.dll");
    if (!m) return false;
    find(m, reset_current, "?resetCurrent@avCommunicator@cockpit@@SAXXZ");
    find(m, squelch_present, "?set_squelch_present@DynamicBaseRadio@cockpit@@QEAAX_N@Z");
    find(m, squelch_on, "?set_squelch_on_off@DynamicBaseRadio@cockpit@@QEAAX_N@Z");
    return find(m, get_handle, "ed_cockpit_get_parameter_handle") && find(m, read_raw, "ed_cockpit_parameter_value_to_number")
        && find(m, contexts, "?contexts@ccCockpitContext@cockpit@@0PAV12@A")
        && find(m, get_device, "?get_wide_device@ccCockpitContext@cockpit@@QEAAPEAVavDevice@2@I@Z")
        && find(m, get_communicator, "?getCommunicator@avBaseRadio@cockpit@@QEAAAEAVavCommunicator@2@XZ")
        && find(m, has_power, "?getElecPower@avBaseRadio@cockpit@@UEBA_NXZ")
        && find(m, set_power, "?setElecPower@avBaseRadio@cockpit@@UEAAX_N@Z")
        && find(m, connect_164, "?connect_electric@avUHF_ARC_164@cockpit@@IEAAXAEAVItemBase@Elec@EagleFM@@@Z")
        && find(m, get_dc_bus, "?getDCbus@avSimpleElectricSystem@cockpit@@QEAAAEAVWire@Elec@EagleFM@@H@Z")
        && find(m, get_volume, "?get_volume@avBaseRadio@cockpit@@MEBAMXZ") && find(m, set_volume, "?set_volume@avBaseRadio@cockpit@@MEAAXM@Z")
        && find(m, get_squelch, "?get_squelch@avBaseRadio@cockpit@@IEBA_NXZ") && find(m, set_squelch, "?set_squelch@avBaseRadio@cockpit@@IEAAX_N@Z")
        && find(m, set_current, "?setAsCurrent@avCommunicator@cockpit@@QEAAXXZ");
}
double value(void* h) { double v = 0; if (h) read_raw(h, v, false); return v; }
int number(void* h) { return static_cast<int>(value(h)); }
avDevice* device(int id) { return get_device(contexts, static_cast<unsigned>(id)); }
void* open(const char* name, const char* what) { char s[32]; std::snprintf(s, sizeof s, "OV10_%s_%s", name, what); return get_handle(s); }

bool link(avDevice* d) {                                             // alla barra in c.c. numero 1 dell'impianto di DCS
    auto* system = dynamic_cast<avSimpleElectricSystem*>(device(number(h_elec)));
    if (!system) return false;
    if (auto* a = dynamic_cast<avUHF_ARC_164*>(d)) connect_164(a, get_dc_bus(system, 1));
    else return false;
    return true;
}

// corrente, volume e silenziamento di una radio
void feed(Set& s) {
    if (!s.h_dev) { s.h_dev = open(s.name, "DEV"); s.h_on = open(s.name, "ON"); s.h_vol = open(s.name, "VOL"); s.h_sq = open(s.name, "SQ"); }
    const int id = number(s.h_dev);
    if (id <= 0) return;
    avDevice* d = device(id);
    auto* electric = dynamic_cast<avBasicElectric*>(d);              // le due funzioni della corrente vogliono questa parte dell'oggetto, non l'inizio
    auto* radio = dynamic_cast<avBaseRadio*>(d);
    if (!electric || !radio) return;
    const bool on = value(s.h_on) > 0.5;
    if (auto* own = dynamic_cast<avDefaultLuaRadio*>(d)) {
        if (s.linked != d) { s.linked = d; s.was_on = false; s.was_sq = -1; if (squelch_present) squelch_present(own, true); }
        const int sq = value(s.h_sq) > 0.5;
        if (squelch_on && sq != s.was_sq) { squelch_on(own, sq != 0); s.was_sq = sq; }
        if (on == s.was_on) return;
        s.was_on = on;
        if (on && current == id) current = 0;
        s.event = on ? 1 : 2;
        return;
    }
    if (on && s.linked == d) {
        const float now = get_volume(radio), want = static_cast<float>(value(s.h_vol));
        if (now >= 0 && now <= 1 && want >= 0 && want <= 1 && (now > want + 0.005f || now < want - 0.005f)) set_volume(radio, want);
        const bool sq = value(s.h_sq) > 0.5;
        if (get_squelch(radio) != sq) set_squelch(radio, sq);
    }
    if (has_power(electric) == on) return;
    if (on && s.linked != d) { if (!link(d)) return; s.linked = d; }
    set_power(electric, on);
    if (on && current == id) current = 0;                            // riaccesa: va scelta di nuovo
    s.event = on ? 1 : 2;
}

// trasmette solo la radio scelta con ICS_XMIT, e solo se e' accesa. Se si spegne resta scelta: muta lo e' gia'
void select() {
    const int want = number(h_sel);
    if (want == current) return;
    for (Set& s : sets) {
        if (s.dead || want <= 0 || !s.linked || number(s.h_dev) != want || value(s.h_on) < 0.5) continue;
        if (auto* radio = dynamic_cast<avBaseRadio*>(device(want))) { set_current(get_communicator(radio)); current = want; }
        return;
    }
    if (current && reset_current) reset_current();
    current = 0;
}
void guarded_feed(Set& s) { __try { feed(s); } __except (EXCEPTION_EXECUTE_HANDLER) { s.dead = true; s.event = -1; } }      // una radio che cade non ferma le altre

// Voce di DCS (VoIP): il microfono su XMIT (OV10_MIC = 1, ics_panel.lua) parla sulla radio scelta, se e' accesa. avIntercom di DCS conosce solo il menu, quindi la voce la mandiamo noi.
// ed_cockpit_voip_start_stop_transmission(numero del dispositivo, premuto): falso se la radio non e' registrata. Le nostre quattro lo sono (dcs.log: "WebRTC VOIP init: registered radio").
// Sta da sola, fuori da look(): serve a ogni passo, e se manca le radio vanno lo stesso.
bool (*talk)(unsigned, bool) = nullptr;
void (*allow)(unsigned, bool) = nullptr;
void (*write)(void*, double) = nullptr;
void *h_mic = nullptr, *h_want = nullptr, *h_voice = nullptr;
int talking = 0, refused = 0;                                        // dispositivo che parla; quello rifiutato, da non richiedere finche' il tasto resta premuto
bool voice_looked = false, voice_dead = false;
void voice() {
    if (!voice_looked) {
        voice_looked = true;
        HMODULE m = GetModuleHandleA("CockpitBase.dll");
        if (!m || !find(m, get_handle, "ed_cockpit_get_parameter_handle") || !find(m, read_raw, "ed_cockpit_parameter_value_to_number") || !find(m, write, "ed_cockpit_update_parameter_with_number")
            || !find(m, talk, "ed_cockpit_voip_start_stop_transmission")) { voice_dead = true; return; }
        find(m, allow, "ed_cockpit_voip_enable_for_transmission");
        h_mic = get_handle("OV10_MIC"); h_want = get_handle("OV10_RADIO_SEL"); h_voice = get_handle("OV10_VOICE");
        for (Set& s : sets) { s.h_dev = open(s.name, "DEV"); s.h_on = open(s.name, "ON"); s.h_vol = open(s.name, "VOL"); s.h_sq = open(s.name, "SQ"); }
        write(h_voice, 0);
    }
    int want = 0;
    if (number(h_mic) == 1) for (Set& s : sets) if (number(h_want) > 0 && number(s.h_dev) == number(h_want) && value(s.h_on) > 0.5) want = number(h_want);
    if (!want) refused = 0;
    if (want == talking || (want && want == refused)) return;
    if (talking) talk(static_cast<unsigned>(talking), false);
    talking = refused = 0;
    if (want) {
        if (allow) allow(static_cast<unsigned>(want), true);
        (talk(static_cast<unsigned>(want), true) ? talking : refused) = want;
    }
    write(h_voice, refused ? -1 : talking);
}
void guarded_voice() { __try { voice(); } __except (EXCEPTION_EXECUTE_HANDLER) { voice_dead = true; } }

// Menu radio dal microfono della manetta (RAlt+\\): OV10_MENU = 1 premuto, 0 lasciato (ics_panel.lua). Con le comunicazioni realistiche il comando comune iCommandToggleCommandMenu in volo
// non apre niente (visto in DCS il 29/12/2026): il menu lo apre il pulsante di trasmissione dell'interfono, come negli altri moduli. OV10_MENU_OK = 1 se la strada c'e', -1 se no: allora Lua usa il comando comune.
void (*push_to_talk)(void*, bool) = nullptr;
void *h_menu = nullptr, *h_menu_ok = nullptr, *h_ics = nullptr;
bool menu_looked = false, menu_dead = false, menu_down = false;
void menu() {
    if (!menu_looked) {
        menu_looked = true;
        HMODULE m = GetModuleHandleA("CockpitBase.dll");
        if (!m || !find(m, get_handle, "ed_cockpit_get_parameter_handle") || !find(m, read_raw, "ed_cockpit_parameter_value_to_number") || !find(m, write, "ed_cockpit_update_parameter_with_number")) { menu_dead = true; return; }
        h_menu = get_handle("OV10_MENU"); h_menu_ok = get_handle("OV10_MENU_OK"); h_ics = get_handle("OV10_ICS_DEV");
        const bool ok = find(m, push_to_talk, "?pushToTalk@avIntercom@cockpit@@IEAAX_N@Z") && find(m, contexts, "?contexts@ccCockpitContext@cockpit@@0PAV12@A")
            && find(m, get_device, "?get_wide_device@ccCockpitContext@cockpit@@QEAAPEAVavDevice@2@I@Z");
        write(h_menu_ok, ok ? 1 : -1);
        if (!ok) { menu_dead = true; return; }
    }
    const bool down = value(h_menu) > 0.5;
    if (down == menu_down) return;
    menu_down = down;
    auto* ics = number(h_ics) > 0 ? dynamic_cast<avIntercom*>(device(number(h_ics))) : nullptr;
    if (ics) push_to_talk(ics, down);
    else { write(h_menu_ok, -1); menu_dead = true; }
}
void guarded_menu() { __try { menu(); } __except (EXCEPTION_EXECUTE_HANDLER) { menu_dead = true; __try { write(h_menu_ok, -1); } __except (EXCEPTION_EXECUTE_HANDLER) {} } }

// ADF AN/ARA-50: lo fa la stessa radio UHF di DCS in posizione ADF (la manopola la gira Systems/uhf_panel.lua). Qui si leggono il rilevamento e se il ricevitore sente qualcuno.
// Parametri: OV10_ADF_ON = 1 funzione su ADF; in uscita OV10_ADF_OK (1 letto, -1 strada assente), OV10_ADF_B rilevamento in radianti, OV10_ADF_SIG segnale ricevuto
struct Adf {
    float (*bearing)(const void*) = nullptr;
    bool (*signal)(const void*) = nullptr;
    void *h_dev = nullptr, *h_on = nullptr, *h_ok = nullptr, *h_b = nullptr, *h_sig = nullptr;
    bool looked = false, dead = false;
    double wait = 0;
} df;
void adf() {
    Adf& a = df;
    if (missing || !looked) return;                      // get_handle, write e gli altri li ha gia' trovati look()
    if (!a.looked) {
        a.looked = true;
        HMODULE m = GetModuleHandleA("CockpitBase.dll");
        a.h_dev = get_handle("OV10_UHF_DEV"); a.h_on = get_handle("OV10_ADF_ON"); a.h_ok = get_handle("OV10_ADF_OK"); a.h_b = get_handle("OV10_ADF_B"); a.h_sig = get_handle("OV10_ADF_SIG");
        if (!m || !find(m, write, "ed_cockpit_update_parameter_with_number") || !find(m, a.bearing, "?getBearing@avUHF_ARC_164@cockpit@@UEBAMXZ") || !find(m, a.signal, "?isSignalReceived@avReceiver@cockpit@@UEBA_NXZ")) { write(a.h_ok, -1); a.dead = true; return; }
    }
    if (value(a.h_on) < 0.5) { write(a.h_ok, 0); return; }
    avDevice* d = device(number(a.h_dev));
    auto* set = dynamic_cast<avUHF_ARC_164*>(d);
    auto* radio = dynamic_cast<avBaseRadio*>(d);
    if (!set || !radio) return;
    const double b = a.bearing(set);
    write(a.h_b, b == b && b > -100 && b < 100 ? b : 0); write(a.h_sig, a.signal(get_communicator(radio))); write(a.h_ok, 1);
}
void guarded_adf() { __try { adf(); } __except (EXCEPTION_EXECUTE_HANDLER) { df.dead = true; __try { write(df.h_ok, -1); } __except (EXCEPTION_EXECUTE_HANDLER) {} } }
void hush() { __try { if (talking && !voice_dead) talk(static_cast<unsigned>(talking), false); } __except (EXCEPTION_EXECUTE_HANDLER) {} talking = refused = 0; }
bool guarded_select() { __try { select(); return true; } __except (EXCEPTION_EXECUTE_HANDLER) { return false; } }
}  // namespace

int radio_step(double dt) {
    if (!voice_dead) guarded_voice();
    if (!menu_dead) guarded_menu();
    if (!df.dead && (df.wait += dt) >= 0.1) { df.wait = 0; guarded_adf(); }
    if (missing) return 0;
    if ((wait += dt) >= 0.2) {
        wait = 0;
        if (!looked) {
            looked = true;
            if (!look()) { missing = true; said = "tutte"; return -2; }
            h_elec = get_handle("OV10_UHF_ELEC"); h_sel = get_handle("OV10_RADIO_SEL");
        }
        for (Set& s : sets) if (!s.dead) guarded_feed(s);
        if (!select_dead && !guarded_select()) { select_dead = true; said = "scelta"; return -1; }
    }
    for (Set& s : sets) if (s.event) { const int e = s.event; s.event = 0; said = s.name; return e; }
    return 0;
}
const char* radio_name() { return said; }
void radio_release() {
    hush(); voice_looked = voice_dead = false; h_mic = h_want = h_voice = nullptr;
    df = Adf{};
    menu_looked = menu_dead = menu_down = false; h_menu = h_menu_ok = h_ics = nullptr;
    for (Set& s : sets) s = Set{s.name};
    h_elec = h_sel = nullptr; current = 0; looked = missing = select_dead = false; wait = 0; said = "";
}
