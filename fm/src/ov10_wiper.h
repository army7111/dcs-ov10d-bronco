// Tergicristallo del vetro centrale [NATOPS OV-10A 1-38, OV-10D 1-39]. Senza dipendenze da DCS, provato da fm/test/systems.cpp.
// "Electrically operated, two-speed": FAST = 250 cicli al minuto con l'altro interruttore su ON; OFF ferma la spazzola dov'e'; PARK la porta a destra.
// La velocita' SLOW non e' data: meta' di FAST [STIMA]. Interruttore termico WSHLD WIPER sulla barra PRIMARIA [FO-2].
#pragma once
#include <cmath>

namespace ov10 {

struct Wiper {
    static constexpr double FAST = 250.0 / 60, SLOW = FAST / 2;      // cicli al secondo
    double phase = 0;                                                // 0 = a riposo a destra, 0.5 = tutta a sinistra
    double pos() const { return 0.5 * (1 - std::cos(phase * 6.283185307179586)); }      // manovella: rallenta ai due estremi [STIMA]
    // sw: +1 ON, 0 OFF, -1 PARK
    void step(double sw, bool fast, bool power, double dt) {
        if (!power || std::fabs(sw) < 0.5) return;
        const double d = (fast ? FAST : SLOW) * dt;
        if (sw > 0) phase = std::fmod(phase + d, 1.0);
        else if (phase > 0) { phase += d; if (phase >= 1) phase = 0; }                    // PARK: finisce la corsa e si ferma
    }
};

}  // namespace ov10
