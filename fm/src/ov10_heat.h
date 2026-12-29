// Calore: freni, turbina, motorino. Senza dipendenze da DCS; li nutre ov10_fm.cpp, li prova fm/test/engine.cpp. Nell'uso normale non cambia nulla.
#pragma once
#include <algorithm>
#include <cmath>

namespace ov10 {
// ---- freni. Tutta l'energia tolta dalla ruota finisce nel pacco dei dischi. Unico dato del manuale: a 13000 lb "recommend brake application at speed no higher than 60 knots" [ND 3-14]:
// sono 1.4 MJ per ruota al massimo, che qui portano il disco a circa 190 C, molto sotto il calo; nemmeno un atterraggio normale a freno
// pieno con inversione ci arriva. Un arresto pieno da 120 nodi senza inversione si'. Niente gomma che si sgonfia: nei manuali non c'e' traccia di tappi fusibili, solo di gomme scoppiate per strisciamento sopra 80 nodi [ND 5-7]
struct Brake {
    static constexpr double TORQUE = 4500.0, RADIUS = 0.328;         // N*m a freno pieno e raggio della ruota: gli stessi di Suspension.lua
    static constexpr double GRIP = 0.65;                             // aderenza della gomma [come nel banco]: oltre, la ruota striscia e il calore va alla gomma
    static constexpr double MASS = 14.0, CP = 550.0;                 // kg d'acciaio che scaldano, su 42.9 della ruota intera; J/kg/K [massa STIMA]
    static constexpr double T0 = 450.0, T1 = 850.0, LEFT = 0.4;      // C: inizio e fine del calo d'attrito, e quanto ne resta [STIMA: guarnizioni sinterizzate dell'epoca]
    static constexpr double AREA = 0.25, EMIT = 0.5;                 // m2 che scambiano, emissivita' [STIMA]
    double t = 15; bool told = false;
    double fade() const { return 1 - (1 - LEFT) * std::max(0.0, std::min((t - T0) / (T1 - T0), 1.0)); }
    // cmd 0..1, carico sulla ruota N, velocita' rispetto alla superficie m/s, aria C, forza lungo la ruota che DCS dice di applicare N: a pari velocita' l'energia e' quella. Di fianco non si conta: e' la gomma
    void step(double cmd, double load, double v, double air, double dt, double along = 1e9) {
        const double heat = v > 0.3 ? std::min({cmd * TORQUE / RADIUS * fade(), GRIP * std::max(load, 0.0), std::fabs(along)}) * v : 0;
        const double k = t + 273.15, a = air + 273.15, out = (8 + 1.2 * v) * AREA * (t - air) + EMIT * 5.67e-8 * AREA * (k * k * k * k - a * a * a * a);     // W/m2/K: 8 fermo, 68 a 50 m/s [STIMA]
        t = std::max(std::min(t + (heat - out) * dt / (MASS * CP), 1500.0), std::min(t, air));
    }
};

// ---- turbina. Il NATOPS ammette punte di 1129 C per un minuto al massimo e, all'avviamento, 815 C per un secondo [ND 1-61, fig. 1-28]; oltre, "severe temperature damage" [ND 1-20], senza misure.
// Qui il minuto e' la dose 1: la vita si dimezza ogni 40 C in piu' (scorrimento a caldo delle palette) [STIMA]. Fino alla dose 1 nessuna conseguenza; poi 10% di potenza a ogni dose, fino al 40% [STIMA].
// Potenza militare 1108 C, inversione piena 930-1050: non contano mai.
struct HotSection {
    static constexpr double SAFE = 1115.0, LIMIT = 1129.0, HALF = 40.0, LIFE = 60.0;
    static constexpr double START = 815.0, START_REF = 840.0, START_LIFE = 20.0;      // avviamento: 20 s a 840 C [STIMA]
    double dose = 0;
    double left() const { return std::max(0.4, 1 - 0.1 * std::max(dose - 1, 0.0)); }
    // vero quando la dose passa un numero intero: riga nel registro
    bool step(double egt, bool running, bool lit, double dt) {
        const double was = dose;
        if (running && egt > SAFE) dose += dt / LIFE * std::pow(2.0, (egt - LIMIT) / HALF);
        else if (!running && lit && egt > START && egt < 1000) dose += dt / START_LIFE * std::pow(2.0, (egt - START_REF) / HALF);      // sopra i 1000 e' la coda di uno spegnimento, non un avviamento
        return std::floor(dose) > std::floor(was);
    }
};

// ---- motorino: limite d'impiego quattro prove da 15 s, con pause di 1, 2 e 10 minuti, "or damage may result to the starter-generator" [ND 1-59]. Dopo quanto non lo dice: si brucia dopo due minuti di lavoro
// quasi di fila, il doppio di quello che le quattro prove in regola sommano [STIMA]. Un avviamento buono ne usa 20 s
struct StarterHeat {
    static constexpr double BURN = 120.0, COOL = 600.0;
    double on = 0; bool burnt = false;
    bool step(bool starter, double dt) {                              // vero nell'istante in cui si brucia
        on = std::max(0.0, on + dt * (starter ? 1.0 : -on / COOL));
        if (burnt || on < BURN) return false;
        return burnt = true;
    }
};
}  // namespace ov10
