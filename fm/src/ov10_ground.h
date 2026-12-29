// Peso sulle ruote e passo dell'elica da mostrare. Senza dipendenze da DCS, provato da fm/test.
#pragma once
#include <algorithm>
#include <cmath>

namespace ov10 {

// Contatto della gamba principale sinistra: nell'aereo vero comanda sterzo, blocco del carrello e fermo dell'inversione [ND 1-15, 1-26].
// Due condizioni insieme, perche' DCS smette di chiamare ed_fm_suspension_feedback in volo e la compressione resta all'ultimo valore:
// gamba compressa oltre il 2% della corsa (da fermo, registro del 14/12: 0.473) e aereo vicino al suolo (da fermo 1.81 m; gambe estese sotto 3 m).
struct WeightOnWheel {
    static constexpr double COMPR = 0.02, AGL = 3.0, DEBOUNCE = 0.1, SETTLE = 0.5;     // antirimbalzo e assestamento [STIMA]
    bool on = false;
    double t = 0, settle = 0;
    void reset(bool ground_start) { on = ground_start; t = 0; settle = ground_start ? SETTLE : 0; }     // a terra DCS impiega qualche passo a caricare le gambe
    bool step(double compression, double agl, double dt) {
        const bool raw = compression > COMPR && agl < AGL;
        if (settle > 0) { settle -= dt; if (agl < AGL) return on; settle = 0; }
        if (raw == on) t = 0;
        else if ((t += dt) >= DEBOUNCE) { on = raw; t = 0; }
        return on;
    }
};

// Velocita' rispetto alla superficie. DCS da' solo quella rispetto alla Terra: su una pista e' la stessa, sul ponte di una nave in moto no, e i freni scalderebbero, lo sterzo si chiuderebbe e le porte
// resterebbero bloccate con l'aereo fermo. Il ponte e' un oggetto piu' alto di quello che c'e' sotto (terreno o mare); la sua velocita' e' quella dell'aereo quando ci sta sopra fermo di sicuro: alla partenza a terra
// e poi ogni volta che a freni premuti la velocita' non cambia per HOLD secondi (cosi' segue anche la nave che accosta). Appena appontato, fino alla prima fermata, vale ancora quella rispetto alla Terra [STIMA]
struct Deck {
    static constexpr double HIGH = 2.0, BORN = 1.0, HOLD = 2.0, STILL = 0.4, AWAY = 5.0;     // m, s, s, m/s, s
    double v[2] = {0, 0}, ref[2] = {0, 0}, t = 0, off = 0, born = 0;
    void restart(bool ground) { *this = Deck(); born = ground ? BORN : 0; }
    // above: altezza dell'oggetto sul terreno; x, z: velocita' orizzontale rispetto alla Terra
    void step(bool ground, double above, double x, double z, bool braked, double dt) {
        if (!ground || above < HIGH) { if ((off += dt) > (ground ? 0 : AWAY)) v[0] = v[1] = 0; t = 0; born = std::max(born - dt, 0.0); return; }
        off = 0;
        if (born > 0) { born -= dt; v[0] = x; v[1] = z; }
        if (!braked || std::hypot(x - ref[0], z - ref[1]) > STILL) { ref[0] = x; ref[1] = z; t = 0; return; }
        if ((t += dt) >= HOLD) { v[0] = ref[0] = x; v[1] = ref[1] = z; }
    }
    double speed(double x, double y, double z) const { return std::sqrt((x - v[0]) * (x - v[0]) + y * y + (z - v[1]) * (z - v[1])); }
};

// Argomenti 413/414 (contratto, aggiunte ASPETTO): -1 = -12 gradi, 0 = +25, +1 = +87 a 0.75 R. Regime del nucleo: 1 volo, 0 GROUND START, -1 inversione piena.
// A GROUND START la pala e' messa a 0 gradi: coppia e spinta minime [STIMA]
inline double prop_pitch_arg(double regime, double feather) {
    const double low = regime >= 0 ? 25.0 * std::min(regime, 1.0) : 12.0 * std::max(regime, -1.0);
    const double beta = low + (87.0 - low) * std::max(0.0, std::min(feather, 1.0));
    return beta >= 25 ? (beta - 25) / 62 : (beta - 25) / 37;
}

// Scia delle eliche nel modello esterno (blender/scripts/prop_blur.py): angolo spazzato da una pala in 1/40 s, diviso 120 gradi: disco pieno da 800 giri [STIMA].
// Due serie di figure, passo di volo (n) e bandiera (f, oltre 55 gradi); quando si passa dall'una all'altra i valori vanno fra -1 e 0: dischi pieni che si incrociano
struct PropSmear {
    double w = 0, n = 0, f = 0; bool fea = false;
    void step(double rpm, double pitch_arg, double dt) {
        fea = pitch_arg > (fea ? 0.42 : 0.48);
        const double a = std::max(0.0, std::min(rpm / 800.0, 1.0)), to = fea ? 1 : 0;
        w = a < 0.08 ? to : w < to ? std::min(w + 4 * dt, to) : std::max(w - 4 * dt, to);
        n = w <= 0 ? a : w >= 1 ? 0 : -std::max((1 - w) * a, 0.02);
        f = w <= 0 ? 0 : w >= 1 ? a : -std::max(w * a, 0.02);
    }
};

}  // namespace ov10
