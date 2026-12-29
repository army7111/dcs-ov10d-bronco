// I cinque serbatoi alari dell'OV-10D [ND 1-20, fig. 1-10]: servono solo a far perdere il carburante da una parte. Il totale lo tiene ov10_fm.cpp, il centrale e'
// quel che avanza. Senza perdite i due lati fanno gli stessi conti e lo sbilanciamento e' zero esatto. Senza dipendenze da DCS, provato da fm/test/systems.cpp.
#pragma once
#include <algorithm>
#include <cmath>

namespace ov10 {

struct Tanks {
    static constexpr double LB_ = 0.45359237, CENTER = 248.0 * LB_, CAP[2] = {441.0 * LB_, 246.15 * LB_};      // kg utili di JP-5: centrale, interno, esterno [ND fig. 1-10]
    static constexpr double Y[2] = {1.21, 2.94};     // m dalla mezzeria, misurati sulla pianta di ND fig. 1-1 (39, 38)
    double q[2][2] = {{0, 0}, {0, 0}};               // [0 sinistra, 1 destra][0 interno, 1 esterno], kg
    bool gone[2] = {false, false};                   // ala esterna persa col suo serbatoio
    double cap(int side, int j) const { return j && gone[side] ? 0.0 : CAP[j]; }
    double missing() const { return (gone[0] ? CAP[1] : 0.0) + (gone[1] ? CAP[1] : 0.0); }      // kg che l'aereo non puo' piu' imbarcare
    double drop(int side) { const double x = q[side][1]; q[side][1] = 0; gone[side] = true; return x; }
    double wings() const { return (q[0][0] + q[0][1]) + (q[1][0] + q[1][1]); }
    void fill(double total) {                        // rifornimento: prima il centrale, poi le ali in proporzione alla capienza [STIMA]
        const double f = std::min(std::max(total - CENTER, 0.0) / (2 * (CAP[0] + CAP[1]) - missing()), 1.0);
        for (int k = 0; k < 2; k++) for (int j = 0; j < 2; j++) q[k][j] = cap(k, j) * f;
    }
    // dopo il consumo o il travaso: il centrale "receives all fuel from inboard and outboard tanks", per caduta ed eiettori [ND 1-20]; ogni serbatoio da' in proporzione a quanto ha [STIMA]
    void level(double total) {
        const double w = wings(), need = CENTER - (total - w);
        if (need > 0) { const double f = need >= w ? 0.0 : 1 - need / w; for (auto& s : q) for (double& x : s) x *= f; }
        else if (need < -1e-6) {                     // sotto e' solo arrotondamento: non deve ribagnare un serbatoio vuoto
            const double room = 2 * (CAP[0] + CAP[1]) - missing() - w; if (room <= 0) return;
            const double f = std::min(-need / room, 1.0);
            for (int k = 0; k < 2; k++) for (int j = 0; j < 2; j++) q[k][j] += (cap(k, j) - q[k][j]) * f;
        }
    }
    double lose(int side, int j, double kg) { const double x = std::min(std::max(kg, 0.0), q[side][j]); q[side][j] -= x; return x; }
    double heavy(int side, int j) const { return std::max(q[side][j] - q[1 - side][j], 0.0); }      // kg in piu' dell'altro lato
    double skew() const { double t = 0; for (int j = 0; j < 2; j++) t += heavy(0, j) + heavy(1, j); return t; }
};

}  // namespace ov10
