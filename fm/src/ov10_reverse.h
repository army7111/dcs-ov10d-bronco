// Inversione di spinta: equilibrio fra l'elica a passo negativo e un turboelica monoalbero, col calo di giri (bog-down) [ND 1-19, 1-20, 1-62, 3-14, 3-15].
// Senza dipendenze: i numeri della variante li passa ov10_core.h. Provato da fm/test/engine.cpp.
//
// Elica. A passo fisso spinta e coppia crescono coi giri al quadrato e col quadrato della velocita' (in pressione dinamica). La FORMA viene da un conto a elementi di
// pala (tre pale, corda 0.18-0.22 m, passo a tre quarti di raggio da -14 a -18 gradi, scia del rotore in discesa): a 100 nodi la spinta frenante e' 1.6 volte quella
// da fermo e la coppia 1.27 volte, a 120 nodi 2.0 e 1.4 [STIMA: corda e passo veri non sono nei manuali]. La MISURA della coppia viene dal NATOPS: "power levers shall not
// be retarded below the GROUND START position until airspeed is below 100 KIAS (OAT 100 F/37.8 C or less), or 75 KIAS (OAT in excess of 100 F/37.8 C)" [ND 1-62]. Il limite non dipende dalla quota e i
// diagrammi d'atterraggio con FULL REVERSE THRUST arrivano a 5000 ft [ND fig. 11-57]: 100 KIAS, 37.8 C e 5000 ft e' il punto in cui l'elica chiede tutta la coppia disponibile, circa 1610 lb*ft
// [ND fig. 11-10] = 1950 riportati alla densita' standard [STIMA: che il manuale non si sia tenuto altro margine]. Riscontri: 45 C, 75 KIAS e 5000 ft regge; la coppia resta sotto i 2300 lb*ft
// ammessi senza limite di tempo [ND fig. 1-28, 3-26]. Piu' in alto e col caldo i giri cedono anche a 100 KIAS: si riportano avanti le leve a 94% [ND 1-62].
#pragma once
#include <algorithm>
#include <cmath>

namespace ov10 {
namespace rev {
const double Q100 = 1950.0;          // lb*ft a passo tutto inverso, 100% dei giri, 100 KIAS, densita' standard; OV-10D
const double KQ = 0.27, KT = 0.60;   // aumento di coppia e di spinta a 100 nodi rispetto a fermi, a parita' di giri [conto a elementi di pala, STIMA]
const double P_EXP = 1.25;           // la coppia cresce poco piu' che in proporzione al passo [stesso conto]
// Giri. Il regolatore di sottogiri (USG) aggiunge combustibile in proporzione allo scarto; il motore da fermo a pieno passo ci arriva se la potenza che i giri permettono basta
const double INERTIA = 28.0;         // kg*m2 all'elica: circa 16 le tre pale e il mozzo, 12 il gruppo a 41730 giri (0.028 kg*m2 per il rapporto 20.9 al quadrato) [STIMA]
const double GAIN = 4.0;             // frazione di potenza chiesta in piu' per unita' di giri mancanti [STIMA]
const double FUEL_TAU = 0.20, FUEL_SLOW = 3.3;     // s: risposta della potenza al 100% dei giri, e quanto si allunga scendendo (1.35 s al 65%) [STIMA: "relative difference in the transient response", ND 1-20]
const double PITCH_TAU = 0.50;       // s: il passo va in inversione piu' in fretta di quanto il motore salga di giri [STIMA: a 0.45 e meno l'inversione di colpo al rullaggio spegne i motori gia' a 30 C, e ND 3-15 li' chiede solo di sorvegliare la TIT; la bandiera intera chiede al piu' 2 s, ND 1-15]
const double DIE = 0.42;             // sotto questi giri il motore non si regge piu' e si spegne [STIMA: poco sotto il 50% a cui stacca il motorino]
// Temperatura: a giri bassi passa meno aria. Dell'eccesso di combustibile sul massimo sostenibile il regolatore ne lascia passare al piu' il 20% [STIMA], e scalda in proporzione
const double OVER_MAX = 0.20, OVER_K = 800.0;      // C per il 100% di combustibile in piu': salto di temperatura del combustore a potenza militare, circa 1380 K meno 580 [STIMA]

inline double base() { return 1 + KQ; }
// coppia dell'elica, frazione di Q100; p passo inverso 0..1, n giri in frazione, veq nodi equivalenti, s densita' relativa
inline double torque(double p, double n, double veq, double s) { return p <= 0 ? 0 : std::pow(p, P_EXP) * (s * n * n + KQ * veq * veq * 1e-4) / base(); }
// spinta frenante, multiplo di quella da fermo a pieno passo e densita' standard
inline double thrust(double p, double n, double veq, double s) { return p <= 0 ? 0 : p * (s * n * n + KT * veq * veq * 1e-4); }

inline double clampdt(double dt) { return std::max(0.0, std::min(dt, 30.0)); }
struct In {
    double pitch_to = 0, pitch_tau = PITCH_TAU, set = 1;       // passo voluto (-1..), giri del regolatore
    double avail = 1, unit = 1;      // W disponibili a pieni giri; W per lb*ft al 100% dei giri
    double idle = 0, ff = 0.3;       // W a passo piatto; consumo a potenza nulla / consumo proporzionale a pieni giri
    double full = Q100, veq = 0, s = 1;
};
// pitch, rpm, frac: stato del motore. power: W assorbiti dall'elica; over: eccesso di combustibile 0..OVER_MAX; use: potenza / massima a questi giri
struct Out { double power = 0, over = 0, use = 0; };
// can(n): W che i giri n permettono. Passi interni di 10 ms, cosi' regge anche i passi enormi dei banchi; con dt 0 lo stato resta fermo e Out e' quello di adesso
template <class Can> inline Out step(double& pitch, double& rpm, double& frac, const In& i, Can can, double dt) {
    Out o; const double W0 = 209.44;                           // rad/s a 2000 giri
    double left = clampdt(dt);
    do {
        const double h = std::min(left, 0.01); left -= h;
        pitch += (i.pitch_to - pitch) * std::min(h / i.pitch_tau, 1.0);
        const double n = std::max(rpm, 0.05), p = std::max(-pitch, 0.0), top = can(n);
        const double load = i.idle * n * n * n * (1 - std::min(p, 1.0)) + i.full * torque(p, n, i.veq, i.s) * i.unit * n;
        const double ask = std::max(0.02, std::min(load / i.avail + GAIN * (i.set - rpm), 1.0));
        frac += (ask - frac) * std::min(h / (FUEL_TAU + FUEL_SLOW * std::max(1 - n, 0.0)), 1.0);
        const double made = std::min(frac * i.avail, top);
        rpm = std::max(0.0, std::min(rpm + h * (made - load) / (INERTIA * W0 * W0 * std::max(n, 0.2)), 1.04));
        o.power = load; o.use = std::min(made / std::max(top, 0.05 * i.avail), 1.0);
        o.over = std::max(0.0, std::min((i.ff + frac) / (i.ff + top / i.avail) - 1, OVER_MAX));
    } while (left > 1e-9);
    return o;
}
}  // namespace rev
}  // namespace ov10
