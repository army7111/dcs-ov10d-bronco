// Strumento d'angolo d'attacco, avviso di stallo, scuotimenti, trim, sterzo, freno di parcheggio. Senza dipendenze da DCS, provato da fm/test.
#pragma once
#include <algorithm>
#include <cmath>

namespace ov10 {

// Unita' dello strumento: retta di ND fig. 11-53 (pag. 11-76) sull'angolo di FUSOLIERA, 3 gradi sotto la corda alare da cui il nucleo misura alfa
inline double aoa_units(double alpha_deg) { return std::max(0.0, std::min(30.0, 10.83 + 0.884 * (alpha_deg - 3.0))); }

// Sonda dell'angolo d'attacco: una paletta. Sotto MIN nodi di aria DAVANTI non ha forza per orientarsi e resta dov'e' (da fermo, col vento in coda);
// poi segue l'aria tanto piu' svelta quanto piu' questa corre. Soglia e tempi STIMA: il manuale non li da'
struct AoaVane {
    static constexpr double MIN = 30, TAU = 0.1, V_REF = 100;
    double deg = 0; bool fresh = true;       // corda alare; 0 = aereo fermo sulle ruote
    void step(double alpha_deg, double ahead_kt, double dt) {
        if (ahead_kt < MIN) return;
        const double r = V_REF / ahead_kt;
        deg += (alpha_deg - deg) * (fresh ? 1.0 : std::min(dt / (TAU * r * r), 1.0)); fresh = false;       // partenza in volo: subito a posto
    }
    double units() const { return aoa_units(deg); }
};

// Scuotitore dei pedali: 1-7 kt sopra lo stallo, escluso col peso sulle ruote [ND 1-35, limiti e manovre]. Soglia sulla portanza usata, isteresi STIMA
struct StallWarning {
    static constexpr double ON = 0.90, OFF = 0.88;
    bool on = false;
    bool step(double cl_ratio, bool wow, bool powered) { return on = !wow && powered && cl_ratio > (on ? OFF : ON); }
};

// Buffet: soglia 0.57 del massimo in manovra [ND, diagramma V-n: 4.5 g a 205 KIAS contro stallo a 155], 0.85 a 1 g [STIMA: altrimenti tremerebbe in ogni finale]
inline double buffet_onset(double n) { return 0.85 - 0.28 * std::max(0.0, std::min(1.0, (n - 1.2) / 0.8)); }
// power: frazione media di potenza. A 1 g con potenza il buffet quasi non si sente [ND 4-3]. Ampiezze STIMA
inline double buffet(double cl_ratio, double n, double stall, double power) {
    const double on = buffet_onset(n);
    double x = std::max(0.0, std::min(1.0, (cl_ratio - on) / 0.35));
    x = x * x * (3 - 2 * x);
    const double pw = std::max(0.0, std::min(1.0, power)) * std::max(0.0, std::min(1.0, (1.5 - n) / 0.3));
    return 0.12 * x * (1 - 0.7 * pw) + 0.4 * std::min(2.0 * stall, 1.0);
}
// Velocita' limite dell'aereo pulito, KIAS: 350 al livello del mare, 315 a 20000 ft [ND 1-62, fig. 1-29]; in linea retta fra le due e ferma piu' in alto [STIMA: il manuale da' solo quei due diagrammi]
inline double vne(double alt_ft) { return 350.0 - 35.0 * std::max(0.0, std::min(1.0, alt_ft / 20000.0)); }
// Oltre le velocita' limite: carrello e flap 158 KIAS, flap oltre 20 gradi 130 [ND 1-62], aereo vne(), 300 a portellone smontato [TACMAN 10-99]. Lo scuotimento e' STIMA: il manuale non ne parla,
// serve solo ad avvisare. Da 1.15 a 1.25 volte vne cresce ancora, e li' Overspeed (ov10_damage.h) comincia a rompere
inline double limit_shake(double kias, double alt_ft, double gear, double flap, bool door_off = false) {
    const double lim = vne(alt_ft);
    double over = kias - (door_off ? std::min(lim, 300.0) : lim);
    if (gear > 0.01 || flap > 1.0) over = std::max(over, kias - 158.0);
    if (flap > 21.0) over = std::max(over, kias - 130.0);
    return 0.20 * std::max(0.0, std::min(1.0, over / 20.0)) + 0.25 * std::max(0.0, std::min(1.0, (kias / lim - 1.15) / 0.10));
}

// Vibrazione a terra: ruote che rotolano oltre 20 kt, fino a 0.10 a 60; inversione piena 0.05 [STIMA]
inline double ground_shake(double v_kt, double reverse) {
    return 0.10 * std::max(0.0, std::min(1.0, (v_kt - 20.0) / 40.0)) + 0.05 * std::max(0.0, std::min(1.0, reverse));
}
// Durezza dei comandi per le barre a ritorno di forza: cavi diretti con alette a molla e servoalette [ND FO-4], cresce con la pressione dinamica fino a 250 kt [STIMA]
inline double ffb_factor(double veq_kt) { return std::min(0.15 + 0.85 * veq_kt * veq_kt / (250.0 * 250.0), 1.0); }

// Trim elettrico: il comando da' il verso, la corsa avanza col tempo (prima dipendeva dai fotogrammi). DCS ripete il comando finche' e' premuto:
// il verso decade HOLD secondi dopo l'ultimo. Velocita' vera NON TROVATA nei NATOPS ne' in [F1]: corsa intera in 10 s [STIMA]
// Partenza dolce: START della velocita' piena, che arriva dopo RAMP secondi [STIMA]. Un tocco da' un passo piccolo: "not so rapidly as to cause
// oversensitivity or trim precision difficulties" [MIL-STD-1797A 4.1.13.2]. La velocita' piena recupera la rampa: la corsa intera resta di 10 s
struct Trim {
    static constexpr double HOLD = 0.15, FULL_TIME = 10.0, START = 0.1, RAMP = 0.8;
    double lim, dir = 0, hold = 0, held = 0;
    explicit Trim(double limit) : lim(limit) {}
    void press(double d) { if (d != dir || hold <= 0) held = 0; dir = d; hold = HOLD; }
    void stop() { hold = 0; }
    double active() const { return hold > 0 ? dir : 0.0; }
    void step(double& value, double dt) {
        if (hold <= 0) return;
        const double h = std::min(dt, hold), v = START + (1 - START) * std::min((held + h / 2) / RAMP, 1.0);
        value = std::max(-lim, std::min(lim, value + dir * 2 * lim / (FULL_TIME - RAMP * (1 - START) / 2) * v * h));
        held += h; hold -= dt;
    }
};

// Pedali dei freni: i primi DEAD di corsa non premono, poi si riparte da zero. A riposo gli assi veri stanno a 0.07-0.12 [volo del 28/12] [STIMA]
inline double brake_pedal(double axis) { constexpr double DEAD = 0.10; return std::max(0.0, std::min(1.0, (0.5 * (axis + 1.0) - DEAD) / (1 - DEAD))); }

// Ruotino: 55 gradi per lato [NR70H-570, ND 1-33]. In corsa a pedale pieno al piu' l'angolo che da' una curva di 0.5 g, interasse 3.55 m [STIMA; la gomma tiene 0.65]:
// 55 gradi fino a 6 kt, 33 a 10, 9 a 20, 1 a 60. Prima erano 14 a 45 kt: un decimo di pedale girava di 5 gradi/s. Il manuale usa il ruotino "below 20 knots", oltre guidano i timoni [NA, ND 4-2].
// yaw + = destra; ritorna gradi, + = destra.
// Modo vero: solo a pulsante STEER tenuto, peso sulla gamba sinistra e corrente; a sinistra e' "extremely weak" [ND 4-2, 1-33]: 0.6 [STIMA]
inline double steer_deg(double yaw, double v_kt, bool real_mode, bool button, bool wow, bool powered, double gear) {
    if (gear < 0.999) return 0;
    if (real_mode && !(button && wow && powered)) return 0;
    if (real_mode && yaw < 0) yaw *= 0.6;
    const double v = std::max(v_kt * 0.514444, 0.5);
    return yaw * std::min(55.0, std::atan(3.55 * 0.5 * 9.80665 / (v * v)) * 57.29578);
}

// Modo facile: sopra FREE il ruotino si lascia libero e guidano timoni e freni, come nell'aereo vero, che lo usa "below 20 knots" [ND 4-2]; torna ai pedali sotto HOOK. Tenuto dritto,
// in frenata faceva girare l'aereo su se stesso sotto i 45 kt; libero, con l'avancorsa di Suspension.lua, corre dritto entro un grado [DCS, 29/12: z_senza_reverse]. Soglie STIMA attorno ai 20 kt del manuale
inline bool steer_free(double v_kt, bool was, bool wow) { constexpr double HOOK = 20, FREE = 25; return wow && v_kt > (was ? HOOK : FREE); }

// Martinetto dello sterzo: insegue i pedali a RATE gradi al secondo [STIMA], e quando riprende la ruota libera parte dal centro, senza strattoni
struct SteerJack {
    static constexpr double RATE = 40;
    double deg = 0;
    void step(double want, bool loose, double dt) { if (loose) deg = 0; else deg += std::max(-RATE * dt, std::min(RATE * dt, want - deg)); }
};

// Freno di parcheggio: pressione intrappolata. Maniglia tirata a pedali premuti; la libera un pedale che, rilasciato, torna a premere piu' forte [ND 1-33]
struct ParkBrake {
    static constexpr double MIN = 0.3;       // [STIMA]
    double held = 0; bool released = false, last = false;
    void set(bool on) { held = on ? 1.0 : 0.0; released = on; last = on; }
    void step(bool handle, double left, double right) {
        const double p = std::max(left, right);
        if (handle && !last && std::min(left, right) > MIN) { held = std::min(left, right); released = false; }
        last = handle;
        if (held > 0) {
            if (p < 0.05) released = true;
            else if (released && p >= held - 0.01) held = 0;
        }
    }
};

}  // namespace ov10
