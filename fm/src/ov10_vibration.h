// Contatto delle ruote, vibrazione di eliche, armi e appoggio, pioggia. Senza dipendenze da DCS, provato da fm/test/systems.cpp.
// Ampiezze per ed_fm_get_shake_amplitude: DCS non ne documenta la scala. Riferimento: i moduli di ED chiamano 0.07 "minor_shake_ampl" e 0.25 "major_shake_ampl"
// (FM/config.lua di F-16C, FA-18C, AH-64D; 0.21 e 0.5 nell'F-15C; reference/dcs/02). Tutte le ampiezze qui sono STIMA, scelte dentro quei due numeri.
#pragma once
#include <algorithm>
#include <cmath>

namespace ov10 {

// Appoggio di ogni gamba (0 muso, 1 sinistra, 2 destra): ruota carica dopo almeno AIR secondi in aria. In volo DCS smette di chiamare ed_fm_suspension_feedback e la
// compressione resta all'ultimo valore, percio' una gamba muta da piu' di QUIET vale in aria (a terra le chiamate arrivano ogni 6 ms, registro del 27/12).
struct GearTouch {
    static constexpr double COMPR = 0.02, AGL = 3.0, AIR = 0.3, QUIET = 0.1, SETTLE = 1.0;     // le prime due come WeightOnWheel, le altre STIMA
    static constexpr double DESIGN = 18.8 * 0.3048;     // m/s, velocita' verticale di progetto su terreno rotto [NR70H-570, p251]; il limite d'uso e' 600 ft/min = 0.53 [ND 1-64]
    double air[3] = {}, mute[3] = {}, settle = SETTLE, was = 0;
    bool down[3] = {};
    int count = 0;              // appoggi dalla partenza
    double force = 0;           // dell'ultimo, 0..1 = velocita' verticale / DESIGN
    void called(int i) { mute[i] = 0; }
    bool any() const { return down[0] || down[1] || down[2]; }
    double step(const double compr[3], double agl, double sink, double dt) {     // ritorna la forza degli appoggi di questo passo, 0 = nessuno
        const double v = std::max(sink, was);           // il passo prima: la gamba frena gia' la discesa
        double hit = 0;
        settle = std::max(settle - dt, 0.0);
        for (int i = 0; i < 3; i++) {
            down[i] = compr[i] > COMPR && agl < AGL && mute[i] < QUIET;
            mute[i] += dt;
            if (!down[i]) { air[i] += dt; continue; }
            if (air[i] > AIR && settle <= 0) { count++; hit = std::max(hit, std::max(0.04, std::min(v / DESIGN, 1.0))); }
            air[i] = 0;
        }
        if (hit > 0) force = hit;
        was = sink;
        return hit;
    }
};

struct Vibration {
    static constexpr double PROP = 0.010;                       // due eliche sane a militare: 1/7 di "minor". In crociera circa 0.008; al minimo a terra 0.004 in T.O./LAND, 0.002 in NORMAL FLIGHT
    static constexpr double BROKEN = 6.0;                       // motore o elica rovinati: fino a 7 volte, oltre a Damage::shake sotto il 70% di integrita'
    static constexpr double GUNS = 0.025;                       // quattro M60C: 4 x 550 colpi/min [TACMAN fig. 4-10] x circa 11 N s (9.5 g a 850 m/s piu' i gas, STIMA)
                                                                // = 0.4 kN medi, lo 0.8% del peso: si sente nel seggiolino, non sposta l'aereo
    static constexpr double ROCKET = 0.05, ROCKET_TAU = 0.12;   // un razzo: colpo breve
    static constexpr double TOUCH = 0.25, TOUCH_TAU = 0.20;     // appoggio alla velocita' di progetto = "major"; a 600 ft/min 0.13
    static constexpr double MAX = 0.30;
    double pulse_r = 0, pulse_t = 0;
    int rockets = -1;                                           // conta dei lanci gia' vista; -1 = non ancora letta
    void step(double hit, double shots, double dt) {
        pulse_r *= std::exp(-dt / ROCKET_TAU); pulse_t *= std::exp(-dt / TOUCH_TAU);
        const int n = (int)shots;
        if (rockets >= 0 && n > rockets) pulse_r = ROCKET;      // in raffica i colpi si inseguono ma non si sommano
        rockets = n;
        pulse_t = std::max(pulse_t, TOUCH * hit);
    }
    // squilibrio delle pale: forza col quadrato dei giri; il resto cresce con la potenza. rpm e load in frazione, ok = integrita' del motore 0..1
    static double engine(double rpm, double load, double ok) {
        const double n = std::max(0.0, std::min(rpm, 1.1)), p = std::max(0.0, std::min(load, 1.0));
        return 0.5 * PROP * n * n * (0.4 + 0.6 * p) * (1 + BROKEN * std::max(0.0, std::min(1 - ok, 1.0)));
    }
    double total(double engines, double guns) const { return std::min(engines + GUNS * std::sqrt(std::max(guns, 0.0)) + pulse_r + pulse_t, MAX); }
};

// Pioggia da DCS (ed_fm_set_clouds_density): negativo = dato non valido. Scala non documentata, presa 0..1:
// i cieli piovosi di Config/Effects/clouds.lua hanno precipitationPower 0.30-0.70 [DA VEDERE nel registro, righe PIOGGIA]. Sotto zero e' neve e non batte
// L'ultimo valore valido regge HOLD secondi: DCS campiona in ritardo e puo' saltare qualche fotogramma, ma uscendo dalla pioggia puo' mandare solo -1 o niente
struct RainFeed {
    static constexpr double HOLD = 2.0;     // STIMA
    double value = 0, age = 0;
    bool say(double x) { if (!(x >= 0) || !std::isfinite(x)) return false; value = x; age = 0; return true; }
    double step(double dt) { age += dt; if (age > HOLD) value = 0; return value; }
};
inline double rain_on_glass(double precipitation, double temp_c) {
    if (!(precipitation > 0)) return 0;
    return std::min(precipitation, 1.0) * std::max(0.0, std::min(temp_c / 2.0, 1.0));
}

}  // namespace ov10
