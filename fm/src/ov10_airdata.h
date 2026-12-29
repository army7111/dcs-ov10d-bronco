// Dati aria: dalla velocita' equivalente del nucleo alla velocita' indicata dallo strumento. Senza dipendenze da DCS, provato da fm/test.
#pragma once
#include <cmath>
#include <algorithm>

namespace ov10 {

// Errore di posizione: nodi da aggiungere all'indicata per avere la calibrata [NATOPS OV-10D fig. 11-3, pag. 11-5; prova di volo
// del 1 set. 1968, quindi prima del muso della D: nessun dato piu' recente]
inline double position_error(double kias) {
    static const double t[][2] = {{65, 0.0}, {70, 0.1}, {75, 0.4}, {80, 0.8}, {85, 1.2}, {90, 1.7}, {95, 2.2}, {100, 2.6}, {105, 2.8}, {110, 2.8}, {115, 2.65},
        {120, 2.5}, {130, 2.1}, {140, 1.8}, {150, 1.5}, {160, 1.5}, {170, 1.4}, {180, 1.5}, {200, 1.6}, {220, 1.75}, {240, 1.9}, {260, 2.0}, {280, 2.1},
        {300, 2.2}, {320, 2.4}, {340, 2.5}, {360, 2.6}, {380, 2.7}, {400, 2.9}, {420, 3.0}};
    const int n = sizeof(t) / sizeof(t[0]);
    if (kias <= t[0][0]) return t[0][1];
    for (int i = 1; i < n; i++)
        if (kias <= t[i][0]) return t[i - 1][1] + (t[i][1] - t[i - 1][1]) * (kias - t[i - 1][0]) / (t[i][0] - t[i - 1][0]);
    return t[n - 1][1];
}
inline double ias_from_cas(double kcas) {
    double k = kcas;
    for (int i = 0; i < 4; i++) k = kcas - position_error(k);
    return k;
}
inline double cas_from_ias(double kias) { return kias + position_error(kias); }

// equivalente -> calibrata: comprimibilita' subsonica, p = pressione statica in Pa. Unita' libere (nodi in, nodi fuori)
inline double cas_from_eas(double eas_kt, double p) {
    const double P0 = 101325.0, A0 = 340.294 / 0.514444;
    p = std::max(p, 1000.0);
    const double m2 = eas_kt * eas_kt / (A0 * A0) * P0 / p;
    const double qc = p * (std::pow(1 + 0.2 * m2, 3.5) - 1);
    return A0 * std::sqrt(5 * (std::pow(qc / P0 + 1, 2.0 / 7.0) - 1));
}

// Tubo di Pitot danneggiato [ND 1-33]. Gravita' sotto 0.5: presa schiacciata, la pressione totale resta chiusa dentro e l'indicata cambia solo con la statica, cioe' con
// la quota (cala scendendo). Da 0.5 in su: tubo strappato, la pressione d'arresto sfugge e la lancetta cade a zero in pochi secondi [soglia e ritardo STIMA]
struct PitotFault {
    double total = -1, shown = 0;                    // Pa trattenuti; nodi mostrati
    static double impact(double cas_kt) { const double m = cas_kt * 0.514444 / 340.294; return 101325.0 * (std::pow(1 + 0.2 * m * m, 3.5) - 1); }
    static double knots(double qc) { return 340.294 / 0.514444 * std::sqrt(5 * (std::pow(std::max(qc, 0.0) / 101325.0 + 1, 2.0 / 7.0) - 1)); }
    double step(double ias, double p, double hurt, double dt) {
        if (hurt <= 0) { total = -1; return shown = ias; }
        if (hurt < 0.5) { if (total < 0) total = p + impact(ias); return shown = knots(total - p); }
        total = -1; return shown -= shown * std::min(dt / 1.5, 1.0);
    }
};

}  // namespace ov10
