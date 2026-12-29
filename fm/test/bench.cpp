// Banco di prova del modello di volo: confronta il nucleo fisico con i dati reali dell'OV-10A.
// Compilare con fm/test.ps1. Non dipende da DCS.
// Ogni confronto con tolleranza passa da chk(): "NO" nella riga e codice d'uscita 1 se qualcuno esce.
#include <cstdio>
#include <vector>
#ifdef OV10_CORE_T
#include "core_t.h"      // copia a costanti modificabili: tunable.py
#else
#include "../src/ov10_core.h"
#endif
#include "../src/ov10_airdata.h"
#include "../src/ov10_ground.h"
#include "../src/ov10_cues.h"
using namespace ov10;

struct Cond { double m, rho, flap, gear, thr_l, thr_r; bool run_l = true, run_r = true; double n = 1; };
const Vec CG(0.032, 0.0, -0.045);     // vuoto: 26.1% della corda e WP 10.48 [NR70H-570], come entry.lua
const double G = 9.80665;

static bool g_tol = false;  // a poca manetta: leve di condizione su T.O./LAND (avvicinamento) invece che NORMAL FLIGHT (crociera, discesa, stallo)
static double g_di = 0;      // indice di resistenza dei carichi usato da eval()
static int n_chk = 0, n_bad = 0;
// confronto con tolleranza: ritorna il segno da stampare accanto al valore
static const char* chk(double v, double lo, double hi) { n_chk++; if (v >= lo && v <= hi) return " "; n_bad++; return "NO"; }
static const char* near_(double v, double ref, double tol) { return ref == 0 ? " " : chk(v, ref - tol, ref + tol); }

static Result eval(const Cond& c, double V, double alpha, double pitch, double beta = 0, double roll = 0, double yaw = 0, Model* keep = nullptr) {
    Model m;
    for (int k = 0; k < 2; k++) { bool r = k == 0 ? c.run_l : c.run_r; m.e[k].running = r; m.e[k].rpm = r ? 1 : 0; m.c.condition[k] = r; }
    m.c.throttle[0] = c.thr_l; m.c.throttle[1] = c.thr_r;
    if (std::max(c.thr_l, c.thr_r) < eng::SPIN_LEVER) m.c.to_land[0] = m.c.to_land[1] = g_tol;
    m.c.flap_target = c.flap; m.c.gear_down = c.gear > 0.5; m.gear = c.gear; m.flap = c.flap;
    m.c.pitch = pitch; m.c.roll = roll; m.c.yaw = yaw; m.c.stores_di = g_di;
    Env env; env.rho = c.rho; env.n = c.n;
    Vec v(V * std::cos(alpha) * std::cos(beta), V * std::sin(beta), V * std::sin(alpha) * std::cos(beta));
    Result r;
    for (int i = 0; i < 3; i++) r = m.step(v, Vec(), CG, env, 1000.0);
    if (keep) *keep = m;
    return r;
}

// equilibrio longitudinale: trova alpha, barra e angolo di rampa. Ritorna false se non esiste (stallo)
static double g_yaw = 0, g_roll = 0;     // pedale e barra laterale usati negli equilibri (servono con un motore solo)
static bool trim(const Cond& c, double V, double& alpha, double& pitch, double& gamma) {
    alpha = 0.05; pitch = 0; gamma = 0;
    for (int it = 0; it < 60; it++) {
        auto res = [&](double a, double p, double g, double* f) {
            Result r = eval(c, V, a, p, 0, g_roll, g_yaw);
            double th = a + g;
            f[0] = (r.F.x - c.m * G * std::sin(th)) / (c.m * G);
            f[1] = (r.F.z + c.n * c.m * G * std::cos(th)) / (c.m * G);      // n = 1 in volo dritto
            f[2] = r.M.y / (c.m * G * geo::C);
        };
        double f0[3], fa[3], fp[3];
        res(alpha, pitch, gamma, f0);
        if (std::fabs(f0[0]) + std::fabs(f0[1]) + std::fabs(f0[2]) < 1e-7) return std::fabs(pitch) <= 1.0 && alpha < 0.45;
        const double h = 1e-4;
        res(alpha + h, pitch, gamma, fa); res(alpha, pitch + h, gamma, fp);
        // prima alpha e barra (f1, f2), poi gamma da f0
        double a11 = (fa[1] - f0[1]) / h, a12 = (fp[1] - f0[1]) / h, a21 = (fa[2] - f0[2]) / h, a22 = (fp[2] - f0[2]) / h;
        double det = a11 * a22 - a12 * a21;
        if (std::fabs(det) < 1e-12) return false;
        double da = (-f0[1] * a22 + f0[2] * a12) / det, dp = (-a11 * f0[2] + a21 * f0[1]) / det;
        alpha += clampd(da, -0.03, 0.03); pitch = clampd(pitch + clampd(dp, -0.2, 0.2), -1.5, 1.5);
        Result r = eval(c, V, alpha, pitch, 0, g_roll, g_yaw);
        gamma = std::asin(clampd(r.F.x / (c.m * G) , -0.9, 0.9)) - alpha;
        // F.x = m g sin(theta) -> theta = asin(Fx/mg)
        if (alpha > 0.6 || alpha < -0.3) return false;
    }
    return false;
}

static double stall_speed(Cond c) {       // velocita' minima con equilibrio a 1 g
    double lo = 20 * KT, hi = 140 * KT, a, p, g;
    for (int i = 0; i < 30; i++) { double mid = 0.5 * (lo + hi); if (trim(c, mid, a, p, g)) hi = mid; else lo = mid; }
    return hi / KT * std::sqrt(c.rho / RHO0);
}
static double roc(const Cond& c, double V) {
    double a, p, g;
    if (c.run_l && c.run_r) { g_yaw = 0; return trim(c, V, a, p, g) ? V * std::sin(g) : -1e9; }
    // un motore: ali livellate, derapata nulla, pedale e barra che annullano imbardata e rollio (resistenza di timoni, alettoni e diruttori compresa)
    g_yaw = c.run_l ? -0.3 : 0.3; g_roll = 0; bool ok = false;
    for (int it = 0; it < 8; it++) {
        ok = trim(c, V, a, p, g); if (!ok) break;
        const double h = 1e-3;
        Result f = eval(c, V, a, p, 0, g_roll, g_yaw), fr = eval(c, V, a, p, 0, g_roll + h, g_yaw), fy = eval(c, V, a, p, 0, g_roll, g_yaw + h);
        if (std::fabs(f.M.x) + std::fabs(f.M.z) < 10.0) break;
        double A = (fr.M.x - f.M.x) / h, B = (fy.M.x - f.M.x) / h, C = (fr.M.z - f.M.z) / h, D = (fy.M.z - f.M.z) / h, d = A * D - B * C;
        g_roll = clampd(g_roll + (-f.M.x * D + B * f.M.z) / d, -1, 1); g_yaw = clampd(g_yaw + (-A * f.M.z + C * f.M.x) / d, -1, 1);
    }
    ok = ok && std::fabs(g_yaw) < 0.999 && std::fabs(g_roll) < 0.999;
    double r = ok ? V * std::sin(g) : -1e9; g_yaw = g_roll = 0; return r;
}
static double vmax(const Cond& c) {
    double lo = 100 * KT, hi = 320 * KT;
    for (int i = 0; i < 40; i++) { double mid = 0.5 * (lo + hi); if (roc(c, mid) > 0) lo = mid; else hi = mid; }
    return lo / KT;
}
static void best_climb(const Cond& c, double& vbest, double& rbest) {
    rbest = -1e9;
    for (double k = 80; k <= 200; k += 2) { double r = roc(c, k * KT / std::sqrt(c.rho / RHO0)); if (r > rbest) { rbest = r; vbest = k; } }
}
static double rho_at(double ft) { double h = ft * 0.3048; return RHO0 * std::pow(1 - 2.25577e-5 * h, 4.2559); }
const double FPM = 196.85;
static double ceiling_ft(double lb, bool one, double step) {     // quota con 100 ft/min residui
    auto up = [&](double ft) {
        Cond c{lb * LB, rho_at(ft), 0, 0, 1, one ? 0.0 : 1.0}; c.run_r = !one;
        double vb, rb; best_climb(c, vb, rb); return rb * FPM >= 100;
    };
    double ft = 0;
    while (ft <= 40000 && up(ft)) ft += step;
    while (ft > 0 && !up(ft - 50)) ft -= 50;                     // al passo di 50: quello di 250 da solo leggeva fino a 250 ft in piu'
    return ft;
}


// ---------------------------------------------------------------- simulazione a 6 gradi di liberta'
struct Sim {
    Model m; Env env; double mass;
    Vec v, w; double phi = 0, theta = 0, psi = 0, alt = 1000;
    // inerzie [STIMA]: scalate dal YOV-10A della NASA TM X-62,320 (vedi OV-10D.lua)
    double Ixx = 15500, Iyy = 17500, Izz = 30500, Ixz = 2000;
    double t = 0;
    void init(const Cond& c, double V, double alpha, double pitch) {
        mass = c.m; env.rho = c.rho;
        for (int k = 0; k < 2; k++) { m.e[k].running = true; m.e[k].rpm = 1; m.c.throttle[k] = k ? c.thr_r : c.thr_l; m.e[k].frac = eng::IDLE + (1 - eng::IDLE) * m.c.throttle[k]; }
        m.c.flap_target = m.flap = c.flap; m.c.gear_down = c.gear > 0.5; m.gear = c.gear; m.c.pitch = pitch;
        v = Vec(V * std::cos(alpha), 0, V * std::sin(alpha)); theta = alpha;
    }
    void step(double dt) {
        env.n += (-m.out.F.z / (mass * G) - env.n) * std::min(dt / 0.3, 1.0);        // come in ov10_fm.cpp
        Result r = m.step(v, w, CG, env, dt);
        double sp = std::sin(phi), cp = std::cos(phi), st = std::sin(theta), ct = std::cos(theta);
        Vec g(-G * st, G * ct * sp, G * ct * cp);
        Vec a = r.F * (1.0 / mass) + g - cross(w, v);
        Vec h(Ixx * w.x - Ixz * w.z, Iyy * w.y, Izz * w.z - Ixz * w.x);
        Vec rhs = r.M - cross(w, h);
        double det = Ixx * Izz - Ixz * Ixz;
        Vec wd((Izz * rhs.x + Ixz * rhs.z) / det, rhs.y / Iyy, (Ixz * rhs.x + Ixx * rhs.z) / det);
        v += a * dt; w += wd * dt;
        phi += (w.x + (w.y * sp + w.z * cp) * st / ct) * dt;
        theta += (w.y * cp - w.z * sp) * dt;
        psi += (w.y * sp + w.z * cp) / ct * dt;
        alt += (v.x * st - v.y * sp * ct - v.z * cp * ct) * dt;
        t += dt;
    }
    double kias() const { return std::sqrt(v.x * v.x + v.y * v.y + v.z * v.z) * std::sqrt(env.rho / RHO0) / KT; }
};

// ---------------------------------------------------------------- corse a terra, bandiera, derapate
const double MU_ROLL = 0.025;        // come wheel_roll_friction_factor in Suspension.lua
static Model ground_model(double flap, double lever, double frac) {
    Model m;
    for (int k = 0; k < 2; k++) { m.e[k].running = true; m.e[k].rpm = 1; m.e[k].frac = frac; m.c.throttle[k] = lever; }
    m.c.flap_target = m.flap = flap; m.gear = 1; m.c.ground = true;
    return m;
}
// decollo: motori gia' a potenza militare, un grado di liberta', assetto a terra (corda parallela al suolo [NR70H-570: linea statica 3 gradi]). Piedi
static double takeoff_run(double lb, double flap, double kias) {
    Model m = ground_model(flap, 1, 1);
    Env env; env.h_wing = 2.45;
    const double mass = lb * LB, dt = 0.01, vend = cas_from_ias(kias) * KT;
    double V = 0, x = 0;
    for (double t = 0; V < vend && t < 120; t += dt) {
        Result r = m.step(Vec(V, 0, 0), Vec(), CG, env, dt);
        V += (r.F.x - MU_ROLL * std::max(mass * G + r.F.z, 0.0)) / mass * dt; x += V * dt;
    }
    return x / 0.3048;
}
// atterraggio: contatto alla velocita' del diagramma, manetta a GROUND IDLE, dopo LAND_DELAY freni e GROUND START; inversione piena solo sotto i 100 KIAS [ND 1-62]. Piedi
const double LAND_DELAY = 2.0;       // s fra il contatto e freni/inversione [STIMA: reazione del pilota e muso giu']
const double LAND_BRAKE = 20000.0;   // N, frenata usata nel confronto [STIMA: circa tre quarti dei 27.4 kN che danno le coppie di Suspension.lua]
static double landing_run(double lb, double flap, double kias, bool reverse, double brake) {
    Model m = ground_model(flap, 0, eng::IDLE);
    Env env; env.h_wing = 2.45;
    const double mass = lb * LB, dt = 0.01;
    double V = cas_from_ias(kias) * KT, x = 0;
    for (double t = 0; V > 0.3 && t < 200; t += dt) {
        if (t > LAND_DELAY && reverse) { m.c.reverse = true; m.c.throttle[0] = m.c.throttle[1] = V < cas_from_ias(100) * KT ? 1 : 0; }
        Result r = m.step(Vec(V, 0, 0), Vec(), CG, env, dt);
        const double N = std::max(mass * G + r.F.z, 0.0), b = t > LAND_DELAY ? std::min(brake, 0.65 * 0.8 * N) : 0.0;   // 0.8: quota di peso sulle principali
        V += (r.F.x - MU_ROLL * N - b) / mass * dt; x += V * dt;
    }
    return x / 0.3048;
}
static void level(Cond& c, double V, double& a, double& p, double& g) {      // manetta per il volo livellato
    double lo = 0, hi = 1;
    for (int i = 0; i < 30; i++) { c.thr_l = c.thr_r = 0.5 * (lo + hi); if (roc(c, V) > 0) hi = c.thr_l; else lo = c.thr_l; }
    trim(c, V, a, p, g);
}
static double glide(double lb, double gear) {        // miglia nautiche ogni 5000 ft a 130 KIAS, due eliche in bandiera
    Cond c{lb * LB, RHO0, 0, gear, 0, 0, false, false};
    double a, p, g; trim(c, 130 * KT, a, p, g);
    return 5000.0 / 6076.1 / std::tan(-g);
}
// derapata a prua costante: barra e pedale che annullano rollio e imbardata con beta fissa
static void sideslip(double kt, double lb, double flap) {
    Cond c{lb * LB, RHO0, flap, 0, 0, 0};
    double V = kt * KT, a, p, g, b = 5 * D2R, r = 0, y = 0; level(c, V, a, p, g);
    for (int it = 0; it < 20; it++) {
        const double h = 1e-3;
        Result f = eval(c, V, a, p, b, r, y), fr = eval(c, V, a, p, b, r + h, y), fy = eval(c, V, a, p, b, r, y + h);
        double A = (fr.M.x - f.M.x) / h, B = (fy.M.x - f.M.x) / h, C = (fr.M.z - f.M.z) / h, D = (fy.M.z - f.M.z) / h, d = A * D - B * C;
        r += (-f.M.x * D + B * f.M.z) / d; y += (-A * f.M.z + C * f.M.x) / d;
    }
    Result f = eval(c, V, a, p, b, r, y);
    printf("   %3.0f kt flap %2.0f: derapata/timone %.2f   alettone/derapata %.2f   inclinazione/derapata %.2f\n", kt, flap,
           std::fabs(5 / (y * 25)), std::fabs(r * 25 / 5), std::fabs(std::asin(clampd(-f.F.y / (c.m * G), -1, 1)) / b));
}
static void dutch(double kt, double& wn, double& zeta, bool yd = false) {
    Cond c{9908 * LB, RHO0, 0, 0, 0, 0};
    double V = kt * KT, a, p, g; level(c, V, a, p, g);
    Sim s; s.init(c, V, a, p); s.theta = a + g; s.m.c.yaw_damper = yd;
    std::vector<double> pk, tm; double b0 = 0, b1 = 0; wn = zeta = 0;
    for (int i = 0; i < 6000; i++) {
        s.m.c.yaw = s.t < 0.5 ? 0.4 : 0; s.step(0.005);
        double b = s.v.y / V;
        if (s.t > 0.8 && (b1 - b0) * (b - b1) < 0) { pk.push_back(b1); tm.push_back(s.t); }
        b0 = b1; b1 = b;
    }
    if (pk.size() < 4) return;
    double d = std::log(std::fabs((pk[1] - pk[2]) / (pk[2] - pk[3]))), T = 2 * (tm[2] - tm[1]);
    zeta = d / std::sqrt(PI * PI + d * d); wn = 2 * PI / T / std::sqrt(1 - zeta * zeta);
}
// velocita' minima di controllo con il motore destro in bandiera: pedale e barra liberi fino a fondo corsa, 5 gradi di inclinazione verso il motore vivo
static double vmc(double lb, double flap) {
    double vmin = 999;
    for (double kt = 140; kt >= 55; kt -= 0.5) {
        Cond c{lb * LB, RHO0, flap, 0, 1, 0}; c.run_r = false;
        double V = kt * KT, a, p, g; if (!trim(c, V, a, p, g)) break;
        double x[3] = {0, 0, c.run_l ? -0.5 : 0.5};            // beta, barra, pedale
        auto f = [&](const double* q, double* o) { Result r = eval(c, V, a, p, q[0], q[1], q[2]); double q0 = 0.5 * c.rho * V * V * geo::S;
            o[0] = (r.F.y - c.m * G * std::sin(5 * D2R)) / q0; o[1] = r.M.x / (q0 * geo::B); o[2] = r.M.z / (q0 * geo::B); };
        for (int it = 0; it < 30; it++) {
            double o[3], d[3], J[3][3]; f(x, o);
            for (int j = 0; j < 3; j++) { double q[3] = {x[0], x[1], x[2]}; q[j] += 1e-3; f(q, d); for (int i = 0; i < 3; i++) J[i][j] = (d[i] - o[i]) / 1e-3; }
            auto det = [](double m[3][3]) { return m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]); };
            const double D = det(J); if (std::fabs(D) < 1e-12) break;
            for (int j = 0; j < 3; j++) { double M[3][3]; for (int i = 0; i < 3; i++) for (int l = 0; l < 3; l++) M[i][l] = l == j ? -o[i] : J[i][l]; x[j] += clampd(det(M) / D, -0.2, 0.2); x[j] = clampd(x[j], j ? -1.0 : -0.4, j ? 1.0 : 0.4); }
        }
        double o[3]; f(x, o);
        if (std::fabs(o[0]) + std::fabs(o[1]) + std::fabs(o[2]) > 1e-4) break;
        vmin = kt;
    }
    return vmin;
}

static void ground_tests() {
    printf("\n== SPINTA A TERRA da fermo, due eliche, N   [il minimo a terra deve stare sotto l'attrito di rotolamento di 4450 kg: 1090 N; ND 1-16: GROUND START = coppia minima]\n");
    {
        double last = 0;
        for (double ax : {0.0, 0.04, 0.08, 0.5, 1.0}) {
            Model m = ground_model(0, ax, eng::IDLE); Env env;
            for (int i = 0; i < 3; i++) m.step(Vec(), Vec(), CG, env, 1000.0);
            const double T = m.e[0].thrust + m.e[1].thrust;
            printf("   manetta %.2f: %6.0f %s\n", ax, T, ax == 0 ? chk(T, 0, 1090) : chk(T, last, 1e9)); last = T;
        }
        for (double ax : {0.0, 0.5, 1.0}) {
            Model m = ground_model(0, ax, eng::IDLE); m.c.reverse = true; Env env;
            for (int i = 0; i < 3; i++) m.step(Vec(), Vec(), CG, env, 1000.0);
            const double T = m.e[0].thrust + m.e[1].thrust;
            printf("   inversione %.1f: %6.0f %s\n", ax, T, ax == 0 ? chk(T, -1, 1) : chk(T, -12000, -1000));
        }
        // inversione chiesta in volo: non deve fare nulla
        Model a = ground_model(0, 0.5, 0.5), b = a; a.c.ground = b.c.ground = false; a.c.reverse = true; Env env;
        for (int i = 0; i < 3; i++) { a.step(Vec(60, 0, 0), Vec(), CG, env, 1000.0); b.step(Vec(60, 0, 0), Vec(), CG, env, 1000.0); }
        printf("   inversione chiesta in volo: differenza di spinta %.0f N %s\n", a.e[0].thrust - b.e[0].thrust, near_(1 + a.e[0].thrust - b.e[0].thrust, 1, 0.5));
        // gia' inserita a terra: un rimbalzo non la toglie, chiuderla si'
        Model r = ground_model(0, 1, eng::IDLE); r.c.reverse = true; for (int i = 0; i < 3; i++) r.step(Vec(35, 0, 0), Vec(), CG, env, 1000.0);
        const double g0 = r.e[0].thrust; r.c.ground = false; for (int i = 0; i < 100; i++) r.step(Vec(35, 0, 0), Vec(), CG, env, .02);
        printf("   rimbalzo in inversione: %.0f N a terra, %.0f N in aria %s\n", g0, r.e[0].thrust, chk(r.e[0].thrust, -20000, -1000));
    }
    {   // derive col flusso da dietro: la forza resta contraria al vento di lato, senza salti a velocita' nulla, e smorza sempre l'imbardata
        printf("\n== VENTO DA DIETRO, motori spenti, aria di lato 20 m/s: forza laterale N, imbardata N*m, smorzamento N*m per rad/s\n");
        auto at = [](double u, double r) { Model m = ground_model(0, 0, 0); for (Engine& g : m.e) g = Engine(); m.c.condition[0] = m.c.condition[1] = false; Env env; return m.step(Vec(u, 20, 0), Vec(0, 0, r), CG, env, 0.01); };
        for (double u : {20.0, 0.1, -0.1, -5.0, -10.0, -20.0, -40.0}) {
            const Result r = at(u, 0); const double nr = (at(u, 0.05).M.z - at(u, -0.05).M.z) / 0.1;
            printf("   u %5.1f m/s: %6.0f%s %6.0f %6.0f%s\n", u, r.F.y, chk(r.F.y, -1e9, -1), r.M.z, nr, chk(nr, -1e9, -1));
        }
        const Result a = at(0.1, 0), b = at(-0.1, 0);
        printf("   salto fra +0.1 e -0.1 m/s: forza %.0f%s momento %.0f%s\n", b.F.y - a.F.y, chk(std::fabs(b.F.y - a.F.y), 0, 0.03 * std::fabs(a.F.y)), b.M.z - a.M.z, chk(std::fabs(b.M.z - a.M.z), 0, 0.03 * std::fabs(a.M.z) + 100));
    }
    {   // imbardata a banderuola da fermo: deve crescere in proporzione al vento
        printf("\n== VENTO AL TRAVERSO da fermo, potenza militare, flap 20: momento d'imbardata, N*m (proporzionale al vento, piu' il corpo di traverso)\n");
        double k5 = 0;
        for (double w : {5.0, 10.0, 20.0}) {
            Model m = ground_model(20, 1, 1); Env env; env.h_wing = 2.45; Result r;
            for (int i = 0; i < 3; i++) r = m.step(Vec(0.5, w * KT, 0), Vec(), CG, env, 1000.0);
            if (w == 5) k5 = r.M.z / 5;
            // la spinta sul corpo di traverso (aero::CROSS) cresce col quadrato del vento: a 20 kt aggiunge circa un quinto [rapporto delle due leggi, STIMA come CROSS_CD]
            printf("   %2.0f kt: %6.0f %s\n", w, r.M.z, chk(r.M.z / w / k5, 0.9, 1.0 + 0.01 * w));
        }
    }
#ifndef OV10_VARIANT_A
    {   // NATOPS OV-10D fig. 11-6 e 11-7: corsa di decollo, s.l.m., 15 C, vento nullo, pista dura
        printf("\n== CORSA DI DECOLLO, ft (modello / NATOPS OV-10D fig. 11-6 e 11-7; tolleranza 0.80-1.15: il modello da' 1040 shp, il diagramma circa 960 [fig. 11-10])\n");
        const double r0[] = {1087, 1350, 1650, 2015, 2430, 2950}, v0[] = {94.5, 99, 103.5, 108, 113, 116.5};
        const double r20[] = {630, 785, 1070, 1443, 1970, 2650}, v20[] = {80, 85, 91, 98, 106, 114};
        for (int i = 0; i < 6; i++) {
            const double w = 10000 + 1000 * i, a = takeoff_run(w, 0, v0[i]), b = takeoff_run(w, 20, v20[i]);
            printf("   %6.0f lb   flap 0 %5.0f / %4.0f (%.2f) %s   flap 20 %5.0f / %4.0f (%.2f) %s\n", w, a, r0[i], a / r0[i], chk(a / r0[i], 0.80, 1.15), b, r20[i], b / r20[i], chk(b / r20[i], 0.80, 1.15));
        }
    }
    {   // NATOPS OV-10D fig. 11-56 e 11-57: corsa d'atterraggio con inversione piena e freni, s.l.m., 15 C
        printf("\n== CORSA D'ATTERRAGGIO, ft: %.0f s fra contatto e inversione/freni [STIMA], freni %.0f kN (modello / NATOPS OV-10D fig. 11-56 e 11-57; tolleranza 0.85-1.15)\n", LAND_DELAY, LAND_BRAKE / 1000);
        const double r0[] = {1200, 1315, 1465, 1600, 1750, 1925}, v0[] = {107, 111, 117, 121, 126, 131};
        const double r20[] = {872, 1015, 1173, 1330, 1475, 1622}, v20[] = {87, 94, 101, 108, 115, 122};
        for (int i = 0; i < 6; i++) {
            const double w = 10000 + 1000 * i, a = landing_run(w, 0, v0[i], true, LAND_BRAKE), b = landing_run(w, 20, v20[i], true, LAND_BRAKE);
            const double nr = landing_run(w, 20, v20[i], false, LAND_BRAKE), nb = landing_run(w, 20, v20[i], true, 0);
            printf("   %6.0f lb   flap 0 %5.0f / %4.0f (%.2f) %s   flap 20 %5.0f / %4.0f (%.2f) %s   flap 20 senza inversione +%.0f%%, senza freni +%.0f%% (NATOPS +80%% e +80%%, solo informativo)\n",
                   w, a, r0[i], a / r0[i], chk(a / r0[i], 0.85, 1.15), b, r20[i], b / r20[i], chk(b / r20[i], 0.85, 1.15), (nr / b - 1) * 100, (nb / b - 1) * 100);
        }
    }
    {   // le velocita' STOL stampate devono stare sopra lo stallo del modello nella stessa configurazione (carrello giu')
        printf("\n== VELOCITA' STOL, KIAS: NATOPS / stallo del modello col carrello giu' (il rapporto deve superare 1)\n");
        const double to_stol[] = {76, 82, 88, 94, 100, 106}, to_max[] = {68, 71.5, 75, 78, 82, 85};     // fig. 11-8 e 11-9, flap 20, potenza militare
        const double l20[] = {80, 84, 88, 92, 95, 0}, l40[] = {74, 78, 82, 86, 89, 94};                  // fig. 11-58 e 11-59: avvicinamento con motore
        for (int i = 0; i < 6; i++) {
            const double w = (10000 + 1000 * i) * LB;
            const double s20 = ias_from_cas(stall_speed(Cond{w, RHO0, 20, 1, 1, 1})), a20 = ias_from_cas(stall_speed(Cond{w, RHO0, 20, 1, 0.3, 0.3})), a40 = ias_from_cas(stall_speed(Cond{w, RHO0, 40, 1, 0.3, 0.3}));
            printf("   %5d lb  decollo %5.1f e %4.1f / %4.1f (%.2f, %.2f) %s  contatto flap 20 %3.0f / %4.1f, flap 40 %3.0f / %4.1f (con 30%% di manetta)", 10000 + 1000 * i, to_stol[i], to_max[i], s20,
                   to_stol[i] / s20, to_max[i] / s20, chk(to_max[i] / s20, 1.0, 1.5), l20[i], a20, l40[i], a40);
            printf(" %s\n", chk(std::min(l20[i] > 0 ? l20[i] / a20 : 9.0, l40[i] / a40), 1.0, 9.1));
        }
        const double b = landing_run(12000, 40, 82, true, LAND_BRAKE), nr = landing_run(12000, 40, 82, false, LAND_BRAKE);
        printf("   contatto STOL a 12000 lb, flap 40: %.0f ft; senza inversione +%.0f%% (NATOPS +50%%, informativo)\n", b, (nr / b - 1) * 100);
    }
#endif
}

static void feather_test() {
    printf("\n== ARRESTO DEL MOTORE DESTRO a 100 KIAS, 9908 lb, sinistro a potenza militare   [bandiera completa in 2 s o meno: NA 3-26]\n");
    for (int mode = 0; mode < 2; mode++) {
        Cond c{9908 * LB, RHO0, 0, 0, 1, 1}; const double V = 100 * KT; double a, p, g; trim(c, V, a, p, g);
        Sim s; s.init(c, V, a, p); s.theta = a + g; s.m.e[0].rpm = s.m.e[1].rpm = 1;
        Model still = s.m; Env env;
        if (mode == 0) s.m.c.condition[1] = still.c.condition[1] = false; else { s.m.e[1].running = still.e[1].running = false; }
        printf("   %s\n", mode == 0 ? "leva di condizione in bandiera" : "avaria, leva avanti: solo NTS [resistenza STIMA]");
        double t95 = -1;
        for (int i = 0; i <= 600; i++) {
            if (i % 100 == 0) {
                printf("      t %.1f s: elica ferma %6.0f N, giri %3.0f%%, passo %.2f; senza pedale: imbardata %5.1f gradi, inclinazione %5.1f\n", s.t, still.e[1].thrust, still.e[1].rpm * 100, still.e[1].feather, s.psi / D2R, s.phi / D2R);
            }
            still.step(Vec(V * std::cos(a), 0, V * std::sin(a)), Vec(), CG, env, 0.005);
            if (t95 < 0 && still.e[1].feather > 0.999) t95 = i * 0.005;
            s.step(0.005);
        }
        if (mode == 0) printf("      bandiera completa in %.1f s %s\n", t95, chk(t95, 0.1, 2.0));
        else {
            double t = 3; while (still.e[1].rpm > 0.40 && t < 60) { still.step(Vec(V, 0, 0), Vec(), CG, env, 0.01); t += 0.01; }
            printf("      giri sotto il 40%% in %.0f s %s (ND 3-28: entro 30 s)\n", t, chk(t, 0, 30));
        }
    }
}

static void dynamics() {
    printf("\n== DINAMICA (6 gradi di liberta', 9908 lb, 150 KIAS, comandi fermi)\n");
    Cond c{9908 * LB, RHO0, 0, 0, 0.5, 0.5};
    double V = 150 * KT, a, p, g, lo = 0, hi = 1;
    for (int i = 0; i < 30; i++) { c.thr_l = c.thr_r = 0.5 * (lo + hi); if (roc(c, V) > 0) hi = c.thr_l; else lo = c.thr_l; }
    trim(c, V, a, p, g);
    const double dt = 0.005;
    {   // fugoide: disturbo di velocita'
        Sim s; s.init(c, V, a, p); s.v.x += 8;
        printf("   fugoide (disturbo +8 m/s): ");
        for (int i = 0; i <= 12000; i++) { if (i % 2000 == 0) printf("t=%2.0fs %5.1f kt %+5.0f m | ", s.t, s.kias(), s.alt - 1000); s.step(dt); }
        printf("\n");
    }
    {   // corto periodo: impulso di barra
        Sim s; s.init(c, V, a, p);
        printf("   corto periodo (barra +0.3 per 0.3 s): velocita' di beccheggio gradi/s: ");
        for (int i = 0; i <= 1000; i++) { s.m.c.pitch = p + (s.t < 0.3 ? 0.3 : 0); if (i % 100 == 0) printf("%+5.1f ", s.w.y / D2R); s.step(dt); }
        printf("\n");
    }
    {   // rollio olandese: colpo di pedale
        Sim s; s.init(c, V, a, p);
        printf("   rollio olandese (pedale destro 0.5 per 1 s): derapata gradi: ");
        for (int i = 0; i <= 3000; i++) { s.m.c.yaw = s.t < 1.0 ? 0.5 : 0; if (i % 200 == 0) printf("%+5.1f ", std::asin(s.v.y / (s.kias() * KT)) / D2R); s.step(dt); }
        printf("\n      inclinazione finale %.1f gradi dopo 15 s\n", s.phi / D2R);
    }
    {   // rollio: barra a fondo corsa
        Sim s; s.init(c, V, a, p); double t60 = -1;
        for (int i = 0; i < 1000; i++) { s.m.c.roll = 1; s.step(dt); if (t60 < 0 && s.phi > 60 * D2R) t60 = s.t; }
        printf("   rollio a fondo corsa: 60 gradi di inclinazione in %.2f s\n", t60);
    }
    for (int flapcase = 0; flapcase < 2; flapcase++) {   // stallo: motori al minimo, barra tirata lentamente, poi rilasciata
        Cond ci = c; ci.thr_l = ci.thr_r = 0; if (flapcase) { ci.flap = 40; ci.gear = 1; }
        double v0 = flapcase ? 90 * KT : 110 * KT, a2, p2, g2; trim(ci, v0, a2, p2, g2);
        Sim s; s.init(ci, v0, a2, p2); s.theta = a2 + g2; s.w.x = 0.002;      // piccolo disturbo di rollio
        double vmin = 999, phimax = 0, amax = 0, tstall = -1, altstall = 0, pull = p2; bool released = false;
        for (int i = 0; i < 12000 && !(released && s.t > tstall + 12); i++) {
            if (!released) { pull = std::min(p2 + 0.03 * s.t, 1.0); if (s.m.out.stall > 0.15) { released = true; tstall = s.t; altstall = s.alt; } }
            else pull = p2 - 0.15;                                             // recupero: barra un po' avanti, niente altro
            s.m.c.pitch = pull; s.step(dt);
            vmin = std::min(vmin, s.kias()); phimax = std::max(phimax, std::fabs(s.phi)); amax = std::max(amax, s.m.out.alpha);
        }
        printf("   stallo %s: a %.0f s, velocita' minima %.0f KIAS, alpha massimo %.0f gradi, inclinazione massima %.0f gradi; dopo 12 s di recupero: alpha %.0f gradi, %.0f KIAS, quota persa %.0f m\n",
               flapcase ? "flap 40" : "pulito ", tstall, vmin, amax / D2R, phimax / D2R, s.m.out.alpha / D2R, s.kias(), altstall - s.alt);
    }
    {   // piantata del motore destro a 120 KIAS, potenza militare: pedale necessario per volare dritto
        Cond ce{9908 * LB, RHO0, 0, 0, 1, 0}; ce.run_r = false;
        for (double k : {80.0, 90.0, 100.0, 120.0}) {
            double Vk = k * KT, lo2 = -1, hi2 = 1;
            for (int i = 0; i < 40; i++) { double mid = 0.5 * (lo2 + hi2); Result r = eval(ce, Vk, 0.12, 0, 0, 0, mid); if (r.M.z > 0) hi2 = mid; else lo2 = mid; }
            printf("   motore destro fermo, sinistro a potenza militare, %3.0f KIAS: pedale %+5.2f per annullare l'imbardata (senza derapata)\n", k, lo2);
        }
    }
}

// tolleranze dello stallo (KIAS) per flap 0, 20, 40: al minimo, con potenza, al minimo col carrello
#ifdef OV10_VARIANT_A
static const double STALL_TOL[3][3] = {{1.5, 2.5, 2}, {2, 2, 2.5}, {2, 2, 2}};       // flap 20 e 40 a 8000 lb al minimo esclusi (vedi sotto)
#else
static const double SE_CLIMB_TOL = 90;     // ft/min
static const double STALL_TOL[3][3] = {{1.5, 2, 1.5}, {1.5, 1.5, 1.5}, {1.5, 2, 1.5}};
#endif

// ---------------------------------------------------------------- motore: avviamento, giri, temperature, olio, caldo e freddo
static void engine_tests() {
    printf("\n== AVVIAMENTO [ND 1-11..1-20, 3-8, 3-9; ritmi STIMA]\n");
    const double dt = 0.01;
    auto still = [](Model& m, double t) { Env env; for (int i = 0; i < t / 0.01; i++) m.step(Vec(), Vec(), CG, env, 0.01); };
    auto cold = [] { Model m; m.c.ground = true; m.c.condition[0] = m.c.condition[1] = false; m.set_running(0, false); m.set_running(1, false); return m; };
    {   // normale: START, a 10% leva di condizione avanti
        Model m = cold(); Env env; m.start(0); double lit = -1, cut = -1, idle = -1, peak = 0, last = 0;
        printf("   t s: giri %% e C :");
        for (int i = 0; i <= 4000; i++) {
            const double t = i * dt; Engine& g = m.e[0];
            if (i % 300 == 0 && t <= 33) printf("  %.0f: %.0f/%.0f", t, g.rpm * 100, g.egt);
            if (g.rpm >= 0.10) { m.c.condition[0] = true; m.c.to_land[0] = false; }
            m.step(Vec(), Vec(), CG, env, dt);
            if (lit < 0 && g.lit) lit = t;
            if (!g.running) peak = std::max(peak, g.egt);
            if (cut < 0 && g.running) { cut = t; last = g.egt; }
            if (idle < 0 && g.running && g.rpm > 0.645) idle = t;
        }
        printf("\n   fiamma a %.1f s%s (limite 15), 50%% a %.1f s%s, salto a TIT %.0f C%s, minimo a %.1f s%s, picco EGT %.0f C%s (limite 815), poi %.0f%% e %.0f C%s\n",
               lit, chk(lit, 1, 14), cut, chk(cut, 12, 25), last, chk(last, 800, 860), idle, chk(idle, 15, 30), peak, chk(peak, 600, 780), m.e[0].rpm * 100, m.e[0].egt, chk(m.e[0].rpm, 0.645, 0.71));
        chk(m.e[0].starter || m.e[0].ign, 0, 0);
    }
    {   // leva dimenticata su FUEL SHUT-OFF, poi ABORT
        Model m = cold(); m.start(0); still(m, 60); const double rpm = m.e[0].rpm, egt = m.e[0].egt;
        m.abort(0); still(m, 60);
        printf("   leva di condizione dimenticata: %.0f%%%s e %.0f C%s [ND 1-11: circa 20%%, 400-500 C]; dopo ABORT %.0f%%%s\n", rpm * 100, chk(rpm, 0.18, 0.22), egt, chk(egt, 400, 500), m.e[0].rpm * 100, chk(m.e[0].rpm, 0, 0.02));
    }
    {   // rifiuti: senza corrente, in volo, secondo motorino insieme al primo; ABORT al 30% con carburante aperto; carburante chiuso a regime
        Model a = cold(); a.c.main_bus = false; Model b = cold(); b.c.ground = false; Model c = cold(); const bool ra = a.start(0), rb = b.start(0), r1 = c.start(0), r2 = c.start(1);
        Model d = cold(); d.start(0); d.c.condition[0] = true; Env env; while (d.e[0].rpm < 0.30) d.step(Vec(), Vec(), CG, env, dt); d.abort(0); still(d, 40);
        printf("   rifiutato senza corrente %d%s in volo %d%s, uno per volta %d %d%s; ABORT al 30%%: giri %.0f%%%s\n", !ra, chk(ra, 0, 0), !rb, chk(rb, 0, 0), r1, !r2, chk(r1 && !r2, 1, 1), d.e[0].rpm * 100, chk(d.e[0].rpm, 0, 0.03));
        Model e = cold(); e.c.condition[0] = true; e.start(0); still(e, 60); const bool on = e.e[0].running; e.c.fuel_sov[0] = true; still(e, 39); const bool on2 = e.e[0].running; still(e, 3);
        printf("   EMERGENCY SHUTOFF: acceso %d, a 39 s %d, a 42 s %d%s\n", on, on2, e.e[0].running, chk(on && on2 && !e.e[0].running, 1, 1));
    }
    {   // riavviamento in volo a 130 KIAS dalla bandiera
        Model m; m.set_running(0, true); m.set_running(1, true); m.c.condition[1] = false; Env env; const Vec v(130 * KT, 0, 0.05);
        for (int i = 0; i < 1000; i++) m.step(v, Vec(), CG, env, dt);
        const double f = m.e[1].feather; m.c.condition[1] = true; m.c.air_start[1] = 1; double t = 0;
        while (!m.e[1].running && t < 60) { m.step(v, Vec(), CG, env, dt); t += dt; }
        printf("   riavviamento in volo: bandiera %.0f%s, acceso dopo %.0f s%s\n", f, chk(f, 1, 1), t, chk(t, 5, 40));
        m = Model(); m.set_running(0, true); env.has_fuel = false; for (int i = 0; i < 200; i++) m.step(v, Vec(), CG, env, dt); chk(m.e[0].running, 0, 0);
    }
    printf("\n== GIRI, %% [ND fig. 1-9, 1-16..1-20]\n   NORMAL FLIGHT, leva 0 .17 .375 .58 .79 1:");
    const double X[] = {0, .17, .375, .58, .79, 1}, R[] = {79, 85, 92, 97, 100, 101};
    for (int i = 0; i < 6; i++) { const double v = 100 * eng::rpm_schedule(false, false, X[i], 1, 150); printf(" %.0f%s", v, near_(v, R[i], 0.1)); }
    const double gi = 100 * eng::rpm_schedule(false, false, 0, 0, 0), rv = 100 * eng::rpm_schedule(false, true, 1, 1, 0), t0 = 100 * eng::rpm_schedule(true, false, 0, 1, 70), t1 = 100 * eng::rpm_schedule(true, false, 0, 1, 130), t2 = 100 * eng::rpm_schedule(true, false, 1, 1, 0);
    printf("   GROUND IDLE %.0f%s  inversione %.0f%s\n   T.O./LAND: minimo lento %.0f%s, minimo a 130 kt %.1f%s, fondo corsa %.0f%s\n", gi, near_(gi, 65, .6), rv, near_(rv, 100.3, .3), t0, chk(t0, 94, 96), t1, chk(t1, 99, 100), t2, chk(t2, 100.5, 101.1));
#ifndef OV10_VARIANT_A
    {   // esempio d'autonomia di pag. 11-43: 5000 ft, 12000 lb, indice 100, 168 KCAS -> 91% dei giri
        Cond c{12000 * LB, rho_at(5000), 0, 0, 0, 0}; double a, p, g; g_di = 50; level(c, 168 * KT / std::sqrt(c.rho / RHO0), a, p, g); g_di = 0;
        const double v = 100 * eng::rpm_schedule(false, false, c.thr_l, 1, 168);
        printf("   volo livellato a 5000 ft, 12000 lb, indice 100, 168 KCAS: manetta %.2f, giri %.0f%s [esempio ND 11-43: 91]\n", c.thr_l, v, chk(v, 87, 95));
    }
#endif
    printf("\n== TEMPERATURA E OLIO\n   TIT a potenza militare %.0f, massima continua %.0f, minimo %.0f C;  olio a 65, 75, 88, 100%%: %.0f %.0f %.0f %.0f psi%s (minimi ND 1-62 piu' 10 [STIMA])\n",
           eng::tit_target(1), eng::tit_target(eng::FRAC_NORM), eng::tit_target(eng::IDLE), eng::oil_psi(.65), eng::oil_psi(.75), eng::oil_psi(.88), eng::oil_psi(1), chk(eng::oil_psi(1), 90, 120));
    {
        Model m; m.set_running(0, true); m.set_running(1, true); Env env; const Vec v(60, 0, 2); for (int i = 0; i < 3000; i++) m.step(v, Vec(), CG, env, dt);
        const double q0 = m.e[0].torque_ind; m.c.throttle[0] = m.c.throttle[1] = 1; double t = 0, q1; { Model n = m; for (int i = 0; i < 3000; i++) n.step(v, Vec(), CG, env, dt); q1 = n.e[0].torque_ind; }
        while (m.e[0].torque_ind < q0 + .95 * (q1 - q0) && t < 20) { m.step(v, Vec(), CG, env, dt); t += dt; }
        printf("   colpo di manetta: 95%% della coppia in %.1f s%s [NA 3-23: circa 4]\n", t, chk(t, 3, 5));
    }
#ifndef OV10_VARIANT_A
    printf("\n== CALDO E FREDDO, potenza militare [ND fig. 11-10]: coppia dello strumento, temperatura, potenza\n");
    const struct { double c, h, ref; } T[] = {{-40, 0, 3282}, {0, 0, 2780}, {15, 0, 2525}, {32, 0, 2200}, {39, 0, 2060}, {5.1, 5000, 2220}, {3.1, 6000, 2170}, {25, 5000, 0}, {-24.6, 20000, 0}};
    double std0 = 0;
    for (auto& q : T) {
        Model m; for (int k = 0; k < 2; k++) { m.c.throttle[k] = 1; m.set_running(k, true); }
        Env env; env.p = 101325 * std::pow(1 - q.h / 145442.0, 5.25588); env.t = q.c + 273.15; env.rho = env.p / (287.053 * env.t);
        for (int i = 0; i < 6000; i++) m.step(Vec(60, 0, 2), Vec(), CG, env, dt);
        const Engine& g = m.e[0]; if (q.h == 0 && q.c == 15) std0 = g.power;
        const double ind = g.torque_ind * g.rpm;                    // il diagramma e' a 2000 giri
        printf("   %5.0f ft %+5.0f C: %4.0f lb*ft%s  %4.0f C%s  %4.0f shp%s\n", q.h, q.c, ind, near_(ind, q.ref, 45), g.egt, chk(g.egt, q.c < -20 && q.h == 0 ? 900 : 1100, 1109), g.power / SHP, chk(g.power, 0, torque::CAP + 1));
    }
    {   // giorno standard: con pressione e temperatura date la potenza deve essere quella di prima
        double worst = 0;
        for (double h : {0.0, 5000.0, 15000.0, 25000.0}) {
            Model a, b; Env ea, eb; ea.rho = eb.rho = rho_at(h); eb.p = 101325 * std::pow(1 - 2.25577e-5 * h * .3048, 5.2559); eb.t = 288.15 * (1 - 2.25577e-5 * h * .3048);
            for (Model* m : {&a, &b}) for (int k = 0; k < 2; k++) { m->c.throttle[k] = 1; m->set_running(k, true); }
            for (int i = 0; i < 50; i++) { a.step(Vec(80, 0, 3), Vec(), CG, ea, .01); b.step(Vec(80, 0, 3), Vec(), CG, eb, .01); }
            worst = std::max(worst, std::fabs(b.e[0].power / a.e[0].power - 1));
        }
        printf("   giorno standard, scarto con e senza temperatura: %.3f%%%s\n", worst * 100, chk(worst, 0, 0.001));
    }
#endif
}

// ---------------------------------------------------------------- avvisi, trim, sterzo, freno, baricentro
static void cue_tests() {
    printf("\n== ANGOLO D'ATTACCO, unita' dello strumento [ND fig. 11-53]: corda 1.2 gradi %.1f%s, 17.9 gradi %.1f%s\n", aoa_units(1.2), near_(aoa_units(1.2), 9.2, .2), aoa_units(17.9), near_(aoa_units(17.9), 24, .3));
    {   // il quadrante dell'abitacolo e' girato perche' questo valore cada sull'indice a ore 3 (AOA_ON in blender/scripts/cockpit_dials.py)
        Cond c{12000 * LB, RHO0, 20, 1, 0, 0}; const double V = cas_from_ias(101) * KT; double a, p, g; g_tol = true; for (double q = 0; q < 1; q += .002) { c.thr_l = c.thr_r = q; if (trim(c, V, a, p, g) && g > -3 * D2R) break; }
        printf("   avvicinamento, 101 KIAS, 12000 lb, flap 20, carrello, discesa di %.1f gradi: alfa della corda %.1f, %.1f unita'%s\n", -g / D2R, a / D2R, aoa_units(a / D2R), near_(aoa_units(a / D2R), 15, .7)); g_tol = false;
    }
    printf("\n== AVVISO DI STALLO E BUFFET, 10000 lb, motori al minimo: velocita' KIAS a cui la portanza usata supera la soglia\n");
    auto ratio = [](double n, double V, double flap, double gear, bool& ok) { Cond c{10000 * LB, RHO0, flap, gear, 0, 0}; c.n = n; double a, p, g; ok = trim(c, V, a, p, g); return eval(c, V, a, p).cl_ratio; };
    for (double flap : {0.0, 20.0, 40.0}) for (double n : {1.0, 1.5, 2.0, 3.0, 4.5}) {
        if (flap > 0 && n > 2) continue;
        Cond c{10000 * LB, RHO0, flap, 0, 0, 0}; c.n = n;
        double lo = 20 * KT, hi = 260 * KT, a, p, g; for (int i = 0; i < 30; i++) { const double mid = .5 * (lo + hi); if (trim(c, mid, a, p, g)) hi = mid; else lo = mid; }
        const double vs = hi / KT; double vw = 0, vb = 0; bool ok;
        for (double v = vs + 90; v > vs; v -= .25) { const double r = ratio(n, v * KT, flap, 0, ok); if (!vb && r > buffet_onset(n)) vb = v; if (!vw && r > StallWarning::ON) vw = v; }
        printf("   flap %2.0f  %.1f g: stallo %5.1f (usata %.2f), scuotitore +%.1f kt%s, buffet %5.1f\n", flap, n, vs, ratio(n, (vs + .1) * KT, flap, 0, ok), vw - vs, n == 1 ? chk(vw - vs, 1, 7) : " ", vb);
    }
    bool ok; const double r1 = ratio(3, 200 * KT, 0, 0, ok), b1 = buffet(r1, 3, 0, .5), r2 = ratio(1, cas_from_ias(87) * KT, 20, 1, ok), b2 = buffet(r2, 1, 0, .3);
    printf("   200 KIAS, 3 g: usata %.2f, scuotimento %.3f%s;  finale a 87 KIAS, flap 20: usata %.2f, scuotimento %.3f%s\n", r1, b1, chk(b1, 0, .001), r2, b2, chk(b2, 0, .001));
    StallWarning w; const bool a1 = w.step(.91, false, true), a2 = w.step(.89, false, true), a3 = w.step(.87, false, true), a4 = w.step(.95, true, true);
    printf("   isteresi %d%s, escluso a terra %d%s\n", a1 && a2 && !a3, chk(a1 && a2 && !a3, 1, 1), !a4, chk(a4, 0, 0));
    printf("   oltre i limiti: carrello a 150 e 170 KIAS %.2f%s %.2f%s, flap 40 a 125 e 140 %.2f%s %.2f%s, pulito a 340 e 360 %.2f%s %.2f%s, 320 a 20000 ft %.2f%s\n",
           limit_shake(150, 0, 1, 0), chk(limit_shake(150, 0, 1, 0), 0, 0), limit_shake(170, 0, 1, 0), chk(limit_shake(170, 0, 1, 0), .05, .2), limit_shake(125, 0, 0, 40), chk(limit_shake(125, 0, 0, 40), 0, 0),
           limit_shake(140, 0, 0, 40), chk(limit_shake(140, 0, 0, 40), .05, .2), limit_shake(340, 0, 0, 0), chk(limit_shake(340, 0, 0, 0), 0, 0), limit_shake(360, 0, 0, 0), chk(limit_shake(360, 0, 0, 0), .05, .2), limit_shake(320, 20000, 0, 0), chk(limit_shake(320, 20000, 0, 0), .01, .2));
    printf("   portellone smontato, limite 300 KIAS [TACMAN 10-99]: a 295 %.2f%s, a 310 %.2f%s\n", limit_shake(295, 0, 0, 0, true), chk(limit_shake(295, 0, 0, 0, true), 0, 0), limit_shake(310, 0, 0, 0, true), chk(limit_shake(310, 0, 0, 0, true), .05, .2));
    printf("\n== TRIM: corsa intera, s, a 30, 60 e 144 fotogrammi al secondo:");
    for (double hz : {30.0, 60.0, 144.0}) { Trim q(.5); double v = -.5, t = 0; while (v < .4999 && t < 30) { q.press(1); q.step(v, 1 / hz); t += 1 / hz; } printf(" %.2f%s", t, near_(t, 10, .1)); }
    {   // un tocco: DCS da' il comando per 0.1 s e poi TrimStop; tenendolo premuto si va alla velocita' piena
        auto tap = [](double s) { Trim q(.5); double v = 0; for (int i = 0; i < s * 100 + .5; i++) { q.press(1); q.step(v, .01); } q.stop(); q.step(v, .01); return v * geo::ELEV_UP / D2R; };
        printf("   tocco di 0.1 s: %.2f gradi di equilibratore%s (a velocita' piena 0.35), 1 s %.1f, 2 s %.1f%s\n", tap(.1), chk(tap(.1), .02, .12), tap(1), tap(2), chk(tap(2), 5, 7));
        Trim q(.5); double v = 0; for (int i = 0; i < 100; i++) { q.press(1); q.step(v, .01); } const double u = v; for (int i = 0; i < 5; i++) { q.press(-1); q.step(v, .01); } printf("   cambio di verso: la rampa riparte, %.4f%s\n", u - v, chk(u - v, 1e-5, .002));
    }
    {   // sonda ferma: l'aria a caso intorno a zero non la muove; col vento in coda nemmeno
        AoaVane s; for (int i = 0; i < 500; i++) s.step(i % 2 ? 170 : -90, i % 3 - 1, .01); const double u0 = s.units(); for (int i = 0; i < 500; i++) s.step(178, -8, .01); const double u1 = s.units();
        s.step(10, 100, .01); const double u2 = s.deg; s.step(20, 100, .01); const double u3 = s.deg; for (int i = 0; i < 100; i++) s.step(20, 100, .01); const double u4 = s.deg; for (int i = 0; i < 500; i++) s.step(-60, 20, .01);
        printf("\n== SONDA D'ANGOLO D'ATTACCO: da ferma %.1f%s, vento in coda %.1f%s, partenza in volo subito a %.0f%s, un gradino la muove piano %.1f%s fino a %.1f%s, sotto 30 kt resta a %.1f%s\n",
               u0, near_(u0, aoa_units(0), .01), u1, near_(u1, u0, .01), u2, near_(u2, 10, .01), u3, chk(u3, 10.5, 12), u4, near_(u4, 20, .1), s.deg, near_(s.deg, u4, .01));
    }
    printf("\n== PEDALI DEI FRENI: a riposo a 0.07 %.2f%s, a 0.12 %.2f%s, meta' %.2f%s, fondo %.2f%s\n", brake_pedal(-.86), chk(brake_pedal(-.86), 0, 0), brake_pedal(-.76), chk(brake_pedal(-.76), 0, .03), brake_pedal(0), chk(brake_pedal(0), .4, .5), brake_pedal(1), chk(brake_pedal(1), 1, 1));
    { Model m; m.c.trim_roll = .10; Env env; m.step(Vec(80, 0, 3), Vec(), CG, env, .01); printf("   diruttore col trim laterale al massimo: %.3f%s\n", m.spoiler[1], chk(m.spoiler[1], 0, 1e-9)); }
    {   // OV-10A: 55 gradi in 1 s a 200 kt
        Cond c{9908 * LB, RHO0, 0, 0, 0, 0}; double V = 200 * KT, a, p, g; level(c, V, a, p, g); Sim s; s.init(c, V, a, p); s.theta = a + g; s.m.c.roll = 1; while (s.t < 1) s.step(.005);
        printf("   barra a fondo corsa a 200 KIAS: %.0f gradi in 1 s%s [OV-10A: 55]\n", s.phi / D2R, chk(s.phi / D2R, 55, 130));
    }
    printf("\n== STERZO, gradi: sempre attivo destra %.0f%s sinistra %.0f%s; modo vero: senza pulsante %.0f%s, destra %.0f%s, sinistra %.0f%s, carrello in corsa %.0f%s\n",
           steer_deg(1, 0, false, false, false, true, 1), chk(steer_deg(1, 0, false, false, false, true, 1), 55, 55), steer_deg(-1, 0, false, false, true, true, 1), chk(steer_deg(-1, 0, false, false, true, true, 1), -55, -55),
           steer_deg(1, 0, true, false, true, true, 1), chk(steer_deg(1, 0, true, false, true, true, 1), 0, 0), steer_deg(1, 0, true, true, true, true, 1), chk(steer_deg(1, 0, true, true, true, true, 1), 55, 55),
           steer_deg(-1, 0, true, true, true, true, 1), chk(steer_deg(-1, 0, true, true, true, true, 1), -33.1, -32.9), steer_deg(1, 0, false, true, true, true, .5), chk(steer_deg(1, 0, false, true, true, true, .5), 0, 0));
    { double a[4]; const double k[4] = {5, 10, 20, 60}; for (int i = 0; i < 4; i++) a[i] = steer_deg(1, k[i], false, false, true, true, 1); printf("   in corsa, pedale a fondo: 5 kt %.0f%s, 10 kt %.0f%s, 20 kt %.1f%s, 60 kt %.2f%s\n", a[0], chk(a[0], 50, 55), a[1], chk(a[1], 25, 40), a[2], chk(a[2], 5, 12), a[3], chk(a[3], .3, 1.5)); }
    {
        ParkBrake b; b.step(true, 0, 0); const double p0 = b.held; b.step(false, .6, .6); b.step(true, .6, .6); const double p1 = b.held; b.step(true, .6, .6); b.step(true, 0, 0); const double p2 = b.held; b.step(true, .4, .4); const double p3 = b.held; b.step(true, .7, .7);
        printf("   freno di parcheggio: senza pedali %.1f%s, intrappolata %.1f%s, a pedali lasciati %.1f%s, pedale leggero %.1f%s, pedale oltre %.1f%s\n", p0, chk(p0, 0, 0), p1, chk(p1, .6, .6), p2, chk(p2, .6, .6), p3, chk(p3, .6, .6), b.held, chk(b.held, 0, 0));
    }
    printf("\n== BARICENTRO, %% della corda [limiti ND 19.0-28.5]: ");
    const double me = 4560, mf = 735.9, xe = .032, xf = -.23, xs = .08, xw = -.05;      // vuoto, carburante, sponson, piloni alari
    auto pc = [](double x) { return 25 + (geo::WING_X - x) / geo::C * 100; };
    const double q[] = {pc(xe), pc((me * xe + mf * xf) / (me + mf)), pc((me * xe + mf * xf + 1090 * xs) / (me + mf + 1090)), pc((me * xe + mf * xf + 540 * xw) / (me + mf + 540)), pc((me * xe + 100 * xf + 1090 * xs) / (me + 100 + 1090))};
    printf("vuoto %.1f%s, pieno %.1f%s, pieno e 2400 lb sugli sponson %.1f%s, pieno e 1190 lb alle ali %.1f%s, 220 lb e 2400 lb %.1f%s\n", q[0], chk(q[0], 19, 28.5), q[1], chk(q[1], 19, 28.5), q[2], chk(q[2], 19, 28.5), q[3], chk(q[3], 19, 28.5), q[4], chk(q[4], 19, 28.5));
}

int main(int argc, char** argv) {
#ifdef OV10_CORE_T
    for (int i = 1; i < argc; i++) { char* q = strchr(argv[i], '='); if (!q) continue; *q = 0; char* b = strchr(argv[i], '['); const int k = b ? atoi(b + 1) : 0; if (b) *b = 0;
        Tunable* t = tunable(argv[i]); if (!t) { printf("manca %s\n", argv[i]); return 2; } t->p[k] = atof(q + 1); }
#else
    (void)argc; (void)argv;
#endif
    printf("##### VARIANTE: %s #####\n", eng::VARIANT);
    // NATOPS NAVAIR 01-60GCB-1, fig. 4-1 (pag. 4-4): velocita' di stallo INDICATE, carrello su, 1 g.
    // Il modello calcola velocita' calibrate: si toglie l'errore di posizione della fig. 11-3 (ov10_airdata.h).
    auto ias = [](double cas) { return ias_from_cas(cas); };
#ifdef OV10_VARIANT_A
    const double off[3][4] = {{75, 84, 92, 99}, {60, 72, 85, 95}, {56, 68, 79, 90}};
    const double on[3][4] = {{59, 70, 81, 89}, {50, 60, 70, 78}, {44, 54, 63, 72}};
#else   // NATOPS OV-10D fig. 4-1 (la tabella parte da 10000 lb; 8000 lb non esiste). 14000 lb flap 40 con potenza: tabella 77, diagramma circa 67
    const double off[3][4] = {{0, 84, 92, 99}, {0, 72, 85, 95}, {0, 68, 79, 90}};
    const double on[3][4] = {{0, 65, 76, 86}, {0, 55, 65, 73}, {0, 48, 59, 67}};
#endif
    // carrello giu', motori al minimo (con potenza la tabella e' identica a carrello su)
#ifdef OV10_VARIANT_A
    const double gd[3][4] = {{0, 91, 100, 109}, {0, 76, 88, 98}, {0, 68, 79, 90}};
#else
    const double gd[3][4] = {{0, 91, 100, 109}, {0, 76, 88, 98}, {0, 68, 79, 90}};
#endif
    for (int pw = 0; pw < 3; pw++) {
        printf("%s== STALLO a 1 g, %s (KIAS modello / NATOPS fig. 4-1)\n", pw ? "\n" : "", pw == 0 ? "MOTORI AL MINIMO DI VOLO" : pw == 1 ? "POTENZA MILITARE" : "MOTORI AL MINIMO, CARRELLO GIU'");
        printf("   peso lb     flap 0         flap 20        flap 40\n");
        for (int i = 0; i < 4; i++) {
            double w = 8000 + 2000 * i;
            printf("   %6.0f ", w);
            for (int f = 0; f < 3; f++) {
                Cond c{w * LB, RHO0, 20.0 * f, pw == 2 ? 1.0 : 0.0, pw == 1 ? 1.0 : 0.0, pw == 1 ? 1.0 : 0.0};
                const double v = ias(stall_speed(c)), ref = pw == 0 ? off[f][i] : pw == 1 ? on[f][i] : gd[f][i];
                const bool skip = pw == 0 && f > 0 && i == 0;       // A a 8000 lb: 60 e 56 kt non stanno sulla stessa curva degli altri pesi ("estimated data")
                printf("   %5.1f / %3.0f%s", v, ref, skip ? " " : near_(v, ref, STALL_TOL[pw][f]));
            }
            printf("\n");
        }
    }
    {   // colonne a 30 e 60 gradi (2 g) di inclinazione, carrello su
        const double n[] = {1 / std::cos(PI / 6), 2.0};      // la tabella scrive 1.2, ma 90/84 = radice(1.155): sono 30 gradi
        const double t_off[2][3][3] = {{{90, 99, 106}, {77, 91, 102}, {73, 85, 97}}, {{119, 130, 140}, {102, 120, 134}, {96, 112, 127}}};
        const double t_on[2][3][3] = {{{71, 83, 94}, {60, 71, 79}, {52, 63, 83}}, {{92, 107, 122}, {78, 92, 103}, {68, 84, 109}}};
#ifdef OV10_VARIANT_A
        const bool have_on = false;      // la tabella con potenza letta e' quella della D
#else
        const bool have_on = true;
#endif
        for (int pw = 0; pw < (have_on ? 2 : 1); pw++) {
            printf("\n== STALLO IN VIRATA, %s (KIAS modello / NATOPS OV-10D fig. 4-1)\n   peso lb       n    flap 0         flap 20        flap 40\n", pw ? "POTENZA MILITARE (solo informativo)" : "MOTORI AL MINIMO DI VOLO");
            for (int i = 0; i < 3; i++) for (int j = 0; j < 2; j++) {
                printf("   %6d    %.2f ", 10000 + 2000 * i, n[j]);
                for (int f = 0; f < 3; f++) {
                    Cond c{(10000 + 2000 * i) * LB, RHO0, 20.0 * f, 0, (double)pw, (double)pw}; c.n = n[j];
                    const double v = ias(stall_speed(c)), ref = pw ? t_on[j][f][i] : t_off[j][f][i];
                    printf("   %5.1f / %3.0f%s", v, ref, pw ? " " : near_(v, ref, 3.5));
                }
                printf("\n");
            }
        }
    }
    printf("\n== VELOCITA' MASSIMA in volo livellato, potenza militare, 10000 lb   [A: 249 KTAS s.l.m., 255-258 a 5000 ft, 246-250 a 10000 ft, 230-240 a 20000 ft; D: 259 s.l.m., circa 261 a 10000 ft, circa 254 a 20000 ft]\n");
#ifdef OV10_VARIANT_A
    const double vm_ref[] = {249, 256.5, 248, 235}, vm_tol[] = {1.5, 7.5, 3.5, 7};
#else
    const double vm_ref[] = {259, 0, 261, 254}, vm_tol[] = {3, 0, 3, 5};
#endif
    int iv = 0;
    for (double ft : {0.0, 5000.0, 10000.0, 20000.0}) {
        Cond c{10000 * LB, rho_at(ft), 0, 0, 1, 1};
        double v = vmax(c);
        printf("   %6.0f ft: %5.1f KTAS  %5.1f KEAS%s\n", ft, v, v * std::sqrt(c.rho / RHO0), near_(v, vm_ref[iv], vm_tol[iv])); iv++;
    }
    printf("\n== SALITA a potenza militare   [Jane's 3020 ft/min, aero-web 2600; velocita' F6: 134 KIAS s.l.m., 125 a 10000 ft, 122 a 20000 ft]\n");
    for (double w : {8000.0, 9908.0, 12000.0, 14444.0})
        for (double ft : {0.0, 10000.0, 20000.0}) {
            Cond c{w * LB, rho_at(ft), 0, 0, 1, 1};
            double vb, rb; best_climb(c, vb, rb);
            double at = ft == 0 ? 134 : (ft == 10000 ? 125 : 122);
            printf("   %6.0f lb %6.0f ft: migliore %5.0f ft/min a %3.0f KIAS; alla velocita' del manuale (%3.0f KIAS) %5.0f ft/min\n", w, ft, rb * FPM, vb, at, roc(c, at * KT / std::sqrt(c.rho / RHO0)) * FPM);
        }
    {   // NATOPS fig. 11-15 (prove di volo, 1 gen. 1970): tempo di salita dal livello del mare, potenza militare, indice 0
        printf("\n== TEMPO DI SALITA dal livello del mare, minuti (modello / NATOPS fig. 11-15), velocita' della tabella del manuale\n");
        printf("   peso lb     5000 ft       10000 ft      15000 ft      20000 ft      25000 ft\n");
#ifdef OV10_VARIANT_A
        const double sched_ft[] = {0, 5000, 10000, 15000, 20000, 25000, 30000}, sched_kt[] = {134, 129, 125, 122, 122, 119, 113};
        const double ref[4][5] = {{1.8, 3.4, 5.1, 8.9, 13.7}, {1.9, 4.6, 8.0, 13.1, 22.9}, {2.5, 6.3, 11.8, 21.8, 0}, {3.8, 8.7, 17.5, 0, 0}};
        const double ws[] = {8000, 10000, 12000, 14000};
#else   // NATOPS OV-10D fig. 11-17 (prove di volo 15 nov. 1977), indice 50; letture con margine del 10%
        const double sched_ft[] = {0, 5000, 10000, 15000, 20000, 25000, 30000}, sched_kt[] = {144, 139, 133, 129, 126, 125, 125};
        const double ref[4][5] = {{1.3, 2.8, 4.7, 7.4, 11.3}, {1.3, 3.4, 6.2, 10.1, 17.0}, {1.8, 4.6, 8.5, 14.9, 0}, {2.3, 5.4, 10.0, 18.5, 0}};
        const double ws[] = {10000, 12000, 14000, 15000};
#endif
        for (int i = 0; i < 4; i++) {
            printf("   %6.0f ", ws[i]);
            double t = 0, w = ws[i]; bool ok = true;
            for (int k = 0; k < 5; k++) {
                for (double ft = k * 5000.0 + 250; ft < (k + 1) * 5000.0 && ok; ft += 500) {
                    int j = (int)(ft / 5000); double f = ft / 5000 - j;
                    double kias = sched_kt[j] + f * (sched_kt[j + 1] - sched_kt[j]);
                    Cond c{w * LB, rho_at(ft), 0, 0, 1, 1};
                    double r = roc(c, kias * KT / std::sqrt(c.rho / RHO0)) * FPM;
                    if (r < 50) ok = false; else t += 500.0 / r;
                }
                if (ok) printf("  %5.1f /", t); else printf("     -  /");
                if (ref[i][k] > 0) printf(" %4.1f%s", ref[i][k], near_(t, ref[i][k], 0.13 * ref[i][k] + 0.2)); else printf("   -  ");
            }
            printf("\n");
        }
    }
    {   // NATOPS fig. 11-24 e 11-25 (prove di volo): quota con 100 ft/min residui, potenza militare, giorno standard
        printf("\n== TANGENZA PRATICA (100 ft/min), ft (modello / NATOPS)\n   peso lb    due motori (fig. 11-24)    un motore (A fig. 11-25, D fig. 11-28 a indice 70)\n");
#ifdef OV10_VARIANT_A
        const double ws[] = {8000, 10000, 12000, 14000}, two[] = {32200, 26800, 21900, 17500}, one[] = {16200, 9700, 3400, 0};
#else   // NATOPS OV-10D fig. 11-27 (indice 50) e tangenza con un motore (indice 70)
        const double ws[] = {10000, 12000, 14000, 15000}, two[] = {32500, 28100, 23900, 22100}, one[] = {15100, 10700, 0, 0};
#endif
        for (int i = 0; i < 4; i++) {
            double res[2];
            for (int se = 0; se < 2; se++) {
#ifndef OV10_VARIANT_A
                g_di = se ? 20 : 0;                  // fig. 11-28: un motore a indice 70, cioe' 20 oltre l'aereo pulito
#endif
                res[se] = ceiling_ft(ws[i], se == 1, 250);
            }
            g_di = 0;
            printf("   %6.0f     %6.0f / %6.0f%s          %6.0f / %6.0f%s\n", ws[i], res[0], two[i], near_(res[0], two[i], 1300), res[1], one[i], near_(res[1], one[i], 2100));
        }
    }
#ifdef OV10_VARIANT_A
    printf("\n== DISCESA al minimo, 177 KIAS s.l.m.   [NATOPS fig. 11-48, prove di volo: 1245 ft/min a 8000 lb, 1320 a 10000, 1500 a 12000]\n");
    for (double w : {8000.0, 10000.0, 12000.0}) {
        Cond c{w * LB, RHO0, 0, 0, 0, 0};
        const double d = -roc(c, 177 * KT) * FPM;
        printf("   %6.0f lb: %5.0f ft/min%s\n", w, d, near_(d, w < 9000 ? 1245 : w < 11000 ? 1320 : 1500, 310));      // il manuale cresce col peso, il modello no
    }
#else
    printf("\n== DISCESA al minimo alla velocita' del manuale, ft/min (modello / NATOPS OV-10D fig. 11-54)\n");
    {
        const double ws[] = {10000, 12000, 14000}, kc[] = {124, 136, 147}, r0[] = {616, 793, 963}, r10[] = {997, 1143, 1295};
        for (int i = 0; i < 3; i++) {
            Cond c{ws[i] * LB, RHO0, 0, 0, 0, 0}, d{ws[i] * LB, rho_at(10000), 0, 0, 0, 0};
            const double d0 = -roc(c, kc[i] * KT) * FPM, d10 = -roc(d, kc[i] * KT / std::sqrt(d.rho / RHO0)) * FPM;
            printf("   %6.0f lb a %3.0f KCAS: s.l.m. %5.0f / %4.0f%s  10000 ft %5.0f / %4.0f%s\n", ws[i], kc[i], d0, r0[i], near_(d0, r0[i], 30), d10, r10[i], near_(d10, r10[i], 86));
        }
    }
#endif
    {   // freno delle eliche al minimo [NA 3-17, 6-2]
        Cond c{10500 * LB, RHO0, 0, 0, 0, 0}; const double w = c.m * G;
        const double d90 = (-roc(c, 130 * KT) + 2 * eng::spin_drag(0.90, 0, 130, 1) / w) * FPM;
        g_tol = true; const double a = -roc(c, 130 * KT) * FPM, b = -roc(c, 225 * KT) * FPM; g_tol = false;
        printf("\n== MINIMO DI VOLO, 10500 lb, pulito: 90%% di giri a 130 KIAS %.0f ft/min%s [1200-1400];  T.O./LAND a 225 KIAS %.0f%s [circa 4000], a 130 KIAS %.0f;  NORMAL a 225 %.0f\n",
               d90, chk(d90, 1100, 1500), b, chk(b, 3300, 4700), a, -roc(c, 225 * KT) * FPM);
    }
    printf("\n== UN MOTORE (destro in bandiera), potenza militare, s.l.m.   [F6: 100 ft/min fra circa 10000 e 13000 lb]\n");
    for (double w : {9000.0, 10000.0, 11000.0, 12000.0, 13000.0}) {
        Cond c{w * LB, RHO0, 0, 0, 1, 0}; c.run_r = false;
        double vb, rb; best_climb(c, vb, rb);
        printf("   %6.0f lb: %5.0f ft/min a %3.0f KIAS (ali livellate, pedale che annulla l'imbardata)\n", w, rb * FPM, vb);
    }
    printf("\n== CARICHI ESTERNI: effetto dell'indice di resistenza   [NATOPS OV-10D 11-23: con un motore -85 ft/min ogni 50 punti]\n");
    for (double di : {0.0, 50.0, 100.0}) {
        g_di = di;
        Cond c1{10000 * LB, RHO0, 0, 0, 1, 0}; c1.run_r = false;
        Cond c2{10000 * LB, RHO0, 0, 0, 1, 1};
        double vb, rb; best_climb(c1, vb, rb);
        printf("   indice %3.0f: un motore %5.0f ft/min, velocita' massima %5.1f kt\n", 50 + di, rb * FPM, vmax(c2));
    }
    {   // NATOPS OV-10D fig. 11-27: tangenza pratica a indice 50 / 100 / 150
        const double ws[] = {10000, 12000, 14000}, ref[3][3] = {{32500, 31400, 30500}, {28100, 27000, 26000}, {23900, 22900, 22000}};
        printf("   tangenza pratica, ft (modello / NATOPS fig. 11-27) a indice 50, 100, 150\n");
        for (int i = 0; i < 3; i++) {
            printf("   %6.0f lb:", ws[i]);
            for (int d = 0; d < 3; d++) {
                g_di = 50.0 * d;
                const double ft = ceiling_ft(ws[i], false, 250);
#ifdef OV10_VARIANT_A
                printf("   %6.0f / %6.0f", ft, ref[i][d]);       // riferimento della D: per l'A solo informativo
#else
                printf("   %6.0f / %6.0f%s", ft, ref[i][d], near_(ft, ref[i][d], 600));
#endif
            }
            printf("\n");
        }
        // esempio stampato a pag. 11-43: 5000 ft, 12000 lb, indice 100, 168 KCAS -> 635 lb/h, 28.6 nmi ogni 100 lb
        g_di = 50;
        Cond c{12000 * LB, rho_at(5000), 0, 0, 0.5, 0.5};
        double V = 168 * KT / std::sqrt(c.rho / RHO0), lo = 0, hi = 1;
        for (int i = 0; i < 30; i++) { c.thr_l = c.thr_r = 0.5 * (lo + hi); if (roc(c, V) > 0) hi = c.thr_l; else lo = c.thr_l; }
        Model m; Env env; env.rho = c.rho;
        for (int k = 0; k < 2; k++) { m.e[k].running = true; m.e[k].rpm = 1; m.c.condition[k] = true; m.c.throttle[k] = c.thr_l; }
        for (int i = 0; i < 3; i++) m.step_systems(env, 1000.0);
        double ff = (m.e[0].fuel_flow + m.e[1].fuel_flow) / LB * 3600;
        printf("   crociera a 5000 ft, 12000 lb, indice 100, 168 KCAS: %4.0f lb/h (NATOPS 635), %4.1f nmi ogni 100 lb (28.6)\n", ff, V / KT / ff * 100);
    }
    g_di = 0;
    printf("\n== EQUILIBRIO E STABILITA' a 9908 lb\n");
    for (double k : {70.0, 90.0, 120.0, 150.0, 200.0, 240.0}) {
        for (int f = 0; f < 2; f++) {
            if (f == 1 && k > 120) continue;
            if (f == 0 && k < 90) continue;
            Cond c{9908 * LB, RHO0, f ? 40.0 : 0.0, f ? 1.0 : 0.0, 0.5, 0.5};
            double a, p, g;
            // potenza per il volo livellato
            double lo = 0, hi = 1;
            for (int i = 0; i < 30; i++) { c.thr_l = c.thr_r = 0.5 * (lo + hi); if (roc(c, k * KT) > 0) hi = c.thr_l; else lo = c.thr_l; }
            if (!trim(c, k * KT, a, p, g)) { printf("   %3.0f KIAS flap %2.0f: nessun equilibrio\n", k, c.flap); continue; }
            Result r0 = eval(c, k * KT, a, p), r1 = eval(c, k * KT, a + 0.01, p);
            double q = 0.5 * RHO0 * k * KT * k * KT;
            double cma = (r1.M.y - r0.M.y) / 0.01 / (q * geo::S * geo::C), cla = -(r1.F.z - r0.F.z) / 0.01 / (q * geo::S);
            printf("   %3.0f KIAS flap %2.0f: alpha %5.1f  barra %+5.2f  manetta %4.2f  CL %4.2f  L/D %4.1f  Cm_alpha %+6.3f  margine statico %4.1f%%\n",
                   k, c.flap, a / D2R, p, c.thr_l, r0.CL, r0.CL / r0.CD, cma, -cma / cla * 100);
        }
    }
    printf("\n== SEGNI E DERIVATE LATERALI a 150 KIAS\n");
    {
        Cond c{9908 * LB, RHO0, 0, 0, 0.5, 0.5};
        double V = 150 * KT, a, p, g; trim(c, V, a, p, g);
        double q = 0.5 * RHO0 * V * V, qsb = q * geo::S * geo::B;
        Result r0 = eval(c, V, a, p), rb = eval(c, V, a, p, 0.02), rr = eval(c, V, a, p, 0, 0.2), ry = eval(c, V, a, p, 0, 0, 0.2);
        printf("   Cn_beta %+6.3f (deve essere +)   Cl_beta %+6.3f (deve essere -)   CY_beta %+6.3f (-)\n",
               (rb.M.z - r0.M.z) / 0.02 / qsb, (rb.M.x - r0.M.x) / 0.02 / qsb, (rb.F.y - r0.F.y) / 0.02 / (q * geo::S));
        printf("   barra a destra 20%%: Cl %+7.4f (+)  Cn %+7.4f      pedale destro 20%%: Cn %+7.4f (+)\n",
               (rr.M.x - r0.M.x) / qsb, (rr.M.z - r0.M.z) / qsb, (ry.M.z - r0.M.z) / qsb);
        // rollio a regime: p tale che Mx = 0 con barra tutta a destra
// Qui incidenza e derapata sono bloccate: in volo libero la derapata favorevole aggiunge il 12-17%, e il confronto col manuale si fa li' (banco comandi)
#ifdef OV10_VARIANT_A
        const double ROLL_V = 250, ROLL_LO = 160, ROLL_HI = 200; printf("   velocita' di rollio a regime, barra a fondo corsa   [NATOPS OV-10A 4-3: oltre 160 gradi/s ad alta velocita', vicino a 200 da 300 KIAS]\n");
#else
        const double ROLL_V = 200, ROLL_LO = 108, ROLL_HI = 116; printf("   velocita' di rollio a regime, barra a fondo corsa   [112 da ferma = 125 in volo libero; NATOPS OV-10D 4-3: 128 gradi/s ad alta velocita']\n");
#endif
        for (double kk : {100.0, 150.0, 200.0, 250.0, 300.0}) {
            double Vk = kk * KT, ak, pk, gk; trim(c, Vk, ak, pk, gk);
            Model m; m.e[0].running = m.e[1].running = true; m.c.throttle[0] = m.c.throttle[1] = 0.5; m.c.gear_down = false; m.gear = 0; m.c.pitch = pk; m.c.roll = 1;
            Env env; Vec v(Vk * std::cos(ak), 0, Vk * std::sin(ak));
            double lo = 0, hi = 6;
            for (int i = 0; i < 40; i++) { double mid = 0.5 * (lo + hi); Result r = m.step(v, Vec(mid, 0, 0), CG, env, 1000.0); if (r.M.x > 0) lo = mid; else hi = mid; }
            printf("      %3.0f KIAS: %3.0f gradi/s%s\n", kk, lo / D2R, kk >= ROLL_V ? chk(lo / D2R, ROLL_LO, ROLL_HI) : " ");
        }
    }
    printf("\n== MOTORE: spinta e consumo\n");
    for (double k : {0.0, 60.0, 120.0, 180.0, 240.0}) {
        double vi; double T = Model::prop_thrust(eng::P_MAX, k * KT, RHO0, vi);
        printf("   %3.0f kt: spinta %5.0f N per elica (rendimento %.2f)\n", k, T, k > 0 ? T * k * KT / eng::P_MAX : 0.0);
    }
    {   // NATOPS fig. 11-29..11-31 (prove di volo): miglia nautiche ogni 100 lb, due motori, indice di resistenza 0
        printf("   AUTONOMIA CHILOMETRICA, nmi ogni 100 lb (modello / NATOPS fig. 11-29..31)\n");
        struct Pt { double ft, w, kcas, ref; };
#ifdef OV10_VARIANT_A
        const Pt pts[] = {{0, 10000, 120, 29.2}, {0, 10000, 158, 32.6}, {0, 10000, 200, 30.7}, {0, 10000, 240, 27.2}, {0, 8000, 150, 34.2},
                          {0, 12000, 170, 30.9}, {10000, 10000, 106, 35.8}, {10000, 10000, 148, 41.5}, {10000, 10000, 200, 37.4},
                          {10000, 8000, 141, 44.0}, {10000, 12000, 160, 38.3}, {20000, 10000, 139, 49.7}, {20000, 8000, 129, 55.4}};
        const double alt[] = {0, 5000, 10000, 15000, 20000}, ref[] = {948, 838, 725, 623, 530};
#else   // NATOPS OV-10D fig. 11-32..34, indice 50: massimi delle curve e punti a potenza normale
        const Pt pts[] = {{0, 10000, 160, 28.1}, {0, 15000, 188, 25.7}, {0, 10000, 241, 23.1}, {10000, 10000, 153, 36.1}, {10000, 12000, 162, 34.2},
                          {10000, 15000, 174, 30.9}, {10000, 10000, 207, 30.4}, {20000, 10000, 136, 44.3}, {20000, 12000, 149, 39.8},
                          {20000, 14000, 161, 36.3}, {20000, 10000, 172, 40.7}};
        const double alt[] = {0, 5000, 10000, 15000, 20000}, ref[] = {1218, 1076, 934, 802, 681};
#endif
        for (const Pt& q : pts) {
            Cond c{q.w * LB, rho_at(q.ft), 0, 0, 0.5, 0.5};
            double V = q.kcas * KT / std::sqrt(c.rho / RHO0), lo = 0, hi = 1;
            for (int i = 0; i < 30; i++) { c.thr_l = c.thr_r = 0.5 * (lo + hi); if (roc(c, V) > 0) hi = c.thr_l; else lo = c.thr_l; }
            Model m; Env env; env.rho = c.rho;
            for (int k = 0; k < 2; k++) { m.e[k].running = true; m.e[k].rpm = 1; m.c.condition[k] = true; m.c.throttle[k] = c.thr_l; }
            for (int i = 0; i < 3; i++) m.step_systems(env, 1000.0);
            double ff = (m.e[0].fuel_flow + m.e[1].fuel_flow) / LB * 3600;
            printf("   %5.0f ft %6.0f lb %3.0f KCAS: %4.0f lb/h, %4.1f / %4.1f%s\n", q.ft, q.w, q.kcas, ff, V / KT / ff * 100, q.ref, near_(V / KT / ff * 100, q.ref, 0.055 * q.ref));
        }
        printf("   CONSUMO a potenza militare, lb/h (modello / NATOPS):");
        for (int i = 0; i < 5; i++) {
            Model m; Env env; env.rho = rho_at(alt[i]);
            for (int k = 0; k < 2; k++) { m.e[k].running = true; m.e[k].rpm = 1; m.c.condition[k] = true; m.c.throttle[k] = 1; }
            for (int j = 0; j < 3; j++) m.step_systems(env, 1000.0);
            const double ff = (m.e[0].fuel_flow + m.e[1].fuel_flow) / LB * 3600;
            printf("  %.0f/%.0f%s", ff, ref[i], near_(ff, ref[i], 0.07 * ref[i]));
        }
        printf("\n");
    }
    printf("\n== UN MOTORE: salita, planata e controllo\n");
#ifndef OV10_VARIANT_A
    {   // NATOPS OV-10D fig. 11-20..22, indice 50, giorno standard
        const double ft[] = {0, 4000, 8000}, w[] = {10000, 12000, 14000}, ref[3][3] = {{1300, 870, 540}, {1075, 670, 355}, {845, 455, 0}};
        for (int i = 0; i < 3; i++) {
            printf("   salita a %4.0f ft:", ft[i]);
            for (int j = 0; j < 3; j++) {
                Cond c{w[j] * LB, rho_at(ft[i]), 0, 0, 1, 0}; c.run_r = false; double vb, rb; best_climb(c, vb, rb);
                printf("   %5.0f lb %5.0f / %4.0f a %3.0f KIAS%s", w[j], rb * FPM, ref[i][j], vb, near_(rb * FPM, ref[i][j], SE_CLIMB_TOL));
            }
            printf("\n");
        }
        for (double lb : {11000.0, 12000.0}) { const double d = glide(lb, 0); printf("   planata a %.0f lb, due eliche in bandiera, 130 KIAS: %.1f miglia ogni 5000 ft (NATOPS 8.2, dato stimato dal costruttore: contano di piu' le prove di volo con un motore)%s, col carrello %.1f\n", lb, d, near_(d, 8.2, 1.4), glide(lb, 1)); }
        const double vm[2][3] = {{83.7, 90.7, 98.6}, {71.5, 83.4, 94.0}};
        for (int f = 0; f < 2; f++) for (int j = 0; j < 3; j++) { const double v = ias_from_cas(vmc(w[j], 20 * f)); printf("   velocita' minima di controllo a %5.0f lb flap %2d: %5.1f / %4.1f KIAS (fig. 11-50, 11-51)%s\n", w[j], 20 * f, v, vm[f][j], near_(v, vm[f][j], f ? 9 : 5)); }
    }
#endif
    printf("\n== DERAPATA A PRUA COSTANTE, solo informativo: i dati NASA CR-2135 sono di cellule diverse (ali di 30 e 34 ft, la nostra 40)\n"
           "   [YOV-10 STOL flap 0: 100 kt 1.30 / 1.75 / 0.78, 125 kt 1.22 / 1.27 / 1.4;  30 ft a 60-75 kt: 0.5 / 2.4]\n");
    sideslip(66, 9908, 20); sideslip(100, 9908, 0); sideslip(125, 9908, 0);
    printf("   rollio olandese senza smorzatore:");
    for (double k : {85.0, 125.0, 190.0, 250.0}) { double wn, z; dutch(k, wn, z); printf("  %3.0f kt %.2f rad/s smorzamento %.3f%s", k, wn, z, chk(z, 0.08, 0.30)); }
    printf("\n   rollio olandese con lo smorzatore:");
    for (double k : {85.0, 125.0, 190.0, 250.0}) {      // a 190 KIAS si deve spegnere entro 1.5 cicli [NA 3-25]: qui il residuo dopo 1.5 cicli
        double wn, z; dutch(k, wn, z, true);
        printf("  %3.0f kt smorzamento %.3f, residuo %.0f%%%s", k, z, 100 * std::exp(-2 * PI * z / std::sqrt(1 - z * z) * 1.5), k == 190 ? chk(z, 0.25, 0.35) : chk(z, 0.18, 0.60));
    }

    printf("\n");
    {
        printf("\n== DATI ARIA (ov10_airdata.h)\n   errore di posizione a 100, 150, 240 KIAS: %.1f %s %.1f %s %.1f %s", position_error(100), near_(position_error(100), 2.6, 0.01), position_error(150), near_(position_error(150), 1.5, 0.01), position_error(240), near_(position_error(240), 1.9, 0.01));
        // esempio stampato a pag. 11-1: 10000 ft, CAS 130 kt, Mach 0.235
        const double p10 = 69682.0, a10 = 638.3;     // atmosfera standard: Pa, nodi
        const double tas = 0.235 * a10, eas = tas * std::sqrt(rho_at(10000) / RHO0), cas = cas_from_eas(eas, p10);
        printf("\n   Mach 0.235 a 10000 ft: %.1f KCAS / 130 %s;  250 KEAS a 20000 ft: %.1f KCAS (deve superare l'equivalente) %s\n", cas, near_(cas, 130, 1), cas_from_eas(250, 46563), chk(cas_from_eas(250, 46563), 251, 260));
    }
    {
        WeightOnWheel w; w.reset(true);
        bool a = true; for (int i = 0; i < 40; i++) a = a && w.step(0.0, 1.8, 0.01);        // primi 0.4 s: gambe non ancora cariche
        bool b = true; for (int i = 0; i < 200; i++) b = w.step(0.47, 1.8, 0.01);
        const bool hop = w.step(0.0, 1.9, 0.05); w.step(0.47, 1.8, 0.01);                    // rimbalzo di 0.05 s
        bool c = true; for (int i = 0; i < 30; i++) c = w.step(0.47, 3.2, 0.01);              // in volo con la compressione rimasta all'ultimo valore
        bool d = true; for (int i = 0; i < 30; i++) d = w.step(0.0, 2.4, 0.01);               // passaggio basso, gambe estese
        w.reset(false); bool e = false; for (int i = 0; i < 30; i++) e = e || w.step(0.0, 500, 0.01);
        printf("\n== PESO SULLA RUOTA SINISTRA (ov10_ground.h)\n   avvio %d%s fermo %d%s rimbalzo %d%s in volo %d%s passaggio basso %d%s partenza in volo %d%s\n",
               a, chk(a, 1, 1), b, chk(b, 1, 1), hop, chk(hop, 1, 1), c, chk(c, 0, 0), d, chk(d, 0, 0), e, chk(e, 0, 0));
        const double p[] = {prop_pitch_arg(-1, 0), prop_pitch_arg(0, 0), prop_pitch_arg(1, 0), prop_pitch_arg(1, 1), prop_pitch_arg(0, 1)};
        printf("   passo mostrato: inversione %.2f%s GROUND START %.2f%s volo %.2f%s bandiera %.2f%s %.2f%s\n", p[0], chk(p[0], -1.001, -0.999), p[1], chk(p[1], -0.7, -0.6), p[2], chk(p[2], -0.001, 0.001), p[3], chk(p[3], 0.999, 1.001), p[4], chk(p[4], 0.999, 1.001));
    }
    ground_tests();
    feather_test();
    dynamics();
    engine_tests();
    cue_tests();
    printf("\n== CONFRONTI CON TOLLERANZA: %d, fuori %d\n", n_chk, n_bad);
    return n_bad ? 1 : 0;
}
