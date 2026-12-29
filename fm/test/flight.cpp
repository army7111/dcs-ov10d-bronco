// Volo simulato con un pilota a bordo: 6 gradi di liberta', carrello con la legge della molla di DCS, leggi di pilotaggio semplici.
// Controlla quello che un pilota direbbe sbagliato, contro i criteri NATOPS (natops_limits_handling.md) e le prove NASA CR-2135. Senza DCS.
// Uso: flight.exe cartella_mod [-v: tracce]. OV10_SEED nell'ambiente cambia il seme dello stallo non simmetrico (ov10_stall.h). Il pilota e' STIMA: guadagni umani, 0.15 s di ritardo di mano; i criteri senza fonte sono informativi.
#include "sim.h"
#include "../src/ov10_crash.h"
using namespace sim;

static int bad = 0, total = 0; static bool verbose = false; static Gear gear0;
static void chk(const char* what, double v, double lo, double hi, const char* src) {
    total++; const bool ok = v >= lo && v <= hi; if (!ok) bad++;
    printf("   %-66s %8.2f  [%g .. %g] %s%s\n", what, v, lo, hi, src, ok ? "" : "   NO");
}
static void info(const char* what, double v, const char* src = "") { printf("   %-66s %8.2f  %s\n", what, v, src); }
static double wrap(double a) { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a; }

struct Pilot {                                                                 // mani e piedi col ritardo umano
    double p = 0, r = 0, y = 0, i_p = 0, i_y = 0, pmax = 0, rmax = 0, ymax = 0;
    void put(Sim& s, double tp, double tr, double ty, double dt) {
        const double k = std::min(dt / .15, 1.0);
        p += (clampd(tp, -1, 1) - p) * k; r += (clampd(tr, -1, 1) - r) * k; y += (clampd(ty, -1, 1) - y) * k;
        s.m.c.pitch = p; s.m.c.roll = r; s.m.c.yaw = y; pmax = std::max(pmax, std::fabs(p)); rmax = std::max(rmax, std::fabs(r)); ymax = std::max(ymax, std::fabs(y));
    }
    double pitch_to(const Sim& s, double th, double dt) {
        const double q = std::pow(120 / std::max(s.keas(), 50.0), 1.0), e = th - s.theta; i_p = clampd(i_p + e * q * 1.2 * dt, -1, 1); return i_p + q * (2.2 * e - 1.3 * s.w.y);
    }
    static double roll_to(const Sim& s, double ph) { const double q = 100 / std::max(s.keas(), 40.0); return q * (2.2 * wrap(ph - s.phi) - .7 * s.w.x); }
};
static Plane loaded(double lb, double cg_pct = 26.5) { Plane p; p.m = lb * LB; p.cg = Vec(geo::WING_X + (25 - cg_pct) / 100 * geo::C, 0, -.045); return p; }
static Sim airborne(const Conf& c, const Plane& p, double alt, Eq* out = nullptr, double gam = 0) {
    Eq g = trim(c, p, true, gam); if (!g.ok) { printf("   NESSUN EQUILIBRIO a %.0f kt\n", c.kt); bad++; }
    Sim s; s.pl = p; s.g = gear0; s.env.rho = c.rho; s.from(g, alt); if (out) *out = g; return s;
}
static void trace(const Sim& s, double every, const char* w) {
    static double last = -9; if (!verbose) return; if (s.t < last) last = -9; if (s.t - last < every) return; last = s.t;
    printf("      %s t %5.1f  %6.1f kt  quota %6.1f m  assetto %6.1f  incl %6.1f  prua %6.1f  alfa %5.1f  derapata %5.1f  p q r %6.1f %6.1f %6.1f  comandi %5.2f %5.2f %5.2f  est %6.1f\n", w, s.t, s.keas(), s.alt, s.theta / D2R, s.phi / D2R, s.psi / D2R,
           s.m.out.alpha / D2R, s.m.out.beta / D2R, s.w.x / D2R, s.w.y / D2R, s.w.z / D2R, s.m.c.pitch, s.m.c.roll, s.m.c.yaw, s.east);
}
const double DT = .004;
// riconoscitore d'urto della DLL (ov10_crash.h) accanto al volo: guarda e basta
struct Watch {
    Crash c; Damage d; double low = 100; int hits = 0;
    void look(const Sim& s) {
        CrashIn i; double R[3][3]; s.body(R); const Vec e = Sim::mul(R, s.v); const Vec o = e - Sim::mul(R, cross(s.w, s.pl.cg));
        i.agl = s.alt; i.v[0] = o.x; i.v[1] = -o.z; i.v[2] = o.y; i.yaw = -s.psi; i.pitch = s.theta; i.roll = s.phi; i.gear = s.m.gear;
        for (int k = 0; k < 2; k++) { i.rpm[k] = s.m.e[k].rpm; i.wheels = i.wheels || (s.g.on[1 + k] && s.g.x[1 + k] > .02 * s.g.leg[1 + k].stroke); }
        hits += c.step(i, d, DT) != 0; low = std::min(low, c.low);
    }
    void check() { chk("urti e danni nuovi visti dalla DLL", hits + d.need_repair(), 0, 0, "[dentro i limiti del carrello]"); info("minima luce della cellula, m", low); }
};
#ifdef OV10_VARIANT_A
const double RUN[2] = {600, 950}, ROC2[2] = {2200, 3100}, ROC1[2] = {450, 900};        // 715 shp per motore: attesi dal banco (bench_results_A.txt)
const char* const S_RUN = "[banco OV-10A]"; const char* const S_ROC2 = "[banco OV-10A]"; const char* const S_ROC1 = "[banco OV-10A]";
#else
const double RUN[2] = {500, 850}, ROC2[2] = {3500, 4500}, ROC1[2] = {850, 1500};
const char* const S_RUN = "[ND fig. 11-14: 630]"; const char* const S_ROC2 = "[banco: 4180]"; const char* const S_ROC1 = "[ND fig. 11-20: 1300 a 112 kt]";
#endif
static double rho_at(double m) { return RHO0 * std::pow(1 - 2.25577e-5 * m, 4.2559); }

static void hands_off() {
    printf("\n== MANI LIBERE, 10000 lb, 150 nodi, 5000 ft: trim fatto, barra e pedali lasciati, poi una raffica laterale di 5 m/s per 1 s\n");
    Conf c; c.kt = 150; c.rho = 1.056; Eq g; Sim s = airborne(c, loaded(10000), 1524, &g); s.m.c.yaw_damper = true; double pk = 0;
    for (int i = 0; i < 60 / DT; i++) { s.wind.y = s.t > 2 && s.t < 3 ? 5 : 0; s.step(DT); pk = std::max(pk, std::fabs(s.phi)); trace(s, 5, "libero"); }
    chk("barra per l'equilibrio a 150 kt, gradi di equilibratore", elev_deg(g), -4, 4, "[CR-2135 fig. 10a, YOV-10 di serie: -0.2]");
    chk("inclinazione massima in 60 s, gradi", pk / D2R, 0, 30, "[STIMA: non deve rovesciarsi]");
    info("inclinazione dopo 60 s, gradi", s.phi / D2R); info("variazione di quota dopo 60 s, m", s.alt - 1524);
}
static void speed_stability() {
    printf("\n== BARRA E VELOCITA' a potenza fissa, equilibrato a 190 KIAS [ND 4-3: spingere per +50 kt, tirare per -50]\n");
    Conf c; c.kt = 190; const Plane p = loaded(10000); Eq g = trim(c, p, true); c.thr[0] = c.thr[1] = g.thr; double e[2];
    for (int i = 0; i < 2; i++) { c.kt = i ? 240 : 140; const Eq q = trim(c, p, false, 0, false, 0, &g); e[i] = q.p - g.p; }
    chk("barra a 140 kt meno barra a 190 (+ = tirare)", e[0], .01, .35, "[ND 4-3 verso; ampiezza informativa]"); chk("barra a 240 kt meno barra a 190", e[1], -.25, -.005, "[ND 4-3 verso]");
}
static void cg_limits() {
    printf("\n== LIMITI DEL BARICENTRO, 10000 lb [ND: 19.0-28.5%%]: l'aereo deve restare governabile davanti e stabile dietro\n");
    const struct { double kt, flap, thr; const char* n; } a[] = {{92, 0, 0, "davanti, pulito, minimo, 92 kt: barra"}, {80, 40, 0, "davanti, flap 40 e carrello, minimo, 80 kt: barra"}};
    for (auto& q : a) { Conf c; c.kt = q.kt; c.flap = q.flap; c.gear = q.flap > 0; const Eq g = trim(c, loaded(10000, 19.0), false); chk(q.n, g.p, -.5, .95, "[deve bastare]"); }
    // A piena potenza la scia toglie stabilita': misurato sul YOV-10A, equilibratore costante a flap 0 e 30/15, e che va al contrario a flap 40/20 [CR-2135 fig. 10b, 10c, 23a]
    const struct { double kt, flap, thr; const char* n; } b[] = {{150, 0, .2, "150 kt in crociera"}, {110, 0, 1, "110 kt pulito, militare"}, {95, 20, 1, "95 kt flap 20, militare"}};
    for (auto& q : b) for (double cg : {26.5, 28.5}) {
        Conf c; c.kt = q.kt; c.flap = q.flap; c.gear = q.flap > 0; c.thr[0] = c.thr[1] = q.thr; const Plane p = loaded(10000, cg); const Eq g = trim(c, p, false); c.kt *= 1.1; const Eq h = trim(c, p, false, 0, false, 0, &g);
        char t[99]; snprintf(t, sizeof t, "baricentro %.1f%%, %s: gradi di equilibratore per +10%% kt", cg, q.n);
        if (q.thr < 1) chk(t, elev_deg(h) - elev_deg(g), .02, 5, "[stabile: si spinge]"); else info(t, elev_deg(h) - elev_deg(g), "[+ stabile, - instabile; CR-2135: circa 0]");
    }
}
static void takeoff(bool maxperf) {
    printf("\n== DECOLLO %s, 10000 lb, flap 20, senza vento\n", maxperf ? "CORTO: barra tutta indietro 5 kt prima della rotazione" : "NORMALE");
    Sim s; s.g = gear0; s.pl = loaded(10000); s.ground = true; Conf c; c.flap = 20; c.gear = 1; s.m = make(c); s.m.c.ground = true; s.alt = 1.90; double vlo = 0, vrot = 0, dist = 0, xlo = 0, hdg = 0; Pilot k; bool up = false; double min_front = 1e9, trot = 0;
    for (int i = 0; i < 3 / DT; i++) { s.brake[0] = s.brake[1] = 1; s.step(DT); }
    const double x0 = s.north, z0 = s.alt, th0 = s.theta; s.t = 0; k.i_p = 0;
    for (int i = 0; i < 40 / DT; i++) {
        s.m.c.throttle[0] = s.m.c.throttle[1] = std::min(s.t / 2, 1.0); s.brake[0] = s.brake[1] = s.t < 2 ? 1 : 0;
        const bool wow = s.g.on[1] || s.g.on[2]; if (!up && s.t > 3 && !wow && s.alt > z0 + .4) { up = true; vlo = s.keas(); xlo = s.north - x0; k.i_p = k.p; }
        s.m.c.ground = !up; const double v = s.keas();
        double tp = 0;
        if (!up) { if (v > (maxperf ? 60 : 66)) { if (trot == 0) trot = s.t; if (!vrot && !s.g.on[0]) vrot = v; tp = maxperf ? (s.theta - th0 > 11 * D2R ? .3 : 1.0) : clampd(.25 + 4 * (th0 + 8 * D2R - s.theta) - 1.5 * s.w.y, -1, 1) * std::min((s.t - trot) / .5, 1.0); } }      // si ruota 10 nodi sotto la velocita' di decollo, 76 [ND 3-17, fig. 11-8]; la barra arriva in mezzo secondo, non a scatto
        else { s.m.c.gear_down = s.alt < z0 + 10; tp = k.pitch_to(s, (v < 90 ? 8 : 12) * D2R, DT); if (v > 100) s.m.c.flap_target = 0; }
        s.steer = steer_deg(k.y, s.gs(), false, false, wow, true, s.m.gear); if (wow) hdg = std::max(hdg, std::fabs(s.psi));
        k.put(s, tp, Pilot::roll_to(s, 0), -2 * s.psi - 1.0 * s.w.z, DT); s.step(DT); trace(s, 2, "decollo"); if (up && !dist && s.alt > z0 + 15.24) dist = s.north - x0; if (up) min_front = std::min(min_front, s.alt);
    }
    if (maxperf) { chk("velocita' a cui il ruotino si stacca a barra tutta indietro, kt", vrot, 55, 70, "[ND: si puo' ruotare 10 kt sotto il decollo]"); chk("velocita' di stacco, kt", vlo, 60, 76, "[ND fig. 11-13: 68 a 10000 lb]"); }
    else { chk("velocita' di stacco, kt", vlo, 70, 84, "[ND fig. 11-13: 76]"); chk("corsa, ft", xlo / .3048, RUN[0], RUN[1], S_RUN); chk("barra massima per ruotare", k.pmax, .05, .7, "[ND 3-15: leggera trazione]"); }
    chk("deviazione di prua a terra, gradi", hdg / D2R, 0, 3, "[ND: controllo direzionale immediato]"); info("ostacolo di 50 ft, ft", dist / .3048); info("quota a 40 s, ft", (s.alt - z0) / .3048);
    chk("affondata dopo lo stacco (quota minima meno quota a terra), m", min_front - z0, 0, 5, "[non deve ricadere]");
}
static void climb() {
    printf("\n== SALITA, 10000 lb, militare, 134 kt sul livello del mare, il pilota tiene la velocita' con la barra\n");
    Conf c; c.kt = 134; const Plane p = loaded(9908); Eq g; Sim s = airborne(c, p, 0, &g); Pilot k; k.p = k.i_p = g.p; double th = g.theta, h1 = 0; s.m.c.yaw_damper = true;
    for (int i = 0; i < 60 / DT; i++) { s.m.c.throttle[0] = s.m.c.throttle[1] = 1; const double e = s.keas() - 134; th = clampd(th + e * .004 * DT, 0, 30 * D2R); s.env.rho = rho_at(std::max(s.alt, 0.0)); k.put(s, k.pitch_to(s, th + e * .008, DT), Pilot::roll_to(s, 0), 0, DT); s.step(DT); if (i == (int)(30 / DT)) h1 = s.alt; trace(s, 5, "salita"); }
    chk("salita media fra 30 e 60 s, ft/min", (s.alt - h1) / .3048 * 2, ROC2[0], ROC2[1], S_ROC2); chk("errore di velocita', kt", s.keas() - 134, -5, 5, "[pilota]");
}
static void stall(double flap, double thr, const char* n, double diff = 0) {       // diff: manetta destra piu' bassa
    printf("\n== STALLO %s, 10000 lb, 8000 ft, 1 kt/s, poi barra rilasciata in avanti e potenza\n", n);
    Conf c; c.kt = flap > 30 ? 82 : flap > 0 ? 86 : 100; c.flap = flap; c.gear = flap > 0; c.rho = rho_at(2438); const Plane p = loaded(10000); Eq g = trim(c, p, true);
    Sim s; s.pl = p; s.g = gear0; s.env.rho = c.rho; s.from(g, 2438); s.m.c.yaw_damper = true; Pilot k; k.p = k.i_p = g.p; double vmin = 999, bank = 0, h0 = 0, hmin = 1e9, tb = 0, amax = 0, thmin = 9, warn = 0; bool shaker = false; double vstall = 0;
    s.m.c.throttle[0] = thr; s.m.c.throttle[1] = thr - diff;
    double th = g.theta; for (int i = 0; i < 90 / DT; i++) {
        const double v = s.keas();
        if (!tb) { const double target = c.kt - 1.0 * s.t; th = clampd(th + (v - target) * .012 * DT, -20 * D2R, 40 * D2R); k.put(s, clampd(k.pitch_to(s, th + (v - target) * .01, DT), -1, 1), Pilot::roll_to(s, 0), -1.5 * s.w.z, DT);
            if (!shaker && s.m.out.cl_ratio > .93) { shaker = true; warn = v; }
            vmin = std::min(vmin, v); if (s.m.out.stall > .35 || std::fabs(s.phi) > 15 * D2R || (k.p > .98 && s.w.y < -2 * D2R) || s.t > 60) { tb = s.t; h0 = s.alt; vstall = v; } }
        else { const double dt2 = s.t - tb; s.m.c.throttle[0] = s.m.c.throttle[1] = std::min(1.0, thr + dt2); if (dt2 < 1.5) { k.put(s, g.p - .2, dt2 > .7 ? Pilot::roll_to(s, 0) : 0, dt2 > .7 ? -1.5 * s.w.z : 0, DT);       // ali livellate dopo 0.7 s di reazione [STIMA]
                k.i_p = g.p; } else k.put(s, k.pitch_to(s, clampd((v - c.kt + 8) * .02, -10 * D2R, .2), DT), Pilot::roll_to(s, 0), 0, DT); bank = std::max(bank, std::fabs(s.phi)); thmin = std::min(thmin, s.theta); if (dt2 > 25) break; }
        s.step(DT); amax = std::max(amax, s.m.out.alpha); if (tb) hmin = std::min(hmin, s.alt); trace(s, 2, "stallo");
    }
    info("velocita' allo stallo, kt equivalenti", vstall); info("anticipo della soglia dello scuotitore, kt", warn - vstall); info("angolo d'attacco massimo della corda, gradi", amax / D2R); info("barra allo stallo", k.pmax);
    chk("rollio allo stacco e nel recupero, gradi", bank / D2R, 0, 45, "[ND 4-7: 45 gradi di rovesciamento non accettabili]"); chk("assetto minimo, gradi", thmin / D2R, -70, 0, "[ND: muso giu' fino a 70]"); chk("quota persa, ft", (h0 - hmin) / .3048, 0, 400, "[ND 4-7: fino a 400 ft]");
    chk("recuperato: inclinazione finale, gradi", std::fabs(s.phi) / D2R, 0, 10, ""); chk("recuperato: velocita', kt", s.keas(), vstall + 5, 250, "");
}
static void stick_force() {                          // sforzo per g e sforzo allo stallo accelerato contro le curve del costruttore
    printf("\n== SFORZO DI BARRA, 9700 lb, 25.5%% MAC, flap 0, livello del mare [MIL-STD-1797A fig. 102 e 103, pag. 323: OV-10A]\n");
    const double REF[6][2] = {{160, 8}, {180, 5.5}, {200, 4.45}, {250, 4.15}, {300, 4.5}, {350, 5.5}}, STALL[3][2] = {{140, 33.3}, {160, 35.4}, {180, 35.5}};
    auto pull = [](double kt, double lb) { Conf c; c.kt = kt; Eq g; Sim s = airborne(c, loaded(9700, 25.5), 0, &g, (kt > 330 ? -15 : kt > 240 ? -8 : 0) * D2R); s.m.c.trim_pitch = g.m.d_elev < 0 ? -g.m.d_elev / geo::ELEV_UP : -g.m.d_elev / geo::ELEV_DN; s.m.c.yaw_damper = true; double top = 0;
        for (int i = 0; i < 2 / DT; i++) { s.m.c.pitch = lb / feel::HAND; s.step(DT); top = std::max(top, -s.m.out.F.z / (s.pl.m * 9.80665)); } return top; };
    for (auto& r : REF) { const double n0 = pull(r[0], 0), f = r[1] * 1.0, n = pull(r[0], f); char t[64]; snprintf(t, sizeof t, "%.0f kt: libbre per g", r[0]); chk(t, f / (std::max)(n - n0, .01), r[1] * .8, r[1] * 1.25, "[figura 102, +-20%]"); }
    for (auto& r : STALL) { double best = 0, at = 0; for (double f = 10; f <= 42; f += 1) { const double n = pull(r[0], f); if (n > best * 1.01) best = n, at = f; } char t[64]; snprintf(t, sizeof t, "%.0f kt: libbre allo stallo accelerato", r[0]); chk(t, at, r[1] * .75, r[1] * 1.3, "[figura 103]"); }
}
static void push(double sign) {                      // barra tutta avanti (o tutta indietro) per qualche secondo, poi al trim: non deve restare agganciato fuori dal campo normale
    printf("\n== BARRA TUTTA %s, 10000 lb, 8000 ft, poi subito al trim: secondi per tornare stabilmente sotto 16 gradi di alfa, il peggiore su baricentro 22, 26.5 e 28.5%%\n", sign < 0 ? "AVANTI" : "INDIETRO");
    int never = 0; double worst = 0;
    for (double flap : {0.0, 20.0, 40.0}) for (double kt : {85.0, 90.0, 100.0, 110.0}) {
        if (flap < 10 && kt < 100) continue;                                                              // pulito: troppo vicino allo stallo
        printf("   flap %2.0f  %3.0f kt:", flap, kt);
        for (double T : {1.0, 1.5, 2.0, 3.0}) {
            double w = 0, am = 0;
            for (double cg : {22.0, 26.5, 28.5}) for (double full : {0.0, 1.0}) {                          // potenza del livellato e militare
                if (full > 0 && sign > 0) continue;                                                        // a militare e barra ferma l'aereo sale da solo in verticale: e' un secondo stallo, non un aggancio
                Conf c; c.kt = kt; c.flap = flap; c.gear = flap > 0; c.rho = rho_at(2438); Eq g; Sim s = airborne(c, loaded(10000, cg), 2438, &g); s.m.c.yaw_damper = true; double in = 0, r = 99;
                for (int i = 0; i < 40 / DT; i++) {
                    if (full > 0) s.m.c.throttle[0] = s.m.c.throttle[1] = 1;
                    s.m.c.pitch = s.t < T ? sign : g.p; s.step(DT); const double al = s.m.out.alpha / D2R; if (std::fabs(al) > std::fabs(am)) am = al;
                    if (s.t > T) { in = std::fabs(al) < 16 ? in + DT : 0; if (in > 2) { r = std::max(s.t - T - 2, 0.0); break; } }
                }
                if (r > 90) never++; w = std::max(w, r);
            }
            worst = std::max(worst, w); printf("  %.1f s -> %4.1f (alfa %3.0f)", T, w, am);
        }
        printf("\n");
    }
    if (sign < 0) {                                                                                         // la reazione istintiva: tirare tutto. L'equilibratore a fondo corsa porta la coda allo stallo negativo
        int n = 0, stuck = 0;
        for (double flap : {0.0, 20.0, 40.0}) for (double kt : {85.0, 100.0, 120.0}) for (double lb : {8500.0, 10000.0, 13000.0}) for (double T : {1.0, 1.5, 2.0, 3.0}) {
            Conf c; c.kt = kt; c.flap = flap; c.gear = flap > 0; c.rho = rho_at(2438); const Eq g = trim(c, loaded(lb), true); if (!g.ok) continue;
            Sim s; s.pl = loaded(lb); s.g = gear0; s.env.rho = c.rho; s.from(g, 2438); s.m.c.yaw_damper = true; double below = 0;
            for (int i = 0; i < 15 / DT; i++) { s.m.c.pitch = s.t < T ? -1 : 1; s.step(DT); if (s.t > T && s.m.out.alpha < -16 * D2R) below += DT; }
            n++; if (below > 3) stuck++;
            for (int i = 0; i < 15 / DT; i++) { s.m.c.pitch = g.p; s.step(DT); } if (s.m.out.alpha < -16 * D2R) never++;     // poi barra al trim per 15 s (erano 8: un caso finisce in scivolata di coda da fermo in verticale, e ne esce da solo in 9)
        }
        printf("   poi barra tenuta TUTTA INDIETRO: %d casi su %d restano oltre 3 s sotto -16 gradi (dopo 15 s torna al trim, e deve uscirne)\n", stuck, n);
    }
    chk("casi senza rientro in 40 s", never, 0, 0, "[non deve agganciarsi]"); chk("rientro piu' lento, s", worst, 0, 5, "[STIMA]");
}
static void spin(double dir, double thr, const char* n, double cg = 26.5, double ail = 0) {
    printf("\n== VITE a %s, %s, 10000 lb, baricentro %.1f%%, 12000 ft: barra tutta indietro e piede allo stallo; dopo 3 giri piede contrario, barra appena avanti, alettoni neutri\n", dir > 0 ? "destra" : "sinistra", n, cg);
    Conf c; c.kt = 95; c.rho = rho_at(3658); const Plane p = loaded(10000, cg); Eq g = trim(c, p, true); Sim s; s.pl = p; s.g = gear0; s.env.rho = c.rho; s.from(g, 3658); Pilot k; k.p = g.p; s.m.c.throttle[0] = s.m.c.throttle[1] = thr;
    double turns = 0, tin = 0, half = 90, t0 = -1, h3 = 0, trec = 0, rec_turn = 0, turn_lost = 0, h1 = 0, rr = 0, amean = 0; int n2 = 0; bool rec = false, done = false; double tl[4] = {0, 0, 0, 0}, hl[4] = {0, 0, 0, 0};
    for (int i = 0; i < 90 / DT; i++) {
        double R[3][3]; s.body(R); const double wz = R[2][0] * s.w.x + R[2][1] * s.w.y + R[2][2] * s.w.z;                      // imbardata sull'asse verticale
        const bool in = s.keas() < 84 || t0 >= 0;
        if (in && t0 < 0) t0 = s.t;
        if (t0 >= 0) turns += wz * DT / (2 * PI) * dir;
        if (t0 >= 0 && turns < .55) half = std::min(half, s.theta / D2R);
        for (int j = 1; j < 4; j++) if (!tl[j] && turns >= j) { tl[j] = s.t; hl[j] = s.alt; }
        if (!rec && turns >= 1.5) { rr += std::sqrt(s.w.x * s.w.x + s.w.z * s.w.z); amean += s.m.out.alpha; n2++; }
        if (!rec && (turns >= 3 || (t0 >= 0 && s.t - t0 > 25))) { rec = true; trec = s.t; h3 = s.alt; rec_turn = turns; h1 = turns; }
        if (!rec) k.put(s, std::min(1.0, g.p + s.t * .12), t0 >= 0 ? ail * dir : 0, t0 >= 0 ? dir : 0, DT);
        else if (!done) { s.m.c.throttle[0] = s.m.c.throttle[1] = 0; k.put(s, -.15, 0, -dir, DT); if (std::fabs(wz) < 15 * D2R && s.m.out.stall < .2) { done = true; turn_lost = turns - rec_turn; tin = s.t; k.i_p = 0; } }
        else { k.put(s, clampd(k.pitch_to(s, std::min(s.theta + 25 * D2R, 0.0), DT), -.3, .6), Pilot::roll_to(s, 0), 0, DT); if (s.theta > -3 * D2R) break; }
        s.env.rho = rho_at(std::max(s.alt, 0.0)); s.step(DT); trace(s, 1, done ? "uscita" : rec ? "rimessa" : "vite");
    }
    info("giri fatti prima della rimessa", h1); info("assetto minimo nel primo mezzo giro, gradi", half, "[ND: fino a 90 giu', piu' spesso una spirale in picchiata col minimo]");
    if (n2) { info("velocita' angolare dopo 1.5 giri, gradi/s", rr / n2 / D2R, "[ND: circa 200 con l'alettone nel verso]"); info("alfa medio, gradi", amean / n2 / D2R); }
    if (tl[2] && tl[3]) info("quota per giro, ft", (hl[2] - hl[3]) / .3048, "[ND 4-9: 300-700]");
    chk("giri dopo i comandi di rimessa", done ? turn_lost : 99, 0, 1.6, "[ND 4-10: mezzo giro, 1.5 con carichi asimmetrici]"); chk("quota per tornare livellati, ft", done ? (h3 - s.alt) / .3048 : 9e9, 0, 2700, "[ND 4-10: circa 2500]"); (void)trec; (void)tin;
}
static void single_engine(int dead) {
    printf("\n== RIATTACCATA CON UN MOTORE (%s fermo in finale), 10000 lb, flap 20 e carrello, 110 kt, 300 ft\n", dead ? "destro" : "sinistro");
    Conf c; c.kt = 110; c.flap = 20; c.gear = 1; const Plane p = loaded(10000); Eq g; Sim s = airborne(c, p, 91, &g, -3 * D2R); s.m.c.yaw_damper = true; Pilot k; k.p = k.i_p = g.p; double th = g.theta, bank = 0, dhd = 0, hmin = 1e9, vmin = 999, h30 = 0;
    for (int i = 0; i < 60 / DT; i++) {
        const double dt2 = s.t - 1; if (dt2 > 0) s.m.c.condition[dead] = false;                            // guasto con la bandiera
        if (dt2 > 1) { s.m.c.throttle[1 - dead] = 1; s.m.c.gear_down = false; }                             // il pilota reagisce dopo 1 s
        if (s.t > 25) s.m.c.flap_target = 0;
        const double v = s.keas(), e = v - 112; if (dt2 > 1) { th = clampd(th + e * .003 * DT, -4 * D2R, 12 * D2R); }
        const double side = dead ? 1 : -1, ph = dt2 > 1.5 ? -side * 4 * D2R : 0;
        const double yr = dt2 > .8 ? clampd(-2.0 * wrap(s.psi) - 1.5 * s.w.z + k.i_y, -1, 1) : 0; if (dt2 > .8) k.i_y = clampd(k.i_y - .8 * wrap(s.psi) * DT, -1, 1);
        k.put(s, k.pitch_to(s, th + (dt2 > 1 ? e * .006 : 0), DT), Pilot::roll_to(s, ph), yr, DT); s.step(DT); trace(s, 2, "un motore");
        bank = std::max(bank, std::fabs(s.phi)); dhd = std::max(dhd, std::fabs(s.psi)); hmin = std::min(hmin, s.alt); if (i) vmin = std::min(vmin, v); if (i == (int)(40 / DT)) h30 = s.alt;
    }
    chk("scarto di prua massimo, gradi", dhd / D2R, 0, 25, "[controllabile]"); chk("inclinazione massima, gradi", bank / D2R, 0, 25, "[controllabile]"); chk("velocita' minima, kt", vmin, 98, 120, "[ND 5-9: 110 minimo del circuito]");
    chk("quota persa, ft", (91 - hmin) / .3048, 0, 200, "[non deve toccare]"); chk("salita pulito con un motore fra 40 e 60 s, ft/min", (s.alt - h30) / .3048 * 3, ROC1[0], ROC1[1], S_ROC1); info("pedale massimo", k.ymax);
}
static void landing(double wind_kt, bool go, const char* n) {
    printf("\n== %s: 10000 lb, flap 20, finale a 3 gradi e 85 kt, vento traverso da destra %.0f kt\n", n, wind_kt);
    Conf c; c.kt = 88; c.flap = 20; c.gear = 1; const Plane p = loaded(10000); Eq g; Sim s = airborne(c, p, 40, &g, -3 * D2R); s.ground = true; s.wind = Vec(0, -wind_kt * KT, 0); s.v.y += 0; Pilot k; k.p = k.i_p = g.p; s.m.c.yaw_damper = true;
    const double crab = std::asin(wind_kt / 88.0); { double R[3][3]; s.psi = crab; s.body(R); s.v = s.v + Sim::tmul(R, s.wind); }
    double sink = 0, vtd = 0, drift = 0, ttd = 0, bmax = 0, dev = 0, xtd = 0, pmaxf = 0, bounce = 0, rmax = 0, vfin = 0, xstop = 0, east0 = 0; bool td = false; double th = g.theta, vz_last = 0, tgo = 0, yi = 0; Watch eye;
    for (int i = 0; i < 70 / DT; i++) {
        const double v = s.keas(), h = s.alt - 1.95, gs = s.gs(); const bool wow = s.g.on[1] || s.g.on[2];
        double tp, tr, ty;
        if (!td) {
            const double vz = h > 7 ? -88 * KT * std::sin(3 * D2R) : -.9 - 1.4 * std::max(h, 0.0) / 7; const bool slip = h < 25;                 // sotto 80 ft: ala bassa e piede, prua sulla pista
            th = clampd(th + (vz - s.vs()) * .03 * DT, -8 * D2R, 13 * D2R); tp = k.pitch_to(s, th + (vz - s.vs()) * .035, DT);
            const double thr = h > 6 ? clampd(g.thr + (86 - v) * .04, 0, 1) : clampd(g.thr * h / 6, 0, 1); s.m.c.throttle[0] = s.m.c.throttle[1] = approach(s.m.c.throttle[0], thr, .5, DT);
            double R[3][3]; s.body(R); const double ve = Sim::mul(R, s.v).y, psi_t = slip ? 0 : crab; yi = clampd(yi + 1.2 * wrap(psi_t - s.psi) * DT, -1, 1);
            ty = 3.0 * wrap(psi_t - s.psi) - 1.2 * s.w.z + yi; tr = Pilot::roll_to(s, clampd(-.03 * (s.east - 0) - .09 * ve + (slip ? .5 * 1.1 * crab * std::min((25 - h) / 10, 1.0) : 0), -15 * D2R, 15 * D2R));
            if (h < 20) { bmax = std::max(bmax, std::fabs(s.phi)); pmaxf = std::max(pmaxf, std::fabs(k.y)); rmax = std::max(rmax, std::fabs(k.r)); }
            if (wow) { td = true; ttd = s.t; sink = -vz_last; vtd = v; drift = std::fabs(wrap(s.psi)); xtd = s.north; east0 = s.east; yi = 0; }
        } else {
            const double dt2 = s.t - ttd; s.m.c.ground = wow; if (dt2 > .5 && !go) bounce = std::max(bounce, std::min(s.g.x[1], s.g.x[2]) <= 0 && !wow ? h : 0);
            tp = go ? 0 : .1; tr = clampd(Pilot::roll_to(s, 0) + (go ? 0 : .3 * wind_kt / 20), -1, 1); yi = clampd(yi - (.3 * wrap(s.psi) + .01 * (s.east - east0)) * DT, -.6, .6); ty = -5.0 * wrap(s.psi) - 2.5 * s.w.z - .04 * (s.east - east0) + yi;      // col ruotino meno pronto (steer_deg) il pilota usa piu' piede
            if (go) { s.m.c.throttle[0] = s.m.c.throttle[1] = clampd((dt2 - 2) / 1.5, 0, 1); if (v > 72 && dt2 > 3) { if (wow) tp = clampd(.25 + 4 * (8 * D2R - s.theta) - 1.5 * s.w.y, -1, 1); else { if (!tgo) { tgo = s.t; k.i_p = k.p; } tp = k.pitch_to(s, (v < 90 ? 7 : 10) * D2R, DT); } } if (tgo && s.t - tgo > 15) break; }
            else { s.m.c.throttle[0] = s.m.c.throttle[1] = 0; s.brake[0] = s.brake[1] = dt2 > 1.5 ? .6 : 0; if (gs < 3) { if (!vfin) { vfin = 1; xstop = s.north; } break; } }
            dev = std::max(dev, std::fabs(s.east - east0));
        }
        s.steer = steer_deg(k.y, gs, false, false, wow, true, s.m.gear); k.put(s, tp, tr, ty, DT); { double R[3][3]; s.body(R); vz_last = Sim::mul(R, s.v).z * -1; } s.step(DT); eye.look(s); trace(s, td ? 1 : 3, td ? "a terra" : "finale");
    }
    eye.check(); chk("toccato", td, 1, 1, ""); chk("discesa al contatto, ft/min", sink / .00508, 30, 600, "[ND 3-22: contatto normale 600]"); info("velocita' al contatto, kt", vtd); info("carico massimo sulla gamba principale, kN", std::max(s.g.Nmax[1], s.g.Nmax[2]) / 1000);
    chk("compressione massima, frazione della corsa", std::max(s.g.xmax[1] / s.g.leg[1].stroke, s.g.xmax[2] / s.g.leg[2].stroke), 0, 1, "[NR70H-570: 0.442 m]");
    if (wind_kt > 0) { info("inclinazione sopravento prima del contatto, gradi", bmax / D2R); chk("pedale massimo in finale", pmaxf, 0, .98, "[ND 3-22: timone piu' che adeguato fino a 20 kt]"); chk("alettoni massimi in finale", rmax, 0, .98, "[autorita' sufficiente]"); chk("angolo fra prua e pista al contatto, gradi", drift / D2R, 0, 5, "[pilota]"); }
    if (!go) { chk("scarto laterale in corsa, m", dev, 0, 8, "[pista di 30 m]"); chk("rimbalzo dopo 0.5 s, m", bounce, 0, .3, ""); info("corsa a terra con freni al 60% senza inversione, ft", (xstop - xtd) / .3048); }
    else { chk("ridecollato", tgo > 0, 1, 1, ""); chk("quota 15 s dopo lo stacco, ft", (s.alt - 1.9) / .3048, 150, 1500, "[sale]"); chk("inclinazione massima nel tocca e vai, gradi", s.phi / D2R, -10, 10, ""); }
}
static void taxi() {
    printf("\n== RULLAGGIO, 10000 lb: sterzo tutto a destra a circa 5 kt [ND fig. 3-2: raggio del ruotino 22.7 ft, punta dell'ala 33.2, ruota esterna 20.6, interna 5.6]\n");
    Sim s; s.g = gear0; s.pl = loaded(10000); s.ground = true; Conf c; c.gear = 1; s.m = make(c); s.m.c.ground = true; s.alt = 1.90; double lean = 0; std::vector<double> x, y, psi;
    for (int i = 0; i < 60 / DT; i++) { const double gs = s.gs(); s.m.c.throttle[0] = s.m.c.throttle[1] = clampd((s.t > 3 ? .12 : 0) + (5 - gs) * .05, 0, .5); s.brake[0] = s.brake[1] = s.t < 3 ? 1 : gs > 6 ? .15 : 0; s.steer = s.t > 8 ? std::min(55.0, (s.t - 8) * 30) : 0; s.step(DT); if (s.t > 25) { x.push_back(s.north); y.push_back(s.east); lean = std::max(lean, std::fabs(s.phi)); } trace(s, 2, "rullaggio"); }
    double R = std::hypot(0, 0); { double mx = 0, my = 0; for (size_t i = 0; i < x.size(); i++) { mx += x[i]; my += y[i]; } double a1 = 1e9, a2 = -1e9, b1 = 1e9, b2 = -1e9; for (size_t i = 0; i < x.size(); i++) { a1 = std::min(a1, x[i]); a2 = std::max(a2, x[i]); b1 = std::min(b1, y[i]); b2 = std::max(b2, y[i]); } R = ((a2 - a1) + (b2 - b1)) / 4; }
    // raggio dell'origine -> centro -> raggio delle ruote: il centro sta sull'asse delle ruote principali
    const double xm = gear0.leg[1].x, rc = std::sqrt(std::max(R * R - xm * xm, 0.0)), rn = std::hypot(rc, gear0.leg[0].x - xm);
    chk("raggio del ruotino, ft", rn / .3048, 13, 24, "[ND fig. 3-2: 22.7 e' il minimo pubblicato; geometria a 55 gradi 14.2]"); info("raggio della punta dell'ala, ft", (rc + geo::B / 2) / .3048); info("inclinazione in curva, gradi", lean / D2R); chk("velocita' in curva, kt", s.gs(), 1, 9, "[il pilota tiene la velocita' con le manette]");
}
static void roll360() {
    printf("\n== TONNEAU a 190 kt, 10000 lb, barra tutta a destra\n"); Conf c; c.kt = 190; Eq g; Sim s = airborne(c, loaded(10000), 1500, &g); double a = 0, b = 0, t1 = 0; s.m.c.yaw_damper = true; Pilot k; k.p = g.p;
    for (int i = 0; i < 8 / DT; i++) { k.put(s, g.p, 1, 0, DT); s.step(DT); a += s.w.x * DT; b = std::max(b, std::fabs(s.m.out.beta)); if (a > 2 * PI) { t1 = s.t; break; } }
    chk("360 gradi in, s", t1, 2, 4, "[NA 4-3: 4 s o meno]"); info("derapata massima, gradi", b / D2R);
}
static void turn() {
    printf("\n== VIRATA a 60 gradi, 200 kt, 10000 lb: barra per il fattore di carico\n"); Conf c; c.kt = 200; Eq g; Sim s = airborne(c, loaded(10000), 1500, &g); s.m.c.yaw_damper = true; Pilot k; k.p = k.i_p = g.p; double p1 = 0, n1 = 0; int m = 0; double b = 0;
    for (int i = 0; i < 25 / DT; i++) { s.m.c.throttle[0] = s.m.c.throttle[1] = clampd(g.thr + (200 - s.keas()) * .1 + .2, 0, 1); const double q = -s.acc.z, dem = s.t > 2 ? 2.0 + s.vs() * -.03 : 1; k.i_p = clampd(k.i_p + (dem - q) * .15 * DT, -1, 1); k.put(s, k.i_p + (dem - q) * .05 - .15 * s.w.y * (s.t > 2 ? 0 : 1), Pilot::roll_to(s, 60 * D2R), 0, DT); s.step(DT); if (s.t > 15) { p1 += k.p; n1 += q; m++; b = std::max(b, std::fabs(s.m.out.beta)); } trace(s, 2, "virata"); }
    p1 /= m; n1 /= m; chk("fattore di carico", n1, 1.7, 2.4, ""); chk("barra per g, frazione della corsa", (p1 - g.p) / (n1 - 1), .03, .3, "[STIMA: tirare per stringere, non troppo leggera]"); info("derapata massima senza piede, gradi", b / D2R);
}
// stallo NATOPS D 3-27: 1 kt/s, rilascio a stall>.35 dopo 0.7 s; piedi fermi con errore ped
static double stall_bank(double thr,double flap,double ped,bool hold,double lb,double&t45){Conf c;c.kt=flap>0?95:110;c.flap=flap;c.gear=flap>0;c.rho=rho_at(2438);Eq g;Sim s=airborne(c,loaded(lb),2438,&g);s.m.c.yaw_damper=true;Pilot k;k.p=k.i_p=g.p;s.m.c.throttle[0]=s.m.c.throttle[1]=thr;double th=g.theta,tb=0,bank=0;t45=0;
 for(int i=0;i<90/DT;i++){double v=s.keas();if(!tb){double target=c.kt-s.t;th=clampd(th+(v-target)*.012*DT,-.35,.7);k.put(s,clampd(k.pitch_to(s,th+(v-target)*.01,DT),-1,1),clampd(Pilot::roll_to(s,0),-.4,.4),ped,DT);if(s.m.out.stall>.35||(k.p>.98&&s.w.y<-.035)||s.t>70)tb=s.t;}
  else{double q=s.t-tb;if(hold)k.put(s,1,0,ped,DT);else if(q<.7)k.put(s,k.p,0,ped,DT);else k.put(s,g.p-.1,Pilot::roll_to(s,0),ped,DT);bank=std::max(bank,fabs(s.phi)/D2R);if(!t45&&bank>45)t45=q;if(q>(hold?4:8))break;}s.step(DT);}
 return bank;}
static void stall_pedal() {                            // prova in DCS del 27/12: con pedali non perfettamente fermi l'ala cadeva oltre 70 gradi in 2 s
    printf("\n== STALLO coi pedali fuori centro, 11000 lb, minimo\n"); double t, b = 0, h = 0;
    const unsigned long long was = Sim::SEED;           // il seme cambia a ogni missione: vale il peggiore di 16
    for (int i = 0; i < 16; i++) { Sim::SEED = was + i; for (double fl : {0., 20.}) { b = std::max(b, stall_bank(0, fl, .1, false, 11000, t)); h = std::max(h, stall_bank(0, fl, .03, true, 11000, t)); } }
    Sim::SEED = was;
    chk("pedale 10%, barra rilasciata: inclinazione, gradi", b, 0, 30, "[ND 3-27: lieve si', 45 no]"); chk("pedale 3%, barra tutta indietro per 4 s: inclinazione", h, 0, 45, "[ND 4-3: stallo dolce; soglia STIMA]");
    chk("pedale 17%, barra tutta indietro per 4 s: inclinazione", stall_bank(0, 0, .17, true, 11000, t), 45, 180, "[ND 4-5: insistendo entra in vite]");
}
// Stallo coi piedi e gli alettoni fermi, semiali diverse e scia (ov10_stall.h), 12 semi: a = quanto rolla da solo (+ a destra), r = imbardata massima gradi/s, rec = secondi per tornare livellato
struct Fall { double a = 0, r = 0, rec = 99; };
static Fall wing_drop(double thr, double flap, double hold, unsigned long long seed) {
    Sim::SEED = seed; Conf c; c.kt = flap > 0 ? 95 : 110; c.flap = flap; c.gear = flap > 0; c.rho = rho_at(2438); Eq g; Sim s = airborne(c, loaded(11000), 2438, &g); s.m.c.yaw_damper = true; Pilot k; k.p = k.i_p = g.p;
    s.m.c.throttle[0] = s.m.c.throttle[1] = thr; double th = g.theta, tb = 0, ok = 0; Fall o;
    for (int i = 0; i < 120 / DT; i++) {
        const double v = s.keas();
        if (!tb) { const double e = v - (c.kt - s.t); th = clampd(th + e * .012 * DT, -.35, .7); k.put(s, k.pitch_to(s, th + e * .01, DT), clampd(Pilot::roll_to(s, 0), -.4, .4), 0, DT); if (s.m.out.stall > .35 || (k.p > .98 && s.w.y < -.035) || s.t > 70) tb = s.t; }
        else {
            const double q = s.t - tb; if (std::fabs(s.phi) > std::fabs(o.a)) o.a = s.phi; o.r = std::max(o.r, std::fabs(s.w.z) / D2R);
            if (q < hold) k.put(s, hold > 1 ? 1 : k.p, 0, 0, DT);
            else {      // rimessa: barra avanti finche' l'ala non riattacca, mai in alfa negativo, poi si esce dalla picchiata. Con la barra avanti fissa per 10 s a 200 kt, flap 40 e alettone a fondo si finiva in un distacco rovescio: colpa del pilota
                const double al = s.m.out.alpha; k.put(s, clampd(g.p + (al > 12 * D2R ? -.3 : 0) - std::min(al, 0.0) * 1.5 + (v > 110 && al < 10 * D2R ? .25 : 0), -1, 1), clampd(Pilot::roll_to(s, 0), -.6, .6), 0, DT); ok = std::fabs(s.phi) < 15 * D2R && s.m.out.stall < .1 ? ok + DT : 0; if (ok > 1) { o.rec = q - hold - 1; break; } if (q - hold > 20) break; }
        }
        s.step(DT);
    }
    o.a /= D2R; return o;
}
static void asym() {
    printf("\n== STALLO CON LE SEMIALI NON UGUALI, 11000 lb, piedi e alettoni fermi, 12 semi: caduta d'ala (mediana e massimo), imbardata\n"); int left = 0, right = 0; double worst = 0, spin = 0, back = 0, med0 = 0; const unsigned long long was = Sim::SEED;
    for (double flap : {0.0, 20.0, 40.0}) for (double thr : {0.0, 0.5}) {
        std::vector<double> b; double y = 0, h = 0;
        for (int i = 1; i <= 12; i++) { const Fall f = wing_drop(thr, flap, .7, 7919 * i); b.push_back(std::fabs(f.a)); (f.a > 0 ? right : left)++; if (i <= 4) { const Fall t = wing_drop(thr, flap, 10, 7919 * i); y = std::max(y, t.r); back = std::max(back, t.rec < 0 ? 99 : t.rec); h = std::max(h, std::fabs(t.a)); } }
        std::sort(b.begin(), b.end()); worst = std::max(worst, b.back()); spin = std::max(spin, y); if (!med0) med0 = b[6];
        printf("   flap %2.0f manetta %.1f: rilasciata dopo 0.7 s %4.1f, massimo %4.1f; tenuta tutta indietro per 10 s %4.0f, imbardata %3.0f gradi/s\n", flap, thr, b[6], b.back(), h, y);
    }
    Sim::SEED = was;
    chk("pulito al minimo: caduta mediana, gradi", med0, .3, 20, "[ND 3-27: lieve]"); chk("la peggiore a barra rilasciata, gradi", worst, 3, 40, "[ND 3-27: 45 no]"); chk("cade da tutte e due le parti: quante volte la meno frequente", std::min(left, right), 10, 36, "[ND 3-27: in either direction]");
    chk("barra tenuta 10 s senza piede e rimessa: imbardata massima, gradi/s", spin, 0, 70, "[ND 4-5: niente vite a potenza simmetrica; in vite sono 100]"); chk("poi barra rilasciata: secondi per tornare livellato (99: mai)", back, 0, 8, "[ND 4-3: si riprende in ogni momento]");
}
// Entrate in stallo di ND 4-5, 12000 lb: si tiene l'assetto (o la virata) finche' l'ala stacca, poi barra lasciata, oppure tenuta tutta indietro. Potenza: thr
struct Entry { double kt = 0, drop = 0, back = 99, bank = 0, amax = 0, lost = 0; bool ok = false; };
static Entry entry(double kt, double flap, double gear, double thr, double nose, double bank, bool pull, double hold) {
    Conf c; c.kt = kt; c.flap = flap; c.gear = gear; c.rho = rho_at(2438); Eq g; Sim s = airborne(c, loaded(12000), 2438, &g); s.m.c.yaw_damper = true; Pilot k; k.p = k.i_p = g.p; Entry o; double tb = 0, th = g.theta, top = 0, h0 = 0, calm = 0, st = g.p;
    for (int i = 0; i < 120 / DT; i++) {
        const double ph = bank * D2R * std::min(s.t / 3, 1.0); s.env.rho = rho_at(s.alt);
        if (!tb) {
            s.m.c.throttle[0] = s.m.c.throttle[1] = pull ? g.thr : g.thr + (thr - g.thr) * std::min(s.t / 2, 1.0);
            if (pull) { if (s.t > 4) st = std::min(st + .4 * DT, 1.0); k.put(s, s.t > 4 ? st : k.pitch_to(s, g.theta, DT), Pilot::roll_to(s, ph), 0, DT); }
            else { th = std::min(th + 4 * D2R * DT, nose * D2R); k.put(s, k.pitch_to(s, th, DT), Pilot::roll_to(s, ph), -1.5 * s.w.z, DT); }
            if (s.m.out.stall > .3 || (k.p > .98 && s.w.y < 0 && s.t > 8)) { tb = s.t; o.ok = true; o.kt = s.keas(); top = s.theta; h0 = s.alt; }
        } else {
            const double q = s.t - tb; o.amax = std::max(o.amax, s.m.out.alpha / D2R); if (q < 3 + (hold > 3 ? hold : 0)) o.drop = std::max(o.drop, (top - s.theta) / D2R);
            o.bank = std::max(o.bank, std::fabs(s.phi) / D2R - bank); o.lost = std::max(o.lost, (h0 - s.alt) / .3048);
            if (q < hold) k.put(s, 1, 0, 0, DT);
            else { const double al = s.m.out.alpha / D2R; k.put(s, g.p + (al > 12 ? -.3 : s.keas() > kt ? .15 : -.05), Pilot::roll_to(s, 0), 0, DT); s.m.c.throttle[0] = s.m.c.throttle[1] = 1; calm = s.m.out.stall < .05 ? calm + DT : 0; if (calm > 1) { o.back = q - hold - 1; break; } if (q > hold + 20) break; }
        }
        s.step(DT); trace(s, 1, "entrata");
    }
    return o;
}
static void entries() {
    printf("\n== ENTRATE IN STALLO di ND 4-5, 12000 lb, 8000 ft: \"At stall, the aircraft pitches down\" [ND 4-3], barra lasciata allo stacco\n");
    struct { const char* n; double kt, flap, gear, thr, nose, bank; bool pull; } e[] = {
        {"potenza militare, muso a 30 gradi", 130, 0, 0, 1, 30, 0, false}, {"minimo, muso a 30 gradi", 130, 0, 0, 0, 30, 0, false}, {"virata in finale: flap 40, 30 gradi, muso a 10", 105, 40, 1, 0, 10, 30, false},
        {"accelerato: 110 KIAS, flap 20, 60 gradi", 110, 20, 0, 0, 0, 60, true}, {"accelerato: 160 KIAS, flap su, 60 gradi", 160, 0, 0, 0, 0, 60, true}};
    double drop = 99, turn = 99, back = 0; int no = 0;
    for (auto& q : e) { const Entry o = entry(q.kt, q.flap, q.gear, q.thr, q.nose, q.bank, q.pull, 0); if (!o.ok) no++; (q.pull ? turn : drop) = std::min(q.pull ? turn : drop, o.drop); back = std::max(back, o.back);
        printf("   %-50s stacca a %3.0f kt, muso giu' di %4.1f gradi in 3 s, alfa %4.1f, riattacca dopo %.1f s\n", q.n, o.kt, o.drop, o.amax, o.back); }
    chk("entrate che non arrivano allo stallo", no, 0, 0, "[ND 4-5]"); chk("muso giu' allo stacco, il caso piu' debole, gradi", drop, 8, 70, "[ND 4-3: fino a 70; CR-2135 fig. 23e: 20]"); chk("accelerati, inclinati di 60 gradi: muso giu', gradi", turn, 4, 70, "[ND 4-3: usually pitches down; soglia STIMA, 8 per il coseno]"); chk("riattacca: secondi, il peggiore", back, 0, 3, "[ND 4-3: si riprende in ogni momento]");
    const Entry h = entry(130, 0, 0, 0, 15, 0, false, 30);
    printf("   barra tenuta tutta indietro per 30 s, minimo, pulito: muso giu' di %.1f gradi, alfa %.1f, quota persa %.0f ft\n", h.drop, h.amax, h.lost);
    chk("barra tenuta 30 s: ala caduta, gradi", h.bank, 0, 60, "[ND 4-5: a potenza simmetrica niente vite; soglia STIMA]"); chk("barra tenuta 30 s: alfa massima, gradi", h.amax, 12, 35, "[ND 4-3: fino a 30]"); chk("poi lasciata: riattacca dopo, s", h.back, 0, 3, "[ND 4-3]");
}
// Forza da tenere a flap mossi senza ritoccare il trim: "trim changes with gear and flap retraction are light" [ND, NA 4-2]; in numeri il limite di quegli anni e' 10 lb di picco [MIL-F-8785C 3.6.3.1]
static void flap_trim() {
    printf("\n== CAMBIO DI TRIM COI FLAP: libbre sulla barra per restare sulla stessa rampa alla stessa velocita', senza toccare il trim\n"); double up = 0, dn = 0;
    for (double lb : {10000.0, 14000.0}) for (double kt : {110.0, 120.0, 140.0}) for (int mil = 1; mil >= 0; mil--) {
        double e[3]; const int n = kt < 130 ? 3 : 2; printf("   %5.0f lb %3.0f kt %s:", lb, kt, mil ? "militare " : "livellato");
        for (int i = 0; i < n; i++) { Conf c; c.kt = kt; c.flap = 20 * i; Eq a = trim(c, loaded(lb), true); if (mil) { c.thr[0] = c.thr[1] = 1; a = trim(c, loaded(lb), false, 0, false, 0, &a); } e[i] = elev_deg(a); printf("  flap %2.0f alfa %4.1f equilibratore %+5.1f", 20.0 * i, a.alpha / D2R, e[i]); }
        const double f1 = (e[1] - e[0]) / feel::deg_per_lb(kt), f2 = n > 2 ? (e[2] - e[1]) / feel::deg_per_lb(kt) : 0; printf("   20-0: %+.1f lb", f1); if (n > 2) printf("  40-20: %+.1f lb", f2); printf("\n");
        if (mil) up = std::max(up, std::fabs(f1)); else if (lb < 11000) dn = std::max(dn, std::max(std::fabs(f1), std::fabs(f2)));
    }
    chk("ritrazione 20-0 a militare, il caso peggiore, lb", up, 0, 10, "[MIL-F-8785C 3.6.3.1, tab. XV]"); chk("estensione 0-20 e 20-40 livellato a 10000 lb, lb", dn, 0, 10, "[MIL-F-8785C 3.6.3.1, tab. XV]");
    {   // come nel volo del 28/12: militare, 20-0 in 4 s, il pilota tiene la rampa
        Conf k; k.kt = 140; k.flap = 20; const Plane q = loaded(14100); Eq g = trim(k, q, true); k.thr[0] = k.thr[1] = 1; g = trim(k, q, false, 0, false, 0, &g); double dh[2], pull = 0;
        for (int hand = 0; hand < 2; hand++) {
            Sim s; s.pl = q; s.from(g, 500); s.m.c.pitch = 0; s.m.c.trim_pitch = -g.m.d_elev / (g.m.d_elev < 0 ? geo::ELEV_UP : geo::ELEV_DN); s.m.c.flap_target = 0; s.m.c.yaw_damper = true; double I = 0, low = 0; const double v0 = s.vs();
            for (int i = 0; i < 8 / DT; i++) { s.step(DT); const double e = (v0 - s.vs()) / (140 * KT); I = clampd(I + 1.5 * e * DT, -1, 1); if (hand) s.m.c.pitch = clampd(I + 3 * e - s.w.y, -1, 1); pull = std::max(pull, s.m.c.pitch * feel::HAND); if (s.t < 4) low = std::min(low, s.alt - 500 - v0 * s.t); }
            dh[hand] = low;
        }
        printf("   140 kt, 14100 lb, militare, flap da 20 a 0 in 4 s: sotto la rampa di %.0f m a mani ferme, %.0f m tirando fino a %.0f lb\n", -dh[0], -dh[1], pull); chk("quota persa correggendo, m", -dh[1], 0, 10, "[STIMA: la portanza dei flap va ritrovata con 4 gradi di alfa]");
    }
}
// Angolo d'attacco contro la carta del costruttore, solo informativo: e' "ESTIMATED DATA". Le misure in volo sul YOV-10A dicono il contrario: a 1 g e motori al minimo
// 16 gradi letti a 100 kt e 25.5 a 83 [CR-2135 fig. 23f], da ridurre di 5-8 [pag. 6, fig. 5]: 8-11 e 17.5-20.5; il nucleo da' 10.8 e 17.7. Percio' ALPHA0 resta com'e'
static void alpha_chart() {
    printf("\n== ANGOLO D'ATTACCO della fusoliera, potenza militare e portanza di 1 g [ND fig. 11-53, NA fig. 11-46], modello / carta\n");
    const double kt[] = {100, 120, 140, 160, 180, 200, 240}, lb[] = {10000, 12000, 14000}, ref[3][7] = {{7.7, 4.2}, {10.4, 6.1}, {12.8, 8.0, 5.0, 3.0, 1.7, .5, -1.1}}; double m = 0; int n = 0;
    for (int w = 0; w < 3; w++) { printf("   %5.0f lb:", lb[w]); for (int i = 0; i < (w < 2 ? 2 : 7); i++) { Conf c; c.kt = kt[i]; const Eq a = trim(c, loaded(lb[w]), true); c.thr[0] = c.thr[1] = 1; const Eq b = trim(c, loaded(lb[w]), false, 0, false, 0, &a); const double f = b.alpha / D2R - 3; m += f - ref[w][i]; n++; printf("  %3.0f kt %.1f / %.1f", kt[i], f, ref[w][i]); } printf("\n"); }
    info("scarto medio, gradi", m / n, "[informativo: carta stimata nel 1967]");
}
// contatto duro, da tre metri, con l'affondata voluta AL CONTATTO: 3.2 m/s (600 ft/min sono 3.05, limite d'impiego) e 5.9 (sotto i 6.1 di progetto). La spinta in giu' iniziale si corregge finche' il contatto viene quello,
// se no dipende da quanta portanza c'e' negli ultimi metri (effetto suolo). Le gambe sono quelle di Suspension.lua
static void hard_landing() {
    printf("\n== CONTATTO DURO: 10000 lb, flap 20, 88 kt, manetta al minimo dopo il contatto\n");
    for (double want : {3.2, 5.9}) for (double roll : {0., 4.}) { double v = want; for (int go = 0; go < 6; go++) {
        Conf c; c.kt = 88; c.flap = 20; c.gear = 1; Eq g; Sim s = airborne(c, loaded(10000), 3.2, &g); s.ground = true; s.phi = roll * D2R; double R[3][3]; s.body(R); s.v = s.v + Sim::tmul(R, Vec(0, 0, v)); Watch eye; eye.c.settle = 0; Pilot k; k.p = k.i_p = g.p; double sink = 0; bool td = false;
        for (int i = 0; i < 6 / DT; i++) { if (!td && (s.g.on[1] || s.g.on[2])) td = true; if (!td) sink = -s.vs(); else { s.m.c.ground = true; s.m.c.throttle[0] = s.m.c.throttle[1] = 0; } k.put(s, td ? 0 : k.pitch_to(s, g.theta, DT), Pilot::roll_to(s, td ? 0 : roll * D2R), -2 * wrap(s.psi) - s.w.z, DT); s.step(DT); eye.look(s); }
        if (go < 5) { v += want - sink; continue; }
        printf("   -- affondata al contatto %.2f m/s, rollio %.0f gradi, corsa usata %.0f%%\n", sink, roll, 100 * std::max(s.g.xmax[1], s.g.xmax[2]) / s.g.leg[1].stroke); eye.check();
    } }
}
static void steering() {                             // atterraggio del 28/12: prua +-5 gradi fra 60 e 25 kt con pochi centesimi di pedale
    printf("\n== STERZO IN CORSA, 10200 lb: imbardata dopo 1 s con un decimo di pedale, col ruotino e col ruotino dritto\n");
    double worst = 0;
    for (double kt : {60.0, 45.0, 30.0, 20.0, 8.0}) { double r[2]; for (int w = 0; w < 2; w++) {
        Sim s; s.g = gear0; s.pl = loaded(10200); s.ground = true; Conf c; c.gear = 1; s.m = make(c); s.m.c.ground = true; s.alt = 1.9; s.v = Vec(kt * KT, 0, 0);
        for (int i = 0; i < 2 / DT; i++) { s.m.c.yaw = s.t > 1 ? .1 : 0; s.steer = w ? 0 : steer_deg(s.m.c.yaw, s.gs(), false, false, true, true, 1); s.m.c.throttle[0] = s.m.c.throttle[1] = clampd(.1 + (kt - s.gs()) * .05, 0, 1); s.step(DT); }
        r[w] = s.w.z / D2R; } printf("   %2.0f kt: %.1f gradi/s, dai soli timoni %.1f\n", kt, r[0], r[1]); if (kt > 25) worst = std::max(worst, r[0]); }
    chk("oltre 25 kt, gradi/s per un decimo di pedale", worst, .3, 2.5, "[STIMA; NA, ND 4-2: ruotino sotto 20 kt, poi i timoni]");
}
int main(int argc, char** argv) {
    if (argc < 2) { printf("uso: flight.exe cartella_mod [-v]\n"); return 2; }
    verbose = argc > 2 && !strcmp(argv[2], "-v"); gear0 = load_gear(argv[1]); Sim::ROUGH = true; if (const char* e = getenv("OV10_SEED")) Sim::SEED = strtoull(e, nullptr, 10); const char* only = verbose && argc > 3 ? argv[3] : "";
    auto on = [&](const char* n) { return !*only || !strcmp(only, n); };
    printf("VOLO SIMULATO, OV-10%s\n",
#ifdef OV10_VARIANT_A
           "A");
#else
           "D");
#endif
    if (on("libero")) hands_off(); if (on("barra")) { speed_stability(); cg_limits(); } if (on("decollo")) { takeoff(false); takeoff(true); } if (on("salita")) climb();
    if (on("stallo")) { stall(0, 0, "pulito, minimo"); stall(20, .5, "flap 20 e carrello, mezza potenza"); stall(20, .5, "flap 20 e carrello, manetta destra piu' bassa del 5%", .05); stall(20, .5, "flap 20 e carrello, manetta destra piu' bassa del 10%", .1); stall(40, 0, "flap 40 e carrello, minimo"); }
    if (on("entrate")) entries(); if (on("flap")) flap_trim(); if (on("alfa")) alpha_chart(); if (on("sterzo")) steering(); if (on("duro")) hard_landing();
    if (on("pedale")) stall_pedal();
    if (on("asimmetria")) asym();
    if (on("sforzo")) stick_force(); if (on("spinta")) { push(-1); push(1); }
    if (on("vite")) { spin(1, 0, "minimo"); spin(-1, 0, "minimo"); spin(1, .5, "con potenza"); spin(1, 0, "minimo, baricentro al limite posteriore", 28.5); spin(1, 0, "minimo, alettone nel verso", 26.5, 1); }
    if (on("motore")) { single_engine(0); single_engine(1); } if (on("vento")) { landing(0, false, "ATTERRAGGIO"); landing(20, false, "ATTERRAGGIO COL VENTO AL LIMITE"); }
    if (on("tocca")) landing(0, true, "TOCCA E VAI"); if (on("rullaggio")) taxi(); if (on("rollio")) roll360(); if (on("virata")) turn();
    printf("\n== CRITERI: %d, fuori %d\n", total, bad); return bad ? 1 : 0;
}
