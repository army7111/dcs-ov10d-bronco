// Strumenti minori e luci interne dell'OV-10D [NATOPS OV-10D 1-22, 1-23, 1-33..1-37, 7-2, FO-2; contratto 3.3, 6.2 e aggiunte ABITACOLO].
// Senza dipendenze da DCS, provato da fm/test/systems.cpp. I valori stimati sono segnati STIMA.
#pragma once
#include <algorithm>
#include <cmath>
#include "ov10_dials.h"

namespace ov10 {

struct PanelIn {
    // manopole e interruttori; i valori iniziali valgono senza il dispositivo SYSTEMS
    double consoles = 0, instruments = 0, flt = 0, flood = 0, high = 0, r_consoles = 0, r_instr = 0, scomp = 0, indexer = 1;
    double ralt_knob = 0.05, gage_sel = 0.5, am_sel = 1;
    bool ralt_test = false, gage_test = false, g_reset = false, gyro_erect = false;
    // stato
    bool main = true, pri = true, acp = true, gen[2] = {true, true};
    double charge = 1, temp_c = 15, ny = 1, f_right = 0, f_up = 1;      // f: forza specifica in g, verso destra e verso l'alto
    double ralt_ft = 0, aoa = 0, fuel_lb = 0, ctr_ext_lb = 0;
    bool gear_locked = true, wow = true, hyd_pump = false, flir = false, pitot = false;
    double surge = 0;                                                   // ricarica dopo un avviamento a batteria (ov10_electric.h)
    bool ralt_warm = true;                                              // radar altimetro caldo: partenze a caldo e in volo
};

struct Panel {
    static constexpr double SLIP_FULL = 14.0;               // gradi di verticale apparente a fondo tubo: SLIP_DEG in cockpit_dials.py
    static constexpr double DIM = 0.35, CAUTION_DIM = 0.25; // FLOOD e INDEXER su DIM, spie d'attenzione con INSTRUMENTS acceso [STIMA]
    static constexpr double AOA_ON = 15.0, AOA_BAND = 1.0;  // come ExtLights [STIMA]
    double cons = 0, inst = 0, flt = 0, flood = 0, high = 0, rcons = 0, rinst = 0, scomp = 0, dim = 1;
    double oat = 0, gmax = 1, gmin = 1, g_age = 0, slip = 0, amp = 0, ralt = 0, bug = 0, fuel = 0;
    double idx[3] = {0, 0, 0};                              // lenta, giusta, veloce
    bool ralt_flag = false, ralt_low = false, adi_flag = false, aoa_flag = false;
    bool born = false;
    double ralt_heat = 0;                                   // s di riscaldamento del radar altimetro
    static constexpr double RALT_WARM = 180.0;              // 3-5 minuti [7-2]
    static constexpr double RALT_TEST_FT = 100.0;           // PUSH TO TEST: 100 (+/-15) ft [7-2]
    double ralt_slow = 0;                                   // s in cui la lancetta e' ancora in movimento per la prova
    static double g_dial(double g) { return std::max(0.0, std::min(1.0, (g + 4.0) / 14.0)); }

    void step(const PanelIn& i, double dt) {
        const auto lag = [&](double& v, double to, double tau) { v = born ? v + (to - v) * std::min(dt / tau, 1.0) : to; };
        // luci: CONSOLES, INSTRUMENTS, FLT INSTR e bussola sulla principale, riflettori e luci bianche sulla primaria [1-35, 6.2]
        const double m = i.main ? 1.0 : 0.0, p = i.pri ? 1.0 : 0.0, T = 0.15;
        lag(cons, m * i.consoles, T); lag(inst, m * i.instruments, T); lag(flt, m * i.flt, T);
        lag(rcons, m * i.r_consoles, T); lag(rinst, m * i.r_instr, T); lag(scomp, i.scomp > 0.5 ? m : 0.0, T);
        lag(flood, p * (i.flood > 0.5 ? i.consoles : i.flood < -0.5 ? DIM : 0.0), T);                  // su BRT li regola la manopola CONSOLES [1-35]
        lag(high, i.high > 0.5 ? p : 0.0, T);
        dim = i.main && i.instruments > 0.02 ? CAUTION_DIM : 1.0;
        // indicatore d'avvicinamento: carrello bloccato giu', peso fuori dalle ruote, barra primaria [1-34]
        const int which = i.aoa > AOA_ON + AOA_BAND ? 0 : i.aoa < AOA_ON - AOA_BAND ? 2 : 1;
        for (int k = 0; k < 3; k++) idx[k] = i.pri && i.gear_locked && !i.wow && k == which ? (i.indexer > 0.5 ? 1.0 : DIM) : 0.0;
        aoa_flag = !i.pri;
        adi_flag = !i.acp || i.gyro_erect;                                                             // [1-34, FO-2]
        // aria esterna: scala -70..40 C [1-33], ritardo della sonda 20 s [STIMA], senza riscaldamento dinamico
        lag(oat, std::max(0.0, std::min(1.0, (i.temp_c + 70.0) / 110.0)), 20.0);
        // accelerometro: due lancette di massima e minima e il pulsante che le riporta a 1 g [1-33]
        if (g_age < 1.5) g_age += dt;                                       // appena nato DCS da' letture di assestamento (0.35 g a 0.05 s): non si segnano
        if (g_age < 1.5 || i.g_reset) gmax = gmin = 1.0;
        else { gmax = std::max(gmax, i.ny); gmin = std::min(gmin, i.ny); }
        // pallina: va dalla parte verso cui tira la verticale apparente; smorzata dal liquido, 0.25 s [STIMA]
        const double a = std::atan2(-i.f_right, std::max(i.f_up, 0.05)) * 57.29577951308232;
        lag(slip, std::max(-1.0, std::min(1.0, a / SLIP_FULL)), 0.25);
        // radar altimetro: manopola su OFF, senza c.a. primaria o nei 3 minuti di riscaldamento = lancetta coperta e bandierina [7-2]
        const bool ralt_on = i.ralt_knob >= 0.01 && i.acp;
        if (!born && i.ralt_warm) ralt_heat = RALT_WARM;
        ralt_heat = std::max(0.0, std::min(RALT_WARM, ralt_heat + (ralt_on ? dt : -dt)));              // spento si raffredda alla stessa velocita' [STIMA]
        ralt_flag = !ralt_on || ralt_heat < RALT_WARM - 5;
        // prova: la lancetta va a 100 ft; lasciando torna, e LOW si accende quando ripassa l'indice [7-2]. Costante della lancetta 0.3 s [STIMA]
        ralt_slow = i.ralt_test && !ralt_flag ? 2.0 : std::max(0.0, ralt_slow - dt);
        const double r_want = ralt_dial(i.ralt_test ? RALT_TEST_FT : i.ralt_ft);
        if (ralt_flag) ralt = 0; else if (ralt_slow > 0) lag(ralt, r_want, 0.3); else ralt = r_want;
        bug = std::max(0.0, std::min(1.0, i.ralt_knob));                                               // manopola lineare sul quadrante [STIMA]
        ralt_low = !ralt_flag && ralt < bug;
        // carico: 60 A, 70 il FLIR, 100 la pompa idraulica, 15 il tubo di Pitot (il suo interruttore termico, FO-2), ricarica della batteria fino a 100 piu' 120 appena
        // dopo l'avviamento, cosi' un generatore scende sotto i 100 A del secondo avviamento [3-9] in meno di mezzo minuto [STIMA]; fondo scala 400
        const int k = i.am_sel > 0.5 ? 0 : 1;
        const double load = 60.0 + (i.pitot ? 15.0 : 0.0) + 120.0 * i.surge + (i.flir ? 70.0 : 0.0) + (i.hyd_pump ? 100.0 : 0.0) + 100.0 * (1.0 - i.charge);
        lag(amp, i.gen[k] ? std::min(load / (i.gen[1 - k] ? 2.0 : 1.0) / 400.0, 1.0) : 0.0, 0.3);
        // carburante: 1750 lb indicate per 1623 utilizzabili, circa 50 a secco [1-21]; FEED = serbatoio centrale, 248 lb; TEST porta a zero, 400 lb/s [STIMA]
        const double want = i.gage_test ? 0.0 : i.gage_sel < 0.25 ? std::min(i.fuel_lb, 248.0) : i.gage_sel > 0.75 ? i.ctr_ext_lb : 50.0 + i.fuel_lb * 1700.0 / 1623.0;
        if (!born) fuel = want; else if (i.acp) fuel += std::max(-400.0 * dt, std::min(400.0 * dt, want - fuel));      // senza corrente resta dov'e'
        born = true;
    }
};

}  // namespace ov10
