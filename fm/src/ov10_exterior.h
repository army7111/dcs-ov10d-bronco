// Luci esterne e porte del tettuccio [NATOPS OV-10D 1-34..1-37, 1-41, 5-14; contratto 6.1 e 6.3]. Senza dipendenze da DCS, provato da fm/test/systems.cpp.
#pragma once
#include <algorithm>
#include <cmath>

namespace ov10 {

struct ExtLights {
    static constexpr double DIM = 0.3;                      // [STIMA]
    static constexpr double AOA_ON = 15.0, AOA_BAND = 1.0;  // unita': indice a ore 3 del nostro quadrante (contratto, aggiunte ABITACOLO); il manuale non da' le soglie [STIMA]
    static constexpr double BEACON_HZ = 1.5;                // 90 lampi al minuto, l'ottimo della norma, fra 40 e 100 [MIL-L-6503H 3.3.1.3]; il NATOPS non lo dice: per l'OV-10D STIMA
    double ph = 0;                                          // giro dei fari anticollisione, 0..1
    double nav = 0, anti = 0, form = 0, landing = 0, app[3] = {0, 0, 0};      // anti: alimentati si'/no, il lampo lo da' beacon(). app: rossa veloce, ambra giusta, verde lenta [1-34]
    static double level(double sw) { return sw > 0.5 ? 1.0 : sw < -0.5 ? DIM : 0.0; }                 // +1 BRT, 0 OFF, -1 DIM
    // master: +1 EXT LTS & LDG LTS, 0 EXT LTS, -1 OFF. Tutto sulla barra secondaria, le tre d'avvicinamento sulla primaria [FO-2]
    void step(double master, double anti_sw, double form_sw, double wing_tail, bool sec, bool pri, bool gear_locked, bool wow, double aoa, double dt = 0) {
        ph = std::fmod(ph + BEACON_HZ * dt, 1.0);
        const bool on = sec && master > -0.5;
        nav = on ? level(wing_tail) : 0; form = on ? level(form_sw) : 0; anti = on && anti_sw > 0.5 ? 1 : 0; landing = on && master > 0.5 ? 1 : 0;
        const int which = aoa < AOA_ON - AOA_BAND ? 0 : aoa > AOA_ON + AOA_BAND ? 2 : 1;
        for (int k = 0; k < 3; k++) app[k] = pri && gear_locked && !wow && k == which ? (master > -0.5 ? DIM : 1.0) : 0.0;   // attenuate con le luci esterne accese [1-35]
    }
    // Argomenti 193 (k = 0, sopra) e 194 (k = 1, sotto): per il giocatore DCS non fa lampeggiare niente, lights_data serve solo all'IA. Faro rotante, percio' impulso morbido:
    // 0.14 s a meta' altezza; quello sotto mezzo giro dopo. Forma, durata e sfasamento STIMA
    double beacon(int k) const { const double c = std::cos(3.141592653589793 * (ph + 0.5 * k)); return anti * std::pow(c * c, 6); }
};

// Una porta del tettuccio: 0 chiusa, 0.9 aperta. A mano, 3 s [STIMA]. Si apre solo a terra e quasi fermi (30 kt, STIMA);
// in volo si puo' solo richiudere, sotto i 90 KIAS [5-14]
// A terra vuol dire anche fermo di pancia, col carrello rotto o rientrato: li' le ruote non sentono peso ma le porte si aprono lo stesso.
// Quota dell'origine sopra la superficie e velocita' STIMA; in volo quei valori insieme non esistono
inline bool door_ground(bool wow, double height, double speed) { return wow || (height < 4.0 && speed < 3.0); }
struct Canopy {
    static constexpr double OPEN = 0.9, TIME = 3.0;
    double pos = 0; bool open = false;
    void set(bool o) { open = o; pos = o ? OPEN : 0; }
    void toggle(bool wow, double kias) {
        if (open) { if (wow || kias <= 90) open = false; }
        else if (wow && kias < 30) open = true;
    }
    void step(double dt) { const double t = open ? OPEN : 0, m = OPEN / TIME * dt; pos += std::max(-m, std::min(m, t - pos)); }
};

// Le quattro porte, ognuna con la sua maniglia [1-41, 1-43]. Ordine: destra e sinistra davanti (38, 87), destra e sinistra dietro (426, 427)
struct Doors {
    Canopy d[4];
    void set(bool o) { for (Canopy& c : d) c.set(o); }
    void toggle(bool wow, double kias) {                     // tutte insieme: solo senza SYSTEMS, che altrimenti muove le maniglie
        const bool was = any_open();
        for (Canopy& c : d) if (c.open == was) c.toggle(wow, kias);
    }
    void handles(const double (&h)[4], bool wow, double kias) { for (int k = 0; k < 4; k++) if ((h[k] > 0.5) != d[k].open) d[k].toggle(wow, kias); }
    void step(double dt) { for (Canopy& c : d) c.step(dt); }
    bool any_open() const { for (const Canopy& c : d) if (c.open) return true; return false; }
    double pos() const { double m = 0; for (const Canopy& c : d) m = std::max(m, c.pos); return m; }      // la piu' aperta: rumore e scuotimento
};

// Portellone di carico (argomento 86): 0 chiuso, 1 aperto a 90 gradi e fermato alla trave sinistra. Si muove a mano da terra [1-47]: qui solo col peso
// sulle ruote e sotto 1 m/s; 5 s e soglia STIMA. Se l'aereo si muove resta dov'e'
// Per i lanci si smonta a terra, "cargo bay door REMOVED" [TACMAN 10-98] (argomento 437): la squadra lo apre, poi lo stacca in WORK secondi [STIMA: quello vero prende minuti].
// Smontato, l'86 resta a 1: per DCS (InternalCargo di OV-10D.lua) il vano e' aperto. Rimontato torna aperto e lo chiude il pilota
struct CargoDoor {
    static constexpr double TIME = 5.0, V_MAX = 1.0, WORK = 10.0;
    double pos = 0, work = 0; bool open = false, off = false, removed = false;      // off = chiesto alla squadra, removed = fatto
    void toggle(bool wow, double gs) { if (wow && gs < V_MAX && !off && !removed) open = !open; }
    void remove(bool wow, double gs) { if (wow && gs < V_MAX) { off = !off; open = true; } }
    void strip() { pos = work = 1; open = off = removed = true; }                   // gia' smontato alla partenza (casella dell'editor)
    void refit() { if (removed || off) { pos = 1; work = 0; open = true; off = removed = false; } }      // rimontato dal riarmo: aperto, come col tasto
    void step(bool wow, double gs, double dt) {
        if (!wow || gs >= V_MAX) return;
        const double m = dt / TIME; pos += std::max(-m, std::min(m, (open ? 1.0 : 0.0) - pos));
        if (off && pos < 0.999) return;
        const double w = dt / WORK; work += std::max(-w, std::min(w, (off ? 1.0 : 0.0) - work));
        if (work > 0.999) removed = true; else if (work < 0.001) removed = false;
    }
    double leaf() const { return removed ? 0.0 : pos; }                             // il portellone che c'e' e puo' sbattere
};

// Portellone aperto in volo [ND 5-14]: "may exhibit low-frequency oscillations"; abbassando i flap si possono rovinare il flap interno sinistro e il dorso del portellone.
// Il manuale non da' ne' numeri ne' limiti di velocita', e nemmeno una resistenza: tutto cio' che segue e' STIMA
struct CargoOpen {
    static constexpr double HZ = 2.0, CN = 0.002;            // imbardata alterna, frazione di q*S*b: a 150 kt circa 0.02 g in cabina [STIMA]
    static constexpr double SHAKE = 0.05, KIAS_REF = 150.0;  // scuotimento della visuale a 150 KIAS, cresce con la pressione dinamica [STIMA]
    static constexpr double P_FULL = 0.5;                    // probabilita' di danno in una corsa intera dei flap, 40 gradi [STIMA]
    double phase = 0, flap = 0; bool hit = false;
    double yaw(double pos, bool wow, double qSb, double dt) {          // N*m, + naso a destra
        phase = std::fmod(phase + HZ * dt, 1.0);
        return wow ? 0 : pos * CN * qSb * std::sin(phase * 6.283185307179586);
    }
    static double shake(double pos, bool wow, double kias) { const double v = kias / KIAS_REF; return wow ? 0 : pos * SHAKE * std::min(v * v, 3.0); }
    // vero nel passo in cui il flap urta. Conta solo la corsa verso il basso fatta in volo col portellone non chiuso; una volta per volo
    template <class Roll> bool strike(double pos, bool wow, double flap_deg, Roll roll) {
        const double d = flap_deg - flap; flap = flap_deg;
        if (hit || wow || pos <= 0 || d <= 0) return false;
        return hit = roll() < 1 - std::pow(1 - P_FULL, d / 40.0);
    }
};

// Dove vanno le fiamme del modello (blender/scripts/fire.py): indietro in volo, in su da fermo. Argomenti 485 angolo dalla coda (0 indietro, 0.5 = 90 gradi, 1 avanti),
// 486 piano attorno all'asse x (-1..1 = +-180 gradi, + a destra), 487 allungamento, 488 fase del fumo. Assi di DCS: x avanti, y alto, z destra. I numeri sono STIMA
struct FlameTrail {
    static constexpr double RISE = 4.0, TAU = 0.3, FULL = 40.0;      // m/s di salita dei gas caldi; s di ritardo; m/s a cui la scia e' tutta distesa
    double d[3] = {0, RISE, 0}, pull = 0, puff = 0, own = 1;         // own: le fiamme nostre si spengono in 1 s quando DCS accende il suo fuoco
    void step(const double v[3], double pitch, double roll, bool dcs_fire, double dt) {      // v = velocita' rispetto all'aria
        const double up[3] = {std::sin(pitch), std::cos(pitch) * std::cos(roll), -std::cos(pitch) * std::sin(roll)};
        for (int k = 0; k < 3; k++) d[k] += (RISE * up[k] - v[k] - d[k]) * std::min(dt / TAU, 1.0);
        pull = std::min(std::sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]) / FULL, 1.0);
        puff = std::fmod(puff + dt * (0.5 + 2.3 * pull), 1.0);
        own = dcs_fire ? std::max(own - dt, 0.0) : 1.0;
    }
    double angle() const { return std::acos(std::max(-1.0, std::min(1.0, -d[0] / std::max(std::sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]), 1e-3)))) / 3.141592653589793; }
    double plane() const { return std::atan2(d[2], d[1]) / 3.141592653589793; }
};

}  // namespace ov10
