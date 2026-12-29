// Banco dei comandi, della stabilita' e dei carichi: percorre l'inviluppo a tappeto e misura modi propri, sforzi, autorita' del trim e del timone, rollio e imbardata,
// energia senza motore, simmetria, salti fra passi vicini, dipendenza dal passo di tempo. Fonti: ND/NA = NATOPS OV-10D/OV-10A, 8785C = MIL-F-8785C, CR = NASA CR-2135.
// Stampa i criteri, che contano nell'uscita; con -v anche le tabelle da leggere.
#include "sim.h"
#include <cstdarg>
#include <complex>
#include "../src/ov10_noise.h"
#include "../src/ov10_damage.h"
using namespace sim;
typedef std::complex<double> cd;

static int bad = 0, total = 0, known = 0; static bool verbose = false;
static void say(const char* f, ...) { if (!verbose) return; va_list a; va_start(a, f); vprintf(f, a); va_end(a); }
static void row(const char* n, double v, double lo, double hi, const char* src) { const bool ok = v >= lo && v <= hi; total++; if (!ok) bad++; printf("   %-78s %9.2f  [%g .. %g] %s %s\n", n, v, lo, hi, src, ok ? "" : "<<< NO"); }
// Difetto noto e dichiarato in REALISMO.md: la fonte resta [lo..hi] e la riga lo dice; conta fra le righe fuori solo se peggiora oltre [wlo..whi], misura di oggi con un margine
static void defect(const char* what, double v, double lo, double hi, double wlo, double whi, const char* src) { if (v >= lo && v <= hi) { row(what, v, lo, hi, src); return; } total++; const bool ok = v >= wlo && v <= whi; if (ok) known++; else bad++; printf("   %-78s %9.2f  [%g .. %g] %s%s\n", what, v, lo, hi, src, ok ? " <<< DIFETTO NOTO" : " <<< NO, PEGGIO DEL DIFETTO NOTO"); }
static Plane plane(double lb, double cg_pct = 26.5, double extra_ixx = 0) { Plane p; p.m = lb * LB; p.cg = Vec(geo::WING_X + (25 - cg_pct) / 100 * geo::C, 0, -.045); p.Ixx += extra_ixx; p.Izz += extra_ixx; return p; }
static double rho_ft(double ft) { return RHO0 * std::pow(1 - 6.8756e-6 * ft, 4.2559); }

// volo livellato (o a manetta data) col trim fatto e mani libere: barra e pedali a zero
static Eq hands_off(Conf c, const Plane& p, bool level, double cap = 1) {
    Eq g = trim(c, p, level); const double d = g.m.d_elev;
    g.m.c.pitch = 0; double lo = -cap, hi = cap; const Vec v(g.res.V * std::cos(g.alpha), 0, g.res.V * std::sin(g.alpha)); Env e; e.rho = c.rho;      // trim cercato sul nucleo: vale con qualunque legge
    for (int i = 0; i < 40; i++) { Model m = g.m; m.c.trim_pitch = .5 * (lo + hi); for (int k = 0; k < 2; k++) m.step(v, Vec(), p.cg, e, 1000); (m.d_elev > d ? lo : hi) = m.c.trim_pitch; }
    g.m.c.trim_pitch = .5 * (lo + hi);
    g.m.c.trim_roll = g.r; g.m.c.roll = 0; g.m.c.trim_yaw = g.y; g.m.c.yaw = 0; return g;
}
// radici di un polinomio (Durand-Kerner) dal polinomio caratteristico (Faddeev-LeVerrier)
static std::vector<cd> eig(const std::vector<std::vector<double>>& A) {
    const int n = (int)A.size(); std::vector<double> c(n + 1); c[0] = 1; std::vector<std::vector<double>> M(n, std::vector<double>(n, 0));
    for (int k = 1; k <= n; k++) {
        std::vector<std::vector<double>> T(n, std::vector<double>(n, 0));
        for (int i = 0; i < n; i++) M[i][i] += c[k - 1];
        for (int i = 0; i < n; i++) for (int j = 0; j < n; j++) for (int l = 0; l < n; l++) T[i][j] += A[i][l] * M[l][j];
        double tr = 0; for (int i = 0; i < n; i++) tr += T[i][i]; c[k] = -tr / k; M = T;
    }
    std::vector<cd> z(n); for (int i = 0; i < n; i++) z[i] = std::pow(cd(.4, .9), i) * 3.0;
    for (int it = 0; it < 3000; it++) for (int i = 0; i < n; i++) { cd p = c[0], q = 1; for (int k = 1; k <= n; k++) p = p * z[i] + c[k]; for (int j = 0; j < n; j++) if (j != i) q *= z[i] - z[j]; z[i] -= p / q; }
    return z;
}
struct Modes { cd sp{0, 0}, ph{0, 0}, ph2{0, 0}, dr{0, 0}; double roll = 0, spiral = 0; bool ph_osc = true; };
// derivate dello stato attorno all'equilibrio: 0 u 1 w 2 q 3 theta 4 eps_f | 5 v 6 p 7 r 8 phi 9 yaw_lp
static void deriv(const Eq& g, const Plane& pl, const Env& env, const double* x, double* f) {
    Model m = g.m; const double dt = 1e-6; const Vec v(x[0], x[5], x[1]), w(x[6], x[2], x[7]);
    { const bool yd = m.c.yaw_damper; m.c.yaw_damper = false; m.keas = 0; m.step(v, w, pl.cg, env, 1000); m.c.yaw_damper = yd; }      // superfici a regime a questa velocita': equilibrio a comandi liberi
    for (int k = 0; k < 2; k++) { m.e[k].frac = g.m.e[k].frac; m.e[k].rpm = g.m.e[k].rpm; } m.eps_f = x[4]; m.yaw_lp = x[9];
    m.step(v, w, pl.cg, env, dt);
    const Vec F = m.out.F, M = m.out.M, a = F * (1 / pl.m) + gravity(x[3], x[8]) - cross(w, v), h(pl.Ixx * w.x - pl.Ixz * w.z, pl.Iyy * w.y, pl.Izz * w.z - pl.Ixz * w.x), q = M - cross(w, h);
    const double det = pl.Ixx * pl.Izz - pl.Ixz * pl.Ixz;
    f[0] = a.x; f[1] = a.z; f[2] = q.y / pl.Iyy; f[3] = w.y * std::cos(x[8]) - w.z * std::sin(x[8]); f[4] = (m.eps_f - x[4]) / dt;
    f[5] = a.y; f[6] = (pl.Izz * q.x + pl.Ixz * q.z) / det; f[7] = (pl.Ixz * q.x + pl.Ixx * q.z) / det; f[8] = w.x + std::tan(x[3]) * (w.y * std::sin(x[8]) + w.z * std::cos(x[8])); f[9] = (m.yaw_lp - x[9]) / dt;
}
static Modes modes(Eq g, const Plane& pl, double rho, bool damper) {
    g.m.c.yaw_damper = damper; Env env; env.rho = rho; const double V = g.res.V; Modes o;
    double x0[10] = {V * std::cos(g.alpha), V * std::sin(g.alpha), 0, g.theta, g.m.eps_f, 0, 0, 0, 0, 0}; const double h[10] = {.05, .05, .002, .002, .0005, .05, .002, .002, .002, .002};
    std::vector<std::vector<double>> J(10, std::vector<double>(10));
    for (int j = 0; j < 10; j++) { double a[10], b[10], fa[10], fb[10]; memcpy(a, x0, sizeof a); memcpy(b, x0, sizeof b); a[j] += h[j]; b[j] -= h[j]; deriv(g, pl, env, a, fa); deriv(g, pl, env, b, fb); for (int i = 0; i < 10; i++) J[i][j] = (fa[i] - fb[i]) / (2 * h[j]); }
    std::vector<std::vector<double>> L(5, std::vector<double>(5)), T = L; for (int i = 0; i < 5; i++) for (int j = 0; j < 5; j++) { L[i][j] = J[i][j]; T[i][j] = J[5 + i][5 + j]; }
    auto el = eig(L), et = eig(T); auto by = [](const cd& a, const cd& b) { return std::abs(a) < std::abs(b); }; std::sort(el.begin(), el.end(), by); std::sort(et.begin(), et.end(), by);
    o.ph = el[0]; o.ph2 = el[1]; o.ph_osc = std::fabs(el[0].imag()) > 1e-6; for (int i = 2; i < 5; i++) if (el[i].imag() > 1e-6) o.sp = el[i]; if (o.sp == cd(0, 0)) o.sp = el[2];
    for (auto& z : et) if (z.imag() > 1e-3) o.dr = z;
    double lo = 1e9, hi = 0; for (auto& z : et) if (std::fabs(z.imag()) < 1e-3) { if (std::abs(z) < lo) { lo = std::abs(z); o.spiral = z.real(); } if (std::abs(z) > hi) { hi = std::abs(z); o.roll = z.real(); } }
    return o;
}
static double zeta(cd z) { return -z.real() / std::abs(z); }
static double hz(cd z) { return std::abs(z); }

int main(int argc, char** argv) {
    verbose = argc > 1 && !strcmp(argv[1], "-v"); printf("BANCO DEI COMANDI, %s\n", eng::VARIANT);

    say("\n== 1. MODI PROPRI (linearizzati dal nucleo vero, comandi fermi, livellato). CR fig. 41a: rollio olandese del YOV-10A 1.42 rad/s, smorzamento 0.10-0.14 a 125 kt\n");
    say("   lb     cg    kt   flap quota | corto periodo w  z | fugoide T(s)  z | olandese OFF w  z  cicli a 1/10 | ON  z  cicli | rollio TR(s) | spirale T2(s), - = converge\n");
    struct Cs { double lb, cg, kt, fl, ft; }; std::vector<Cs> cs;
    for (double kt : {90., 110., 130., 150., 190., 230., 259.}) cs.push_back({10000, 26.5, kt, 0, 0});
    for (double kt : {75., 90., 110.}) cs.push_back({10000, 26.5, kt, 20, 0});
    for (double kt : {70., 85., 100.}) cs.push_back({10000, 26.5, kt, 40, 0});
    for (double kt : {110., 150., 200.}) cs.push_back({14000, 26.5, kt, 0, 0});
    for (double kt : {110., 150., 200.}) cs.push_back({10000, 19, kt, 0, 0});
    for (double kt : {110., 150., 200.}) cs.push_back({10000, 28.5, kt, 0, 0});
    for (double kt : {130., 150.}) cs.push_back({10000, 26.5, kt, 0, 15000});
    double zmin = 9, cyc190 = 0, cyc190off = 0, spw = 9;
    for (const Cs& s : cs) {
        Conf c; c.kt = s.kt; c.flap = s.fl; c.gear = s.fl > 30; c.rho = rho_ft(s.ft); const Plane p = plane(s.lb, s.cg); const Eq g = hands_off(c, p, true);
        if (!g.ok) { say("   %5.0f %4.1f %4.0f %3.0f %6.0f | nessun equilibrio livellato\n", s.lb, s.cg, s.kt, s.fl, s.ft); continue; }
        const Modes a = modes(g, p, c.rho, false), b = modes(g, p, c.rho, true);
        auto cyc = [](cd z) { return std::log(10.) / (2 * PI) * std::sqrt(1 - zeta(z) * zeta(z)) / std::max(zeta(z), 1e-6); };
        char ph[40]; if (a.ph_osc) snprintf(ph, 40, "%5.1f %5.2f", 2 * PI / std::fabs(a.ph.imag()), zeta(a.ph)); else snprintf(ph, 40, "reali %.3f %.3f", a.ph.real(), a.ph2.real());
        say("   %5.0f %4.1f %4.0f %3.0f %6.0f | %5.2f %5.2f | %-18s | %5.2f %5.2f %5.2f | %5.2f %5.2f | %5.2f | %6.1f\n", s.lb, s.cg, s.kt, s.fl, s.ft, hz(a.sp), zeta(a.sp), ph, hz(a.dr), zeta(a.dr), cyc(a.dr), zeta(b.dr), cyc(b.dr), -1 / a.roll, std::log(2.) / a.spiral);
        zmin = std::min(zmin, zeta(a.dr)); if (s.fl == 0) spw = std::min(spw, zeta(a.sp)); if (s.kt == 190) { cyc190 = cyc(b.dr); cyc190off = cyc(a.dr); }
    }
    row("smorzamento minimo dell'olandese, smorzatore spento", zmin, .02, .30, "[8785C liv. 2; ND 4-3: 'somewhat weak']");
    row("190 kt, smorzatore acceso: cicli per scendere a 1/10", cyc190, .2, 1.5, "[NA 3-25]");
    row("190 kt, smorzatore spento: cicli per scendere a 1/10", cyc190off, 1.5, 9, "[ND 4-3: slight Dutch-Roll; deve essere peggio che acceso]");
    row("smorzamento minimo del corto periodo, flap 0", spw, .30, 2.5, "[8785C cat. B liv. 1]");

    say("   Comandi liberi, flap 40 e carrello, in finale: raddoppio della parte lenta (velocita') - 99 = nessuna divergenza\n"); double t2 = 99;
    for (double cgp : {22., 26.5}) for (double kt : {75., 85., 100., 120.}) for (double gm : {0., -3., -6.}) { Conf c; c.kt = kt; c.flap = 40; c.gear = 1; const Plane p = plane(10000, cgp); Eq g = trim(c, p, true, gm * D2R); if (!g.ok) continue; c.thr[0] = c.thr[1] = g.thr; g = hands_off(c, p, false); const Modes a = modes(g, p, RHO0, true); const double r = std::max({a.ph.real(), a.ph2.real(), 1e-9}), z = std::min(std::log(2.) / r, 99.); say("   cg %.1f %3.0f kt rampa %+.0f: %s radici %.3f%+.3fi %.3f%+.3fi, raddoppio %.0f s\n", cgp, kt, gm, a.ph_osc ? "oscilla" : "reali  ", a.ph.real(), a.ph.imag(), a.ph2.real(), a.ph2.imag(), z); if (cgp > 25 && gm < 0) t2 = std::min(t2, z); }
    row("in finale coi flap 40 la velocita' che scappa raddoppia lo scarto in, s", t2, 6, 99, "[8785C 3.2.1.1 liv. 3: mai sotto 6 s; livello 1: nessuna divergenza]");

    say("\n== 2. AUTORITA' DEL TRIM DI BECCHEGGIO. ND 4-1: 'Below 150 KIAS, pitch trim capacity is approximately 20 pounds stick force'. Barra libera, trim a fondo\n");
    say("   kt   gradi di equilibratore su/giu'   libbre equivalenti su/giu'   | g di picco in 1.5 s, trim tutto su / tutto giu'\n");
    double worst_lb = 0, worst_g = 0;
    for (double kt : {90., 120., 150., 200., 250., 300., 350.}) {
        Conf c; c.kt = kt; const Plane p = plane(9700, 25.5); const bool lev = kt < 255; if (!lev) c.thr[0] = c.thr[1] = 1;
        const Eq g = hands_off(c, p, lev); double nz[2], de[2];
        for (int s = 0; s < 2; s++) {
            Sim q; q.pl = p; q.from(g, 2000); q.m.c.trim_pitch = s ? -.5 : .5; q.env.n = 1; double pk = s ? 9 : -9;
            { Model m = q.m; Env e; for (int i = 0; i < 3; i++) m.step(q.v, Vec(), p.cg, e, 1000); de[s] = m.d_elev / D2R; }
            for (int i = 0; i < 250; i++) { q.step(.006); const double n = -q.acc.z; pk = s ? std::min(pk, n) : std::max(pk, n); } nz[s] = pk;
        }
        const double k = feel::deg_per_lb(kt);
        say("   %3.0f        %6.1f / %5.1f                %6.1f / %5.1f              | %6.2f / %6.2f\n", kt, de[0], de[1], -de[0] / k, de[1] / k, nz[0], nz[1]);
        if (kt <= 150) worst_lb = std::max(worst_lb, std::max(std::fabs(-de[0] / k - 20), std::fabs(de[1] / k - 20))); worst_g = std::max(worst_g, nz[0]);
    }
    row("scarto massimo dalle 20 lb sotto 150 KIAS, lb", worst_lb, 0, 6, "[ND 4-1]");
    row("g massimi col solo trim tutto su, a qualunque velocita'", worst_g, 1, 6.5, "[20 lb a 4.2-4.5 lb/g: MIL-STD-1797A fig. 102]");

    say("\n== 3. BARRA CONTRO VELOCITA', trim fatto a 190 kt, manetta fissa [ND 4-2: salendo di velocita' lo sforzo 'nose-up' cresce in fretta]\n   libbre (+ = tirare):");
    { Conf c; c.kt = 190; const Plane p = plane(10000); const Eq g = hands_off(c, p, true); c.thr[0] = c.thr[1] = g.thr; double last = 0, mono = 0;
      for (double kt : {110., 130., 150., 170., 190., 210., 230., 260., 300., 350.}) {
          Conf d = c; d.kt = kt; const Eq e = trim(d, p, false); Model m = g.m; Env en; const double al = e.alpha, V = kt * KT; (void)al;
          m.c.pitch = 0; for (int i = 0; i < 3; i++) m.step(Vec(V * std::cos(e.alpha), 0, V * std::sin(e.alpha)), Vec(), p.cg, en, 1000);
          const double lb = (m.d_elev - e.m.d_elev) / D2R / feel::deg_per_lb(kt); say("  %.0f kt %+.1f", kt, lb); if (kt > 110) mono = std::max(mono, lb - last); last = lb; }
      say("\n"); row("libbre: la curva non deve mai risalire (stabile a ogni passo)", mono, -99, .05, "[ND 4-2, 4-3]"); }

    say("\n== 4. SFORZO PER g, 9700 lb s.l.m.: flap, baricentro, quota [ND 4-2: 'somewhat high below 140 KIAS with flaps up', flap 20 lo riducono]. libbre in piu' per 1.5 g in richiamata stabilizzata\n");
    auto lbg = [&](double kt, double fl, double cgp, double lb, double ft) {      // q stabilizzata di una richiamata a 1.5 g
        Conf c; c.kt = kt; c.flap = fl; c.rho = rho_ft(ft); const Plane p = plane(lb, cgp); const Eq g = hands_off(c, p, true); if (!g.ok) return -1.;
        double lo = 0, hi = 1; for (int it = 0; it < 30; it++) { const double x = .5 * (lo + hi); Model m = g.m; m.c.pitch = x; const double V = g.res.V, q = .5 * G / V; double al = g.alpha; Env e; e.rho = c.rho; e.n = 1.5; Result r;
            for (int j = 0; j < 60; j++) { const Vec w(0, q, 0); for (int k = 0; k < 2; k++) r = m.step(Vec(V * std::cos(al), 0, V * std::sin(al)), w, p.cg, e, 1000); const double n = -r.F.z / (p.m * G); al += clampd((1.5 * std::cos(g.theta) - n) * .02, -.01, .01); }
            (r.M.y < 0 ? lo : hi) = x; }
        return .5 * (lo + hi) * feel::HAND / .5; };
    say("   kt      flap 0  flap 20  flap 40 | cg 19%%   28.5%% | 13000 lb | 15000 ft\n");
    double hb = 0, f20 = 0;
    for (double kt : {100., 120., 140., 160., 200., 250.}) {
        const double a = lbg(kt, 0, 25.5, 9700, 0), b = kt <= 160 ? lbg(kt, 20, 25.5, 9700, 0) : -1, d = kt <= 130 ? lbg(kt, 40, 25.5, 9700, 0) : -1;
        say("   %3.0f     %6.1f  %6.1f   %6.1f | %6.1f  %6.1f | %6.1f | %6.1f\n", kt, a, b, d, lbg(kt, 0, 19, 9700, 0), lbg(kt, 0, 28.5, 9700, 0), lbg(kt, 0, 25.5, 13000, 0), lbg(kt, 0, 25.5, 9700, 15000));
        if (kt == 120) { hb = a; f20 = b; } }
    row("120 kt: flap 20 contro flap 0, rapporto degli sforzi per g", f20 / std::max(hb, .1), .3, .97, "[ND 4-2: flap 20 riducono lo sforzo]");

    say("\n== 5. ROLLIO A BARRA PIENA. ND 4-3: 128 gradi/s ad alta velocita'; NA 4-2: 200 kt a carico esterno massimo, circa 55 gradi in 1 s; imbardata contraria sotto 140-150, favorevole sopra 160\n");
    say("   lb     kt  flap | gradi/s a regime  gradi in 1 s  tempo al 63%% | derapata massima (+ = prua contro il rollio) entro 60 gradi | g in un giro, g laterali\n");
    double r200 = 0, adv130 = 0, fav180 = 0, ss250 = 0, ss300 = 0, ay300 = 0;
    struct Rl { double lb, kt, fl, ixx; };
    for (Rl s : std::vector<Rl>{{10000, 80, 20, 0}, {10000, 100, 0, 0}, {10000, 130, 0, 0}, {10000, 150, 0, 0}, {10000, 180, 0, 0}, {10000, 200, 0, 0}, {10000, 250, 0, 0}, {10000, 300, 0, 0}, {10000, 350, 0, 0}, {14400, 200, 0, 0}, {14400, 200, 0, 5000}}) {
        Conf c; c.kt = s.kt; c.flap = s.fl; const Plane p = plane(s.lb, 26.5, s.ixx); const bool lev = s.kt < 250; if (!lev) c.thr[0] = c.thr[1] = 1; const Eq g = hands_off(c, p, lev);
        Sim q; q.pl = p; q.from(g, 2500); q.m.c.roll = 1; const double ramp = s.lb > 14000 ? .25 : 0; double ang = 0, a1 = 0, pk = 0, be = 0, ay = 0, yawd = 0, nlo = 9, nhi = -9, t63 = 0; bool seen60 = false;
        std::vector<double> pr; for (int i = 0; i < 700; i++) { if (ramp > 0) q.m.c.roll = std::min(i * .006 / ramp, 1.0); q.step(.006); ang += q.w.x * .006 / D2R; pr.push_back(q.w.x / D2R); if (i == 166) a1 = ang; pk = std::max(pk, q.w.x / D2R); if (ang < 360) ay = std::max(ay, std::fabs(q.acc.y));
            const double b = std::asin(q.v.y / std::sqrt(q.v.x * q.v.x + q.v.y * q.v.y + q.v.z * q.v.z)) / D2R; if (ang < 60) { if (std::fabs(b) > std::fabs(be)) be = b; yawd = q.psi / D2R; } if (ang < 360) { nlo = std::min(nlo, -q.acc.z); nhi = std::max(nhi, -q.acc.z); } }
        const double ss = pr[(size_t)std::min(1.5 / .006, 699.)]; for (size_t i = 0; i < pr.size(); i++) if (pr[i] > .632 * ss) { t63 = i * .006; break; }
        say("   %5.0f %3.0f %3.0f%s | %7.0f  %12.0f  %12.2f    | %7.1f          | %5.2f .. %5.2f  %5.2f\n", s.lb, s.kt, s.fl, s.ixx ? " Ixx+5000" : "", ss, a1, t63, be, nlo, nhi, ay); (void)yawd;
        if (s.kt == 200 && s.ixx) r200 = a1; if (s.kt == 130) adv130 = be; if (s.kt == 180) fav180 = be; if (s.kt == 250) ss250 = ss; if (s.kt == 300) { ss300 = ss; ay300 = ay; } (void)seen60; }
    row("200 kt a 14400 lb, barra a fondo in 0.25 s: gradi in 1 s", r200, 40, 70, "[NA 4-2: circa 55]");
    row("130 kt: derapata nei primi 60 gradi (+ = imbardata contraria)", adv130, .1, 15, "[ND 4-2, 4-3: contraria sotto 140-150]");
    row("180 kt: derapata nei primi 60 gradi (- = imbardata favorevole)", fav180, -15, -.1, "[ND 4-3: favorevole sopra 160]");

#ifdef OV10_VARIANT_A
    row("250 kt: gradi/s a regime", ss250, 160, 210, "[NA 4-3: 'in excess of 160']"); row("300 kt: gradi/s a regime", ss300, 180, 205, "[NA 4-3: vicino a 200 da 300 KIAS]");
#else
    row("250 kt: gradi/s a regime", ss250, 115, 141, "[ND 4-3: 128, +-10%]"); row("300 kt: gradi/s a regime", ss300, 115, 141, "[ND 4-3: 128, +-10%]");
#endif
    defect("300 kt: g laterali in un rollio a barra piena", ay300, .1, .6, .1, .75, "[NA 4-3: fino a 0.5]");

    say("\n== 6. CURVA DELLA BARRA LATERALE: velocita' di rollio a regime per corsa (zona morta?), 150 kt\n   corsa:");
    { Conf c; c.kt = 150; const Plane p = plane(10000); const Eq g = hands_off(c, p, true); double prev = 0;
      for (int k = 0; k <= 20; k++) { const double x = k / 20.; Model m = g.m; m.c.roll = x; m.c.trim_roll = 0; double lo = 0, hi = 4; Env e; for (int it = 0; it < 40; it++) { const double w = .5 * (lo + hi); Model n = m; Result r; for (int j = 0; j < 2; j++) r = n.step(Vec(g.res.V * std::cos(g.alpha), 0, g.res.V * std::sin(g.alpha)), Vec(w, 0, 0), p.cg, e, 1000); (r.M.x > 0 ? lo : hi) = w; }
          const double w = .5 * (lo + hi) / D2R; say(" %.2f:%.0f(%+.1f)", x, w, w - prev); prev = w; } say("\n"); }

    say("\n== 7. TIMONE A FONDO CORSA, tenuto 3 s, ali tenute livellate con la barra. Pedaliera senza alette [ND 4-2]: i pedali li muove solo la gamba\n");
    say("   kt    timone gradi | derapata massima  accelerazione laterale g | momento di cerniera STIMATO, lb sul pedale\n"); double full = 0, ay350 = 0;
    for (double kt : {80., 100., 130., 160., 200., 250., 300., 350.}) {
        Conf c; c.kt = kt; const Plane p = plane(10000); const bool lev = kt < 250; if (!lev) c.thr[0] = c.thr[1] = 1; const Eq g = hands_off(c, p, lev); Sim q; q.pl = p; q.from(g, 2500); q.m.c.yaw = 1; double b = 0, ay = 0;
        for (int i = 0; i < 500; i++) { q.m.c.roll = clampd(-2 * q.phi - q.w.x, -1, 1); q.step(.006); b = std::max(b, std::fabs(std::atan2(q.v.y, q.v.x)) / D2R); ay = std::max(ay, std::fabs(q.acc.y)); }
        const double qpsf = .5 * RHO0 * kt * kt * KT * KT / 47.88, lbdeg = 2 * qpsf * 11.16 * 1.67 * .006 * 1.6; say("   %3.0f      %5.1f      | %7.1f           %7.2f            | %6.0f\n", kt, q.m.d_rud / D2R, b, ay, lbdeg * std::fabs(q.m.d_rud) / D2R); if (kt == 100) full = q.m.d_rud / D2R; if (kt == 350) ay350 = ay; }
    row("100 kt: timone a fondo pedale, gradi", full, 24.9, 25.1, "[velocita' minima di controllo: ND 4-8 la vuole a pedale tutto dentro]"); row("350 kt: g laterali a fondo pedale", ay350, .1, 1.5, "[pedaliera senza alette ne' servo, ND 4-2; soglia STIMA, col timone libero erano 5.8]");

    say("\n== 8. ENERGIA A MOTORI SPENTI (eliche ferme in bandiera): potenza delle forze aerodinamiche, F.v + M.w, su 200000 stati a caso: mai positiva\n");
    { Noise rn; rn.s = 7; int pos = 0; double worst = -9; char wt[200] = ""; auto U = [&](double a, double b) { return a + (b - a) * .5 * (rn.pm() + 1); };
      for (int i = 0; i < 200000; i++) {
          Conf c; c.run[0] = c.run[1] = false; c.flap = U(0, 40); c.gear = i & 1; Model m = make(c); for (int k = 0; k < 2; k++) m.e[k].feather = 1; m.c.pitch = U(-1, 1); m.c.roll = U(-1, 1); m.c.yaw = U(-1, 1); m.c.trim_pitch = U(-.5, .5);
          const double V = U(20, 180), al = U(-PI, PI) * (i % 3 ? .12 : 1), be = U(-1.5, 1.5) * (i % 3 ? .3 : 1), kw = std::min(V / 60, 1.0); const Vec v(V * std::cos(al) * std::cos(be), V * std::sin(be), V * std::sin(al) * std::cos(be)), w(U(-2, 2) * kw, U(-.5, .5) * kw, U(-.7, .7) * kw);
          Env e; Result r; for (int k = 0; k < 3; k++) r = m.step(v, w, Vec(.032, 0, -.045), e, 1000); const double P = r.F.x * v.x + r.F.y * v.y + r.F.z * v.z + r.M.x * w.x + r.M.y * w.y + r.M.z * w.z, x = P / (.5 * RHO0 * V * V * V * geo::S);
          if (x > 0) pos++; if (x > worst) { worst = x; snprintf(wt, 200, "V %.0f m/s alfa %.0f beta %.0f p %.2f q %.2f r %.2f flap %.0f barra %.2f %.2f %.2f", V, al / D2R, be / D2R, w.x, w.y, w.z, c.flap, m.c.pitch, m.c.roll, m.c.yaw); } }
      say("   stati con potenza positiva: %d su 200000; il peggiore, come coefficiente: %.4f a %s\n", pos, worst, wt); row("coefficiente di potenza peggiore (negativo = perde energia)", worst, -9, 0, "[fisica: un aliante non guadagna energia dall'aria ferma]"); }
    { double worst = -9; Noise rn; rn.s = 3;       // volo intero con comandi a caso
      for (int run = 0; run < 40; run++) { Conf c; c.kt = 100 + 5 * run; c.run[0] = c.run[1] = false; c.flap = run % 3 * 20.; const Plane p = plane(10000); Sim q; q.pl = p; q.m = make(c); for (int k = 0; k < 2; k++) q.m.e[k].feather = 1; q.alt = 6000; q.v = Vec(c.kt * KT, 0, 3); double E0 = 1e99, x = 0, y = 0, z = 0;
          for (int i = 0; i < 10000; i++) { if (i % 150 == 0) { x = rn.pm(); y = rn.pm(); z = rn.pm(); } q.m.c.pitch = x; q.m.c.roll = y; q.m.c.yaw = z; q.step(.006);
              const double E = .5 * p.m * (q.v.x * q.v.x + q.v.y * q.v.y + q.v.z * q.v.z) + .5 * (p.Ixx * q.w.x * q.w.x + p.Iyy * q.w.y * q.w.y + p.Izz * q.w.z * q.w.z) - p.Ixz * q.w.x * q.w.z + p.m * G * q.alt; if (i % 50 == 0) { if (E0 < 1e98) worst = std::max(worst, (E - E0) / (p.m * G) / .3); E0 = E; } if (q.alt < 500) break; } }
      row("60 s di manovre a caso, motori spenti: guadagno massimo di quota-energia, m/s", worst, -99, .3, "[fisica; 0.3 = errore di integrazione]"); }

    say("\n== 9. SIMMETRIA: stato specchiato, forze specchiate (20000 stati, aereo intero, manette uguali)\n");
    { Noise rn; rn.s = 11; double w0 = 0; auto U = [&](double a, double b) { return a + (b - a) * .5 * (rn.pm() + 1); };
      for (int i = 0; i < 20000; i++) { Conf c; c.thr[0] = c.thr[1] = U(0, 1); c.flap = U(0, 40); Model a = make(c), b; a.c.pitch = U(-1, 1); a.c.yaw_damper = true; b = a; const double r = U(-1, 1), y = U(-1, 1), V = U(30, 180), al = U(-.3, .5), be = U(-.4, .4), P = U(-2, 2), Q = U(-.5, .5), R = U(-.6, .6);
          a.c.roll = r; b.c.roll = -r; a.c.yaw = y; b.c.yaw = -y; const Vec v(V * std::cos(al), V * be, V * std::sin(al)); Env e; Result x, z; const Vec cg(.032, 0, -.045); for (int k = 0; k < 2; k++) { x = a.step(v, Vec(P, Q, R), cg, e, .01); z = b.step(Vec(v.x, -v.y, v.z), Vec(-P, Q, -R), cg, e, .01); }
          const double s = .5 * RHO0 * V * V * geo::S; w0 = std::max({w0, std::fabs(x.F.x - z.F.x) / s, std::fabs(x.F.y + z.F.y) / s, std::fabs(x.F.z - z.F.z) / s, std::fabs(x.M.x + z.M.x) / s, std::fabs(x.M.y - z.M.y) / s, std::fabs(x.M.z + z.M.z) / s}); }
      row("differenza massima, parti per milione", w0 * 1e6, 0, 1, ""); }

    say("\n== 10. SALTI: ogni coefficiente contro ogni variabile, a passi di un millesimo di corsa; si stampa il salto piu' grande diviso il salto mediano dello stesso tratto\n");
    { const char* NM[] = {"alfa -25..35", "derapata -30..30", "kt 60..350", "barra beccheggio", "barra laterale", "pedale", "flap 0..40", "carrello 0..1", "manetta", "rollio rad/s", "imbardata rad/s"}; double tot = 0;
      for (int var = 0; var < 11; var++) for (int cs = 0; cs < 3; cs++) {
          std::vector<double> d[6]; Result pr; bool has = false; double at[6] = {}, big[6] = {};
          for (int i = 0; i <= 2000; i++) { const double x = i / 2000.; double al = cs == 1 ? .2 : .06, be = 0, kt = cs == 2 ? 220 : 110; Conf c; c.thr[0] = c.thr[1] = .4; c.flap = cs == 1 ? 20 : 0; Vec w; double pi = 0, ro = 0, ya = 0;
              switch (var) { case 0: al = (-25 + 60 * x) * D2R; break; case 1: be = (-30 + 60 * x) * D2R; break; case 2: kt = 60 + 290 * x; break; case 3: pi = -1 + 2 * x; break; case 4: ro = -1 + 2 * x; break; case 5: ya = -1 + 2 * x; break; case 6: c.flap = 40 * x; break; case 7: c.gear = x; break; case 8: c.thr[0] = c.thr[1] = x; break; case 9: w.x = -2 + 4 * x; break; case 10: w.z = -1 + 2 * x; }
              Model m = make(c); m.c.hyd_power = false; m.c.gear_down = false; m.c.pitch = pi; m.c.roll = ro; m.c.yaw = ya; m.c.yaw_damper = true; const double V = kt * KT; const Vec v(V * std::cos(al) * std::cos(be), V * std::sin(be), V * std::sin(al) * std::cos(be)); Env e; Result r; m.elev_set = false;
              for (int k = 0; k < 2; k++) r = m.step(v, w, Vec(.032, 0, -.045), e, k ? 1e-9 : 100);       // senza idraulica: carrello e flap fermi dove sono
              const double s = .5 * RHO0 * V * V * geo::S; Result n; n.F = r.F * (1 / s); n.M = r.M * (1 / (s * geo::C));
              if (has) { const double q[6] = {n.F.x - pr.F.x, n.F.y - pr.F.y, n.F.z - pr.F.z, n.M.x - pr.M.x, n.M.y - pr.M.y, n.M.z - pr.M.z}; for (int j = 0; j < 6; j++) { const double z = std::fabs(q[j]); d[j].push_back(z); if (z > big[j]) { big[j] = z; at[j] = x; } } }
              pr = n; has = true; }
          for (int j = 0; j < 6; j++) { std::vector<double> t = d[j]; std::sort(t.begin(), t.end()); const double hi = t[t.size() * 98 / 100], jump = big[j]; if (jump > 2e-3 && jump > 4 * std::max(hi, 1e-5)) { static const char* CN[] = {"CX", "CY", "CZ", "Cl", "Cm", "Cn"}; say("   SALTO %s, caso %d: %s di %.4f a %.3f della corsa (98%% dei passi sotto %.5f)\n", NM[var], cs, CN[j], jump, at[j], hi); tot++; } } }
      row("salti trovati", tot, 0, 0, ""); }

    say("\n== 11. PASSO DI TEMPO: stessa manovra (raddoppio di equilibratore, rollio, pedale, smorzatore acceso) a 0.006, 0.02, 0.05 s contro 0.001; fisica integrata a 0.001 in tutti i casi\n");
    for (double kt : {100., 190., 330.}) { double ref[4] = {};
        for (double dt : {.001, .006, .02, .05}) { Conf c; c.kt = kt; const Plane p = plane(10000); const bool lev = kt < 250; if (!lev) c.thr[0] = c.thr[1] = 1; const Eq g = hands_off(c, p, lev); Sim q; q.pl = p; q.from(g, 2000); q.m.c.yaw_damper = true; Model held = q.m; const int n = (int)std::lround(dt / .001); double pk = 0, pp = 0;
            for (int i = 0; i < 6000; i++) { const double t = i * .001; if (i % n == 0) { q.m.c.pitch = t < .5 ? .25 : t < 1 ? -.25 : 0; q.m.c.roll = t > 1.5 && t < 2.2 ? .7 : 0; q.m.c.yaw = t > 3 && t < 3.5 ? .3 : 0; q.env.n += (-q.m.out.F.z / (p.m * G) - q.env.n) * std::min(dt / .3, 1.); q.m.step(q.v, q.w, p.cg, q.env, dt); }
                const Vec F = q.m.out.F, M = q.m.out.M; const Vec a = F * (1 / p.m) + gravity(q.theta, q.phi) - cross(q.w, q.v), h(p.Ixx * q.w.x - p.Ixz * q.w.z, p.Iyy * q.w.y, p.Izz * q.w.z - p.Ixz * q.w.x), m = M - cross(q.w, h); const double det = p.Ixx * p.Izz - p.Ixz * p.Ixz, h1 = .001;
                q.v += a * h1; q.w += Vec((p.Izz * m.x + p.Ixz * m.z) / det, m.y / p.Iyy, (p.Ixz * m.x + p.Ixx * m.z) / det) * h1; q.phi += h1 * (q.w.x + std::tan(q.theta) * (q.w.y * std::sin(q.phi) + q.w.z * std::cos(q.phi))); q.theta += h1 * (q.w.y * std::cos(q.phi) - q.w.z * std::sin(q.phi)); pk = std::max(pk, -F.z / (p.m * G)); pp = std::max(pp, std::fabs(q.w.x) / D2R); }
            const double o[4] = {pk, pp, q.phi / D2R, q.theta / D2R}; if (n == 1) memcpy(ref, o, sizeof ref); say("   %3.0f kt dt %.3f: g massimi %.3f (%+.3f)  rollio massimo %.1f (%+.1f)  dopo 6 s inclinazione %.1f (%+.1f) assetto %.1f (%+.1f)\n", kt, dt, o[0], o[0] - ref[0], o[1], o[1] - ref[1], o[2], o[2] - ref[2], o[3], o[3] - ref[3]);
            if (n == 6) row("0.006 s: scarto di inclinazione dopo 6 s, gradi", std::fabs(o[2] - ref[2]), 0, 3, ""); if (n == 50) row("0.05 s: g massimi, scarto", std::fabs(o[0] - ref[0]), 0, .6, "[8 volte il passo di DCS: basta che non diverga]"); } }

    say("\n== 12. OLTRE I LIMITI DI CARRELLO E FLAP [ND 1-62: 158 KIAS carrello e flap 20, 130 flap 40]: che cosa sente l'aereo\n");
    for (double kt : {130., 158., 200., 250., 300.}) { Conf c; c.kt = kt; const Plane p = plane(10000); Conf a = c; a.flap = 40; a.gear = 1; const Eq g = hands_off(a, p, false); const Eq l = hands_off(c, p, false); say("   %3.0f kt, flap 40 e carrello: rampa %.0f gradi al minimo, equilibratore %.1f (pulito %.1f), alfa della corda %.1f; pressione dinamica %.2f volte quella a 130 kt %s\n", kt, g.gam / D2R, elev_deg(g), elev_deg(l), g.alpha / D2R, kt * kt / 16900, g.ok ? "" : "NESSUN EQUILIBRIO"); }

    say("   Flap lasciati giu' mentre la velocita' sale di 2 kt/s: velocita' a cui cede un flap esterno, KIAS:"); { double v40 = 0, v20 = 0;
      for (double fl : {20., 40.}) { FlapOver f; Dice d; const double cell[2] = {1, 1}; double k = 100; while (k < 400 && f.step(k, fl, cell, false, d, .006) < 0) k += .012; say(" %.0f gradi %.0f", fl, k); (fl > 30 ? v40 : v20) = k; } say("\n");
      row("flap 20: rottura / velocita' limite", v20 / 158, 1.1, 1.3, "[1.5 di carico = 1.22 di velocita']"); row("flap 40: rottura / velocita' limite", v40 / 130, 1.1, 1.3, "[idem]");
      Conf c; c.kt = 165; c.flap = 40; const Plane p = plane(10000); Eq g = hands_off(c, p, false); Conf h = c; h.h.flap[1][1] = 0; Model m = make(h); m.flap = 40; const Vec v(g.res.V * std::cos(g.alpha), 0, g.res.V * std::sin(g.alpha)); Env e; double need = 9; for (int i = 0; i <= 100; i++) { m.c.roll = -i / 100.; Result r = m.step(v, Vec(), p.cg, e, 1000); if (r.M.x <= 0) { need = i / 100.; break; } }
      say("   flap esterno destro perso a 40 gradi e 165 kt: barra laterale per tenere le ali, corsa %.2f\n", need); }

    {   // oltre la velocita' limite: secondi a rapporto costante prima che si stacchi il primo pezzo; 99 = mai entro 60 s
        auto hold = [](double x, bool immortal, double& wear) { Overspeed o; Dice d; const double cell[3] = {1, 1, 1}; bool w; for (double t = 0; t < 60; t += .006) if (o.step(x, cell, immortal, d, .006, w) >= 0) { wear = o.wear; return t; } wear = o.wear; return 99.; };
        double w1, w2, w3, w4; const double t1 = hold(1.149, false, w1), t2 = hold(1.249, false, w2), t3 = hold(1.26, false, w3), t4 = hold(1.4, true, w4);
        row("1.149 volte il limite per 60 s: usura", w1 + (t1 < 99), 0, 0, "[MIL-A-8870: niente flutter fino a 1.15]"); row("1.249 volte per 60 s: usura, senza distacchi", w2 + (t2 < 99), .3, .5, "[STIMA]");
        row("1.26 volte: secondi al primo distacco", t3, 2, 8, "[STIMA: alcuni secondi]"); row("immortale a 1.4 volte: usura", w4 + (t4 < 99), 0, 0, ""); (void)w3;
        row("limite a 0, 10000 e 25000 ft: scarto massimo da 350, 332.5 e 315", std::fabs(vne(0) - 350) + std::fabs(vne(10000) - 332.5) + std::fabs(vne(25000) - 315), 0, 1e-9, "[ND 1-62, fig. 1-29]");
        row("scuotimento a 1.25 volte meno quello a 1.14", limit_shake(437.5, 0, 0, 0) - limit_shake(399, 0, 0, 0), .2, .3, "[STIMA]"); }

    say("\n== 13. CARICO DA UN LATO SOLO: 500 lb a 3.5 m (stazione alare), DI 20. Barra laterale per volare diritti; sotto lo stallo del comando non si tiene. Trim laterale: 5 lb [ND 4-2]\n");
    for (double kt : {85., 100., 120., 150., 200., 250.}) { Conf c; c.kt = kt; Plane p = plane(10500); p.cg.y = 500. * 3.5 / 10500; const Eq g = trim(c, p, true); say("   %3.0f kt: barra %.2f pedale %.2f derapata %.1f%s\n", kt, g.r, g.y, g.beta / D2R, g.ok ? "" : "  NON SI TIENE"); }

    say("\n== 14. RISPOSTA A UNO SCALINO DELLA BARRA in un passo di 6 ms: accelerazione angolare subito dopo, frazione del valore finale\n");
    { Conf c; c.kt = 200; const Plane p = plane(10000); const Eq g = hands_off(c, p, true); for (int ax = 0; ax < 3; ax++) { Model m = g.m; (ax == 0 ? m.c.pitch : ax == 1 ? m.c.roll : m.c.yaw) = .5; const Vec v(g.res.V * std::cos(g.alpha), 0, g.res.V * std::sin(g.alpha)); Env e; Result r = m.step(v, Vec(), p.cg, e, .006); const double a = ax == 0 ? r.M.y : ax == 1 ? r.M.x : r.M.z; double b = 0; for (int i = 0; i < 300; i++) { r = m.step(v, Vec(), p.cg, e, .006); b = ax == 0 ? r.M.y : ax == 1 ? r.M.x : r.M.z; }
          say("   %s: %.0f%% al primo passo\n", ax == 0 ? "equilibratore" : ax == 1 ? "alettoni e diruttori" : "timoni", 100 * a / b); if (ax) row(ax == 1 ? "alettoni: quota della forza che arriva nel primo passo, %" : "timoni: quota della forza che arriva nel primo passo, %", 100 * a / b, 0, 60, "[una superficie e una gamba hanno massa: NA 4-3, 55 gradi in 1 s]"); } }
    say("\n== 15. ALLEGGERIMENTO DELLO SFORZO PRIMA DELLO STALLO [ND 4-3: 'stick force lightening ... regardless of flap or power']. Libbre per tenere 1 g rallentando, trim a 1.4 Vs, minimo\n");
    for (double fl : {0., 20., 40.}) { const Plane p = plane(10000); const double vs = fl < 10 ? 84 : fl < 30 ? 74 : 68; Conf c; c.flap = fl; c.kt = 1.4 * vs; const Eq g = hands_off(c, p, false); say("   flap %2.0f:", fl);
      for (double k : {1.4, 1.3, 1.2, 1.15, 1.1, 1.06, 1.03, 1.01}) { Conf d = c; d.kt = k * vs; const Eq e = trim(d, p, false); Model m = g.m; Env en; const double V = d.kt * KT; for (int i = 0; i < 3; i++) m.step(Vec(V * std::cos(e.alpha), 0, V * std::sin(e.alpha)), Vec(), p.cg, en, 1000); say("  %.2f Vs %+.1f%s", k, (m.d_elev - e.m.d_elev) / D2R / feel::deg_per_lb(d.kt), e.ok ? "" : "?"); } say("\n"); }

    say("\n== 16. PICCHIATA a potenza militare da 15000 ft, muso a 60 gradi, barra tenuta: velocita' raggiunta [ND 4-2: da oltre 12000 ft si arriva vicino al limite, 350 KIAS]\n   ");
    { Conf c; c.kt = 140; c.rho = rho_ft(15000); const Plane p = plane(10000); Eq g = hands_off(c, p, true); if (!g.ok) say("(nessun equilibrio di partenza) "); Sim q; q.pl = p; q.from(g, 15000 * .3048); for (int k = 0; k < 2; k++) q.m.c.throttle[k] = 1; double top = 0; for (int i = 0; i < 12000 && q.alt > 600; i++) { q.env.rho = rho_ft(q.alt / .3048); q.m.c.pitch = clampd(.03 * (-60 - q.theta / D2R) - .5 * q.w.y, -.4, .4); q.m.c.roll = clampd(-q.phi - .3 * q.w.x, -1, 1); q.step(.006); top = std::max(top, q.keas()); if (i % 800 == 0) say("%.0f ft %.0f kt  ", q.alt / .3048, q.keas()); }
      say("\n"); defect("velocita' massima in picchiata, KEAS", top, 330, 460, 330, 475, "[ND 4-2: 'near design limit'; il tetto e' STIMA, da 402 KIAS in su si rompe]"); }
    say("\n== 17. IL TRIM BASTA? Libbre di trim per volare a mani ferme (+ = a cabrare); disponibili 20 [ND 4-1]. Coppie: livellato, minimo\n");
    { double worst = 0; for (double lb : {9000., 14000.}) for (double cgp : {19., 26.5, 28.5}) for (double fl : {0., 20., 40.}) { const Plane p = plane(lb, cgp); say("   %5.0f lb cg %4.1f flap %2.0f:", lb, cgp, fl);
        const double vs = (fl < 10 ? 84 : fl < 30 ? 74 : 68) * std::sqrt(lb / 10000), lo = 1.2 * vs, top = fl < 10 ? 230 : fl < 30 ? 158 : 130;
        for (int j = 0; j <= 4; j++) for (int idle = 0; idle < 2; idle++) { Conf c; c.kt = lo + (top - lo) * j / 4; c.flap = fl; c.gear = fl > 10 ? 1 : 0; const Eq e = trim(c, p, idle == 0); if (!e.ok) { say("     --"); continue; } const double f = -e.m.d_elev / D2R / feel::deg_per_lb(c.kt); say(" %+6.1f", f); if (std::fabs(f) > std::fabs(worst)) worst = f; } say("   (da %.0f a %.0f kt)\n", lo, top); }
      say("   caso peggiore %.1f lb. Senza criterio: ND 4-1 dice quanto trim c'e', non che basti sempre; quel che manca lo tiene la mano\n", worst); }
    printf("\n== CRITERI: %d, difetti noti %d, fuori %d\n", total, known, bad);
    return bad ? 1 : 0;
}
