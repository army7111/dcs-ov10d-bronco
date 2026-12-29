// Impianti dell'abitacolo dell'OV-10D: pompe dei serbatoi esterni, strumenti senza corrente, ciclo del motorino, comandi di carrello e flap
// [NATOPS OV-10D 1-14, 1-16, 1-21..1-23, 1-31, 1-33, 1-37, 1-59, FO-2]. Senza dipendenze da DCS, provato da fm/test/cabin.cpp. I valori stimati sono segnati STIMA.
#pragma once
#include <algorithm>
#include <cmath>

namespace ov10 {

// ---- EXT FUEL TRANSFER [1-22, 1-23, 3-14]: tre pompe sulla barra primaria, 720-750 lb/h l'una. Il posto libero si divide in parti uguali fra i serbatoi
// in funzione. Senza portata per 10 s la pompa si ferma; OFF per 60 s la ripristina, poi 60 s di adescamento.
// La fermata scatta solo a portata nulla: con gli interni pieni e i motori accesi la portata e' il consumo, la spia resta accesa ma la pompa gira [STIMA].
struct AuxFuel {
    static constexpr double RATE = 735.0 * 0.45359237 / 3600.0;      // kg/s per serbatoio
    static constexpr double GPM1 = 408.0 * 0.45359237 / 3600.0;      // 1 gal/min di JP-5 a 6.8 lb/gal: sotto si accende la spia
    static constexpr double STOP = 10.0, RESET = 60.0, PRIME = 60.0;
    bool cut[3] = {false, false, false}, lamp[3] = {false, false, false};
    double dry[3] = {0, 0, 0}, off[3] = {0, 0, 0}, prime[3] = {0, 0, 0}, flow[3] = {0, 0, 0}, moved[3] = {0, 0, 0};
    // qty e room in kg; moved: kg passati in questo passo. automatic: senza dispositivo SYSTEMS, niente fermate
    void step(const bool on[3], const bool present[3], const double qty[3], double room, bool pri, bool automatic, double dt) {
        bool run[3], wait[3]; int n = 0;
        for (int k = 0; k < 3; k++) {
            moved[k] = 0;
            if (automatic) { cut[k] = false; prime[k] = dry[k] = 0; }
            if (on[k]) off[k] = 0; else if ((off[k] += dt) >= RESET && cut[k]) { cut[k] = false; prime[k] = PRIME; }
            wait[k] = on[k] && pri && !cut[k] && prime[k] > 0;
            if (wait[k]) prime[k] -= dt;
            run[k] = on[k] && pri && !cut[k] && !wait[k];
            n += run[k] && qty[k] > 0;
        }
        double left = std::max(room, 0.0);
        for (int pass = 0; pass < 3 && n > 0 && left > 1e-12; pass++) {      // quel che un serbatoio non riesce a dare passa agli altri
            const double share = left / n; n = 0;
            for (int k = 0; k < 3; k++) {
                if (!run[k] || qty[k] <= moved[k]) continue;
                const double x = std::min(share, std::min(RATE * dt, qty[k]) - moved[k]);
                if (x > 0) { moved[k] += x; left -= x; }
                n += moved[k] < std::min(RATE * dt, qty[k]) - 1e-12;
            }
        }
        for (int k = 0; k < 3; k++) {
            flow[k] += (moved[k] / std::max(dt, 1e-6) - flow[k]) * std::min(dt / 0.5, 1.0);
            dry[k] = run[k] && moved[k] <= 0 ? dry[k] + dt : 0;
            if (dry[k] >= STOP && !automatic) cut[k] = true;
            lamp[k] = pri && on[k] && present[k] && flow[k] < GPM1;       // senza serbatoio appeso resta spenta [STIMA]
        }
    }
};

// ---- strumenti che si fermano o cadono senza la loro barra [FO-2]
struct GaugeIn {
    bool bat = true, pri = true, acp = true, gyro_erect = false;
    bool running[2] = {true, true}, air_on[2] = {false, false};
    double tit[2] = {15, 15}, oil[2] = {0, 0}, tq[2] = {0, 0};           // C del nucleo, psi, lb*ft
    double aoa = 0, turn = 0, trim = 0, flaps = 0, gear = 1, pitch = 0, bank = 0;
};
struct Gauges {
    static constexpr double EGT_STEP = 200.0;    // C fra scarico e ingresso turbina: 650 -> 850 nell'esempio di 1-16; costante sopra il 50% e' STIMA
    double tit[2] = {15, 15}, oil[2] = {0, 0}, tq[2] = {0, 0}, aoa = 0, turn = 0, trim = 0, flaps = 0, gear = 1, pitch = 0, bank = 0;
    bool born = false;
    void step(const GaugeIn& i, double dt) {
        const auto lag = [&](double& v, double to, double tau) { v = born ? v + (to - v) * std::min(dt / tau, 1.0) : to; };      // ritardi STIMA
        for (int k = 0; k < 2; k++) {
            // TIT: indicatore sulla barra batteria. Sopra il 50% mostra l'ingresso turbina solo con la c.a. primaria e AIR START non su ON, altrimenti lo scarico [1-16]
            const bool exhaust = i.running[k] && (!i.acp || i.air_on[k]);
            lag(tit[k], !i.bat ? 0.0 : i.tit[k] - (exhaust ? EGT_STEP : 0.0), 0.5);
            if (i.bat || !born) lag(oil[k], i.oil[k], 0.3);
            lag(tq[k], i.pri ? i.tq[k] : 0.0, 0.1);
        }
        lag(aoa, i.pri ? i.aoa : 0.0, 0.1); lag(turn, i.pri ? i.turn : 0.0, 0.1);
        if (i.pri || !born) { trim = i.trim; flaps = i.flaps; }
        gear = !i.pri ? 0.5 : i.gear < 0.01 ? 0.0 : i.gear > 0.99 ? 1.0 : 0.5;                                                    // finestrelle: tratteggio in corsa e senza corrente
        if ((i.acp && !i.gyro_erect) || !born) { pitch = i.pitch; bank = i.bank; }
        born = true;
    }
};

// ---- ciclo del motorino [1-59, 3-8]: quattro prove da 15 s al massimo, con pause di 1, 2 e 10 minuti, poi 60. Qui si conta e si scrive nel registro; il motorino bruciato e' in ov10_heat.h
struct StarterDuty {
    int tries = 0; bool was = false, warned = false;
    double on = 0, rest = 1e9;
    // 0 in regola, 1 prova oltre 15 s senza accensione, 2 pausa troppo corta. Una sola segnalazione per prova
    int step(bool starter, bool lit, double dt) {
        int out = 0;
        if (starter && !was) {
            const double need[4] = {60, 120, 600, 3600};
            if (rest >= 3600) tries = 0;
            if (tries > 0 && rest < need[std::min(tries, 4) - 1]) out = 2;
            tries = tries >= 4 ? 1 : tries + 1; on = 0; warned = false;
        }
        if (starter) { on += dt; rest = 0; if (on > 15 && !lit && !warned) { warned = true; out = 1; } }
        else rest += dt;
        was = starter;
        return out;
    }
};

// ---- giroscopio colpito: rallenta e si corica, prima piano poi sempre piu' in fretta. Ritmi STIMA; nessuna bandierina, che segue solo la corrente [FO-2]
struct Topple {
    static constexpr double RAMP = 0.0015, MAX = 0.05;                   // rad/s in piu' ogni secondo, e massimo
    double t = 0, bank = 0, pitch = 0;
    void step(bool bad, double dt) {
        if (!bad) { t = bank = pitch = 0; return; }
        t += dt; const double r = std::min(t * RAMP, MAX) * dt;
        bank = std::min(bank + r, 1.4); pitch = std::max(pitch - 0.4 * r, -0.6);
    }
};
// ---- maniglia del carrello [1-31]: col peso a terra si alza ma il carrello resta giu'
inline bool gear_command(bool handle_down, bool wow, double gear) { return handle_down || (wow && gear > 0.5); }
// ---- leva dei flap [1-30]: UP 0, HOLD 1/3 (ferma dov'e'), T/O 2/3, DOWN 1. Il comando vuole la barra primaria
inline double flap_command(double lever, bool pri, double flap) { return !pri || (lever > 0.2 && lever < 0.5) ? flap : lever > 0.83 ? 40.0 : lever > 0.5 ? 20.0 : 0.0; }
// ---- quota indicata: regolazione in inHg, senza dato 29.92
inline double pressure_alt_ft(double pa) { return 44330.8 * (1.0 - std::pow(std::max(0.01, std::min(pa / 101325.0, 1.3)), 0.190263)) / 0.3048; }
inline double baro_alt_ft(double pa, double inhg) { return pressure_alt_ft(pa) - (inhg < 1 ? 0.0 : pressure_alt_ft(inhg * 3386.389)); }

}  // namespace ov10
