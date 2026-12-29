// Raffiche distribuite: DCS da' alla DLL il vento in un punto solo, e una raffica uguale su tutto l'aereo non lo fa ne' rollare ne' imbardare. Senza dipendenze da DCS.
// Modello di MIL-F-8785C (par. 3.7, forma di Dryden): i gradienti della raffica valgono come velocita' angolari dell'aria attorno all'aereo.
//   imbardata e beccheggio: turbolenza congelata, dW/dx = (dW/dt)/V, coi filtri d'apertura della norma  Hr = (s/V)/(1 + 3b/(pi V) s),  Hq = (s/V)/(1 + 4b/(pi V) s).
//     (W - W filtrato)/lunghezza e' lo stesso filtro senza derivare un segnale rumoroso; in pratica la coda incontra la raffica dopo l'ala.
//   rollio: il gradiente lungo l'apertura non si vede da un punto solo. E' rumore proprio con lo spettro della norma, Hp, e l'intensita' e' quella misurata nel vento verticale di DCS.
// Il vento entra in assi TERRA: una virata non lo cambia. Vento costante, e strato in cui varia piano con la quota: zero esatto, sotto la soglia DEAD.
// La norma da' spettri, non dice come misurare l'intensita': finestra, soglia e raccordo a bassa velocita' sono STIMA.
#pragma once
#ifndef OV10_CORE_T
#include "ov10_core.h"
#endif
#include "ov10_noise.h"

namespace ov10 {

struct GustIn {
    double wind[3] = {0, 0, 0};                      // m/s, assi TERRA di DCS: x nord, y in alto, z est
    double V = 0, agl = 1000;                        // velocita' all'aria, m/s; quota sul terreno, m
    double yaw = 0, pitch = 0, roll = 0;             // come li da' DCS: imbardata + a sinistra, beccheggio + in su, rollio + a destra
    bool field = false, use = false;                 // DCS ha risposto anche in quattro punti; use: al posto del modello, altrimenti si misura soltanto
    double at[4][3] = {};                            // vento in quei punti, assi corpo di DCS (x avanti, y in alto, z a destra): centro, sinistra, destra, coda
};

struct Gust {
    static constexpr double LR = 3 * geo::B / PI, LQ = 4 * geo::B / PI;          // m: lunghezze dei filtri d'apertura [MIL-F-8785C]
    static constexpr double DEAD = 0.04;             // m/s: sotto e' arrotondamento o uno strato di vento attraversato in salita (10 m/s in 1500 m a 4000 ft/min: 0.035); intero dal doppio [STIMA]
    static constexpr double WINDOW = 4.0;            // s: media dell'intensita' [STIMA]
    static constexpr double V0 = 15.0, V1 = 30.0;    // m/s: sotto la turbolenza congelata non vale, l'effetto si spegne [STIMA]
    static constexpr double MAX = 0.5;               // rad/s
    static constexpr double PT_Y = 3.52, PT_X = -5.8;       // m: punti chiesti a DCS. Semiala a b/(2 radice 3), braccio quadratico medio dell'ala rettangolare; coda fra derive e piano
    Noise n;
    bool set = false;
    double lr[3] = {0, 0, 0}, lq[3] = {0, 0, 0}, ms = 0, x = 0, seen_t = 0, seen_f = 0;
    Vec rate;                                        // p, q, r equivalenti, assi del nucleo

    void restart(std::uint64_t seed) { *this = Gust(); n.s = seed; }
    static double scale(double agl) {                // lunghezza della turbolenza verticale, m: quota sotto 1000 ft, 1750 ft sopra 2000 [MIL-F-8785C]
        const double h = agl / 0.3048;
        return 0.3048 * (h < 1000 ? std::max(h, 10.0) : h > 2000 ? 1750.0 : 1000.0 + 0.75 * (h - 1000));
    }
    static double gate(double d) { const double s = clampd(std::fabs(d) / DEAD - 1, 0, 1); return s * s * (3 - 2 * s); }      // zero esatto sotto DEAD
    static double soft(double d) { return d * gate(d); }
    // da valori nei quattro punti a velocita' angolari
    static Vec from_field(const double w[4][3]) {
        return Vec(soft(w[2][1] - w[1][1]) / (2 * PT_Y), -soft(w[0][1] - w[3][1]) / -PT_X, -soft(w[0][2] - w[3][2]) / -PT_X);
    }
    const Vec& step(const GustIn& i, double dt) {
        for (int k = 0; k < 3; k++) if (std::fabs(i.wind[k] - lr[k]) > 20) set = false;       // salto del vento piu' forte di qualunque raffica: missione nuova o aereo spostato
        if (!set) { for (int k = 0; k < 3; k++) lr[k] = lq[k] = i.wind[k]; set = true; }
        const double Vt = std::max(i.V, V0), fade = clampd((i.V - V0) / (V1 - V0), 0, 1);
        double r[3], q[3], nr = 0, nq = 0;
        for (int k = 0; k < 3; k++) {
            lr[k] += (i.wind[k] - lr[k]) * (1 - std::exp(-dt * Vt / LR)); lq[k] += (i.wind[k] - lq[k]) * (1 - std::exp(-dt * Vt / LQ));
            r[k] = i.wind[k] - lr[k]; q[k] = i.wind[k] - lq[k]; nr += r[k] * r[k]; nq += q[k] * q[k];
        }
        nr = std::sqrt(nr); nq = std::sqrt(nq);
        const double kr = gate(nr), kq = gate(nq);
        for (int k = 0; k < 3; k++) { r[k] *= kr; q[k] *= kq; }
        // assi del corpo visti da terra; prua = -yaw di DCS
        const double h = -i.yaw, ch = std::cos(h), sh = std::sin(h), ct = std::cos(i.pitch), st = std::sin(i.pitch), cp = std::cos(i.roll), sp = std::sin(i.roll);
        const double R[3] = {-sh * cp + st * ch * sp, -ct * sp, ch * cp + st * sh * sp}, D[3] = {st * ch * cp + sh * sp, -ct * cp, st * sh * cp - ch * sp};
        const double wr = r[0] * R[0] + r[1] * R[1] + r[2] * R[2], wd = q[0] * D[0] + q[1] * D[1] + q[2] * D[2];
        // intensita': per Dryden la media di (W - W filtrato su LQ)^2 vale 1.5 sigma^2 LQ/L, e Hp dipende proprio da sigma^2/L. Solo la parte verticale: negli strati di vento e' nulla
        const double a = std::min(dt / WINDOW, 1.0);
        ms += (q[1] * q[1] - ms) * a; if (ms < 1e-7) ms = 0;
        const double sp2 = ms / (1.5 * LQ) * 0.8 * std::cbrt(PI * scale(i.agl) / (4 * geo::B)) * PI * PI / (8 * geo::B);
        n.walk(x, dt, LQ / Vt);
        Vec m(std::sqrt(sp2) * x, wd / LQ, -wr / LR);
        // Se DCS da' davvero un vento diverso da punto a punto vale quello; se lo da' uguale dappertutto resta il modello. Misura: scarto fra i punti contro scarto nel tempo
        seen_t += (nq * nq * kq * kq - seen_t) * a; if (seen_t < 1e-7) seen_t = 0;
        Vec f; double df = 0;
        if (i.field) { f = from_field(i.at); for (int k = 1; k < 3; k++) { const double e = soft(i.at[0][k] - i.at[3][k]); df += e * e; } { const double e = soft(i.at[2][1] - i.at[1][1]); df += e * e; } }
        seen_f += (df - seen_f) * a; if (seen_f < 1e-7) seen_f = 0;
        if (i.use) m = f + m * (1 - clampd(seen_f / std::max(0.2 * seen_t, 1e-9), 0, 1));
        return rate = Vec(clampd(m.x * fade, -MAX, MAX), clampd(m.y * fade, -MAX, MAX), clampd(m.z * fade, -MAX, MAX));
    }
};

}  // namespace ov10
