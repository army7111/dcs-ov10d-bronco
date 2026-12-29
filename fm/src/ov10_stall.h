// Stallo non perfettamente simmetrico: le due semiali non staccano mai nello stesso istante e la scia staccata scuote ali e coda. Senza dipendenze da DCS.
// Il NATOPS dice CHE COSA succede: caduta d'ala lieve "in either direction" accettabile, brusca con 45 gradi o piu' no [ND 3-27]; "slight directional wandering",
// "random pitch oscillations" [ND 4-3]; non incline a viti involontarie a potenza simmetrica [ND 4-5]. Nessuna fonte misura la differenza fra le semiali: numeri STIMA.
// Fuori dallo stallo non cambia niente: la differenza sta solo nel massimo di portanza, la scia solo sulle parti staccate.
#pragma once
#include "ov10_noise.h"

namespace ov10 {

struct StallAsym {
    // Ampiezze scelte col banco (flight, "asimmetria"): lieve se si rilascia la barra, mai una vite da sola. Col pedale fuori centro del 3% e barra tenuta 4 s nessuno di 200 semi passa 45 gradi (D 42, A 44); con ampiezze doppie 18 su 200.
    // Differenza di portanza massima fra le semiali, frazione. Una parte e' dell'esemplare (bordo d'attacco, giochi dei flap, sensore di stallo solo a destra [ND 1-35]) e resta per tutta la
    // missione, una cambia a ogni stallo (dove comincia lo stacco). In tutto al massimo 0.4%, meno di un quinto di nodo fra lo stallo di un'ala e dell'altra [STIMA]
    static constexpr double PLANE = 0.002, EACH = 0.002;
    static constexpr double WAKE_CL = 0.008;         // scarto quadratico del Cl sulle strisce staccate: sotto 0.040 nei profili senza instabilita' di bassa frequenza [Broeren, tesi Univ. of Illinois, 2000, sommario]; un quinto, perche' lungo la semiala le celle si compensano [STIMA]
    static constexpr double WAKE_ANG = 0.007;        // rad (0.4 gradi): direzione della corrente in coda con tutta l'ala staccata [STIMA]
    static constexpr double WAKE_T = 0.3;            // s: durata di una fluttuazione, circa 6 corde a 85 kt [STIMA]
    static constexpr double CALM = 1.0;              // s senza stacchi prima che il prossimo stallo sia un altro stallo [STIMA]
    Noise n;
    double plane = 0, each = 0, want = 0, calm = 0, x[4] = {0, 0, 0, 0};
    double clmax[2] = {0, 0}, cl[2] = {0, 0}, ang[2] = {0, 0};                   // uscite: per Model::side_clmax, wake_cl, wake_ang
    void restart(std::uint64_t seed) { *this = StallAsym(); n.s = seed; plane = PLANE * n.pm(); each = want = EACH * n.pm(); }
    void step(double stall, double dt) {             // stall: quota d'ala staccata al passo prima
        if (stall > 0.10) calm = 0;
        else { if (calm < CALM && calm + dt >= CALM) want = EACH * n.pm(); calm += dt; }
        each += (want - each) * (dt < 0.5 ? dt / 0.5 : 1.0);
        clmax[0] = 0.5 * (plane + each); clmax[1] = -clmax[0];
        for (double& v : x) n.walk(v, dt, WAKE_T);
        cl[0] = WAKE_CL * x[0]; cl[1] = WAKE_CL * x[1]; ang[0] = WAKE_ANG * x[2]; ang[1] = WAKE_ANG * x[3];
    }
    template <class M> void apply(M& m) const { for (int k = 0; k < 2; k++) { m.side_clmax[k] = clmax[k]; m.wake_cl[k] = cl[k]; m.wake_ang[k] = ang[k]; } }
};

}  // namespace ov10
