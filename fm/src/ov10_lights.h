// Spie dell'OV-10D: condizioni e soglie del NATOPS NAVAIR 01-OV10D-1, fig. 5-1 e 5-2 e sezione 1.
// File senza dipendenze da DCS: lo prova fm/test/lights.cpp.
// Barre [ND FO-2]: TIT, TORQUE, START IGN, BOOST PUMP e MTV PRESS sulla principale, FIRE sulla batteria o sulla c.a. primaria, le altre sulla primaria.
// IFF: la decide Systems/iff_panel.lua, qui passa per barra, prova luci e attenuazione come le altre. SEMPLIFICAZIONI: FIRE, limatura e HYD PRESS le decidono i danni (ov10_damage.h); un solo totale di carburante fa da serbatoio centrale e di alimentazione.
#pragma once
#include <cmath>
namespace ov10 {
#define OV10_LAMPS(X) X(WHEELS) X(TIT_L) X(TOR_L) X(TIT_R) X(TOR_R) X(FIRE_L) X(FIRE_R) X(BOOST) X(IGN) X(FEED) X(GEN_L) X(GEN_R) X(LOW) \
    X(CHIP_L) X(CHIP_R) X(IFF) X(INST) X(MTV_L) X(MTV_R) X(AUX_L) X(AUX_C) X(AUX_R) X(DOOR) X(GEAR) X(HYDP) X(PUMP) X(TRIM_R) X(TRIM_A) X(PLT) X(LASING) X(INHIB)
enum Lamp {
#define X(n) L_##n,
    OV10_LAMPS(X)
#undef X
    L_COUNT };

struct LightsIn {
    double gear = 1; bool gear_down = true, ground = false;     // posizione 0..1, maniglia, peso a terra
    bool to_land[2] = {true, true}, condition[2] = {true, true}, ign[2] = {false, false}, gen[2] = {true, true};
    bool main = true, pri = true, bat = true, acp = true;
    double throttle[2] = {0, 0}, rpm[2] = {1, 1}, tit[2] = {15, 15}, torque_lbft[2] = {0, 0};
    double flap = 0, flap_target = 0, fuel_lb = 1600, trim_roll = 0, trim_yaw = 0;
    bool aux[3] = {false, false, false};                // sinistro, centrale, destro: portata sotto 1 gal/min (ov10_systems.h)
    bool fire[2] = {false, false}, boost_fail = false, hyd_fail = false, steer = false, chip[2] = {false, false};      // danni e avarie; pulsante STEER tenuto
    bool flir_pilot = false, lasing = false, inhib = false, iff = false, test = false;
    bool door = false;                                                     // portellone di carico non chiuso [ND 1-47, 5-14]; il tettuccio non c'entra
};

class Lights {
    bool hot_[2] = {false, false}, over_[2] = {false, false};
    double t_ = 0;
public:
    double out[L_COUNT] = {};
    void step(const LightsIn& i, double dt) {
        t_ = std::fmod(t_ + dt, 1000.0);
        const bool flash = std::fmod(t_, 0.5) < 0.25;    // 2 lampi al secondo [STIMA: il manuale dice solo "flashing"]
        for (int k = 0; k < 2; k++) {
            hot_[k] = i.tit[k] > (hot_[k] ? 1119.0 : 1125.0);              // si spegne 6 C sotto
            over_[k] = i.torque_lbft[k] > (over_[k] ? 3245.0 : 3282.0);    // si spegne circa 37 lb*ft sotto
        }
        const bool locked_down = i.gear > 0.999, retarded = i.throttle[0] < 0.5 && i.throttle[1] < 0.5;
        const bool cond = (i.to_land[0] && i.condition[0]) || (i.to_land[1] && i.condition[1]);
        bool on[L_COUNT] = {};
        on[L_WHEELS] = !locked_down && cond && (retarded || i.flap >= 30.0) && flash;
        on[L_TIT_L] = hot_[0]; on[L_TIT_R] = hot_[1]; on[L_TOR_L] = over_[0]; on[L_TOR_R] = over_[1];
        on[L_IGN] = i.ign[0] || i.ign[1];                                  // dal 10 al 52% col motorino, o AIR START su ON [1-14, 3-8]
        on[L_GEN_L] = !i.gen[0]; on[L_GEN_R] = !i.gen[1]; on[L_INST] = !i.acp;
        on[L_MTV_L] = i.rpm[0] < 0.5; on[L_MTV_R] = i.rpm[1] < 0.5;        // pressione di travaso assente a motore fermo [STIMA la soglia]
        on[L_FEED] = i.fuel_lb < 50.0; on[L_LOW] = i.fuel_lb < 220.0;
        on[L_AUX_L] = i.aux[0]; on[L_AUX_C] = i.aux[1]; on[L_AUX_R] = i.aux[2];
        on[L_GEAR] = i.gear_down ? !locked_down : i.gear > 0.001;
        // HYD PRESS: la pressione non sale quando serve, cioe' con carrello, flap o sterzo in funzione [1-28]; a terra a maniglia su la pompa e' esclusa
        const bool demand = (on[L_GEAR] && !(i.ground && !i.gear_down)) || std::fabs(i.flap - i.flap_target) > 0.05 || i.steer;
        on[L_PUMP] = demand && !i.hyd_fail; on[L_HYDP] = demand && i.hyd_fail;
        on[L_FIRE_L] = i.fire[0]; on[L_FIRE_R] = i.fire[1]; on[L_BOOST] = i.boost_fail || !(i.gen[0] || i.gen[1]);     // si spegne col primo generatore [3-9]
        on[L_CHIP_L] = i.chip[0]; on[L_CHIP_R] = i.chip[1];
        on[L_TRIM_R] = std::fabs(i.trim_yaw) < 0.004; on[L_TRIM_A] = std::fabs(i.trim_roll) < 0.004;
        on[L_PLT] = i.flir_pilot; on[L_LASING] = i.lasing; on[L_INHIB] = i.inhib; on[L_IFF] = i.iff;
        on[L_DOOR] = i.door;                                               // barra primaria [ND FO-2]
        for (int k = 0; k < L_COUNT; k++) {
            const bool main = k == L_TIT_L || k == L_TIT_R || k == L_TOR_L || k == L_TOR_R || k == L_IGN || k == L_BOOST || k == L_MTV_L || k == L_MTV_R;
            const bool power = k == L_FIRE_L || k == L_FIRE_R ? i.bat || i.acp : main ? i.main : i.pri;
            const bool press = k == L_PUMP || k == L_HYDP || k == L_TRIM_R || k == L_TRIM_A;      // si provano premendole [1-31, 3-8]
            out[k] = (on[k] && power) || (i.test && i.pri && !press) ? 1.0 : 0.0;
        }
    }
};
}  // namespace ov10
