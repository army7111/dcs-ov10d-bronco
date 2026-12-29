// Barre elettriche dell'OV-10D [NATOPS OV-10D 1-23..1-25, FO-2]. Senza dipendenze da DCS, provato da fm/test/systems.cpp.
// Le usano avviamento, idraulica, trim, pompe, strumenti, spie e luci (ov10_fm.cpp) e, con OV10_FM_SYS = 1, i dispositivi Lua.
#pragma once
#include <algorithm>

namespace ov10 {

struct ElecIn {
    double battery = 0, inst = 1;            // BATTERY +1 EMERG, 0 ON, -1 OFF; INST PWR +1 INV NO.1, 0 OFF, -1 INV NO.2
    double gen[2] = {0, 0}, air[2] = {0, 0}; // +1 RESET, 0 NORM, -1 TRIP; AIR START +1 ON, 0 AUTO, -1 CRANK
    double rpm[2] = {0, 0};
    bool starter[2] = {false, false};
    bool handle_down = true, master_arm = false;
    bool gen_ok[2] = {true, true}, inv_ok[2] = {true, true}, cell_ok[2] = {true, true};      // danni: generatori, invertitori 1 e 2, le due batterie
    bool ground = false;                     // a terra e fermo: carrello di alimentazione, vedi GROUND
};

struct Electric {
    static constexpr double GROUND = 0.35;   // a terra la batteria non resta mai sotto un avviamento e mezzo: comodita', come se arrivasse un carrello; si riporta su in un minuto [STIMA]
    double surge = 0;                        // ricarica forte dopo un avviamento a batteria, 1 -> 0, costante 12 s [STIMA]
    bool gen[2] = {false, false}, trip[2] = {false, false}, air_was[2] = {false, false};
    double charge = 1;                       // batterie, 0..1
    bool bat = false, main = false, pri = false, sec = false, mon = false, arm = false, acp = false, acm = false, starting = false;
    double volt = 0;                         // voltmetro: barra primaria
    void step(const ElecIn& i, double dt) {
        for (int k = 0; k < 2; k++) {
            if (i.gen[k] < -0.5 || i.air[k] > 0.5) trip[k] = true;                                     // il ripristino torna da solo con AIR START su AUTO [1-23]
            else if (i.gen[k] > 0.5 || (air_was[k] && i.air[k] < 0.5)) trip[k] = false;
            air_was[k] = i.air[k] > 0.5;
            gen[k] = i.rpm[k] >= (gen[k] ? 0.48 : 0.50) && !trip[k] && !i.starter[k] && i.gen_ok[k];                  // isteresi STIMA
        }
        const bool any = gen[0] || gen[1], on = i.battery > -0.5, batt = charge > 0.02 && (i.cell_ok[0] || i.cell_ok[1]);
        const double size = i.cell_ok[0] && i.cell_ok[1] ? 1.0 : 0.5;                                  // due batterie uguali da 30 Ah [1-23]: con una sola dura la meta'
        const bool cranking = (i.starter[0] || i.starter[1]) && !any && on && batt;
        if (cranking && !starting) charge = std::max(charge - 0.25 / size, 0.0);                              // quattro avviamenti senza ricarica [1-23]
        surge = cranking ? 1 : any ? surge * (1 - std::min(dt / 12.0, 1.0)) : surge;
        starting = cranking;
        if (any && on) charge = std::min(charge + dt / 1200, 1.0);                                     // venti minuti [1-23]
        else if (!any && on) charge = std::max(charge - dt / 1200 / size, 0.0);
        if (i.ground && !any && !cranking && charge < GROUND) charge = std::min(charge + dt * GROUND / 60, GROUND);
        bat = batt || (any && on);
        main = any || (on && batt);
        pri = main && !cranking;                                                                       // staccata durante l'avviamento a batteria [1-24]
        sec = pri && (any || i.battery > 0.5 || i.handle_down);
        mon = pri && any;
        arm = mon && i.master_arm && !i.handle_down;
        acm = mon && i.inv_ok[1];                                                                               // invertitore 2, sempre in moto; guasto porta via il TACAN [5-13]
        acp = (pri && i.inst > 0.5 && i.inv_ok[0]) || (acm && i.inst < -0.5);
        volt = !pri ? 0 : any ? 28.0 : 24.0 * (0.90 + 0.10 * charge);                                   // curva di scarica STIMA
    }
};

}  // namespace ov10
