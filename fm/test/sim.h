// Attrezzi comuni dei banchi di volo: equilibrio completo, 6 gradi di liberta' e carrello con la legge della molla di DCS. Senza DCS.
// Assi "aeronautici" del nucleo (x avanti, y destra, z basso). Con OV10_CORE_T usa la copia a costanti modificabili (tunable.py).
#pragma once
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <functional>
#include <string>
#include <vector>
#ifdef OV10_CORE_T
#include "core_t.h"
#else
#include "../src/ov10_core.h"
#endif
#include "../src/ov10_airdata.h"
#include "../src/ov10_cues.h"
#include "../src/ov10_ground.h"
#include "../src/ov10_stall.h"

namespace sim {
using namespace ov10;
const double G = 9.80665;

struct Plane {                         // massa, baricentro (assi del nucleo), inerzie
    double m = 5000; Vec cg{0.032, 0, -0.045};
    double Ixx = 15500, Iyy = 17500, Izz = 30500, Ixz = 2000;      // come entry.lua
};
struct Conf { double kt = 120, flap = 0, gear = 0, thr[2] = {0, 0}, rho = RHO0, di = 0; bool run[2] = {true, true}; Health h; };      // h: danni (systems.cpp)

inline Model make(const Conf& c) {
    Model m; m.h = c.h;
    for (int k = 0; k < 2; k++) { m.c.condition[k] = c.run[k]; m.c.throttle[k] = clampd(c.thr[k], 0, 1); m.set_running(k, c.run[k]); }
    m.c.flap_target = m.flap = c.flap; m.c.gear_down = c.gear > .5; m.gear = c.gear; m.c.stores_di = c.di; m.c.yaw_damper = false;
    return m;
}
inline Vec gravity(double th, double ph) { return Vec(-G * std::sin(th), G * std::cos(th) * std::sin(ph), G * std::cos(th) * std::cos(ph)); }

// Equilibrio in volo dritto. level: manetta (uguale) incognita e rampa gam data; altrimenti manette date e rampa libera.
// hold_beta: derapata data e inclinazione libera; altrimenti inclinazione data e derapata libera.
struct Eq { double alpha = .08, theta = .08, p = 0, r = 0, y = 0, lat = 0, thr = .3, gam = 0, beta = 0, phi = 0; bool ok = false; Model m; Result res; };
inline Eq trim(Conf c, const Plane& pl, bool level, double gam = 0, bool hold_beta = false, double fixed = 0, const Eq* guess = nullptr) {
    Eq t; if (guess) { t = *guess; t.ok = false; } else t.thr = c.thr[0];
    const double V = c.kt * KT / std::sqrt(c.rho / RHO0);
    const int n = level ? 7 : 6;
    double x[7] = {t.alpha, t.theta, t.p, t.r, t.y, guess ? (hold_beta ? t.phi : t.beta) : 0, t.thr};
    auto f = [&](const double* q, double* o, Eq* keep) {
        Conf k = c; if (level) k.thr[0] = k.thr[1] = q[6];
        Model m = make(k); m.c.pitch = q[2]; m.c.roll = q[3]; m.c.yaw = q[4];
        const double be = hold_beta ? fixed : q[5], ph = hold_beta ? q[5] : fixed;
        const Vec v(V * std::cos(q[0]) * std::cos(be), V * std::sin(be), V * std::sin(q[0]) * std::cos(be));
        Env e; e.rho = c.rho; Result r;
        for (int i = 0; i < 3; i++) r = m.step(v, Vec(), pl.cg, e, 1000.0);              // passo enorme: motori, scia e superfici a regime
        const Vec a = r.F * (1 / pl.m) + gravity(q[1], ph);
        const double sg = (v.x * std::sin(q[1]) - (v.y * std::sin(ph) + v.z * std::cos(ph)) * std::cos(q[1])) / V;
        o[0] = a.x / G; o[1] = a.z / G; o[2] = a.y / G;
        o[3] = r.M.x / (pl.m * G); o[4] = r.M.y / (pl.m * G); o[5] = r.M.z / (pl.m * G); if (level) o[6] = sg - std::sin(gam);
        if (keep) { keep->m = m; keep->res = r; keep->gam = std::asin(clampd(sg, -1, 1)); keep->beta = be; keep->phi = ph; }
    };
    for (int it = 0; it < 80; it++) {
        double o[7], d[7], J[7][8], err = 0; f(x, o, nullptr); for (int i = 0; i < n; i++) err += std::fabs(o[i]);
        if (err < 1e-6) { t.ok = true; break; }
        for (int j = 0; j < n; j++) { double q[7]; memcpy(q, x, sizeof q); q[j] += 1e-4; f(q, d, nullptr); for (int i = 0; i < n; i++) J[i][j] = (d[i] - o[i]) / 1e-4; }
        for (int i = 0; i < n; i++) J[i][n] = -o[i];
        for (int i = 0; i < n; i++) {
            int b = i; for (int k = i + 1; k < n; k++) if (std::fabs(J[k][i]) > std::fabs(J[b][i])) b = k;
            if (std::fabs(J[b][i]) < 1e-12) return t;
            std::swap(J[i], J[b]);
            for (int k = 0; k < n; k++) if (k != i) { const double z = J[k][i] / J[i][i]; for (int l = i; l <= n; l++) J[k][l] -= z * J[i][l]; }
        }
        const double lim[7] = {.04, .06, .2, .2, .2, .06, .15}, lo[7] = {-.5, -1.5, -1, -1, -1, -.7, 0}, hi[7] = {.6, 1.5, .999, .999, .999, .7, .999};
        for (int i = 0; i < n; i++) x[i] = clampd(x[i] + clampd(J[i][n] / J[i][i], -lim[i], lim[i]), lo[i], hi[i]);
    }
    double last[7]; f(x, last, &t);
    t.alpha = x[0]; t.theta = x[1]; t.p = x[2]; t.r = x[3]; t.y = x[4]; t.thr = level ? x[6] : c.thr[0];
    t.ok = t.ok && std::fabs(t.p) <= 1 && std::fabs(t.r) <= 1 && std::fabs(t.y) <= 1 && (!level || (t.thr >= -.005 && t.thr <= 1.005));
    return t;
}
inline double elev_deg(const Eq& q) { return q.m.d_elev / D2R; }      // con lo sforzo di barra q.p e' una forza, non una posizione
inline double elev_deg(double stick) { return -stick * (stick >= 0 ? geo::ELEV_UP : geo::ELEV_DN) / D2R; }      // + = bordo d'uscita in basso

// ------------------------------------------------------------------ carrello: legge della molla come in gear.cpp, ruota sotto il punto di contatto.
// Aderenza laterale STIMA: satura a circa 6 gradi di deriva della ruota; attriti di Suspension.lua.
struct Leg { double x, y, z, stroke, k, rate, pre, red, cd, cb, brake; };        // z del contatto a gamba estesa; brake N massimi
const double MU_ROLL = .025, MU_STAT = .65;
inline double MU_SIDE = .65;
struct Gear { Leg leg[3]; double x[3] = {}, N[3] = {}, Nmax[3] = {}, xmax[3] = {}; bool on[3] = {}; };
inline Gear load_gear(const std::string& mod);                                  // legge Suspension.lua e OV-10D.lua

struct Sim {
    Model m; Env env; Plane pl; Gear g; bool ground = false;                     // ground: suolo a quota 0
    Vec v, w; double phi = 0, theta = 0, psi = 0, alt = 1000, north = 0, east = 0, t = 0;      // alt = quota dell'ORIGINE del modello
    Vec wind;                                                                    // m/s, assi terra (nord, est, giu')
    double steer = 0, brake[2] = {0, 0};                                         // gradi, 0..1
    Vec vb_air, acc;                                                             // ultima velocita' all'aria e fattore di carico (assi corpo, g)
    WeightOnWheel wow; double freeze_dt = 0;
    inline static bool ROUGH = false; inline static unsigned long long SEED = 1;      // stallo non simmetrico: lo accende flight.cpp; ogni Sim nuovo riparte dallo stesso seme
    StallAsym sa; bool sa_on = false; int sub = 1;
    void body(double R[3][3]) const {                                            // da corpo a terra
        const double a = std::cos(phi), b = std::sin(phi), c = std::cos(theta), d = std::sin(theta), e = std::cos(psi), f = std::sin(psi);
        const double q[3][3] = {{c * e, b * d * e - a * f, a * d * e + b * f}, {c * f, b * d * f + a * e, a * d * f - b * e}, {-d, b * c, a * c}};
        memcpy(R, q, sizeof q);
    }
    static Vec mul(const double R[3][3], const Vec& q) { return Vec(R[0][0] * q.x + R[0][1] * q.y + R[0][2] * q.z, R[1][0] * q.x + R[1][1] * q.y + R[1][2] * q.z, R[2][0] * q.x + R[2][1] * q.y + R[2][2] * q.z); }
    static Vec tmul(const double R[3][3], const Vec& q) { return Vec(R[0][0] * q.x + R[1][0] * q.y + R[2][0] * q.z, R[0][1] * q.x + R[1][1] * q.y + R[2][1] * q.z, R[0][2] * q.x + R[1][2] * q.y + R[2][2] * q.z); }
    void from(const Eq& tr, double alt_m) {
        m = tr.m; v = Vec(); const double V = tr.res.V; v = Vec(V * std::cos(tr.alpha) * std::cos(tr.beta), V * std::sin(tr.beta), V * std::sin(tr.alpha) * std::cos(tr.beta));
        w = Vec(); phi = tr.phi; theta = tr.theta; psi = 0; alt = alt_m; t = 0;
    }
    void step(double dt) {
        double R[3][3]; body(R);
        const Vec wb = tmul(R, wind); vb_air = v - wb;
        env.h_wing = ground ? std::max(alt - geo::WING_Z, .3) : 1000.0;
        env.n += (-m.out.F.z / (pl.m * G) - env.n) * std::min(dt / .3, 1.0);     // come ov10_fm.cpp
        if (ROUGH) { if (!sa_on) { sa.restart(SEED); sa_on = true; } sa.step(m.out.stall, dt); sa.apply(m); }
        env.v_surf = ground ? gs() * KT : -1;                                    // il suolo e' fermo: la leva sotto il minimo di volo guarda le ruote, non l'aria
        Result r = m.step(vb_air, w, pl.cg, env, dt);
        Vec F = r.F, M = r.M;
        for (int i = 0; i < 3 && ground; i++) {
            const Leg& l = g.leg[i]; const Vec p0 = Vec(l.x, l.y, l.z) - pl.cg;
            // quota del punto a gamba estesa rispetto al suolo: alt e' l'origine
            const Vec pe = mul(R, Vec(l.x, l.y, l.z)); const double gap = alt - pe.z, tilt = std::max(R[2][2], .3);
            const double x = std::max(0.0, -gap / tilt); g.on[i] = x > 0 && m.gear > .99; g.x[i] = x; g.N[i] = 0;
            if (!g.on[i]) continue;
            const Vec pc = p0 - Vec(0, 0, x); const Vec ve = mul(R, v + cross(w, pc));
            const double xd = ve.z / tilt, s = std::min(x, l.stroke);
            double N = (l.pre + l.k * std::pow(s, l.rate)) * std::min(s / l.red, 1.0) + (xd > 0 ? l.cd : l.cb) * xd + 5e6 * std::max(0.0, x - l.stroke);
            N = std::max(N, 0.0); g.N[i] = N; g.Nmax[i] = std::max(g.Nmax[i], N); g.xmax[i] = std::max(g.xmax[i], x);
            const double h = psi + (i == 0 ? steer * D2R : 0), ch = std::cos(h), sh = std::sin(h);
            const double vl = ve.x * ch + ve.y * sh, vs = -ve.x * sh + ve.y * ch;       // lungo e di traverso alla ruota
            double Fs = -MU_SIDE * N * clampd(vs / (std::fabs(vl) * std::tan(6 * D2R) + .15), -1, 1);
            double Fl = -(MU_ROLL * N + (i ? brake[i - 1] * l.brake : 0)) * clampd(vl / .1, -1, 1);
            const double lim = MU_STAT * N, tot = std::hypot(Fs, Fl); if (tot > lim) { Fs *= lim / tot; Fl *= lim / tot; }
            const Vec fb = tmul(R, Vec(Fl * ch - Fs * sh, Fl * sh + Fs * ch, -N));
            F += fb; M += cross(pc, fb);
        }
        acc = F * (1 / (pl.m * G));
        const double ds = dt / sub;                                                  // sub > 1: forze tenute per tutto il passo e moto integrato piu' fitto, per separare il modello dall'integratore
        for (int is = 0; is < sub; is++) { if (is) body(R);
        const Vec a = F * (1 / pl.m) + gravity(theta, phi) - cross(w, v);
        const Vec h(pl.Ixx * w.x - pl.Ixz * w.z, pl.Iyy * w.y, pl.Izz * w.z - pl.Ixz * w.x), q = M - cross(w, h);
        const double det = pl.Ixx * pl.Izz - pl.Ixz * pl.Ixz;
        v += a * ds; w += Vec((pl.Izz * q.x + pl.Ixz * q.z) / det, q.y / pl.Iyy, (pl.Ixz * q.x + pl.Ixx * q.z) / det) * ds;
        // assetto con la matrice (nessuna singolarita' a +-90 gradi)
        const double dW[3][3] = {{1, -w.z * ds, w.y * ds}, {w.z * ds, 1, -w.x * ds}, {-w.y * ds, w.x * ds, 1}}; double Q[3][3];
        for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) { Q[i][j] = 0; for (int k = 0; k < 3; k++) Q[i][j] += R[i][k] * dW[k][j]; }
        theta = std::asin(clampd(-Q[2][0] / std::sqrt(Q[2][0] * Q[2][0] + Q[2][1] * Q[2][1] + Q[2][2] * Q[2][2]), -1, 1)); phi = std::atan2(Q[2][1], Q[2][2]); psi = std::atan2(Q[1][0], Q[0][0]);
        body(R); const Vec vo = mul(R, v - cross(w, pl.cg)); alt -= vo.z * ds; north += vo.x * ds; east += vo.y * ds;
        }
        t += dt;
    }
    double keas() const { return std::sqrt(vb_air.x * vb_air.x + vb_air.y * vb_air.y + vb_air.z * vb_air.z) * std::sqrt(env.rho / RHO0) / KT; }
    double kias() const { return ias_from_cas(keas()); }
    double gs() const { double R[3][3]; body(R); const Vec e = mul(R, v); return std::hypot(e.x, e.y) / KT; }
    double vs() const { double R[3][3]; body(R); return -mul(R, v).z; }                                          // m/s, + in salita
};

// ------------------------------------------------------------------ lettura dei file Lua (come gear.cpp)
inline std::string slurp(const std::string& p) {
    FILE* f = fopen(p.c_str(), "rb"); if (!f) { printf("manca %s\n", p.c_str()); exit(2); }
    std::string t, o; char b[4096]; size_t n; while ((n = fread(b, 1, sizeof b, f)) > 0) t.append(b, n); fclose(f);
    for (size_t i = 0; i < t.size(); i++) { if (t[i] == '-' && i + 1 < t.size() && t[i + 1] == '-') while (i < t.size() && t[i] != '\n') i++; if (i < t.size()) o += t[i]; }
    return o;
}
inline double num(const std::string& t, const std::string& name, size_t from, size_t to, int n = 0, double def = -1e99) {
    for (size_t p = from; (p = t.find(name, p)) != std::string::npos && p < to; p += name.size()) {
        if (p && (isalnum((unsigned char)t[p - 1]) || t[p - 1] == '_')) continue;
        size_t q = p + name.size(); while (q < t.size() && isspace((unsigned char)t[q])) q++;
        if (t[q] != '=') continue;
        for (int k = 0;; k++) { while (q < t.size() && !isdigit((unsigned char)t[q]) && t[q] != '-' && t[q] != '.') q++; char* e; const double v = strtod(t.c_str() + q, &e); if (k == n) return v; q = e - t.c_str(); }
    }
    if (def > -1e98) return def;
    printf("manca %s\n", name.c_str()); exit(2);
}
inline Gear load_gear(const std::string& mod) {
    const std::string S = slurp(mod + "/Suspension.lua"), O = slurp(mod + "/OV-10D.lua"); Gear g;
    size_t e[4]; e[0] = S.find("wheel{", S.find("OV10D_suspension")); for (int i = 1; i < 4; i++) { e[i] = S.find("wheel{", e[i - 1] + 5); if (e[i] == std::string::npos) e[i] = S.size(); }
    for (int i = 0; i < 3; i++) {
        auto q = [&](const char* n, double d = -1e99) { return num(S, n, e[i], e[i + 1], 0, d); };
        const std::string p = i ? "main_gear_pos" : "nose_gear_pos"; Leg& l = g.leg[i];
        l.x = num(O, p, 0, O.size(), 0); l.z = -num(O, p, 0, O.size(), 1); l.y = (i == 0 ? 0 : i == 1 ? -1 : 1) * std::fabs(num(O, p, 0, O.size(), 2));
        l.stroke = q("stroke"); l.k = q("spring"); l.rate = q("rate"); l.pre = q("preload"); l.red = q("reduce"); l.cd = q("damper"); l.cb = q("back", l.cd * .6);
        l.brake = i ? q("brake") / q("radius") : 0;
    }
    return g;
}
}  // namespace sim
