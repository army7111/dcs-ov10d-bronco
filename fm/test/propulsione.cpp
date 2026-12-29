// Prova a tappeto di motori ed eliche: mappe di spinta, giri, coppia e consumo, risposta alla manetta, avaria, NTS, bandiera, riavviamento, monomotore,
// simmetria e passo di tempo. Non serve DCS. Uso: propulsione.exe [mappe manetta avaria riaccende mono limiti passo inverso strappi]; senza argomenti tutte.
#include "sim.h"
#include "../src/ov10_heat.h"
#include "../src/ov10_damage.h"
#include "../src/ov10_negg.h"
using namespace sim;
static int bad = 0, warn = 0;
static void ok(bool c, const char* t, double a = 0, double b = 0) { printf("%s  %-96s %10.2f %10.2f\n", c ? "ok  " : "ERR ", t, a, b); if (!c) bad++; }
static void note(bool c, const char* t, double a = 0, double b = 0) { printf("%s  %-96s %10.2f %10.2f\n", c ? "ok  " : "BUCO", t, a, b); if (!c) warn++; }      // mancanza misurata, non fa fallire il banco
static const Vec CG(0.032, 0, -0.045);
static Env atm(double ft, double dC = 0) { Env e; const double th = 1 - ft / 145442.0; e.p = 101325 * std::pow(th, 5.2559); e.t = 288.15 * th + dC; e.rho = e.p / 287.053 / e.t; return e; }
static Env oat(double ft, double c) { Env e = atm(ft); e.t = c + 273.15; e.rho = e.p / 287.053 / e.t; return e; }
static Model prop_on(double thr, bool tol, bool ground = false) { Model m; m.c.ground = ground; m.gear = ground; m.c.gear_down = ground; m.c.yaw_damper = false; for (int k = 0; k < 2; k++) { m.c.to_land[k] = tol; m.c.throttle[k] = thr; m.set_running(k, true); } return m; }
static void run(Model& m, const Env& e, double V, double s, double dt = .02, double al = 0) { const long n = std::lround(s / dt); for (long i = 0; i < n; i++) m.step(Vec(V * std::cos(al), 0, V * std::sin(al)), Vec(), CG, e, dt); }
static Engine steady(double thr, bool tol, const Env& e, double V, bool ground = false) { Model m = prop_on(thr, tol, ground); for (int i = 0; i < 4; i++) m.step(Vec(V, 0, 0), Vec(), CG, e, 1000); return m.e[0]; }
static double tas(double keas, const Env& e) { return keas * KT / std::sqrt(e.rho / RHO0); }

static void mappe() {
    printf("\n== A. MAPPE A REGIME, una elica (giorno standard)\n");
    for (int tol = 0; tol < 2; tol++) for (double thr : {1.0, 0.5, 0.0}) {
        printf(" %s, leva %.1f: spinta N / giri %% / SHP / lb*ft / lb/h\n   KEAS ", tol ? "T.O./LAND" : "NORMAL FLIGHT", thr); for (double ft : {0., 5000., 10000., 15000., 20000., 25000., 30000.}) printf("%24.0f ft", ft); printf("\n");
        for (double k : {0., 60., 100., 130., 160., 200., 250., 300., 350.}) { printf("   %4.0f ", k); for (double ft : {0., 5000., 10000., 15000., 20000., 25000., 30000.}) { const Env e = atm(ft); const Engine g = steady(thr, tol, e, tas(k, e)); printf(" %6.0f/%3.0f/%4.0f/%4.0f/%3.0f ", g.thrust, g.rpm * 100, g.power / SHP, g.torque_ind, g.fuel_flow / LB * 3600); } printf("\n"); }
    }
    printf("\n== A2. CALDO E FREDDO a potenza militare, 120 KEAS: SHP / N / TIT / lb*ft / lb/h\n    C   "); for (double ft : {0., 5000., 10000., 20000., 30000.}) printf("%26.0f ft", ft); printf("\n");
    for (double c : {-55., -40., -30., -15., 0., 15., 30., 40., 50.}) { printf("  %4.0f  ", c); for (double ft : {0., 5000., 10000., 20000., 30000.}) { const Env e = oat(ft, c); const Engine g = steady(1, true, e, tas(120, e)); printf("  %5.0f/%6.0f/%5.0f/%4.0f/%4.0f ", g.power / SHP, g.thrust, g.egt, g.torque_ind, g.fuel_flow / LB * 3600); } printf("\n"); }

    printf("\n== A3. TAPPETO: leva 0..1 passo .01, 0..400 KTAS passo 5, 0..30000 ft passo 2500, OAT standard -40/0/+35, due leve di condizione\n");
    long n = 0, badf = 0, over1 = 0, dv = 0, dl = 0, dh = 0, dt_ = 0, dff = 0, zero = 0; double etamax = 0, jl = 0, jv = 0, jlx[4] = {}, jvx[4] = {}, wl = 0, wlx[4] = {}; double span[13] = {}, deadmax[13] = {};
    for (int tol = 0; tol < 2; tol++) for (double dC : {-40., 0., 35.}) for (int h = 0; h <= 12; h++) {
        const Env e = atm(h * 2500., dC); static double T[101][81], P[101][81], F[101][81];
        for (int i = 0; i <= 100; i++) for (int j = 0; j <= 80; j++) { const Engine g = steady(i * .01, tol, e, j * 5 * KT); T[i][j] = g.thrust; P[i][j] = g.power; F[i][j] = g.fuel_flow; n++;
            if (!std::isfinite(g.thrust + g.power + g.rpm + g.egt + g.torque_ind + g.fuel_flow)) badf++;
            if (g.power > 1) { const double eta = g.thrust * j * 5 * KT / g.power; etamax = std::max(etamax, eta); if (eta > 1) over1++; } if (g.power <= 0) zero++; }
        for (int i = 0; i <= 100; i++) for (int j = 0; j <= 80; j++) {
            if (j && T[i][j] > T[i][j - 1] + 50 && T[i][j] > 0) { if (!dv++) printf("        primo punto con spinta crescente: leva %.2f %d KTAS %d ft tol %d dC %.0f: %.0f -> %.0f N\n", i * .01, j * 5, h * 2500, tol, dC, T[i][j - 1], T[i][j]); }
            if (j) { const double d = std::fabs(T[i][j] - T[i][j - 1]); if (d > jv) { jv = d; jvx[0] = i; jvx[1] = j * 5; jvx[2] = h * 2500; jvx[3] = tol; } }
            if (i) { const double d = T[i][j] - T[i - 1][j]; if (d < -1) { dl++; if (d < wl) { wl = d; wlx[0] = i; wlx[1] = j * 5; wlx[2] = h * 2500; wlx[3] = tol; } } if (std::fabs(d) > jl) { jl = std::fabs(d); jlx[0] = i; jlx[1] = j * 5; jlx[2] = h * 2500; jlx[3] = tol; } if (F[i][j] < F[i - 1][j] - 1e-9) dff++; }
        }
        if (dC == 0 && !tol) { int i = 0; while (i < 100 && P[i][30] <= .02 * P[100][30]) i++; deadmax[h] = i; }
    }
    ok(badf == 0, "valori non finiti", (double)badf, (double)n); ok(over1 == 0, "spinta x velocita' mai oltre la potenza all'albero: rendimento massimo", etamax);
    ok(dv == 0, "la spinta non cresce mai con la velocita': punti fuori", (double)dv); ok(dl == 0, "la spinta cresce sempre con la leva: punti fuori, peggiore N", (double)dl, wl); if (dl) printf("        peggiore: leva %.2f, %.0f KTAS, %.0f ft, tol %.0f\n", wlx[0] * .01, wlx[1], wlx[2], wlx[3]);
    ok(dff == 0, "il consumo cresce sempre con la leva: punti fuori", (double)dff);
    printf("        salto massimo per 1%% di leva %.0f N (leva %.2f, %.0f KTAS, %.0f ft, tol %.0f);  per 5 nodi %.0f N (leva %.2f, %.0f KTAS, %.0f ft, tol %.0f)\n", jl, jlx[0] * .01, jlx[1], jlx[2], jlx[3], jv, jvx[0] * .01, jvx[1], jvx[2], jvx[3]);
    note(zero == 0, "punti a motore acceso con potenza nulla", (double)zero, (double)n);
    printf("        NORMAL FLIGHT, 150 KTAS: corsa di leva morta (potenza sotto il 2%% del massimo), %% a 0, 2500 .. 30000 ft:"); for (double d : deadmax) printf(" %.0f", d); printf("\n");
    printf("        NORMAL FLIGHT, 130 KEAS: potenza / potenza militare contro leva 0 .1 .2 .3 .4 .5 .6 .8 1\n"); for (double ft : {0., 10000., 15000., 20000., 25000., 30000.}) { const Env e = atm(ft); const double full = steady(1, false, e, tas(130, e)).power; printf("          %5.0f ft:", ft); for (double l : {0., .1, .2, .3, .4, .5, .6, .8, 1.}) printf(" %.3f", steady(l, false, e, tas(130, e)).power / full); printf("\n"); }

    printf("\n== A4. ALL'INDIETRO E DI FIANCO (elica a potenza militare, NORMAL, slm): spinta N, forza dell'elica\n");
    for (double u : {-60., -30., -10., -1., 0., 1., 10., 30.}) { const Engine g = steady(1, false, atm(0), u); const Engine i = steady(0, false, atm(0), u); Model f = prop_on(0, false); f.c.condition[0] = f.c.condition[1] = false; run(f, atm(0), u, 30); printf("   u %5.0f m/s: militare %7.0f  minimo %6.0f  in bandiera %6.0f\n", u, g.thrust, i.thrust, f.e[0].thrust); }

    printf("\n== A5. AFFONDATA: mach all'estremita' della pala (2000 giri x giri%%) e rendimento del modello a potenza militare\n");
    for (double ft : {0., 10000., 20000.}) for (double k : {200., 250., 300., 350.}) { if (ft > 15000 && k > 315) continue; const Env e = atm(ft); const double V = tas(k, e), a = std::sqrt(1.4 * 287.053 * e.t); const Engine g = steady(1, true, e, V); printf("   %5.0f ft %3.0f KEAS (%3.0f KTAS): mach elicoidale %.3f  rendimento %.3f  spinta %5.0f N\n", ft, k, V / KT, std::hypot(V, g.rpm * 209.44 * 1.295) / a, g.thrust * V / g.power, g.thrust); }
}

// ---- manetta
struct Resp { double t95 = -1, tmin = 0, T0 = 0, Tmin = 1e9, T1 = 0, tq0 = 0; double rpm3 = 0; };
static Resp colpo(bool tol, double from, double to, double keas, double dt, double ft = 0) {
    const Env e = atm(ft); const double V = tas(keas, e); Model m = prop_on(from, tol); run(m, e, V, 30, .02); Resp r; r.T0 = m.e[0].thrust; const double fin = steady(to, tol, e, V).torque_ind, ini = m.e[0].torque_ind;
    for (int k = 0; k < 2; k++) m.c.throttle[k] = to;
    for (double t = dt; t < 15; t += dt) { run(m, e, V, dt, dt); const Engine& g = m.e[0]; if (g.thrust < r.Tmin) { r.Tmin = g.thrust; r.tmin = t; } if (r.t95 < 0 && std::fabs(g.torque_ind - fin) < .05 * std::fabs(fin - (to > from ? 0 : ini))) r.t95 = t; if (t <= 3.001) r.rpm3 = g.rpm; }
    r.T1 = m.e[0].thrust; return r;
}
static void manetta() {
    printf("\n== B. RISPOSTA ALLA MANETTA a 120 KEAS, slm: secondi al 95%% della coppia, spinta iniziale / minima / finale N, giri dopo 3 s\n");
    for (int tol = 1; tol >= 0; tol--) for (auto& p : std::vector<std::pair<double, double>>{{0, 1}, {.3, 1}, {.3, .6}, {1, 0}, {.6, .3}}) for (double dt : {.006, .02, .05}) { const Resp r = colpo(tol, p.first, p.second, 120, dt); printf("   %-13s %.1f -> %.1f  dt %.3f: %5.2f s   %6.0f / %6.0f a %.2f s / %6.0f    giri %.1f\n", tol ? "T.O./LAND" : "NORMAL FLIGHT", p.first, p.second, dt, r.t95, r.T0, r.Tmin, r.tmin, r.T1, r.rpm3 * 100); }
    // ND 1-19: in NORMAL FLIGHT "an increase in power lever gives a momentary decrease in thrust until rpm reaches the new value"
    { const Resp r = colpo(false, .1, .6, 120, .02), q = colpo(true, .1, .6, 120, .02);
      note(r.Tmin < .95 * r.T0, "NORMAL FLIGHT: aprendo, la spinta cala un attimo mentre i giri salgono [ND 1-19]: iniziale, minima N", r.T0, r.Tmin); ok(q.Tmin >= .98 * q.T0, "T.O./LAND: nessun calo, giri gia' alti [ND 1-17]", q.T0, q.Tmin); }
    // al contrario chiudendo: i giri che scendono rendono energia [ND 1-19]. Ampiezza STIMA, nessuna fonte
    for (double c : {15., -30.}) for (double tl : {.01, .5}) { const Env e = oat(0, c); Model m = prop_on(1, false); run(m, e, 62, 30); const double T0 = m.e[0].thrust, Q0 = m.e[0].torque_ind; double T = T0, Q = Q0; for (int i = 0; i < 300; i++) { m.c.throttle[0] = m.c.throttle[1] = std::max(1 - i * .01 / tl, 0.0); run(m, e, 62, .01, .01); T = std::max(T, m.e[0].thrust); Q = std::max(Q, m.e[0].torque_ind); }
      printf("   NORMAL FLIGHT, da militare a minimo in %.1f s a %.0f C: spinta %.0f, al massimo %.0f N (%+.0f%%); coppia allo strumento %.0f, al massimo %.0f lb*ft (spia TOR da %.0f)\n", tl, c, T0, T, 100 * (T / T0 - 1), Q0, Q, 3282.0); }
    const double w = 209.44; printf("   energia dei giri: da 79 a 100%% %.0f kJ; con i giri del modello (tau 1 s) la potenza che serve all'inizio e' %.0f SHP\n", .5 * rev::INERTIA * w * w * (1 - .79 * .79) / 1000, rev::INERTIA * w * w * .79 * .21 / SHP);
    printf("   quota: stessa prova 0 -> 1 in T.O./LAND a 0, 10000, 20000 ft: "); for (double ft : {0., 10000., 20000.}) printf("%.2f s  ", colpo(true, 0, 1, 120, .02, ft).t95); printf("\n");
}

// ---- avaria e bandiera
static void avaria() {
    printf("\n== C. AVARIA DEL MOTORE SINISTRO: spinta N dell'elica ferma a 0.25 .5 1 1.5 2 3 5 10 30 60 120 s; giri; passo\n");
    const char* W[] = {"FEATHER & FUEL SHUT-OFF", "FUEL SHUT-OFF (NTS)", "carburante finito (NTS)", "motore distrutto (NTS)"};
    for (double thr : {1., 0.}) for (double k : {100., 130., 200., 300.}) for (int w = 0; w < 4; w++) {
        const Env e = atm(5000); const double V = tas(k, e); Model m = prop_on(thr, true); run(m, e, V, 20); printf("   %3.0f KEAS leva %.0f %-24s", k, thr, W[w]);
        if (w == 0) m.c.condition[0] = false; if (w == 1) { m.c.condition[0] = false; m.c.shut[0] = true; } if (w == 2) m.h.feed[0] = false; if (w == 3) m.h.eng[0] = 0;
        double t = 0; for (double s : {.25, .5, 1., 1.5, 2., 3., 5., 10., 30., 60., 120.}) { run(m, e, V, s - t); t = s; printf(" %5.0f/%2.0f/%.1f", m.e[0].thrust, m.e[0].rpm * 100, m.e[0].feather); } printf("\n");
    }
    { const Env e = atm(0); const double q = .5 * e.rho * std::pow(tas(130, e), 2), A = PI * 1.295 * 1.295; double f[3]; for (int j = 0; j < 3; j++) { Model m = prop_on(0, true); run(m, e, tas(130, e), 5); m.c.condition[0] = false; m.c.shut[0] = j > 0; run(m, e, tas(130, e), j == 2 ? .01 : 5); f[j] = -m.e[0].thrust / (q * A); }
      ok(f[1] > f[0] && f[1] < 2.0 * f[0], "NTS: resistenza 'only slightly higher than in feather' [ND 1-18]: CD bandiera, NTS", f[0], f[1]); }
    // simmetria: avaria a sinistra e a destra specchiate
    { double worst = 0; for (double al : {0., .1, .2}) for (double k : {90., 150., 250.}) for (double thr : {0., .5, 1.}) for (int w = 0; w < 2; w++) { const Env e = atm(3000); Model a = prop_on(thr, true), b = a; a.c.condition[0] = b.c.condition[1] = false; a.c.shut[0] = b.c.shut[1] = w; for (int i = 0; i < 300; i++) { const Result x = a.step(Vec(tas(k, e) * std::cos(al), 3, tas(k, e) * std::sin(al)), Vec(.1, .05, .1), CG, e, .02), y = b.step(Vec(tas(k, e) * std::cos(al), -3, tas(k, e) * std::sin(al)), Vec(-.1, .05, -.1), CG, e, .02);
          worst = std::max({worst, std::fabs(x.F.x - y.F.x), std::fabs(x.F.y + y.F.y), std::fabs(x.F.z - y.F.z), std::fabs(x.M.x + y.M.x), std::fabs(x.M.y - y.M.y), std::fabs(x.M.z + y.M.z)}); } }
      ok(worst < 1e-6, "avaria sinistra e destra: forze e momenti specchiati, scarto massimo", worst); }
    // energia: eliche senza motore
    { double worst = -1e9; for (double f : {0., 1.}) for (double al : {-3., -1.5, -.5, 0., .3, 1., 2., 3.}) for (double be : {-1., 0., 1.}) for (double V : {5., 30., 80., 160.}) { Model m = prop_on(0, true); m.c.condition[0] = m.c.condition[1] = false; m.c.shut[0] = m.c.shut[1] = f < .5; const Vec v(V * std::cos(al) * std::cos(be), V * std::sin(be), V * std::sin(al) * std::cos(be)); for (int i = 0; i < 500; i++) m.step(v, Vec(), CG, atm(0), .02); const Result r = m.out; worst = std::max(worst, (r.F.x * v.x + r.F.y * v.y + r.F.z * v.z) / V); }
      ok(worst <= 0, "motori spenti: la forza aerodinamica non fa mai lavoro positivo, N lungo il moto", worst); }
    printf("\n== C2. AVARIA IN VOLO SENZA INTERVENTO, 10000 lb, potenza militare, flap 0: rollio e imbardata gradi dopo 1 2 3 s; gradi/s massimi\n");
    for (double k : {90., 110., 150., 220.}) for (int side = 0; side < 2; side++) for (double dt : {.006, .02, .05}) {
        Conf c; c.kt = k; c.thr[0] = c.thr[1] = 1; Plane pl; pl.m = 10000 * LB; const Eq q = trim(c, pl, false); Sim s; s.pl = pl; s.from(q, 1000); s.m.h.feed[side] = false; printf("   %3.0f KEAS %s dt %.3f:", k, side ? "destro  " : "sinistro", dt); double pm = 0, rm = 0;
        for (int j = 1; j <= 3; j++) { while (s.t < j - 1e-6) { s.step(dt); pm = std::max(pm, std::fabs(s.w.x)); rm = std::max(rm, std::fabs(s.w.z)); } printf("  %6.1f %6.1f", s.phi / D2R, s.psi / D2R); } printf("   max p %.1f r %.1f\n", pm / D2R, rm / D2R);
    }
}

// ---- riavviamento in volo [ND 5-10, 5-11]
static void riaccende() {
    printf("\n== D. RIAVVIAMENTO IN VOLO da bandiera ferma (procedura ND 5-10): secondi al 10%%, all'acceso, minimo della spinta N\n");
    for (double ft : {0., 10000., 20000., 25000., 30000.}) { printf("  %5.0f ft:", ft); for (double k : {40., 50., 80., 110., 130., 160., 200., 300.}) { const Env e = atm(ft); const double V = tas(k, e); Model m = prop_on(0, false); m.c.condition[0] = false; run(m, e, V, 60); m.c.shut[0] = true; m.c.air_start[0] = 1; double t10 = -1, on = -1, low = 0;
            for (double t = 0; t < 90 && on < 0; t += .02) { run(m, e, V, .02); if (t10 < 0 && m.e[0].rpm >= .1) { t10 = t; m.c.condition[0] = true; m.c.shut[0] = false; } low = std::min(low, m.e[0].thrust); if (m.e[0].running) on = t; } printf("  %.0fkt %4.1f/%4.1f/%5.0f", k, t10, on, low); } printf("\n"); }
    { const Env e = atm(28000); Model m = prop_on(0, false); m.c.condition[0] = false; run(m, e, tas(130, e), 60); m.c.condition[0] = true; m.c.air_start[0] = 1; run(m, e, tas(130, e), 60); note(!m.e[0].running, "a 28000 ft non si riaccende [ND 5-10: 'may be obtained below 20,000 feet']: giri", m.e[0].rpm * 100); }
    { const Env e = atm(5000); const double V = tas(130, e); Model m = prop_on(0, false); m.c.condition[0] = false; run(m, e, V, 60); const double f = m.e[0].thrust; m.c.shut[0] = true; m.c.air_start[0] = 1; bool sw = false; double low = 0, at = 0; for (int i = 0; i < 3000; i++) { run(m, e, V, .02); if (!sw && m.e[0].rpm >= .1) { sw = true; m.c.condition[0] = true; m.c.shut[0] = false; } if (m.e[0].rpm > .55 && m.e[0].thrust < low) { low = m.e[0].thrust; at = m.e[0].rpm; } if (m.e[0].running) m.c.air_start[0] = 0; }
      note(low < 2 * f, "colpo di resistenza passando per l'80% dei giri [ND/NA 5-7 'drag pulse']: bandiera N, minimo oltre il 55%", f, low); (void)at; }
}

// ---- monomotore
static Eq se(double lb, double k, double flap, double gear, double phi, int dead, double thr = 1, bool hold_beta = false, const Eq* g = nullptr) {
    Conf c; c.kt = k; c.flap = flap; c.gear = gear; c.run[dead] = false; c.thr[1 - dead] = thr; Plane pl; pl.m = lb * LB; return trim(c, pl, false, 0, hold_beta, hold_beta ? 0 : phi, g);
}
static double vmc(double lb, double flap, double gear, double phi, int dead, Eq* last = nullptr) { double best = -1; Eq g; bool have = false; for (double k = 140; k >= 60; k -= .5) { const Eq q = se(lb, k, flap, gear, phi, dead, 1, false, have ? &g : nullptr); if (!q.ok || std::fabs(q.y) > .998 || std::fabs(q.r) > .998 || q.res.stall > .2 || q.alpha > 18 * D2R || std::fabs(q.gam) > .3) break; g = q; have = true; best = k; } if (last) *last = g; return best; }
static void mono() {
    printf("\n== E. VELOCITA' MINIMA DI CONTROLLO a motore fermo in bandiera, altro a militare, KEAS: ali livellate / 5 gradi verso il vivo / NATOPS / pedale, alettone, derapata al limite\n");
    const struct { double lb, flap, gear, nd; } P[] = {{10000, 0, 0, 83.7}, {12000, 0, 0, 90.7}, {14000, 0, 0, 98.6}, {10000, 0, 1, 92.7}, {12000, 0, 1, 100.2}, {10000, 20, 0, 71.5}, {12000, 20, 0, 83.4}, {14000, 20, 0, 94.0}, {10000, 20, 1, 77}, {12000, 20, 1, 88.9}};
    for (auto& p : P) for (int d = 0; d < 2; d++) { Eq a; const double lev = vmc(p.lb, p.flap, p.gear, 0, d, &a), five = vmc(p.lb, p.flap, p.gear, (d ? -5 : 5) * D2R, d); printf("   %5.0f lb flap %2.0f carrello %.0f fermo %s: %5.1f / %5.1f / %5.1f    y %+.2f r %+.2f beta %+.1f alfa %.1f\n", p.lb, p.flap, p.gear, d ? "destro  " : "sinistro", lev, five, p.nd, a.y, a.r, a.beta / D2R, a.alpha / D2R); }
    printf("\n== E2. SALITA CON UN MOTORE ft/min, derapata nulla: modello / fig. 11-21 a 10 C slm 10000 lb: 90 kt 1080, 105 1332, 118 1393, 130 1356, 150 1157, 160 984, 175 642\n   ");
    { Plane pl; const Env e = oat(0, 10); (void)e; const double K[] = {90, 105, 118, 130, 150, 160, 175}, R[] = {1080, 1332, 1393, 1356, 1157, 984, 642}; for (int i = 0; i < 7; i++) { const Eq q = se(10000, K[i], 0, 0, 0, 1, 1, true); printf(" %.0f kt %.0f/%.0f (%.0f%%)  ", K[i], std::sin(q.gam) * q.res.V / .3048 * 60, R[i], q.phi / D2R); } printf("   [parentesi: inclinazione, gradi; ND 11-69: circa 2]\n"); }
    printf("\n== E3. CONTRIBUTI AL MOMENTO D'IMBARDATA CON UN MOTORE a 100 KEAS, slm: spinta x braccio, e quello che il modello non ha (stime)\n");
    { const Eq q = se(10000, 100, 0, 0, 0, 1); const Engine& g = q.m.e[0]; const double V = q.res.V, a = q.alpha, om = 209.44, x = .75 * 1.295, vt = om * x;
      // elica in incidenza: la pala che scende vede piu' velocita' e piu' incidenza. dT(psi)/T = 2 V sen(a)/(om r) + d_alfa/alfa_pala; alfa della pala STIMA 0.12 rad, inflow V/(om r)
      const double dv = V * std::sin(a) / vt, infl = (V + g.vi) / vt, da = infl * dv, amp = 2 * dv + da / .12, dy = .5 * amp * x;
      printf("   spinta %.0f N, alfa %.1f: momento %.0f N*m; pala che scende verso la fusoliera: centro di spinta %.3f m verso l'interno = %.0f N*m (%.1f%%)\n", g.thrust, a / D2R, g.thrust * geo::PROP_Y, dy, g.thrust * dy, 100 * dy / geo::PROP_Y);
      const double H = rev::INERTIA * om; printf("   giroscopio di una elica sola: H %.0f kg*m2/s; a 30 gradi/s di beccheggio %.0f N*m d'imbardata = %.2f rad/s2; a 60 gradi/s d'imbardata %.0f N*m di beccheggio\n", H, H * 30 * D2R, H * 30 * D2R / 30500, H * 60 * D2R); }
}

static void limiti() {
    printf("\n== F. LIMITI E DANNO\n");
    { const Env e = atm(0); Model m = prop_on(1, true); HotSection h; double hot = 0, tq = 0, rp = 0; for (int i = 0; i < 90 * 60 * 10; i++) { m.step(Vec(60, 0, 0), Vec(), CG, e, .1); h.step(m.e[0].egt, true, true, .1); hot = std::max(hot, m.e[0].egt); tq = std::max(tq, m.e[0].torque_ind); rp = std::max(rp, m.e[0].rpm); } printf("   90 minuti a potenza militare: TIT %.0f, coppia %.0f, giri %.1f, dose %.2f, potenza %.2f [limite 30 min, ND 1-59]\n", hot, tq, rp * 100, h.dose, h.left()); }
    double mx = 0, mt = 0, at[2] = {}; for (double c = -55; c <= 50; c += 2.5) for (double ft = 0; ft <= 30000; ft += 1000) for (int tol = 0; tol < 2; tol++) for (double l : {.6, .8, .9, 1.}) { const Engine g = steady(l, tol, oat(ft, c), 60); if (g.torque_ind > mx) { mx = g.torque_ind; at[0] = c; at[1] = ft; } mt = std::max(mt, g.egt); }
    note(mx > 3283, "leva a fondo col freddo: la coppia puo' passare 3282 lb*ft (spia TOR 3282-3318 [ND 1-16], nessun limitatore nel manuale): massimo, a C", mx, at[0]); printf("        TIT massima in tutto l'inviluppo %.0f C\n", mt);
    { double pk = 0; for (int tol = 0; tol < 2; tol++) for (double c : {-30., 15., 45.}) { const Env e = oat(0, c); Model m = prop_on(0, tol); run(m, e, 60, 20); for (int k = 0; k < 2; k++) m.c.throttle[k] = 1; for (int i = 0; i < 500; i++) { run(m, e, 60, .02); pk = std::max(pk, m.e[0].egt); } } printf("   colpo di manetta da minimo a militare: TIT massima %.0f C, sempre sotto 1108: nessun picco d'accelerazione [transitorio ammesso 1109-1129, ND fig. 1-28]\n", pk); }
    { Model m = prop_on(1, true); double worst = 0; for (double k = 0; k <= 350; k += 10) { m.c.throttle[0] = m.c.throttle[1] = 0; run(m, atm(0), k * KT, 5); worst = std::max(worst, m.e[0].rpm); } printf("   affondata a leva chiusa fino a 350 KEAS: giri massimi %.1f%%\n", worst * 100); }
}

static void passo() {
    printf("\n== G. SENSIBILITA' AL PASSO: stessa storia (avaria, bandiera, riavviamento, colpi di leva) a dt .006 .02 .05; scarto massimo di spinta N contro .002\n");
    const auto story = [](double dt) { std::vector<double> o; const Env e = atm(3000); const double V = tas(130, e); Model m = prop_on(.6, false); const auto go = [&](double s) { const int n = (int)std::lround(s / .3); for (int i = 0; i < n; i++) { run(m, e, V, .3, dt); o.push_back(m.e[0].thrust); o.push_back(m.e[0].rpm * 1000); } };
        go(6); m.c.throttle[0] = 1; go(9); m.c.throttle[0] = 0; go(9); m.c.to_land[0] = true; go(6); m.c.throttle[0] = 1; go(6); m.h.feed[0] = false; go(30); m.c.condition[0] = false; go(9); m.h.feed[0] = true; m.c.shut[0] = true; m.c.air_start[0] = 1; go(6); m.c.condition[0] = true; m.c.shut[0] = false; go(30); m.c.air_start[0] = 0; go(12); return o; };
    const auto ref = story(.002); for (double dt : {.006, .02, .05}) { const auto s = story(dt); double w = 0, r = 0; for (size_t i = 0; i < s.size(); i += 2) { w = std::max(w, std::fabs(s[i] - ref[i])); r = std::max(r, std::fabs(s[i + 1] - ref[i + 1])); } printf("   dt %.3f: %.0f N, %.2f punti di giri\n", dt, w, r / 10); ok(w < 900, "scarto massimo di spinta sotto il 9% della militare", w); }
    double jump = 0; { const Env e = atm(0); for (double k : {60., 100., 150.}) { Model m = prop_on(.3, true); run(m, e, k * KT, 10); double last = m.e[0].thrust; m.c.ground = true; for (int i = 0; i < 200; i++) { run(m, e, k * KT, .006, .006); jump = std::max(jump, std::fabs(m.e[0].thrust - last)); last = m.e[0].thrust; } m.c.ground = false; for (int i = 0; i < 200; i++) { run(m, e, k * KT, .006, .006); jump = std::max(jump, std::fabs(m.e[0].thrust - last)); last = m.e[0].thrust; } } }
    ok(jump < 150, "passaggio terra-aria e aria-terra: salto massimo di spinta in 6 ms, N", jump);
}

// strappi: la spinta di un'elica in un passo di 6 ms quando il pilota o un guasto cambiano qualcosa di colpo, T.O./LAND
static void strappi() {
    printf("\n== I. STRAPPI IN UN PASSO DI 6 ms (T.O./LAND, slm): spinta prima e dopo, N\n");
    const char* W[] = {"leva 0 -> 1", "leva 1 -> 0", "leva 0 -> .25", "leva a 0, motore spento", "leva a 0, tocca terra", "leva a 0, passa a NORMAL FLIGHT", "leva 1, motore spento", "leva 1, bandiera"};
    double worst = 0; for (int w = 0; w < 8; w++) for (double k : {90., 110., 130., 200.}) { const Env e = atm(0); const double V = tas(k, e); Model m = prop_on(w == 1 || w >= 6, true); run(m, e, V, 30); const double a = m.e[0].thrust;
        if (w == 0) m.c.throttle[0] = 1; if (w == 1) m.c.throttle[0] = 0; if (w == 2) m.c.throttle[0] = .25; if (w == 3 || w == 6) m.h.feed[0] = false; if (w == 4) m.c.ground = true; if (w == 5) m.c.to_land[0] = false; if (w == 7) m.c.condition[0] = false;
        run(m, e, V, .006, .006); const double b = m.e[0].thrust; worst = std::max(worst, std::fabs(b - a)); if (std::fabs(b - a) > 200) printf("   %-32s %3.0f KEAS: %6.0f -> %6.0f\n", W[w], k, a, b); }
    ok(worst < 300, "nessuna forza cambia a gradino: salto massimo N per elica", worst);
    // storie intere, un'elica: olio che manca e torna, spegnimento con le pale gia' in bandiera, riaccensione in volo. Spinta e momento d'imbardata (scia che gira) senza gradini
    double jt = 0, jm = 0; for (double k : {90., 130., 200.}) for (double thr : {0., 1.}) for (int w = 0; w < 3; w++) { const Env e = atm(0); const double V = tas(k, e); Model m = prop_on(thr, true); run(m, e, V, 20); double a = m.e[0].thrust, b = m.out.M.z;
        const auto go = [&](double s) { for (double t = 0; t < s; t += .006) { run(m, e, V, .006, .006); jt = std::max(jt, std::fabs(m.e[0].thrust - a)); jm = std::max(jm, std::fabs(m.out.M.z - b)); a = m.e[0].thrust; b = m.out.M.z; } };
        if (w == 0) { m.h.oil[0] = false; go(6); m.h.oil[0] = true; go(6); } if (w == 1) { m.h.oil[0] = false; go(6); m.c.condition[0] = false; go(6); }
        if (w == 2) { m.c.condition[0] = false; go(30); m.c.shut[0] = true; m.c.air_start[0] = 1; go(8); m.c.condition[0] = true; m.c.shut[0] = false; go(25); ok(m.e[0].running, "riacceso", k, thr); } }
    ok(jt < 300, "olio, spegnimento in bandiera, riaccensione: salto massimo di spinta in 6 ms, N", jt); ok(jm < 300 * geo::PROP_Y, "  e di momento d'imbardata, N*m", jm);
    // un motore solo, leva a passi piccoli: il momento d'imbardata non ha gradini nemmeno dove la spinta passa per lo zero
    jm = 0; for (double k : {60., 90., 117., 150., 200.}) for (int tol = 0; tol < 2; tol++) { double last = 0; for (int i = 0; i <= 2000; i++) { Model m = prop_on(i * 1e-4, tol); m.c.condition[0] = false; m.set_running(0, false); for (int j = 0; j < 3; j++) m.step(Vec(k * KT, 0, 0), Vec(), CG, atm(0), 1000); if (i) jm = std::max(jm, std::fabs(m.out.M.z - last)); last = m.out.M.z; } }
    ok(jm < 60, "un motore, leva 0 .. 0.2 a passi di 0.0001: salto massimo d'imbardata, N*m", jm);
}

static void inverso() {
    printf("\n== H. INVERSIONE: spinta N, giri, coppia a regime, T.O./LAND, slm, contro la corsa e la velocita'\n");
    for (double l : {0., .25, .5, .75, 1.}) { printf("   corsa %.2f:", l); for (double k : {0., 20., 40., 60., 80., 100.}) { Model m = prop_on(0, true, true); run(m, atm(0), k * KT, 5); m.c.reverse = true; m.c.throttle[0] = m.c.throttle[1] = l; run(m, atm(0), k * KT, 15); printf("  %3.0f kt %6.0f/%3.0f/%4.0f", k, m.e[0].thrust, m.e[0].rpm * 100, m.e[0].torque_ind); } printf("\n"); }
    { Model m = prop_on(0, true); m.c.reverse = true; m.c.throttle[0] = m.c.throttle[1] = 1; const Env e = atm(0); run(m, e, 70, 10); ok(m.e[0].thrust > 0, "chiesta in volo: il fermo la impedisce [ND 1-16]", m.e[0].thrust); }
    // leva su GROUND START e ritorno: transizione liscia
    { double jump = 0; Model m = prop_on(0, true, true); const Env e = atm(0); run(m, e, 40, 5); double last = m.e[0].thrust; for (int i = 0; i < 3000; i++) { const double t = i * .006; m.c.reverse = t < 8; m.c.throttle[0] = m.c.throttle[1] = t < 1 ? t : t < 7 ? 1 : t < 8 ? 8 - t : 0; run(m, e, 40, .006, .006); jump = std::max(jump, std::fabs(m.e[0].thrust - last)); last = m.e[0].thrust; } ok(jump < 150, "dentro e fuori dall'inversione a 78 kt: salto massimo in 6 ms, N", jump); }
}

// g nulli o negativi: solo i tempi; l'effetto su elica e motore e' provato in dll.py
static void negativi() {
    printf("\n== L. G NULLI O NEGATIVI: fino a 10 s niente [ND 1-62], poi olio e carburante [STIMA]\n");
    const auto run = [](NegG& g, double n, double s, bool air = true) { for (double t = 0; t < s; t += .006) g.step(air, n, .006); };
    const auto clean = [](const NegG& g) { return g.oil(0) == 1 && g.oil(1) == 1 && g.fuel(0) && g.fuel(1); };
    NegG a; run(a, 1, 5); run(a, -1, 10); ok(clean(a), "10 s a -1 g: niente", a.oil(0), a.oil(1)); run(a, -1, 5); ok(a.oil(0) == 0 && a.oil(1) > 0 && a.fuel(0), "15 s: olio finito a sinistra, in calo a destra", a.oil(0), a.oil(1));
    run(a, -1, 10); ok(!a.fuel(0) && a.fuel(1), "25 s: carburante finito a sinistra soltanto", a.t); run(a, 1, 3); ok(a.fuel(0) && a.fuel(1), "3 s a 1 g: il carburante torna", a.t); run(a, 1, 1); ok(clean(a), "dopo 4 s torna anche l'olio", a.oil(0));
    NegG b; run(b, 1, 5); for (int i = 0; i < 100; i++) { run(b, -1, .5); run(b, 2.5, .5); } ok(clean(b) && b.t < 1, "turbolenza forte, 100 s: niente", b.t); NegG c; for (int i = 0; i < 10; i++) { run(c, -.5, 8); run(c, 1.5, 2); } ok(clean(c), "dieci spinte di 8 s con 2 s in mezzo: niente", c.t);
    NegG d; run(d, 1, 5); run(d, .2, 60); ok(clean(d), "parabola a 0.2 g: niente", d.t); NegG e; run(e, 0, 60, false); ok(clean(e), "a terra, urti compresi: niente", e.t); NegG f; run(f, -50, .9); ok(clean(f) && f.n == 1, "valori strani all'avvio della missione: ignorati", f.n);
}

int main(int n, char** v) {
    const auto want = [&](const char* s) { if (n < 2) return true; for (int i = 1; i < n; i++) if (!std::strcmp(v[i], s)) return true; return false; };
    if (want("mappe")) mappe(); if (want("manetta")) manetta(); if (want("avaria")) avaria(); if (want("riaccende")) riaccende(); if (want("mono")) mono(); if (want("limiti")) limiti(); if (want("passo")) passo(); if (want("inverso")) inverso(); if (want("strappi")) strappi(); if (want("negativi")) negativi();
    printf("\nPROPULSIONE: errori %d, buchi misurati %d\n", bad, warn); return bad != 0;
}
