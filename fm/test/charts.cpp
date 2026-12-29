// Dati dei grafici del manuale (capitolo 6 e smorzatore del 4), riletti dal nucleo con le stesse funzioni del banco. Non e' una prova: scrive un JSON.
// Lo compila e lo lancia tools/make_manual_charts.py, che poi disegna. Uso: charts.exe file.json
// Velocita' in KIAS se non e' scritto altro. ND = NAVAIR 01-OV10D-1.
#define main bench_main
#include "bench.cpp"
#undef main
#include "sim.h"
#include "../src/ov10_damage.h"
#include <initializer_list>

static FILE* o;
static bool first = true;
struct Table {                         // una chiave del JSON: una riga per chiamata
    bool f = true;
    Table(const char* k) { fprintf(o, "%s\n\"%s\":[", first ? "" : ",", k); first = false; }
    ~Table() { fprintf(o, "]"); }
    void operator()(std::initializer_list<double> v) { fprintf(o, "%s[", f ? "" : ","); f = false; int i = 0; for (double x : v) fprintf(o, "%s%.7g", i++ ? "," : "", x); fprintf(o, "]"); }
};
static double tas(const Cond& c, double kcas) { return kcas * KT / std::sqrt(c.rho / RHO0); }
static double fuel(const Cond& c) {            // lb/h, due motori, come nel banco
    Model m; Env env; env.rho = c.rho;
    for (int k = 0; k < 2; k++) { m.e[k].running = true; m.e[k].rpm = 1; m.c.condition[k] = true; m.c.throttle[k] = c.thr_l; }
    for (int i = 0; i < 3; i++) m.step_systems(env, 1000.0);
    return (m.e[0].fuel_flow + m.e[1].fuel_flow) / LB * 3600;
}
static double stall_n(Cond c) {                // KCAS, come stall_speed ma fino a 4.5 g: si scende un nodo per volta, perche' la bisezione larga puo' cadere in un equilibrio isolato piu' lento
    double lo = 280 * KT, hi = lo, a, p, g;
    while (lo > 20 * KT && !trim(c, lo, a, p, g)) lo -= KT;                  // coi flap giu' molto veloce non c'e' equilibrio
    while (lo > 20 * KT && trim(c, lo, a, p, g)) { hi = lo; lo -= KT; }
    for (int i = 0; i < 20; i++) { const double m = .5 * (lo + hi); if (trim(c, m, a, p, g)) hi = m; else lo = m; }
    return hi / KT;
}

static void stall() {
    { Table r("stall");                        // flap, lb, al minimo, militare, al minimo col carrello giu'
      for (double f : {0., 20., 40.}) for (double w = 8000; w <= 15000; w += 500) { double v[3]; for (int k = 0; k < 3; k++) v[k] = ias_from_cas(stall_speed(Cond{w * LB, RHO0, f, k == 2 ? 1. : 0., k == 1 ? 1. : 0., k == 1 ? 1. : 0.})); r({f, w, v[0], v[1], v[2]}); } }
    { Table r("stall_n");                      // lb, flap, g, stallo, inizio dello scuotimento; motori al minimo
      for (double f : {0., 20., 40.}) for (double n = 1; n <= (f > 0 ? 3.01 : 4.51); n += .125) {
          Cond c{10000 * LB, RHO0, f, 0, 0, 0}; c.n = n; double a, p, g; const double vs = stall_n(c); double vb = vs;
          for (double v = vs + 110; v > vs; v -= .25) if (trim(c, v * KT, a, p, g) && eval(c, v * KT, a, p).cl_ratio > buffet_onset(n)) { vb = v; break; }
          r({10000, f, n, ias_from_cas(vs), ias_from_cas(vb)}); } }
    { Table r("bank");                         // gradi, g, stallo in virata livellata a 10000 lb pulito
      for (double d : {0., 30., 45., 60.}) { Cond c{10000 * LB, RHO0, 0, 0, 0, 0}; c.n = 1 / std::cos(d * D2R); r({d, c.n, ias_from_cas(stall_n(c))}); } }
    { Table r("neg");                          // g negativi: velocita' minima a cui l'ala li da'
      for (double n = -.3; n >= -1.01; n -= .1) { double hit = 0; for (double v = 60; v < 200 && !hit; v += .5) { Cond c{10000 * LB, RHO0, 0, 0, 0, 0}; bool ok = false;
          for (double a = 0; a > -.32 && !ok; a -= .002) for (double q = -1; q <= 1.001 && !ok; q += .1) { const Result x = eval(c, v * KT, a, q); ok = x.F.z >= -n * c.m * G && std::fabs(x.M.y) < .1 * c.m * G * geo::C; }
          if (ok) hit = v; } if (hit) r({n, ias_from_cas(hit)}); } }
    { Table r("g_limit");                      // lb, limite d'uso, l'ala si piega, l'ala si stacca (ov10_damage.h: soglie STIMA)
      for (double w = 9000; w <= 14444; w += w < 14440 ? std::min(100., 14444 - w) : 100) r({w, limit_g(w * LB), Overstress::YIELD * airframe_g(w * LB), Overstress::BREAK * airframe_g(w * LB)}); }
}
static void perform() {
    { Table r("drag");                         // lb, flap, indice oltre il pulito, KIAS, resistenza lb, L/D; coi flap il carrello e' giu'
      struct K { double f, di; }; for (K k : {K{0, 0}, K{0, 50}, K{0, 100}, K{20, 0}, K{40, 0}}) for (double v = 64; v <= (k.f > 0 ? 160 : 262); v += 1) {
          g_di = k.di; Cond c{10000 * LB, RHO0, k.f, k.f > 0 ? 1. : 0., .5, .5}; double a, p, g; level(c, v * KT, a, p, g);
          if (!trim(c, v * KT, a, p, g) || std::fabs(g) > .003) continue;
          const Result q = eval(c, v * KT, a, p); r({10000, k.f, k.di, ias_from_cas(v), q.CD * .5 * RHO0 * v * KT * v * KT * geo::S / (LB * G), q.CL / q.CD}); }
      g_di = 0; }
    { Table r("climb");                        // lb, ft, ft/min, KCAS migliore; due motori, militare
      for (double w : {10000., 12000., 14000.}) for (double ft = 0; ft <= 33000; ft += 1000) { const Cond c{w * LB, rho_at(ft), 0, 0, 1, 1}; double vb, rb; best_climb(c, vb, rb); if (rb * FPM < 50) break; r({w, ft, rb * FPM, vb}); } }
    { Table r("time");                         // lb, ft, minuti dal mare alle velocita' di ND fig. 11-17
      const double sk[] = {144, 139, 133, 129, 126, 125, 125};
      for (double w : {10000., 12000., 14000.}) { double t = 0; r({w, 0, 0}); for (double ft = 250; ft < 30000; ft += 500) { const int j = (int)(ft / 5000); const double f = ft / 5000 - j; const Cond c{w * LB, rho_at(ft), 0, 0, 1, 1}; const double q = roc(c, tas(c, sk[j] + f * (sk[j + 1] - sk[j]))) * FPM; if (q < 50) break; t += 500 / q; r({w, ft + 250, t}); } } }
    { Table r("vmax");                         // lb, indice del manuale (50 = pulito), ft, KTAS
      for (double di : {0., 50., 100.}) { g_di = di; for (double ft = 0; ft <= 30000; ft += 1000) r({10000, di + 50, ft, vmax(Cond{10000 * LB, rho_at(ft), 0, 0, 1, 1})}); } g_di = 0; }
    { Table r("vmax_ias");                     // lb, KIAS al livello del mare (li' vera, equivalente e calibrata coincidono)
      for (double w : {10000., 12000., 14000.}) r({w, ias_from_cas(vmax(Cond{w * LB, RHO0, 0, 0, 1, 1}))}); }
    { Table r("range");                        // lb, ft, KCAS, miglia ogni 100 lb, lb/h
      for (double w : {10000., 14000.}) for (double ft : {0., 10000., 20000.}) for (double k = 100; k <= 258; k += 2) { Cond c{w * LB, rho_at(ft), 0, 0, .5, .5}; double a, p, g; level(c, tas(c, k), a, p, g); if (c.thr_l > .9999 || !trim(c, tas(c, k), a, p, g)) continue; const double f = fuel(c); r({w, ft, k, tas(c, k) / KT / f * 100, f}); } }
}
static void field() {
    { Table r("takeoff");                      // lb, corsa flap 0, corsa flap 20, stacco flap 0 [ND 11-6], flap 20 [11-7], corto flap 20 [11-8], stallo flap 20 a militare
      const double s0[] = {94.5, 99, 103.5, 108, 113, 116.5}, s20[] = {80, 85, 91, 98, 106, 114}, stol[] = {76, 82, 88, 94, 100, 106};
      for (int i = 0; i < 6; i++) { const double w = 10000 + 1000 * i; r({w, takeoff_run(w, 0, s0[i]), takeoff_run(w, 20, s20[i]), s0[i], s20[i], stol[i], ias_from_cas(stall_speed(Cond{w * LB, RHO0, 20, 1, 1, 1}))}); } }
    { Table r("landing");                      // lb, flap 0, flap 20; flap 20 solo freni, solo inversione; contatto a flap 0 [ND 11-56], flap 20 [11-57], corto flap 40 [11-59]
      const double s0[] = {107, 111, 117, 121, 126, 131}, s20[] = {87, 94, 101, 108, 115, 122}, s40[] = {74, 78, 82, 86, 89, 94};
      for (int i = 0; i < 6; i++) { const double w = 10000 + 1000 * i; r({w, landing_run(w, 0, s0[i], true, LAND_BRAKE), landing_run(w, 20, s20[i], true, LAND_BRAKE), landing_run(w, 20, s20[i], false, LAND_BRAKE), landing_run(w, 20, s20[i], true, 0), s0[i], s20[i], s40[i]}); } }
}
static void one_engine() {
    { Table r("se_climb");                     // lb, KIAS, ft/min; elica destra in bandiera, derapata nulla, come nel banco
      for (double w : {10000., 12000., 14000.}) for (double v = 78; v <= 180; v += 1) { Cond c{w * LB, RHO0, 0, 0, 1, 0}; c.run_r = false; const double q = roc(c, v * KT) * FPM; if (q > -1e6) r({w, ias_from_cas(v), q}); } }
    { Table r("se_pedal");                     // lb, flap, inclinazione, KIAS, pedale 0..1: dall'alto fino alla minima di controllo, coi criteri di propulsione.cpp
      for (double w : {10000., 12000., 14000.}) for (double f : {0., 20.}) for (double phi : {0., 5.}) { sim::Eq g; bool have = false;
          for (double k = 140; k >= 60; k -= .5) { sim::Conf c; c.kt = k; c.flap = f; c.run[1] = false; c.thr[0] = 1; sim::Plane pl; pl.m = w * LB;
              const sim::Eq q = sim::trim(c, pl, false, 0, false, -phi * D2R, have ? &g : nullptr);
              if (!q.ok || std::fabs(q.y) > .998 || std::fabs(q.r) > .998 || q.res.stall > .2 || q.alpha > 18 * D2R || std::fabs(q.gam) > .3) break;
              g = q; have = true; r({w, f, phi, ias_from_cas(k), std::fabs(q.y)}); } } }
}
static void yaw_kick() {
    { Table r("dutch");                        // smorzatore, s, derapata in gradi: colpo di pedale di mezzo secondo a 190 KIAS
      for (int yd = 0; yd < 2; yd++) { Cond c{9908 * LB, RHO0, 0, 0, 0, 0}; const double V = 190 * KT; double a, p, g; level(c, V, a, p, g); Sim s; s.init(c, V, a, p); s.theta = a + g; s.m.c.yaw_damper = yd; for (int i = 0; i < 2000; i++) { s.m.c.yaw = s.t < .5 ? .4 : 0; s.step(.005); if (i % 8 == 0) r({(double)yd, s.t, s.v.y / V / D2R}); } } }
}

int main(int n, char** v) {
    if (n < 2 || !(o = fopen(v[1], "w"))) { printf("uso: charts.exe file.json\n"); return 2; }
    fprintf(o, "{"); stall(); perform(); field(); one_engine(); yaw_kick(); fprintf(o, "\n}\n"); fclose(o); return 0;
}
