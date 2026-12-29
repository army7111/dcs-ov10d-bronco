// Strumenti con contatori a tamburo e scale non lineari: conti puri, provati in fm/test/lights.cpp
#pragma once
#include <algorithm>
#include <cmath>

struct AltDrums { double hundreds, thousands, ten_thousands; };   // frazione di giro di ogni tamburo (0.1 = una cifra)

// Il tamburo delle centinaia gira con la lancetta; gli altri avanzano di una cifra mentre quello alla loro destra passa da 9 a 0.
inline AltDrums alt_drums(double ft) {
    ft = std::max(ft, 0.0);
    auto roll = [](double digits) { double d = std::floor(digits), f = digits - d; return d + std::max(0.0, (f - 0.9) / 0.1); };
    AltDrums a;
    a.hundreds = std::fmod(ft, 1000.0) / 1000.0;
    const double th = roll(std::fmod(ft, 10000.0) / 1000.0);
    a.thousands = std::fmod(th / 10.0, 1.0);
    a.ten_thousands = std::fmod((std::floor(ft / 10000.0) + std::max(0.0, th - 9.0)) / 10.0, 1.0);
    return a;
}

// AN/APN-171: angoli letti sulla foto della fig. 7-2 del NATOPS; stessa tabella in blender/scripts/cockpit_dials.py
inline double ralt_dial(double ft) {
    static const double F[] = {0, 25, 50, 75, 100, 125, 150, 175, 200, 1000, 2000, 3000, 4000, 5000};
    static const double A[] = {180, 202.7, 228, 251, 275.5, 302, 326, 354.6, 379, 441, 457, 471, 487.5, 503.4};
    const int n = 14;
    if (!(ft > 0)) return 0;
    for (int i = 1; i < n; i++)
        if (ft < F[i]) return (A[i - 1] + (A[i] - A[i - 1]) * (ft - F[i - 1]) / (F[i] - F[i - 1]) - A[0]) / (A[n - 1] - A[0]);
    return 1;
}

// Variometro a capsula: la cassa si svuota da un foro tarato e l'indice mostra la differenza fra la statica e la pressione rimasta dentro, cioe' la salita filtrata con quel ritardo.
// In servizio la costante di tempo e' circa 5 s, da 3 a 7 sul livello del mare [brevetto US 3683690, Andresen, 1972]; quella dello strumento dell'OV-10 non e' in nessun manuale.
// 3 s [STIMA]: il minimo della fascia, assestato al 95% in 9 s. Col foro capillare il ritardo cresce come 1/pressione [legge di Poiseuille]
struct Variometer {
    static constexpr double T0 = 3.0;                // s, sul livello del mare
    bool set = false; double ref = 0, was = 0;       // ft di quota di pressione: dentro la cassa, e fuori al passo prima
    double step(double alt_ft, double p, double dt) {                                // -> ft/min
        const double T = T0 * 101325.0 / std::max(p, 5000.0);
        if (!set || std::fabs(alt_ft - was) > 1000.0) { ref = alt_ft; set = true; }    // partenza o salto di posizione: 1000 ft in un passo solo. Non si guarda ref: in picchiata verticale resta indietro di oltre 3000 ft davvero
        was = alt_ft;
        ref += (alt_ft - ref) * (1 - std::exp(-dt / T));
        return (alt_ft - ref) / T * 60.0;
    }
};
