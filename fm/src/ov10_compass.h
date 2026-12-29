// Bussole dell'OV-10D [NATOPS OV-10D 7-1, 1-34]: AN/ASN-75 (giroscopio direzionale asservito che muove la rosa della BDHI) e bussola di riserva a liquido.
// Senza dipendenze da DCS, provato da fm/test/systems.cpp. Angoli in radianti, prue in senso orario. I valori stimati sono segnati STIMA.
// La declinazione la misura navcom.lua coi sensori di DCS: OV10_MAG_VAR = prua della griglia della mappa - prua magnetica, + a est.
#pragma once
#include <algorithm>
#include <cmath>

namespace ov10 {

inline double wrap_pi(double a) { return std::remainder(a, 6.283185307179586); }
inline double wrap_2pi(double a) { a = std::fmod(a, 6.283185307179586); return a < 0 ? a + 6.283185307179586 : a; }

struct CompassIn {
    double grid = 0, var = 0, lat = 0;                                  // prua della griglia, declinazione, latitudine
    bool known = false;                                                 // declinazione arrivata; prima la rosa segna la griglia, senza deriva
    bool power = true, ok = true, slaved = true;                        // c.a. primaria [7-1, FO-2]; centralina sana; levetta SLAVED
    double set = 0;                                                     // PUSH TO SET: +1 premuta e girata verso +, -1 verso il punto
};

struct Compass {
    static constexpr double D = 0.017453292519943295;
    static constexpr double SLAVE = 2.5 * D / 60;                       // 2.5 (+-1.25) gradi al minuto [7-1]
    static constexpr double BAND = 0.5 * D;                             // sotto mezzo grado l'asservimento rallenta e non oscilla [STIMA]
    static constexpr double EARTH = 15.041 * D / 3600;                  // rotazione terrestre, gradi l'ora
    static constexpr double KNOB = 5.0 * D;                             // gradi/s della manopola tenuta girata [STIMA]
    static constexpr double COAST = 60.0;                               // s senza corrente prima che il giroscopio perda il riferimento [STIMA]
    static constexpr double ANN = 2.0 * D;                              // errore a fondo scala dell'annunciatore [STIMA]
    double off = 0, hdg = 0, ann = 0, dark = 0;                         // riferimento del giroscopio rispetto alla griglia, prua sulla rosa, annunciatore -1..1, s senza corrente
    bool born = false, was_ok = true, was_known = false;

    void step(const CompassIn& i, double dt) {
        const double var = i.known ? i.var : 0.0;
        if (!born || (i.ok && !was_ok) || (i.known && !was_known)) { off = -var; hdg = wrap_2pi(i.grid + off); dark = 0; }      // nascita, riparazione, prima declinazione: allineata
        born = true; was_ok = i.ok; was_known = i.known;
        const bool on = i.power && i.ok;
        dark = i.power ? 0.0 : dark + dt;
        if (!i.ok || dark > COAST) off = wrap_pi(hdg - i.grid);         // giroscopio fermo: la rosa resta dov'e', e l'errore pure quando torna la corrente
        // Precessione apparente: la Terra gira sotto il giroscopio, 15 gradi/h x sen(latitudine), a nord la prua cala. Quella di trasporto si elide con la convergenza della griglia:
        // tutte e due valgono V_est tan(lat) / R. Il pannello non ha correzione di latitudine [fig. 7-1]. La deriva meccanica non e' in nessuna fonte trovata: manca
        else if (i.known) off -= EARTH * std::sin(i.lat) * dt;
        double err = wrap_pi(off + var);                                // + = la rosa segna troppo: errore orario, segno + dell'annunciatore [7-1, verso interpretato]
        if (on) {
            if (i.slaved) off -= SLAVE * std::max(-1.0, std::min(1.0, err / BAND)) * dt;
            off = wrap_pi(off - KNOB * i.set * dt);                     // girando verso il segno mostrato l'indice torna al centro [TM 1-1520-240-10, stesso pannello C-8021/ASN-75]
            hdg = wrap_2pi(i.grid + off); err = wrap_pi(off + var);
        }
        ann = on && i.slaved ? std::max(-1.0, std::min(1.0, err / ANN)) : 0.0;                         // vale solo in SLAVED [7-1]
    }
};

// ---- bussola a liquido: la rosa sta perpendicolare alla verticale apparente e segue la parte del campo che cade nel suo piano. Da qui escono da soli gli errori di virata
// e d'accelerazione, con le formule di E. Williams, "Compass Errors" (edwilliams.org/compass): fm/test/systems.cpp le confronta
struct WetIn {
    double mag = 0, pitch = 0, bank = 0, dip = 0;                       // prua magnetica, assetto (rollio + a destra), inclinazione del campo (+ in basso)
    double fx = 0, fy = 0, fz = 1;                                      // forza specifica in g: avanti, destra, alto
};
struct WetCompass {
    static constexpr double PERIOD = 5.0, DAMPING = 0.5, PENDULUM = 0.5, STOP = 0.32;                  // periodo e smorzamento della rosa, ritardo del pendolo, tangente a fine corsa: 18 gradi [STIMA]
    double dev = 0, rate = 0, tx = 0, ty = 0, hdg = 0;                  // scarto della rosa dal nord magnetico e sua velocita', inclinazione della rosa rispetto alla custodia
    bool born = false;

    // prua che la rosa segnerebbe da ferma; pull = parte del campo che la tiene, 1 = in piano
    static double steady(const WetIn& i, double tx, double ty, double* pull = nullptr) {
        const double ch = std::cos(i.mag), sh = std::sin(i.mag), ct = std::cos(i.pitch), st = std::sin(i.pitch), cb = std::cos(i.bank), sb = std::sin(i.bank), H = std::cos(i.dip), Z = std::sin(i.dip);
        const double b[3] = {ct * ch * H - st * Z, (sb * st * ch - cb * sh) * H + sb * ct * Z, (cb * st * ch + sb * sh) * H + cb * ct * Z};       // campo: avanti, destra, basso
        const double n = 1 / std::sqrt(1 + tx * tx + ty * ty), d[3] = {tx * n, ty * n, n}, bd = b[0] * d[0] + b[1] * d[1] + b[2] * d[2];            // d = basso apparente
        const double p[3] = {b[0] - bd * d[0], b[1] - bd * d[1], b[2] - bd * d[2]}, q[3] = {1 - d[0] * d[0], -d[0] * d[1], -d[0] * d[2]};           // campo e muso nel piano della rosa
        const double s = d[0] * (p[1] * q[2] - p[2] * q[1]) + d[1] * (p[2] * q[0] - p[0] * q[2]) + d[2] * (p[0] * q[1] - p[1] * q[0]);
        if (pull) *pull = std::sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]) / std::max(H, 0.05);
        return std::atan2(s, p[0] * q[0] + p[1] * q[1] + p[2] * q[2]);
    }
    void step(const WetIn& i, double dt) {
        const double up = std::max(i.fz, 0.1), x = -i.fx / up, y = -i.fy / up, m = std::max(1.0, std::sqrt(x * x + y * y) / STOP), k = born ? std::min(dt / PENDULUM, 1.0) : 1.0;
        tx += (x / m - tx) * k; ty += (y / m - ty) * k;
        double pull = 1; const double to = wrap_pi(steady(i, tx, ty, &pull) - i.mag), w = 6.283185307179586 / PERIOD;
        if (!born) { dev = to; rate = 0; }
        rate += (-w * w * pull * std::sin(dev - to) - 2 * DAMPING * w * rate) * dt; dev = wrap_pi(dev + rate * dt);
        hdg = wrap_2pi(i.mag + dev); born = true;
    }
};

}  // namespace ov10
