// Danni, guasti degli impianti, incendi, avarie previste e riparazione: celle di DCS -> stato di salute del nucleo (Health in ov10_core.h).
// Contratto: reference/dcs/08_danni.md. Senza dipendenze da DCS, provato da fm/test/systems.cpp. ND = NATOPS OV-10D, pagina del manuale.
// Il manuale dice CHE COSA succede; quanto in fretta e con che probabilita' non lo dice nessuna fonte: quei numeri sono tutti STIMA.
// Con tutto a 1 il volo e' identico, bit per bit, a quello senza danni.
#pragma once
#include <cstdint>
#include <cstring>
#include "ov10_core.h"

namespace ov10 {

// Numeri di Scripts/Aircrafts/_Common/Damage.lua di DCS [contratto, cap. 1]. ENG = trave davanti a x -0.65, BOOM = trave dietro
enum Cell { C_NOSE = 0, C_CABIN = 3, C_SPON_L = 9, C_SPON_R = 10, C_ENG_L = 11, C_ENG_R = 12, C_WOUT_L = 23, C_WOUT_R = 24, C_AIL_L = 25, C_AIL_R = 26, C_FLAP_L_OUT = 31, C_FLAP_R_OUT = 32,
            C_WING_L = 35, C_WING_R = 36, C_FLAP_L = 37, C_FLAP_R = 38, C_FIN_L = 39, C_FIN_R = 40, C_ELEV = 51, C_RUD_L = 53, C_RUD_R = 54, C_TAIL = 55, C_BOOM_L = 56, C_BOOM_R = 57,
            C_FUSE = 82, C_WHEEL_F = 83, C_WHEEL_L = 84, C_WHEEL_R = 85, C_CREW_1 = 90, C_CREW_2 = 91, C_CANOPY = 99, C_COUNT = 200 };

// Componenti: sempre la sinistra subito prima della destra
enum Part { K_PITOT, K_FLIR, K_LAMP, K_NWS, K_AOA, K_OXY, K_HYD, K_GYRO, K_INV3, K_OIL_L, K_OIL_R, K_GEN_L, K_GEN_R, K_LINE_L, K_LINE_R, K_BATT_L, K_BATT_R, K_TCAB_L, K_TCAB_R,
            K_UHF, K_TACAN, K_COMPASS, K_INV1, K_INV2, K_TANK_L, K_TANK_R, K_TOUT_L, K_TOUT_R, K_FEED, K_ACAB_L, K_ACAB_R, K_GUN_L, K_GUN_R, K_FM1, K_FM2, K_HF, K_IFF, K_COUNT };
// Nomi: dove esiste, quello dell'avaria dell'editor (contratto, cap. 5)
const char* const PART_NAME[K_COUNT] = {"PITOT", "FLIR", "LAMP", "NWS", "AOA", "OXY", "HYD_LEAK", "GYRO", "INV3", "L_OIL", "R_OIL", "L_GEN", "R_GEN", "L_FUEL_LINE", "R_FUEL_LINE", "L_BATTERY", "R_BATTERY",
            "L_TAIL_CABLE", "R_TAIL_CABLE", "UHF", "TACAN", "COMPASS", "INV1", "INV2", "L_FUEL_LEAK", "R_FUEL_LEAK", "L_TANK_OUT", "R_TANK_OUT", "FEED_TANK", "L_AIL_CABLE", "R_AIL_CABLE", "L_GUNS", "R_GUNS", "FM1", "FM2", "HF", "IFF"};

// Dove sta ogni cosa [contratto, cap. 2; ND fig. 1-1, numeri fra parentesi] e k = esposizione: quota della cella che il componente occupa vista da chi spara. k tutti STIMA.
// Due posti seguono la figura e non la tabella del contratto: batterie (46) una per trave, x -0.44..-0.66 misurata sul foglio 2, cioe' nella cella del motore;
// invertitori 1 e 2 (57, "electronics equipment bay (right): inverters") nella trave destra e non dietro la cabina.
struct Site { int cell; Part part; double k; };
const Site SITES[] = {
    {C_NOSE, K_PITOT, 0.25}, {C_NOSE, K_FLIR, 0.60}, {C_NOSE, K_LAMP, 0.25}, {C_NOSE, K_NWS, 0.25},                       // (1) (27) (29)
    {C_CABIN, K_AOA, 0.15}, {C_CABIN, K_OXY, 0.25},                                                                        // (24) (8)
    {C_FUSE, K_HYD, 0.40}, {C_FUSE, K_GYRO, 0.20}, {C_FUSE, K_INV3, 0.35},                                                 // (10) (21) (15)
    {C_ENG_L, K_OIL_L, 0.80}, {C_ENG_L, K_GEN_L, 0.45}, {C_ENG_L, K_LINE_L, 0.50}, {C_ENG_L, K_BATT_L, 0.30},
    {C_ENG_R, K_OIL_R, 0.80}, {C_ENG_R, K_GEN_R, 0.45}, {C_ENG_R, K_LINE_R, 0.50}, {C_ENG_R, K_BATT_R, 0.30},
    {C_BOOM_L, K_TCAB_L, 0.35}, {C_BOOM_L, K_UHF, 0.40}, {C_BOOM_L, K_TACAN, 0.40}, {C_BOOM_L, K_COMPASS, 0.30},           // (48)
    {C_BOOM_R, K_TCAB_R, 0.35}, {C_BOOM_R, K_INV1, 0.35}, {C_BOOM_R, K_INV2, 0.35},                                        // (57)
    {C_WING_L, K_TANK_L, 0.90}, {C_WING_L, K_FEED, 0.15}, {C_WING_L, K_ACAB_L, 0.30},                                      // (39) (40)
    {C_WING_R, K_TANK_R, 0.90}, {C_WING_R, K_FEED, 0.15}, {C_WING_R, K_ACAB_R, 0.30},
    {C_WOUT_L, K_TOUT_L, 0.40}, {C_WOUT_R, K_TOUT_R, 0.40},                                                                // (38)
    {C_SPON_L, K_GUN_L, 0.70}, {C_SPON_R, K_GUN_R, 0.70},                                                                  // (22)
    {C_BOOM_L, K_FM2, 0.30}, {C_BOOM_R, K_FM1, 0.30}, {C_BOOM_R, K_IFF, 0.30}, {C_FUSE, K_HF, 0.25},                       // (48) FM n. 2; (57) FM n. 1 e IFF-SIF; (13) HF
};
// Pezzi che cadono con quello che li regge (deps_cells del contratto): la DLL non aspetta che lo dica DCS
const int DEPS[][2] = {{C_WING_L, C_WOUT_L}, {C_WING_L, C_FLAP_L}, {C_WOUT_L, C_FLAP_L_OUT}, {C_WOUT_L, C_AIL_L}, {C_WING_R, C_WOUT_R}, {C_WING_R, C_FLAP_R}, {C_WOUT_R, C_FLAP_R_OUT},
            {C_WOUT_R, C_AIL_R}, {C_FIN_L, C_RUD_L}, {C_FIN_R, C_RUD_R}, {C_TAIL, C_ELEV}};
// Resistenza in piu' a cella distrutta, CD riferito all'ala; l'aereo pulito ha 0.020 di corpo. Tutte STIMA
struct Rough { int cell, where; double cd; };       // where: 0 sinistra, 1 fusoliera, 2 destra
const Rough ROUGH[] = {{C_NOSE, 1, 0.010}, {C_CABIN, 1, 0.006}, {C_FUSE, 1, 0.008}, {C_CANOPY, 1, 0.004}, {C_SPON_L, 1, 0.003}, {C_SPON_R, 1, 0.003},
            {C_ENG_L, 0, 0.006}, {C_BOOM_L, 0, 0.005}, {C_ENG_R, 2, 0.006}, {C_BOOM_R, 2, 0.005}};

// Generatore casuale nostro (splitmix64, dominio pubblico): stesso seme, stessi guasti su ogni compilatore
struct Dice { std::uint64_t s = 1;
    double roll() { std::uint64_t z = (s += 0x9E3779B97F4A7C15ull); z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; return (double)((z ^ (z >> 31)) >> 11) / 9007199254740992.0; } };

struct DamageIn {                                    // quel che i guasti devono sapere dell'aereo
    bool running[2] = {false, false}, lit[2] = {false, false}, sov[2] = {false, false};      // motore acceso, fiamma, FUEL EMERG SHUT OFF chiusa
    double rpm[2] = {0, 0}, egt[2] = {15, 15}, gear = 1;
    bool bleed[2] = {true, true};                    // aria di spillamento aperta: porta il fumo in cabina [ND 5-12]
    bool has_fuel = true, immortal = false;
    bool wet[2][2] = {{true, true}, {true, true}};   // c'e' carburante nel serbatoio alare [lato][0 interno, 1 esterno]: vuoto o caduto con l'ala non alimenta fiamme
};
// Quello che la DLL passa a DCS: danno di una cella o fuoco (contratto, cap. 4)
struct DamageEvent { bool fire = false; int index = 0; double value = 0, pos[3] = {0, 0, 0}; };

struct Damage {
    // --- costanti, tutte STIMA salvo dove detto
    static constexpr double ECHO = 0.005;            // sotto questa differenza e' l'eco di un nostro evento, non un colpo: DCS la rimanda a scatti di 1/252 (misurato il 27/12: 0.30 di danno torna 0.698)
    static constexpr double OIL_EMPTY = 14.0;        // s per svuotare il serbatoio a tubo tranciato: 1.25 gal utili a 4-7 gal/min [ND 1-12]; un foro piccolo va col quadrato della gravita'
    static constexpr double OIL_LOW = 0.5, OIL_DRY = 0.05;       // sotto la meta' la pompa pesca aria: la pressione oscilla e cala; sotto il 5% non c'e' piu'
    static constexpr double SEIZE = 60.0;            // s di moto senz'olio prima del grippaggio
    static constexpr double HYD_EMPTY = 60.0;        // s per perdere i 0.6 gal del serbatoio [quantita' ND 1-53] col foro massimo
    static constexpr double SEAL_MAX = 0.6, SEAL_T = 30.0;       // foro piccolo: il telo autosigillante [ND 1-20] lo chiude con questa costante di tempo, s
    static constexpr double TANK_FLOW = 0.40, LINE_FLOW = 0.10;  // kg/s a gravita' 1: serbatoio; tubo del motore, poco sopra il consumo a potenza militare (0.077 [ND fig. 11-32])
    static constexpr double ENG_FIRE = 0.3;          // integrita' del motore sotto cui la gondola prende fuoco di sicuro, se e' calda e c'e' carburante
    static constexpr double HOT = 250.0;             // C dello scarico
    static constexpr double LEAK_FIRE = 40.0;        // s in media fra la perdita sul motore caldo e l'incendio, a gravita' 1
    static constexpr double GROW = 40.0, FADE = 15.0;            // s: fuoco alimentato da zero a pieno, fuoco affamato da pieno a zero
    static constexpr double STUB0 = 0.10, STUB1 = 0.60, STUB_T = 60.0;   // probabilita' che resti acceso lo stesso ("if fire persists" [ND 5-11]): cresce con quanto ha gia' bruciato
    static constexpr double KEEP = 0.45, BURNT = 240.0;          // intensita' a cui resta; s di fuoco dopo i quali non c'e' piu' niente da bruciare
    static constexpr double EAT_ENG = 45.0, EAT_WING = 60.0;     // s di fuoco pieno per consumare il motore, poi l'ala interna
    static constexpr double STEP = 0.05;             // il danno del fuoco va a scatti: un evento a DCS ogni 5%
    static constexpr double TIRE = 25.0;             // s di fuoco pieno prima che scoppi la gomma nella gondola [ND 5-12: succede; il tempo no]
    static constexpr double DETECT = 0.05;           // intensita' che accende la spia FIRE
    static constexpr double FOAM = 0.03;             // probabilita' che un colpo al serbatoio lo incendi: la schiuma [ND 1-20] lo rende raro
    static constexpr double WEAK = 0.35;             // forza persa da un pilota ferito quasi a morte

    double cell[C_COUNT], told[C_COUNT];             // integrita'; ultima che DCS conosce, l'abbia detta lui o noi
    double hurt[K_COUNT];                            // gravita' del guasto: 0 sano, 0.25..1
    bool eng_fail[2], hyd_fail, flaps_fail, boost_fail;          // avarie previste dall'editor (tabella Failures di OV-10D.lua)
    double seal[K_COUNT], oil[2], wear[2], fluid;    // foro del serbatoio ancora aperto, olio e fluido rimasti, usura senz'olio: 0..1
    double fire[2], burn[2], luck[2], eat[2], heat[2], wfire[2], weat[2];       // gondole: intensita', s di fuoco, sorte, danno in sospeso, gomma; ali
    double smoke, wave;                              // fumo in cabina 0..1; orologio del pendolamento
    bool seized[2], tire[2];
    double sent[4] = {0, 0, 0, 0};                   // scala dei fuochi gia' comunicata a DCS
    Dice dice;

    Damage() { repair(); }
    void repair() {
        for (int i = 0; i < C_COUNT; i++) cell[i] = told[i] = 1;
        for (int i = 0; i < K_COUNT; i++) { hurt[i] = 0; seal[i] = 1; }
        for (int k = 0; k < 2; k++) { eng_fail[k] = seized[k] = tire[k] = false; oil[k] = 1; wear[k] = fire[k] = burn[k] = luck[k] = eat[k] = heat[k] = wfire[k] = weat[k] = 0; }
        hyd_fail = flaps_fail = boost_fail = false; fluid = 1; smoke = wave = 0;         // sent resta: i fuochi accesi in DCS vanno spenti con un evento
    }
    void restart(std::uint64_t seed) { repair(); for (double& s : sent) s = 0; dice.s = seed; }     // missione nuova: DCS non ha fuochi nostri

    // --- colpi
    // integrita' comunicata da DCS; risale solo con la riparazione
    bool hit(int element, double integrity) {
        if (element < 0 || element >= C_COUNT || !(integrity == integrity)) return false;
        const double now = clampd(integrity, 0, 1);
        told[element] = std::min(told[element], now);
        if (now >= cell[element] - ECHO && !(now <= 0 && cell[element] > 0)) return true;
        lower(element, now);
        return true;
    }
    // danno deciso da noi (fuoco, gomma, sovraccarico): next_event() lo racconta a DCS
    void lower(int c, double now) {
        now = clampd(now, 0, 1);
        const double drop = cell[c] - now;
        if (drop <= 0) return;
        cell[c] = now;
        for (const Site& s : SITES) if (s.cell == c && (hurt[s.part] <= 0 || seal[s.part] < 1)) {      // un serbatoio che si sta richiudendo, o gia' richiuso, si puo' forare di nuovo
            const double r = dice.roll(), g = dice.roll();
            if (r < 1 - std::pow(1 - drop, s.k)) shatter(s.part, 0.25 + 0.75 * g);           // contratto, cap. 2
        }
        if (now <= 0) for (const auto& d : DEPS) if (d[0] == c) lower(d[1], 0);
    }
    void shatter(int p, double g) {
        hurt[p] = std::max(hurt[p] * seal[p], g); seal[p] = 1;                                                   // vale il foro piu' grande ancora aperto
        const int side = p == K_TANK_R || p == K_TOUT_R; const bool out = p == K_TOUT_L || p == K_TOUT_R;
        if ((p == K_TANK_L || p == K_TANK_R || (out && !torn(side))) && dice.roll() < FOAM) wfire[side] = std::max(wfire[side], 0.1);
    }
    void ignite(int k) { if (fire[k] <= 0) { fire[k] = 0.1; burn[k] = heat[k] = 0; luck[k] = dice.roll(); } }
    // avaria prevista dall'editor (contratto, cap. 5): stesso effetto del componente colpito, gravita' STIMA
    bool fail(const char* id) {
        if (!id) return false;
        static const struct { const char* id; int part; double g; } LIST[] = {{"L_OIL", K_OIL_L, .5}, {"R_OIL", K_OIL_R, .5}, {"L_GEN", K_GEN_L, 1}, {"R_GEN", K_GEN_R, 1}, {"INV1", K_INV1, 1}, {"INV2", K_INV2, 1},
            {"INV3", K_INV3, 1}, {"PITOT", K_PITOT, .4}, {"GYRO", K_GYRO, 1}, {"AOA", K_AOA, 1}, {"FLIR", K_FLIR, 1}, {"UHF", K_UHF, 1}, {"TACAN", K_TACAN, 1}, {"COMPASS", K_COMPASS, 1}, {"FM1", K_FM1, 1}, {"FM2", K_FM2, 1}, {"HF", K_HF, 1}, {"IFF", K_IFF, 1},
            {"L_FUEL_LEAK", K_TANK_L, .8}, {"R_FUEL_LEAK", K_TANK_R, .8}, {"NWS", K_NWS, 1}, {"L_AIL_CABLE", K_ACAB_L, 1}, {"R_AIL_CABLE", K_ACAB_R, 1}, {"L_TAIL_CABLE", K_TCAB_L, 1}, {"R_TAIL_CABLE", K_TCAB_R, 1}};
        for (const auto& f : LIST) if (!std::strcmp(id, f.id)) { hurt[f.part] = std::max(hurt[f.part] * seal[f.part], f.g); seal[f.part] = 1; return true; }
        if (!std::strcmp(id, "L_ENGINE")) eng_fail[0] = true;
        else if (!std::strcmp(id, "R_ENGINE")) eng_fail[1] = true;
        else if (!std::strcmp(id, "BOOST_PUMP")) boost_fail = true;
        else if (!std::strcmp(id, "FLAPS")) flaps_fail = true;
        else if (!std::strcmp(id, "HYD")) hyd_fail = true;
        else if (!std::strcmp(id, "L_FIRE") || !std::strcmp(id, "R_FIRE")) { const int k = id[0] == 'R'; hurt[K_LINE_L + k] = std::max(hurt[K_LINE_L + k], 0.5); ignite(k); }
        else return false;
        return true;
    }

    // --- lo scorrere del tempo: olio, fluido, fori che si chiudono, incendi, fumo
    void step(const DamageIn& i, double dt) {
        wave = std::fmod(wave + dt, 100.0);
        if (hurt[K_HYD] > 0) fluid = std::max(fluid - dt * hurt[K_HYD] / HYD_EMPTY, 0.0);
        for (int p : {K_TANK_L, K_TANK_R, K_TOUT_L, K_TOUT_R, K_FEED}) if (hurt[p] > 0 && hurt[p] < SEAL_MAX) { seal[p] -= seal[p] * std::min(dt / SEAL_T, 1.0); if (seal[p] < 0.01) seal[p] = 0; }
        double fume = 0;
        for (int k = 0; k < 2; k++) {
            const double g = hurt[K_OIL_L + k], e = cell[C_ENG_L + k];
            if (g > 0 && i.rpm[k] > 0.10) oil[k] = std::max(oil[k] - dt * g * g * std::min(i.rpm[k], 1.0) / OIL_EMPTY, 0.0);      // a elica ferma non c'e' pressione che spinga fuori l'olio
            if (oil[k] <= OIL_DRY && i.running[k] && !seized[k]) {
                wear[k] += dt / SEIZE;
                if (wear[k] >= 1) { seized[k] = true; if (dice.roll() < 0.3 && i.has_fuel && !i.immortal) { hurt[K_LINE_L + k] = std::max(hurt[K_LINE_L + k], 0.4); ignite(k); } }       // un grippaggio su tre rompe la gondola [STIMA]
            }
            // incendio di gondola: carburante che esce sul motore caldo. Lo alimenta la perdita, e la perdita la chiude solo FUEL EMERG SHUT OFF, a monte della gondola [ND 5-11]
            const double flow = line_leak(k);
            const bool fed = i.has_fuel && !i.sov[k] && flow > 0, hot = i.lit[k] || i.egt[k] > HOT;
            if (fire[k] <= 0) { if (fed && hot && !i.immortal && (e < ENG_FIRE || dice.roll() < dt * flow / LINE_FLOW / LEAK_FIRE)) ignite(k); }
            else {
                burn[k] += dt * fire[k];
                const bool stub = luck[k] < STUB0 + STUB1 * std::min(burn[k] / STUB_T, 1.0);
                if (fed) fire[k] = std::min(fire[k] + dt / GROW, 1.0);
                else if (fire[k] > KEEP || !stub || burn[k] > BURNT) fire[k] = std::max(fire[k] - dt / FADE, stub && burn[k] <= BURNT ? KEEP : 0.0);
                if (!i.immortal) {
                    // gomma: a carrello su sta nel vano dietro il motore [ND 5-12: "putting the gear down may preclude further damage"]
                    if (i.gear < 0.5 && !tire[k] && cell[C_WHEEL_L + k] > 0 && (heat[k] += dt * fire[k]) >= TIRE) {
                        tire[k] = true; lower(C_WHEEL_L + k, 0); lower(C_ENG_L + k, e - 0.30); lower(C_WING_L + k, cell[C_WING_L + k] - 0.25); lower(C_BOOM_L + k, cell[C_BOOM_L + k] - 0.20);
                    }
                    eat[k] += dt * fire[k] / (cell[C_ENG_L + k] > 0 ? EAT_ENG : EAT_WING);
                    if (eat[k] >= STEP) { eat[k] -= STEP; const int c = cell[C_ENG_L + k] > 0 ? C_ENG_L + k : C_WING_L + k; lower(c, cell[c] - STEP < 1e-6 ? 0 : cell[c] - STEP); }
                }
                if (i.bleed[k]) fume = std::max(fume, 0.9 * fire[k]);
            }
            if (g > 0 && i.running[k] && oil[k] < 0.9 && i.bleed[k]) fume = std::max(fume, 0.3);                // olio nell'aria di spillamento [STIMA]
            // incendio dell'ala: vive finche' perde un serbatoio che ha ancora carburante
            const bool drip = i.has_fuel && ((i.wet[k][0] && tank_leak(K_TANK_L + k) > 0) || (i.wet[k][1] && !torn(k) && tank_leak(K_TOUT_L + k) > 0));
            if (wfire[k] <= 0) { if (drip && fire[k] > 0.8 && !i.immortal && dice.roll() < dt / LEAK_FIRE) wfire[k] = 0.1; }
            else {
                wfire[k] = drip ? std::min(wfire[k] + dt / GROW, 1.0) : std::max(wfire[k] - dt / FADE, 0.0);
                if (!i.immortal && (weat[k] += dt * wfire[k] / EAT_WING) >= STEP) { weat[k] -= STEP; lower(C_WING_L + k, cell[C_WING_L + k] - STEP < 1e-6 ? 0 : cell[C_WING_L + k] - STEP); }
            }
        }
        smoke += (fume - smoke) * std::min(dt / (fume > smoke ? 8.0 : 25.0), 1.0);                             // entra in 8 s, esce in 25 [STIMA]
        if (smoke < 1e-3 && fume <= 0) smoke = 0;
    }

    // --- quel che ne vede il resto dell'aereo
    bool bad(int p) const { return hurt[p] > 0; }
    bool hyd_out() const { return hyd_fail || fluid <= 0; }
    bool nws_out() const { return hyd_out() || bad(K_NWS); }
    bool fire_lamp(int k) const { return fire[k] > DETECT; }
    bool torn(int k) const { return cell[C_WOUT_L + k] <= 0; }                                                  // ala esterna staccata
    double wound(int who) const { return 1 - cell[C_CREW_1 + who]; }
    double brake(int side) const { return cell[C_WHEEL_L + side]; }
    double line_leak(int k) const { const double e = cell[C_ENG_L + k]; return std::max(LINE_FLOW * hurt[K_LINE_L + k], e < 0.5 ? 0.05 * (1 - 2 * e) : 0.0); }     // kg/s; il motore sfondato perde anche a tubo sano, da zero sotto meta` in su, senza scatto [STIMA]
    double tank_leak(int p) const { return TANK_FLOW * hurt[p] * seal[p]; }                                     // kg/s
    double sway(int k) const { return hurt[K_OIL_L + k] > 0 && oil[k] < OIL_LOW ? std::sin(2 * PI * 0.8 * wave) * 0.7 + std::sin(2 * PI * 1.93 * wave + 1) * 0.3 : 0; }      // "fluctuating" [ND 5-11]; ritmo STIMA
    // pressione dello strumento: a olio sano quella di sempre
    double oil_psi(int k, double rpm) const {
        const double p = eng::oil_psi(rpm);
        if (hurt[K_OIL_L + k] <= 0 || oil[k] >= OIL_LOW) return p;
        return oil[k] <= OIL_DRY ? 0.0 : p * std::max(oil[k] / OIL_LOW * (1 + 0.25 * sway(k)), 0.0);
    }
    bool need_repair() const {
        for (double c : cell) if (c < 1) return true;
        for (double h : hurt) if (h > 0) return true;
        return eng_fail[0] || eng_fail[1] || hyd_fail || flaps_fail || boost_fail || seized[0] || seized[1];
    }
    Health health() const {
        Health h;
        for (int k = 0; k < 2; k++) {
            h.wing[k] = cell[C_WING_L + k]; h.wing_out[k] = cell[C_WOUT_L + k]; h.ail[k] = cell[C_AIL_L + k];
            h.flap[k][0] = cell[C_FLAP_L + k]; h.flap[k][1] = cell[C_FLAP_L_OUT + k];
            h.fin[k] = cell[C_FIN_L + k]; h.rud[k] = cell[C_RUD_L + k];
            h.eng[k] = eng_fail[k] || seized[k] ? 0 : cell[C_ENG_L + k];
            h.ail_cable[k] = !bad(K_ACAB_L + k); h.feed[k] = hurt[K_LINE_L + k] < 0.8;                          // tubo quasi tranciato: il motore si spegne [soglia STIMA]
            h.oil[k] = oil[k] > OIL_DRY; h.pulse[k] = h.oil[k] ? 0.12 * sway(k) : 0;                            // "surges in engine rpm and torque" [ND 5-11]; 12% STIMA
        }
        h.tail = cell[C_TAIL]; h.elev = cell[C_ELEV]; h.hyd = !hyd_out(); h.flap_normal = !flaps_fail;
        h.tail_ctl = !(bad(K_TCAB_L) && bad(K_TCAB_R));
        for (const Rough& r : ROUGH) h.drag[r.where] += r.cd * (1 - cell[r.cell]);
        const double w = wound(0); h.hands = w >= 1 ? 0 : 1 - WEAK * w;
        return h;
    }
    // scuotimento per i danni grossi: bordi squarciati dell'ala e della coda con la pressione dinamica, elica e motore rovinati finche' girano. Ampiezze STIMA
    double shake(double kias, const double rpm[2]) const {
        double worst = 1, a = 0;
        for (int c : {C_WING_L, C_WING_R, C_WOUT_L, C_WOUT_R, C_FIN_L, C_FIN_R, C_TAIL, C_ELEV, C_BOOM_L, C_BOOM_R}) worst = std::min(worst, cell[c]);
        const double q = std::min(kias * kias / (200.0 * 200.0), 1.0);
        a = 0.15 * clampd((0.7 - worst) / 0.7, 0, 1) * q;
        for (int k = 0; k < 2; k++) a = std::max(a, std::max(0.12 * clampd((0.7 - cell[C_ENG_L + k]) / 0.7, 0, 1), oil[k] <= OIL_DRY ? 0.08 : 0.0) * clampd(rpm[k], 0, 1));
        return a;
    }
    // --- eventi verso DCS: uno per chiamata, falso quando DCS sa gia' tutto (il suo ciclo finisce sempre)
    bool next_event(DamageEvent& e) {
        for (int c = 0; c < C_COUNT; c++) if (cell[c] < told[c] - 1e-6) { told[c] = cell[c]; e = DamageEvent(); e.index = c; e.value = cell[c]; return true; }
        for (int n = 0; n < 4; n++) {
            const double f = n < 2 ? fire[n] : wfire[n - 2];
            if (f <= 0 ? sent[n] <= 0 : sent[n] > 0 && std::fabs(f - sent[n]) < 0.1 && !(f >= 1 && sent[n] < 1)) continue;
            // origine negli assi di DCS (x avanti, y alto, z destra): gondola x 0.3, z +-2.2 [contratto, cap. 4; modello 3D]; ala sul serbatoio interno, bordo d'uscita
            static const double AT[4][3] = {{0.3, 0.0, -2.2}, {0.3, 0.0, 2.2}, {-0.6, 0.55, -1.21}, {-0.6, 0.55, 1.21}};
            sent[n] = std::max(f, 0.0); e = DamageEvent(); e.fire = true; e.index = n + 1; e.value = sent[n];
            for (int k = 0; k < 3; k++) e.pos[k] = AT[n][k];
            return true;
        }
        return false;
    }
};

// Sovraccarico. Limiti d'impiego dell'OV-10D: +4.5/-1.0 g fino a 13142 lb, poi in linea retta fino a +4.0, qui a 14444 lb; rollando +3.6 [ND 1-62, 1-64].
// La cellula e' quella dell'OV-10A, che ne ammette 6.5 a 9700 lb, 5.5 a 11100 e 4.5 a 13142 [NA 1-65]: circa 60000 lb di portanza a ogni peso. Anche sulla D la resistenza e'
// quella [DEDOTTO]; in negativo scala allo stesso modo da -2.5 g [STIMA]. Oltre: scricchiola passato il limite d'impiego; da 1.15 volte la resistenza l'ala resta storta
// (snervamento); da 1.5 volte per un quarto di secondo se ne stacca UNA, la parte esterna (1.5 = carico ultimo su limite, MIL-A-8860). Tempi e misura della deformazione: STIMA
inline double limit_g(double mass_kg) { return 4.5 - 0.5 * clampd((mass_kg / LB - 13142.0) / (14444.0 - 13142.0), 0, 1); }
inline double airframe_g(double mass_kg) {
    const double lb = mass_kg / LB;
    return lb <= 11100 ? std::min(6.5, 6.5 - (lb - 9700) / 1400) : lb <= 13142 ? 5.5 - (lb - 11100) / 2042 : limit_g(mass_kg);
}
#ifdef OV10_VARIANT_A
inline double use_g(double mass_kg) { return airframe_g(mass_kg); }
#else
inline double use_g(double mass_kg) { return limit_g(mass_kg); }
#endif
// Flap abbassati oltre la velocita' limite: 158 KIAS fino a 20 gradi, 130 a 40 [ND 1-62], in linea retta fra i due [STIMA]. Il carico va con la pressione dinamica; il pezzo cede a 1.5 volte il
// carico limite (carico ultimo, MIL-A-8860), cioe' a 1.22 volte la velocita' limite, 193 KIAS a 20 gradi e 159 a 40. Cede UNO dei due flap esterni e l'aereo rolla da quella parte: il manuale
// ha una procedura per i flap asimmetrici [ND 5-14]. Fattore, lato e mezzo secondo di ritardo sono STIMA. I flap li muovono martinetti a vite [ND 1-31]: sotto carico non si richiudono. Il carrello oltre 158 KIAS resta senza danno: nessuna fonte dice che cosa cede
struct FlapOver {
    static constexpr double LOAD = 1.5, TIME = 0.5;
    double t = 0;
    static double limit(double deg) { return 158.0 - 28.0 * clampd((deg - 20.0) / 20.0, 0, 1); }
    static double load(double kias, double deg) { const double x = kias / limit(deg); return deg < 2 ? 0.0 : x * x * std::min(deg / 20.0, 1.0); }      // poco estesi, poco carico [STIMA]
    // ritorna il lato che si rompe adesso (0 sinistra, 1 destra), se no -1
    int step(double kias, double deg, const double cell[2], bool immortal, Dice& dice, double dt) {
        const double l = load(kias, deg); t = l > LOAD * (0.4 + 0.6 * std::min(cell[0], cell[1])) && !immortal ? t + dt : 0;
        if (t < TIME || cell[0] <= 0 || cell[1] <= 0) return -1;
        t = 0; return cell[0] < cell[1] ? 0 : cell[1] < cell[0] ? 1 : dice.roll() < 0.5;
    }
};
// Oltre la velocita' limite, una legge sola. Flutter calcolato per un OV-10D senza l'apparato notturno: 432 KEAS, flessione del piano di coda [NASA TM-109168, pag. 3], contro i 437 KIAS di BREAK; tempi, usura e quota STIMA.
// Quale pezzo cede lo decide la sorte (STIMA). Fino a SAFE volte vne() solo scuotimento: e' il margine di flutter chiesto ai velivoli militari
// [MIL-A-8870, letto come citazione in STO-EN-SCI-277-07], 402 KIAS in basso. Da SAFE a BREAK ala esterna e piano di coda si logorano, al piu' a meta' della vita; oltre BREAK (437 KIAS) in BREAK_T
// secondi se ne va un pezzo, poi un altro ogni due. L'usura resta fino alla riparazione
struct Overspeed {
    static constexpr double SAFE = 1.15, BREAK = 1.25, WEAR_T = 20.0, BREAK_T = 4.0, HALF = 0.5, STEP = 0.05, FLOOR = 0.30;
    static constexpr int PIECE[3] = {C_WOUT_L, C_WOUT_R, C_TAIL};
    double wear = 0;
    // ratio = KIAS / vne. Ritorna il pezzo (0..2) che si stacca adesso, se no -1; worn: uno scatto di usura da togliere ai pezzi ancora interi
    int step(double ratio, const double cell[3], bool immortal, Dice& dice, double dt, bool& worn) {
        worn = false; if (immortal || ratio <= SAFE) return -1;
        const double was = wear;
        if (ratio > BREAK) wear += dt / BREAK_T; else if (wear < HALF) wear = std::min(wear + dt / WEAR_T * (ratio - SAFE) / (BREAK - SAFE), HALF);
        worn = std::floor(wear / STEP) > std::floor(was / STEP);
        if (wear < 1) return -1;
        wear = HALF; int p = -1; double low = 9;                                 // cede il piu' malconcio; a pari integrita' decide la sorte
        for (int k = 0; k < 3; k++) if (const double x = cell[k] + 1e-3 * dice.roll(); cell[k] > 0 && x < low) { low = x; p = k; }
        return p;
    }
};
struct OverIn {
    double n = 1, mass = 4500, p = 0, ail = 0;       // g AERODINAMICI (portanza su peso: urti, scoppi e suolo non contano), kg, rollio rad/s, alettone rad (+ = barra a destra)
    double wing[2] = {1, 1};                         // integrita' dell'ala, interna ed esterna insieme
    bool torn[2] = {false, false}, air = true, immortal = false;
};
struct Overstress {
    static constexpr double YIELD = 1.15, BREAK = 1.5, BREAK_T = 0.25, BENT = 0.20;
    double n = 1, air_t = 0, over_t = 0, bent[2] = {0, 0}, creak = 0, load = 0;
    int side = -1;
    void reset() { *this = Overstress(); }
    static double rolling(double p) { return 1 - 0.2 * clampd((std::fabs(p) - 20 * PI / 180) / (40 * PI / 180), 0, 1); }      // 3.6 su 4.5; fra 20 e 60 gradi/s [STIMA]
    static double negative(double kg) { return -2.5 * airframe_g(kg) / 6.5; }                    // -2.5 g: fonte secondaria (OV-10 Bronco Association)
    // ritorna l'ala che si stacca adesso (0 sinistra, 1 destra), se no -1
    int step(const OverIn& i, Dice& dice, double dt) {
        air_t = i.air ? air_t + dt : 0;
        n += ((i.air ? i.n : 1.0) - n) * std::min(dt / 0.1, 1.0);
        if (air_t < 2.0) { creak = load = over_t = 0; return -1; }
        const double roll = rolling(i.p), weak = 0.4 + 0.6 * clampd(std::min(i.wing[0], i.wing[1]), 0, 1);      // un'ala gia' colpita regge meno [STIMA]
        load = std::max(n / (airframe_g(i.mass) * roll), n / negative(i.mass)) / weak;
        creak = clampd(std::max(n / (use_g(i.mass) * roll), -n) - 1, 0, 1);
        if (load < 1) side = -1;
        else if (std::fabs(i.ail) > 0.03) side = (i.ail < 0) != (n < 0);                                    // cede l'ala caricata di piu': quella che sale, l'altra coi g negativi
        else if (side < 0) side = std::fabs(bent[0] - bent[1]) > 0.01 ? bent[1] > bent[0] : dice.roll() < 0.5;
        if (i.immortal) { over_t = 0; return -1; }
        const double want = BENT * clampd((load - YIELD) / (BREAK - YIELD), 0, 1);
        if (side >= 0) for (int k = 0; k < 2; k++) bent[k] += std::max(want * (k == side ? 1 : 0.5) - bent[k], 0.0) * std::min(dt / 0.3, 1.0);
        over_t = load > BREAK ? over_t + dt : 0;
        if (over_t < BREAK_T || i.torn[0] || i.torn[1]) return -1;
        over_t = 0; return side;
    }
    double shake(double kias) const { return 0.10 * creak + 0.25 * std::max(bent[0], bent[1]) * std::min(kias * kias / (200.0 * 200.0), 1.0); }      // [STIMA]
};

}  // namespace ov10
