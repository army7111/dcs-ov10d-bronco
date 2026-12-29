// Raffiche distribuite (ov10_gust.h) e variometro (ov10_dials.h), senza DCS: zero esatto in aria calma, spettro della norma nella turbolenza di Dryden, versi, effetto sull'aereo.
#include "sim.h"
#include "../src/ov10_gust.h"
#include "../src/ov10_dials.h"
#include "../src/ov10_systems.h"
using namespace sim;

static int bad = 0, total = 0;
static void chk(const char* what, double v, double lo, double hi, const char* src = "") {
    total++; const bool ok = v >= lo && v <= hi; if (!ok) bad++;
    printf("   %-78s %9.4f  [%g .. %g] %s%s\n", what, v, lo, hi, src, ok ? "" : "   NO");
}
static double sq(double x) { return x * x; }
static double big(const Vec& v) { return std::max(std::fabs(v.x), std::max(std::fabs(v.y), std::fabs(v.z))); }

// turbolenza di Dryden in assi terra di DCS, tre componenti indipendenti (filtri della norma: Hu orizzontale lungo il moto, Hv e Hw di traverso)
struct Dryden {
    Noise n; double L = 533.4, sigma = 1.5, u = 0, a[2] = {0, 0}, b[2] = {0, 0};
    void step(double V, double dt, double w[3]) {
        const double T = L / V; n.walk(u, dt, T); w[0] = sigma * u;
        for (int k = 0; k < 2; k++) {       // sigma*sqrt(T)*(1 + sqrt3 T s)/(1 + T s)^2 su rumore bianco unitario
            const double e = n.gauss() * std::sqrt(T / dt); double y = a[k] + b[k];
            const double c1 = std::sqrt(3.0), da = (c1 * e - a[k]) / T * dt;                 // (sqrt3)/(1+Ts) + (1-sqrt3)/(1+Ts)^2
            const double p = a[k] / c1; a[k] += da; b[k] += ((1 - c1) * p - b[k]) / T * dt; w[k + 1] = sigma * y;
        }
    }
};
static GustIn from(const Sim& s, const double w[3]) { GustIn i; for (int k = 0; k < 3; k++) i.wind[k] = w[k]; i.V = s.m.out.V; i.agl = s.alt; i.yaw = -s.psi; i.pitch = s.theta; i.roll = s.phi; return i; }

static void calm() {
    printf("\n== ARIA CALMA: deve valere zero esatto, qualunque cosa faccia l'aereo\n");
    double dt = .006, m = 0;
    auto fly = [&](double wx, double wz, double shear, double climb, double turn) {       // shear: m/s per metro; climb m/s; turn rad/s
        Gust g; g.restart(3); double top = 0; for (double t = 0; t < 120; t += dt) {
            GustIn i; const double h = 300 + (t > 20 && t < 90 ? climb * (t - 20) : t >= 90 ? climb * 70 : 0), k = shear * (clampd(h, 500, 2000) - 500);
            i.wind[0] = (float)(wx + k); i.wind[2] = (float)(wz + .5 * k); i.V = 70; i.agl = h; i.yaw = std::remainder(turn * t, 2 * PI); i.roll = 1.0 * std::sin(turn * t * 7); i.pitch = .4 * std::sin(t); top = std::max(top, big(g.step(i, dt))); }
        return top; };
    m = fly(0, 0, 0, 0, .5); chk("senza vento, virate e tonneau: raffica massima, rad/s", m, 0, 0);
    m = fly(-12, 9, 0, 10, .5); chk("vento costante di 15 m/s, virate, salita: rad/s", m, 0, 0);
    m = fly(3, 0, 10.0 / 1500, 20, .1); chk("strato di vento, 11 m/s in 1500 m, salita a 4000 ft/min: rad/s", m, 0, 0);
    m = fly(3, 0, 10.0 / 1500, -60, .1); chk("lo stesso in picchiata a 12000 ft/min (la coda e' davvero in un vento diverso): rad/s", m, 0, .02);
    Conf c; c.kt = 130; Eq e = trim(c, Plane(), true); Sim a, b; a.from(e, 1000); b.from(e, 1000); Gust g; const double w[3] = {5, 0, -8}; double d = 0; a.wind = b.wind = Vec(5, -8, 0);
    for (int i = 0; i < 5000; i++) { a.m.c.roll = b.m.c.roll = i < 800 ? .3 : i < 1600 ? -.3 : 0; b.env.gust = g.step(from(b, w), .004); a.step(.004); b.step(.004); d = std::max(d, std::fabs(a.phi - b.phi)); }
    chk("aereo in virata nel vento costante: differenza fra acceso e spento, rad", d, 0, 0, "[identico bit per bit]");
}
static void spectrum() {
    printf("\n== TURBOLENZA DI DRYDEN, L 533 m [MIL-F-8785C]: scarti quadratici contro la norma\n");
    for (double V : {50.0, 100.0}) for (double sg : {.75, 1.5, 3.0}) {
        Dryden t; t.sigma = sg; t.n.s = 11; Gust g; g.restart(5); const double dt = .006, b = geo::B; double p = 0, q = 0, r = 0, s2 = 0, mean = 0; int n = 0;
        for (double x = 0; x < 1500; x += dt) { GustIn i; t.step(V, dt, i.wind); i.V = V; i.agl = 2000; const Vec w = g.step(i, dt); if (x > 60) { p += w.x * w.x; q += w.y * w.y; r += w.z * w.z; s2 += i.wind[1] * i.wind[1]; mean += w.x; n++; } }
        const double s = std::sqrt(s2 / n), L = 533.4;       // riferimenti: integrale di Phi_p; Phi_q e Phi_r = 1.5 sigma^2/(L * filtro) per filtro << L
        const double P = s * std::sqrt(.8 * std::cbrt(PI * L / (4 * b)) * PI * PI / (8 * b * L)), Q = s * std::sqrt(1.5 / (L * Gust::LQ)), R = s * std::sqrt(1.5 / (L * Gust::LR)); char u[120];
        snprintf(u, sizeof u, "V %3.0f m/s, sigma misurato %.2f m/s: rollio %.2f gradi/s, rapporto con la norma", V, s, std::sqrt(p / n) / D2R); chk(u, std::sqrt(p / n) / P, .75, 1.25);
        chk("      beccheggio, rapporto", std::sqrt(q / n) / Q, .75, 1.25); chk("      imbardata, rapporto", std::sqrt(r / n) / R, .75, 1.25); chk("      rollio medio / scarto", std::fabs(mean / n) / std::sqrt(p / n), 0, .1);
    }
    Dryden t; Gust g; const double dt = .006; double last = 0; for (double x = 0; x < 200; x += dt) { GustIn i; if (x < 60) t.step(70, dt, i.wind); i.V = 70; i.agl = 2000; if (big(g.step(i, dt)) > 0) last = x; }
    chk("la turbolenza finisce a 60 s: ultimo istante diverso da zero, s", last, 60, 130);
}
static void signs() {
    printf("\n== VERSI: raffica a gradino e punti di DCS\n"); const double dt = .006;
    for (double psi : {0.0, 1.2, -2.5}) {
        Gust g; GustIn i; i.V = 70; i.yaw = -psi; g.step(i, dt); i.wind[0] = -5 * std::sin(psi); i.wind[2] = 5 * std::cos(psi); Vec w = g.step(i, dt);       // vento che spinge a destra
        chk("raffica da sinistra: la coda non l'ha ancora sentita, r negativo", w.z, -.5, -.3); chk("      e niente rollio ne' beccheggio", std::fabs(w.x) + std::fabs(w.y), 0, 1e-9);
        g = Gust(); GustIn j; j.V = 70; j.yaw = -psi; g.step(j, dt); j.wind[1] = 3; w = g.step(j, dt); chk("raffica in su: q negativo", w.y, -.25, -.1);
    }
    double f[4][3] = {{0, 0, 0}, {0, 0, 0}, {0, 0, 0}, {0, 0, 0}}; f[2][1] = 2; f[1][1] = -2; chk("punti di DCS, aria che sale a destra e scende a sinistra: p positivo", Gust::from_field(f).x, .4, .7);
    Model m; m.set_running(0, true); m.set_running(1, true); m.c.gear_down = false; m.gear = 0; Env e; const Vec v(70, 0, 5); e.gust = Gust::from_field(f);
    double x = 0; for (int i = 0; i < 50; i++) x = m.step(v, Vec(), Vec(.032, 0, -.045), e, .02).M.x; chk("      e l'ala destra si alza: momento di rollio, kN m", x / 1000, -200, -5);
    // vento uguale nei quattro punti: resta il modello; vento diverso: contano i punti
    for (int k = 0; k < 2; k++) {
        Dryden t; t.n.s = 4; Gust g, h; g.restart(9); h.restart(9); Noise z; double c1 = 0, c2 = 0, y = 0; int n = 0;
        for (double s = 0; s < 120; s += dt) { GustIn i; t.step(70, dt, i.wind); i.V = 70; const Vec a = h.step(i, dt); i.field = i.use = true; for (int j = 0; j < 4; j++) for (int l = 0; l < 3; l++) i.at[j][l] = i.wind[l]; if (k) { z.walk(y, dt, .3); i.at[1][1] -= .4 * y; i.at[2][1] += .4 * y; i.at[3][2] += .3 * y; }
            const Vec w = g.step(i, dt), q = Gust::from_field(i.at); if (s > 20) { c1 += sq(w.x - a.x); c2 += sq(w.x - q.x); n++; } }
        chk(k ? "punti diversi: scarto quadratico dal vento dei punti, rad/s" : "punti uguali: scarto dal modello, rad/s", std::sqrt((k ? c2 : c1) / n), 0, k ? 2e-3 : 1e-12);
    }
}
static void aircraft() {
    printf("\n== AEREO NELLA TURBOLENZA, 10000 lb, 150 kt, 3000 ft, sigma 1.5 m/s, comandi liberi con smorzatore, 60 s, otto serie\n"); double k[2][4] = {};
    for (int on = 0; on < 2; on++) { int n = 0; for (int sd = 1; sd <= 8; sd++) {
        Conf c; c.kt = 150; c.rho = 1.12; Plane p; p.m = 4536; Eq e = trim(c, p, true); Sim s; s.pl = p; s.env.rho = c.rho; s.from(e, 914); s.m.c.yaw_damper = true; Dryden t; t.n.s = sd; Gust g; g.restart(sd + 100); double w[3];
        for (int i = 0; i < 15000; i++) { t.step(std::max(s.m.out.V, 40.0), .004, w); s.wind = Vec(w[0], w[2], -w[1]); if (on) s.env.gust = g.step(from(s, w), .004); s.step(.004); k[on][0] += sq(s.w.x / D2R); k[on][1] += sq(s.w.z / D2R); k[on][2] = std::max(k[on][2], std::fabs(s.phi) / D2R); k[on][3] += sq(s.w.y / D2R); n++; }
        } for (int j : {0, 1, 3}) k[on][j] = std::sqrt(k[on][j] / n); printf("   raffica distribuita %s: rollio %.2f, beccheggio %.2f, imbardata %.2f gradi/s; inclinazione massima %.0f gradi\n", on ? "accesa" : "spenta", k[on][0], k[on][3], k[on][1], k[on][2]); }
    chk("rollio in piu', gradi/s", std::sqrt(std::max(sq(k[1][0]) - sq(k[0][0]), 0.0)), .5, 4, "[sigma_p della norma: 1.9]"); chk("inclinazione massima a comandi liberi, gradi", k[1][2], 1, 45, "[STIMA: si corregge senza sforzo]");
}
static void vsi() {
    printf("\n== VARIOMETRO: ritardo di 3 s sul livello del mare [US 3683690: in servizio 3-7 s, media 5]\n");
    auto press = [](double ft) { return 101325.0 * std::pow(1 - ft * .3048 / 44330.8, 1 / .190263); };
    for (double h0 : {0.0, 18000.0}) {
        Variometer v; double t63 = 0, end = 0, top = 0; const double dt = .006; for (int i = 0; i < 500; i++) top = std::max(top, std::fabs(v.step(pressure_alt_ft(press(h0)), press(h0), dt)));
        for (double t = 0; t < 60; t += dt) { const double p = press(h0 + 2000 * t / 60); end = v.step(pressure_alt_ft(p), p, dt); if (!t63 && end > 2000 * (1 - std::exp(-1))) t63 = t; }
        const double T = Variometer::T0 * 101325 / press(h0); chk("livellato: ft/min", top, 0, 1e-6); chk("salita a 2000 ft/min: secondi per il 63%", t63, .97 * T, 1.04 * T); chk("      a regime, ft/min", end, 1980, 2020);
    }
    Variometer v; v.step(500, 101325, .01); chk("aereo spostato di 10000 ft: niente fondo scala", v.step(10500, 69000, .01), 0, 0);
    Variometer d; double hi = -1e9; for (double t = 0; t < 12; t += .006) { const double p = press(25000 - 850 * t), x = d.step(pressure_alt_ft(p), p, .006); if (t > 2) hi = std::max(hi, x); }
    chk("picchiata verticale da 25000 ft, 51000 ft/min: resta a fondo scala, ft/min", hi, -60000, -6000);
}
int main() {
    printf("ARIA, OV-10%s\n", eng::VARIANT + 5); calm(); spectrum(); signs(); aircraft(); vsi();
    printf("\n== CRITERI: %d, fuori %d\n", total, bad); return bad ? 1 : 0;
}
