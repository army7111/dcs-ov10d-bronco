// Volo a g nulli o negativi: "zero or negative g in excess of 10 seconds" e' vietato [ND 1-62], la parte del serbatoio centrale che nutre i motori ha "limited inverted flight capability" [ND 1-20] e in vite rovescia
// il regolatore puo' sentire poca pressione dell'olio e mandare l'elica verso la bandiera a motore acceso, con forte resistenza da quel lato e rischio di sovratemperatura [ND 4-7].
// Il manuale da' il limite e che cosa succede, non i tempi: fino a 10 s niente, poi cala l'olio e piu' tardi manca il carburante. Tutti i tempi oltre i 10 s sono STIMA; i due lati non sono uguali
// perche' non lo sarebbero due motori veri. Senza dipendenze da DCS, provato da fm/test/propulsione.cpp e dll.py.
#pragma once
#include <algorithm>

namespace ov10 {
struct NegG {
    static constexpr double LEVEL = 0.1, GRACE = 10.0, BACK = 5.0;       // g sotto cui l'olio e il carburante stanno in alto; s senza effetti; quanto piu' in fretta si torna a posto [STIMA]
    static constexpr double SMOOTH = 0.5, BORN = 1.0;                    // s: una raffica non conta; assestamento alla partenza [STIMA]
    double t = 0, n = 1, born = BORN;
    void step(bool air, double ny, double dt) {
        if (born > 0) { born -= dt; n = 1; return; }
        n += (ny - n) * std::min(dt / SMOOTH, 1.0);
        t = !air ? 0 : n <= LEVEL ? std::min(t + dt, 60.0) : std::max(t - BACK * dt, 0.0);
    }
    double oil(int k) const { return 1 - std::max(0.0, std::min((t - GRACE) / (k ? 7.0 : 4.0), 1.0)); }      // pressione che resta: niente dopo 14 s a sinistra e 17 a destra [STIMA]
    bool fuel(int k) const { return t < (k ? 27.0 : 23.0); }                                                  // s: il motore si spegne; poi va riavviato [STIMA]
};
}  // namespace ov10
