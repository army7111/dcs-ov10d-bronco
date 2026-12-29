// Banco del SUOLO e dell'ARIA: cerca buchi e aiuti da arcade a terra, al decollo, all'atterraggio, col vento e nelle raffiche. Stampa numeri e segna '<<' i sospetti;
// le righe "soglia" sono la regressione dei difetti gia' corretti: se una non torna l'uscita e' 1. Soglie [STIMA] messe fra il valore di oggi e quello col difetto.
// Uso: suolo.exe cartella_mod [sezione]
#include "sim.h"
#include "../src/ov10_crash.h"
#include "../src/ov10_gust.h"
#include "../src/ov10_heat.h"
using namespace sim;
static Gear gear0; static int bad = 0;
static void need(bool ok, const char* what, double v) { printf("   soglia %-5s %s: %.3f\n", ok ? "ok" : "FUORI", what, v); bad += !ok; }
static double wrap(double a) { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a; }
static double sgn(double x) { return x > 0 ? 1 : x < 0 ? -1 : 0; }
static Plane loaded(double lb, double cg_pct = 26.5) { Plane p; p.m = lb * LB; p.cg = Vec(geo::WING_X + (25 - cg_pct) / 100 * geo::C, 0, -.045); const double k = p.m / 4536; p.Ixx *= k; p.Iyy *= k; p.Izz *= k; return p; }
struct Pilot {
    double p = 0, r = 0, y = 0, i_p = 0, pmax = 0, rmax = 0, ymax = 0;
    void put(Sim& s, double tp, double tr, double ty, double dt) {
        const double k = std::min(dt / .15, 1.0); p += (clampd(tp, -1, 1) - p) * k; r += (clampd(tr, -1, 1) - r) * k; y += (clampd(ty, -1, 1) - y) * k;
        s.m.c.pitch = p; s.m.c.roll = r; s.m.c.yaw = y; pmax = std::max(pmax, std::fabs(p)); rmax = std::max(rmax, std::fabs(r)); ymax = std::max(ymax, std::fabs(y));
    }
    double pitch_to(const Sim& s, double th, double dt) { const double q = 120 / std::max(s.keas(), 50.0), e = th - s.theta; i_p = clampd(i_p + e * q * 1.2 * dt, -1, 1); return i_p + q * (2.2 * e - 1.3 * s.w.y); }
    static double roll_to(const Sim& s, double ph) { const double q = 100 / std::max(s.keas(), 40.0); return q * (2.2 * wrap(ph - s.phi) - .7 * s.w.x); }
};
static double isa_rho(double ft, double dT) { const double h = ft * .3048, T0 = 288.15 - .0065 * h, p = 101325 * std::pow(1 - 2.25577e-5 * h, 5.25588); return p / (287.053 * (T0 + dT)); }
static double isa_p(double ft) { return 101325 * std::pow(1 - 2.25577e-5 * ft * .3048, 5.25588); }
static void air(Env& e, double ft, double tc) { const double h = ft * .3048; e.p = isa_p(ft); e.t = tc + 273.15; e.rho = isa_rho(ft, e.t - (288.15 - .0065 * h)); }
static Model gmodel(double flap, double lever, double frac, bool ground = true) {
    Model m; m.c.flap_target = m.flap = flap; m.gear = 1; m.c.ground = ground;
    for (int k = 0; k < 2; k++) { m.c.throttle[k] = lever; m.set_running(k, true); if (frac >= 0) m.e[k].frac = frac; }
    return m;
}
static const Vec CG(0.032, 0, -0.045);

// ---------------------------------------------------------------- 1. vento da ogni parte su un aereo fermo
static void rosa() {
    printf("\n== ROSA DEL VENTO, aereo fermo in assetto statico: salti fra 1 grado e il successivo, simmetria, valori non finiti (coefficienti riferiti a q S)\n");
    const char* N[3] = {"GROUND IDLE", "militare", "inversione piena"}; double kink = 0, skew = 0; int nan = 0;
    for (double flap : {0., 40.}) for (int pw = 0; pw < 3; pw++) for (double w : {2., 5., 8., 9., 10., 11., 12., 20., 35.}) {
        Vec F[361], M[361]; double al[361]; int bad = 0;
        for (int a = 0; a <= 360; a++) {
            Model m = gmodel(flap, pw == 0 ? 0 : 1, -1); m.c.reverse = pw == 2; Env e; e.h_wing = 2.45; const double r = a * D2R; const Vec v(w * std::cos(r), w * std::sin(r), 0); Result o;
            for (int i = 0; i < 4; i++) o = m.step(v, Vec(), CG, e, 20.0);
            F[a] = o.F; M[a] = o.M; al[a] = o.stall; if (!std::isfinite(o.F.x + o.F.y + o.F.z + o.M.x + o.M.y + o.M.z)) bad++;
        }
        const double q = .5 * RHO0 * w * w * geo::S; double j[6] = {}, sy = 0; int at[6] = {};
        for (int a = 0; a < 360; a++) { const double d[6] = {F[a + 1].x - F[a].x, F[a + 1].y - F[a].y, F[a + 1].z - F[a].z, (M[a + 1].x - M[a].x) / geo::B, (M[a + 1].y - M[a].y) / geo::C, (M[a + 1].z - M[a].z) / geo::B}; for (int k = 0; k < 6; k++) if (std::fabs(d[k]) > j[k]) { j[k] = std::fabs(d[k]); at[k] = a; } }
        const double ref = q + std::fabs(F[90].x);         // piu' la spinta: a militare con poco vento q S e' 400 N contro 24000
        if (w >= 5) for (int a = 1; a < 359; a++) kink = std::max({kink, std::fabs(F[a + 1].x - 2 * F[a].x + F[a - 1].x) / ref, std::fabs(M[a + 1].z - 2 * M[a].z + M[a - 1].z) / ref / geo::B});
        for (int a = 1; a < 180; a++) sy = std::max(sy, std::fabs(F[a].x - F[360 - a].x) + std::fabs(F[a].y + F[360 - a].y) + std::fabs(F[a].z - F[360 - a].z) + std::fabs(M[a].x + M[360 - a].x) + std::fabs(M[a].y - M[360 - a].y) + std::fabs(M[a].z + M[360 - a].z));
        printf("   flap %2.0f %-16s %2.0f m/s: salto max/qS  Fx %.3f@%d Fy %.3f@%d Fz %.3f@%d  Mx %.3f@%d My %.3f@%d Mz %.3f@%d  asimmetria %.1e N%s%s\n", flap, N[pw], w, j[0] / q, at[0], j[1] / q, at[1], j[2] / q, at[2], j[3] / q, at[3], j[4] / q, at[4], j[5] / q, at[5], sy, bad ? "  NAN <<" : "", sy > 1 ? " <<" : ""); nan += bad; skew = std::max(skew, sy);
    }
    need(!nan, "rosa del vento: valori non finiti", nan); need(skew < 1, "rosa del vento: asimmetria fra destra e sinistra, N", skew);
    need(kink < .009, "rosa del vento da 5 m/s in su: spigolo di Fx e Mz fra un grado e l'altro, su q S piu' la spinta (con la scia che scatta: 0.013 a 11 m/s)", kink);
    printf("   valori a GROUND IDLE, flap 0, 10 m/s: direzione, Fx Fy Fz N, Mx My Mz N*m\n");
    for (int a = 0; a <= 180; a += 15) { Model m = gmodel(0, 0, -1); Env e; e.h_wing = 2.45; const double r = a * D2R; Result o; for (int i = 0; i < 4; i++) o = m.step(Vec(10 * std::cos(r), 10 * std::sin(r), 0), Vec(), CG, e, 20.0); printf("      %3d  %7.0f %7.0f %7.0f   %8.0f %8.0f %8.0f   spinta %6.0f\n", a, o.F.x, o.F.y, o.F.z, o.M.x, o.M.y, o.M.z, m.e[0].thrust + m.e[1].thrust); }
}
// ---------------------------------------------------------------- 2. fermo sulle ruote col vento: quando scivola o si ribalta
static void fermo() {
    printf("\n== AEREO FERMO, motori spenti, freni tirati: vento a cui si muove (0.5 m), ruota (5 gradi) o alza un'ala (3 gradi) in 20 s; motori spenti con elica sui blocchi\n");
    for (double lb : {8500., 10000., 14000.}) for (double dir : {0., 45., 90., 135., 180.}) for (int flap = 0; flap <= 40; flap += 40) {
        double lim = 0; const char* why = "-";
        for (double kt = 10; kt <= 100 && !lim; kt += 2.5) {
            Sim s; s.g = gear0; s.pl = loaded(lb); s.ground = true; Conf c; c.gear = 1; c.flap = flap; c.run[0] = c.run[1] = false; s.m = make(c); s.m.c.ground = true; s.alt = 1.9; s.brake[0] = s.brake[1] = 1;
            for (int i = 0; i < 3 / .002; i++) s.step(.002);
            const double n0 = s.north, e0 = s.east, p0 = s.psi, r0 = s.phi; const double a = dir * D2R;
            for (int i = 0; i < 20 / .002 && !lim; i++) { const double k = std::min(i * .002 / 5, 1.0); s.wind = Vec(-kt * KT * k * std::cos(a), -kt * KT * k * std::sin(a), 0); s.step(.002);
                if (std::hypot(s.north - n0, s.east - e0) > .5) { lim = kt; why = "scivola"; } else if (std::fabs(wrap(s.psi - p0)) > 5 * D2R) { lim = kt; why = "ruota"; } else if (std::fabs(s.phi - r0) > 3 * D2R) { lim = kt; why = "alza un'ala"; } else if (s.g.N[0] <= 0 && s.g.N[1] + s.g.N[2] > 0 && s.theta > 5 * D2R) { lim = kt; why = "siede sulla coda"; } }
        }
        printf("   %5.0f lb flap %2d, vento da %3.0f gradi: %s\n", lb, flap, dir, lim ? (std::to_string((int)lim) + " kt, " + why).c_str() : "fino a 100 kt fermo");
    }
}
// ---------------------------------------------------------------- 3. decollo, un grado di liberta', come bench.cpp ma con temperatura, quota, vento, pendenza, attrito
struct Run { double lb = 10000, flap = 20, kias = 80, ft = 0, tc = 15, head = 0, slope = 0, mu = .025, thr = 1; bool rampup = false; };
static double takeoff(const Run& r, double* thrust0 = nullptr) {
    Model m = gmodel(r.flap, 1, 1); Env env; env.h_wing = 2.45; air(env, r.ft, r.tc); const double mass = r.lb * LB, dt = .01; const double sr = std::sqrt(env.rho / RHO0), vend = cas_from_ias(r.kias) * KT / sr; double V = 0, x = 0; const double wind = r.head * KT;
    for (double t = 0; V + wind < vend && t < 200; t += dt) { Result o = m.step(Vec(V + wind, 0, 0), Vec(), CG, env, dt); if (t < .02 && thrust0) *thrust0 = m.e[0].thrust + m.e[1].thrust; V += ((o.F.x - r.mu * std::max(mass * G + o.F.z, 0.0)) / mass - G * r.slope) * dt; x += V * dt; if (V < 0) return 1e9; }
    return x / .3048;
}
static double landing(const Run& r, bool rev, double brake, double delay = 2, double mu_b = .65) {
    Model m = gmodel(r.flap, 0, eng::IDLE); Env env; env.h_wing = 2.45; air(env, r.ft, r.tc); const double mass = r.lb * LB, dt = .01, sr = std::sqrt(env.rho / RHO0), wind = r.head * KT; double V = cas_from_ias(r.kias) * KT / sr - wind, x = 0;
    for (double t = 0; V > .3 && t < 200; t += dt) {
        if (t > delay && rev) { m.c.reverse = true; m.c.throttle[0] = m.c.throttle[1] = (V + wind) * sr < cas_from_ias(100) * KT ? 1 : 0; }
        Result o = m.step(Vec(V + wind, 0, 0), Vec(), CG, env, dt); const double N = std::max(mass * G + o.F.z, 0.0), b = t > delay ? std::min(brake, mu_b * .8 * N) : 0; V += ((o.F.x - r.mu * N - b) / mass - G * r.slope) * dt; x += V * dt;
    }
    return x / .3048;
}
static void corse() {
    printf("\n== DECOLLO: sensibilita' (piedi e rapporto col caso base 12000 lb, flap 20, 91 KIAS, 15 C, livello del mare)\n");
    Run b; b.lb = 12000; b.kias = 91; double T0; const double base = takeoff(b, &T0); printf("   base %.0f ft, spinta statica %.0f N\n", base, T0);
    auto one = [&](const char* n, Run r, const char* ref) { const double x = takeoff(r); printf("   %-34s %6.0f ft  x%.3f   %s\n", n, x, x / base, ref); };
    { Run r = b; r.head = 20; one("vento contro 20 kt", r, "[ND 11-9: 1820 -> 1250 a 13000 lb, x0.687]"); r.head = -10; one("vento in coda 10 kt", r, ""); r = b; r.slope = .01; one("salita 1%", r, "[ND: +4%]"); r = b; r.mu = .025 * 2; one("attrito doppio 0.05", r, ""); r = b; r.mu = .05; }
    for (double t : {-20., 0., 15., 30., 45.}) { Run r = b; r.tc = t; char n[60]; snprintf(n, sizeof n, "temperatura %.0f C", t); one(n, r, ""); }
    for (double h : {2000., 4000., 6000., 8000.}) { Run r = b; r.ft = h; r.tc = 15 - .0019812 * h; char n[60]; snprintf(n, sizeof n, "quota %.0f ft ISA", h); one(n, r, ""); }
    { Run r = b; r.lb = 13000; r.kias = 98; r.tc = 32; const double a0 = takeoff(r); r.head = 20; const double a1 = takeoff(r); printf("   esempio ND 11-9: 13000 lb, 32 C, slm, flap 20: %.0f ft, con 20 kt contro %.0f  [diagramma a coppia nominale 1820/1.30 = 1400 e 1250/1.30 = 960]\n", a0, a1); }
    printf("\n== ATTERRAGGIO 12000 lb, 2000 ft, 30 C, 10 kt contro, 101 KIAS flap 20 [ND 11-81: 1055 ft con freni e inversione, 1899 solo freni]\n");
    { Run r; r.lb = 12000; r.kias = 101; r.ft = 2000; r.tc = 30; r.head = 10; printf("   freni 20 kN: %.0f con inversione, %.0f senza;  senza freni con inversione %.0f\n", landing(r, true, 20000), landing(r, false, 20000), landing(r, true, 0));
      for (double b2 : {8000., 10000., 12000., 14000., 16000., 20000., 27400.}) { const double a = landing(r, true, b2), n = landing(r, false, b2), nb = landing(r, true, 0); printf("      freni %5.0f N: %5.0f ft, senza inversione %5.0f (+%.0f%%), senza freni %5.0f (+%.0f%%)\n", b2, a, n, (n / a - 1) * 100, nb, (nb / a - 1) * 100); }
      for (double mb : {.25, .35, .45, .55, .65}) { const double a = landing(r, true, 27400, 2, mb), n = landing(r, false, 27400, 2, mb), nb = landing(r, true, 0); printf("      aderenza %.2f: %5.0f ft, senza inversione %5.0f (+%.0f%%), senza freni (+%.0f%%)\n", mb, a, n, (n / a - 1) * 100, (nb / a - 1) * 100); } }
}
// ---------------------------------------------------------------- 4. freni contro potenza militare: a che peso cedono
static void tiene() {
    printf("\n== FRENI A FONDO CONTRO POTENZA MILITARE, flap 20: si muove sotto un certo peso [ND 3-17: 13500 lb la D; NA 3-16: 9500 lb la A]\n");
    for (double lb = 8000; lb <= 15000; lb += 1000) { Sim s; s.g = gear0; s.pl = loaded(lb); s.ground = true; Conf c; c.gear = 1; c.flap = 20; s.m = make(c); s.m.c.ground = true; s.alt = 1.9; s.brake[0] = s.brake[1] = 1; for (int i = 0; i < 3 / .002; i++) s.step(.002); const double x0 = s.north; for (int i = 0; i < 15 / .002; i++) { s.m.c.throttle[0] = s.m.c.throttle[1] = std::min(1.0, i * .002 / 3); s.step(.002); }
        printf("   %5.0f lb: spostato %7.2f m in 15 s, spinta %.0f N, gambe principali %.0f N, muso %.0f N, portanza da soffio %.0f N\n", lb, s.north - x0, s.m.e[0].thrust + s.m.e[1].thrust, s.g.N[1] + s.g.N[2], s.g.N[0], -s.m.out.F.z); }
}
// ---------------------------------------------------------------- 5. effetto suolo
static void suolo_effetto() {
    printf("\n== EFFETTO SUOLO a 85 KEAS, flap 20, carrello giu', 10000 lb: alfa 8 gradi, minimo di volo e mezza potenza; quota dell'ala\n");
    for (double thr : {0., .5}) { double L0 = 0, D0 = 0, M0 = 0, up = 0, low = 0; bool grows = true; for (double h : {60., 20., 10., 6., 4., 3., 2.45, 2.0}) { Model m = gmodel(20, thr, -1, false); Env e; e.h_wing = h; const double a = 8 * D2R, V = 85 * KT; Result o; for (int i = 0; i < 4; i++) o = m.step(Vec(V * std::cos(a), 0, V * std::sin(a)), Vec(), CG, e, 1000.0); const double L = -o.F.z * std::cos(a) + o.F.x * std::sin(a), D = -o.F.x * std::cos(a) - o.F.z * std::sin(a); if (h == 60) { L0 = L; D0 = D; M0 = o.M.y; } printf("   manetta %.1f, ala a %5.2f m: portanza %6.0f N (%+.1f%%), resistenza-spinta %+.0f N rispetto al largo, momento %+.0f N*m, scia %.2f gradi\n", thr, h, L, (L / L0 - 1) * 100, D - D0, o.M.y - M0, m.eps_f / D2R); const double g = L / L0 - 1; grows = grows && g > up - 1e-6; up = g; if (h == 2.45) low = g; }
        need(grows && low > .05 && low < .10, "portanza in piu' con le ruote a terra, sempre crescente scendendo [Wieselsberger, NACA TM 77]", low); }
}
// ---------------------------------------------------------------- 6. decollo completo col vento
struct TO { double vlo = 0, x = 0, vrot = 0, dev = 0, bank = 0, bank_lo = 0, rmax = 0, ymax = 0, hdg = 0; bool ok = false; };
static TO decollo(double lb, double xw_kt, double head_kt, double vr, double fail_v, double dt, bool hold_roll, bool trace = false) {
    Sim s; s.g = gear0; s.pl = loaded(lb); s.ground = true; Conf c; c.flap = 20; c.gear = 1; s.m = make(c); s.m.c.ground = true; s.alt = 1.9; Pilot k; TO o; s.brake[0] = s.brake[1] = 1; for (int i = 0; i < 3 / dt; i++) { s.wind = Vec(-head_kt * KT, -xw_kt * KT, 0) * std::min(i * dt / 2, 1.0); s.step(dt); }
    const double x0 = s.north, y0 = s.east, z0 = s.alt, th0 = s.theta; s.t = 0; bool up = false, dead = false; double tr0 = 0;
    for (int i = 0; i < 60 / dt; i++) {
        s.m.c.throttle[0] = s.m.c.throttle[1] = std::min(s.t / 2, 1.0); s.brake[0] = s.brake[1] = s.t < 2 ? 1 : 0; const double v = s.keas(); const bool wow = s.g.on[1] || s.g.on[2];
        if (fail_v > 0 && v > fail_v && !dead) { dead = true; s.m.e[1].running = s.m.e[1].lit = false; s.m.h.feed[1] = false; }
        if (dead) { s.m.c.throttle[0] = 1; }
        if (!up && s.t > 3 && !wow && s.alt > z0 + .4) { up = true; o.vlo = v; o.x = (s.north - x0) / .3048; o.bank_lo = s.phi / D2R; k.i_p = k.p; }
        if (!up && !o.vrot && !s.g.on[0] && s.t > 3) o.vrot = v;
        s.m.c.ground = wow; const double tp = up ? k.pitch_to(s, 8 * D2R, dt) : v > vr ? clampd(.25 + 4 * (th0 + 8 * D2R - s.theta) - 1.5 * s.w.y, -1, 1) : 0;
        const double tr = hold_roll || up ? Pilot::roll_to(s, up && s.alt > z0 + 3 ? 0 : 0) : 0; tr0 = tr;
        const double ty = clampd(-4 * wrap(s.psi) - 2 * s.w.z - (wow ? .03 * (s.east - y0) : 0), -1, 1); s.steer = steer_deg(k.y, s.gs(), false, false, wow, true, 1); k.put(s, tp, tr, ty, dt); s.step(dt);
        if (!up) { o.dev = std::max(o.dev, std::fabs(s.east - y0)); o.bank = std::max(o.bank, std::fabs(s.phi) / D2R); o.hdg = std::max(o.hdg, std::fabs(s.psi) / D2R); if (v < 15) o.bank = 0; }
        if (trace && std::fmod(s.t, 1.0) < dt) printf("      t %4.1f v %5.1f gs %5.1f quota %5.2f assetto %5.1f incl %5.1f prua %5.1f est %6.1f  barra %.2f %.2f pedale %.2f  N %.0f %.0f %.0f\n", s.t, v, s.gs(), s.alt - z0, s.theta / D2R, s.phi / D2R, s.psi / D2R, s.east - y0, k.p, k.r, k.y, s.g.N[0], s.g.N[1], s.g.N[2]);
        if (up && s.alt > z0 + 10) { o.ok = true; break; } if (std::fabs(s.phi) > 60 * D2R || std::fabs(s.east - y0) > 100) break;
    }
    o.rmax = k.rmax; o.ymax = k.ymax; (void)tr0; return o;
}
static void traverso() {
    printf("\n== DECOLLO COL VENTO DA DESTRA, 10000 lb, flap 20: ala sopravento [NA/ND 4-2: oltre 10 kt l'ala sopravento si alza in modo pronunciato, alettoni insufficienti fino a poco prima dello stacco; timone piu' che adeguato fino a 20]\n");
    for (double w : {0., 5., 10., 15., 20., 25., 30., 35.}) for (int hold = 0; hold < 2; hold++) { const TO o = decollo(10000, w, 0, w > 14 ? 76 : 68, 0, .004, hold); printf("   %2.0f kt %-15s: stacco %5.1f kt, corsa %5.0f ft, inclinazione massima a terra %4.1f gradi (allo stacco %+.1f), scarto %5.1f m, prua %4.1f, alettone %.2f, pedale %.2f %s\n", w, hold ? "alettoni usati" : "alettoni neutri", o.vlo, o.x, o.bank, o.bank_lo, o.dev, o.hdg, o.rmax, o.ymax, o.ok ? "" : "PERSO <<"); }
    printf("\n== DECOLLO: MOTORE DESTRO FERMO a velocita' data, 10000 lb, senza vento, potenza sinistra mantenuta [ND 5-7: impossibile proseguire ai pesi normali]\n");
    for (double v : {30., 45., 60., 70., 80.}) { const TO o = decollo(10000, 0, 0, 68, v, .004, true); printf("   a %2.0f kt: scarto %6.1f m, prua %5.1f gradi, pedale %.2f, %s\n", v, o.dev, o.hdg, o.ymax, o.ok ? "decollato lo stesso" : "non decolla o esce di pista"); }
    printf("\n== PASSO DI TEMPO, decollo 10000 lb con 15 kt da destra\n");
    for (double dt : {.002, .006, .01, .02, .05}) { const TO o = decollo(10000, 15, 0, 76, 0, dt, true); printf("   dt %.3f: stacco %.1f kt, corsa %.0f ft, scarto %.2f m, inclinazione %.2f %s\n", dt, o.vlo, o.x, o.dev, o.bank, o.ok ? "" : "PERSO"); }
}
// ---------------------------------------------------------------- 7. raffica verticale netta: carico contro la teoria
static void raffica() {
    printf("\n== RAFFICA VERTICALE a gradino di 5 m/s, volo livellato: variazione di carico massima contro rho V a U S / 2W per il coefficiente di alleviamento di Pratt [NACA 1206]: K = .88 mu/(5.3 + mu)\n");
    for (double lb : {9000., 12000.}) for (double kt : {100., 150., 200., 250.}) {
        Conf c; c.kt = kt; const Plane p = loaded(lb); Eq g = trim(c, p, true); if (!g.ok) { printf("   niente equilibrio %g\n", kt); continue; } double pk[3]; int j = 0;
        for (double dt : {.002, .006, .02}) { Sim s; s.pl = p; s.g = gear0; s.from(g, 1000); s.env.rho = c.rho; double mx = 0; for (int i = 0; i < 3 / dt; i++) { s.wind = Vec(0, 0, s.t > .5 ? -5.0 : 0); s.step(dt); mx = std::max(mx, -s.acc.z - 1); } pk[j++] = mx; }
        const double V = kt * KT, a = 2 * PI * geo::AR / (2 + std::sqrt(4 + geo::AR * geo::AR)), WS = p.m * G / geo::S, mu = 2 * WS / (RHO0 * geo::C * a * G), K = .88 * mu / (5.3 + mu), dn = RHO0 * V * a * 5 / (2 * WS);
        printf("   %5.0f lb %3.0f kt: picco %.3f / %.3f / %.3f g (dt 2, 6, 20 ms); teoria a gradino %.3f, con alleviamento di Pratt (rampa 12.5 corde) %.3f\n", lb, kt, pk[0], pk[1], pk[2], dn, dn * K);
    }
    printf("\n== RAFFICA LATERALE a gradino 5 m/s, 150 kt, comandi fermi, smorzatore acceso: massimi in 10 s\n");
    { Conf c; c.kt = 150; const Plane p = loaded(10000); Eq g = trim(c, p, true); for (double sg : {1., -1.}) { Sim s; s.pl = p; s.g = gear0; s.from(g, 1000); s.m.c.yaw_damper = true; double r = 0, y = 0, a = 0; for (int i = 0; i < 10 / .004; i++) { s.wind = Vec(0, s.t > .5 ? 5 * sg : 0, 0); s.step(.004); r = std::max(r, std::fabs(s.phi)); y = std::max(y, std::fabs(s.w.z)); a = std::max(a, std::fabs(s.acc.y)); } printf("   verso %+.0f: inclinazione %.2f gradi, imbardata %.2f gradi/s, carico laterale %.3f g\n", sg, r / D2R, y / D2R, a); } }
    printf("\n== TAGLIO DEL VENTO in finale a 87 KIAS, 10000 lb, flap 20, comandi fermi: vento contro che cala di N kt in 3 s\n");
    { for (double n : {5., 10., 20.}) { Conf c; c.kt = 88; c.flap = 20; c.gear = 1; Eq g = trim(c, loaded(10000), true, -3 * D2R); Sim s; s.pl = loaded(10000); s.g = gear0; s.wind = Vec(-n * KT, 0, 0); s.from(g, 300); s.v.x -= n * KT; double R[3][3]; double vmin = 999, sk = 0; for (int i = 0; i < 12 / .004; i++) { s.wind = Vec(-n * KT * (1 - clampd((s.t - 1) / 3, 0, 1)), 0, 0); s.step(.004); s.body(R); vmin = std::min(vmin, s.keas()); sk = std::min(sk, s.vs()); } printf("   -%2.0f kt: velocita' minima %.1f kt, discesa massima %.0f ft/min, quota dopo 12 s %.0f m sotto la planata\n", n, vmin, sk * -196.85, 300 - s.alt - 12 * 88 * KT * std::sin(3 * D2R)); } }
}
// ---------------------------------------------------------------- 8. turbolenza della DLL: scarto quadratico contro la norma
static void turbolenza() {
    printf("\n== TURBOLENZA: gradienti equivalenti di ov10_gust.h, vento con spettro di Dryden sintetico, 120 s, 150 kt, quota 1500 ft; dipendenza dal passo\n");
    for (double sig : {1., 3.}) for (double dt : {.006, .02, .05}) { Gust gu; gu.restart(7); GustIn in; Noise n; n.s = 3; double x[3] = {}; double sp = 0, sq = 0, sr = 0; int N = 0; const double V = 150 * KT, L = 500; in.V = V; in.agl = 457; for (double t = 0; t < 400; t += dt) { for (int k = 0; k < 3; k++) { n.walk(x[k], dt, L / V); in.wind[k] = sig * x[k]; } gu.step(in, dt); if (t > 20) { sp += gu.rate.x * gu.rate.x; sq += gu.rate.y * gu.rate.y; sr += gu.rate.z * gu.rate.z; N++; } }
        printf("   sigma %.0f m/s dt %.3f: p %.2f q %.2f r %.2f gradi/s (rms)\n", sig, dt, std::sqrt(sp / N) / D2R, std::sqrt(sq / N) / D2R, std::sqrt(sr / N) / D2R); }
    printf("   a terra e sotto 30 m/s di aria l'effetto svanisce: V 15 m/s -> 0, V 22.5 -> meta'\n");
}
// ---------------------------------------------------------------- 9. urto sulle ruote: affondate crescenti
static void duro() {
    printf("\n== CONTATTO SULLE RUOTE, 10000 e 14000 lb, flap 20, 88/100 kt: affondata, carico massimo, corsa, rimbalzo, che cosa rompe la DLL [ND 1-64: 600 ft/min = 3.05 m/s; progetto 6.1 m/s]\n");
    double soft = 1, hard = 1; for (double lb : {10000., 14000.}) for (double v : {1., 2., 3.05, 4., 5., 6., 7., 8.5, 10.}) {
        Conf c; c.kt = lb > 12000 ? 100 : 88; c.flap = 20; c.gear = 1; const Plane p = loaded(lb); Eq g = trim(c, p, true); Sim s; s.pl = p; s.g = gear0; s.ground = true; s.from(g, 2.9); double R[3][3]; s.body(R); s.v = s.v + Sim::tmul(R, Vec(0, 0, v)); Crash cr; cr.settle = 0; Damage d; Pilot k; k.p = k.i_p = g.p; bool td = false; double sink = 0, top = 0, z0 = 1.9; int hit = 0; const char* why = "";
        for (int i = 0; i < 6 / .002; i++) { const bool wow = s.g.on[1] || s.g.on[2]; if (!td && wow) td = true; if (!td) sink = -s.vs(); else { s.m.c.ground = wow; s.m.c.throttle[0] = s.m.c.throttle[1] = 0; if (!wow) top = std::max(top, s.alt - z0); }
            k.put(s, k.pitch_to(s, td ? std::min(s.theta, g.theta) : g.theta, .002), Pilot::roll_to(s, 0), -2 * wrap(s.psi) - s.w.z, .002); s.step(.002); CrashIn ci; s.body(R); const Vec e = Sim::mul(R, s.v - cross(s.w, s.pl.cg)); ci.agl = s.alt; ci.v[0] = e.x; ci.v[1] = -e.z; ci.v[2] = e.y; ci.pitch = s.theta; ci.roll = s.phi; ci.gear = 1; ci.rpm[0] = ci.rpm[1] = 1; ci.wheels = wow; const int q = cr.step(ci, d, .002); if (q) { hit = q; why = cr.why ? cr.why : "tocco"; } if (cr.why) break; }
        printf("   %5.0f lb %4.1f m/s (%4.0f ft/min): gamba %5.1f kN, corsa %3.0f%%, rimbalzo %.2f m, DLL: %s, fusoliera %.2f, ruote %.2f %.2f %.2f\n", lb, sink, sink * 196.85, std::max(s.g.Nmax[1], s.g.Nmax[2]) / 1000, 100 * std::max(s.g.xmax[1], s.g.xmax[2]) / s.g.leg[1].stroke, top, hit ? why : "niente", d.cell[C_FUSE], d.cell[C_WHEEL_F], d.cell[C_WHEEL_L], d.cell[C_WHEEL_R]);
        const double worst = std::min(d.cell[C_FUSE], std::min(d.cell[C_WHEEL_L], d.cell[C_WHEEL_R])); if (sink < 6.1) soft = std::min(soft, worst); else if (sink > 6.5) hard = std::min(hard, 1 - std::max(d.cell[C_FUSE], std::max(d.cell[C_WHEEL_L], d.cell[C_WHEEL_R])));
    }
    need(soft == 1, "sotto i 6.1 m/s di progetto niente si rompe", soft); need(hard > .05, "oltre i 6.5 m/s ruote e fusoliera si rompono: danno minimo", hard);
}
// ---------------------------------------------------------------- 10. nave in movimento: quello che dipende dalla velocita' al suolo
static void nave() {
    printf("\n== PONTE IN MOVIMENTO: fermo coi freni tirati: con la velocita' rispetto alla Terra (com'era) e rispetto al ponte (ov10_ground.h, Deck)\n");
    for (double kt : {5., 10., 15., 20., 25., 30.}) { Brake b; double t95 = -1; for (double t = 0; t < 600; t += .01) { b.step(1, 18000, kt * KT, 15, .01); if (t95 < 0 && b.fade() < .95) t95 = t; } printf("   nave a %2.0f kt: disco dopo 10 min %.0f C, efficacia dei freni %.2f, comincia a calare dopo %.0f s; ruotino a pedale pieno %.1f gradi (fermo: 55); vibrazione %.3f; porte e portellone %s\n", kt, b.t, b.fade(), t95, steer_deg(1, kt, false, false, true, true, 1), ground_shake(kt, 0), kt > 30 ? "bloccati" : "ok"); }
    Deck d; d.restart(true); Brake b; double top = 0; for (double t = 0; t < 600; t += .01) { const double x = 10 + .15 * std::sin(.6 * t), z = -5; d.step(true, 20, x, z, true, .01); top = std::max(top, d.speed(x, 0, z)); b.step(1, 18000, d.speed(x, 0, z), 15, .01); }
    need(top < .5, "nave a 22 kt che beccheggia: velocita' massima rispetto al ponte, m/s", top); need(b.t < 30, "freni tirati 10 minuti: disco, C", b.t);
    d.restart(false); d.step(false, 0, 45, 0, false, .01); for (double t = 0; t < 1; t += .01) d.step(true, 20, 20, 0, true, .01); const double roll = d.speed(20, 0, 0); for (double t = 0; t < 3; t += .01) d.step(true, 20, 10, 0, true, .01);
    need(roll == 20 && d.speed(10, 0, 0) < .01, "appontato: in corsa vale la Terra, alla prima fermata il ponte", d.speed(10, 0, 0));
    for (double t = 0; t < 6; t += .01) d.step(false, 0, 45, 0, false, .01); need(d.speed(45, 0, 0) == 45, "decollato: il ponte e' dimenticato, m/s", d.speed(45, 0, 0));
    d.restart(true); for (double t = 0; t < 5; t += .01) d.step(true, 0, 10, 0, true, .01); need(d.speed(10, 0, 0) == 10, "in pista la velocita' resta quella vera, m/s", d.speed(10, 0, 0));
}
// ---------------------------------------------------------------- 11. inversione: forze di lato, un solo motore, vento
static void inversione() {
    printf("\n== INVERSIONE con un motore solo o vento, rullaggio in corsa 10000 lb: imbardata con pedale a fondo contrario\n");
    for (double v : {80., 60., 40.}) for (int mode = 0; mode < 2; mode++) { Sim s; s.g = gear0; s.pl = loaded(10000); s.ground = true; Conf c; c.gear = 1; c.flap = 20; s.m = make(c); s.m.c.ground = true; s.alt = 1.9; s.v = Vec(v * KT, 0, 0); s.m.out.V = v * KT; Pilot k; double dev = 0, hd = 0; bool rev = false; double x0 = 0; for (int i = 0; i < 20 / .004; i++) { if (s.t > 1) { rev = true; s.m.c.rev_side[0] = true; s.m.c.rev_side[1] = mode == 1; s.m.c.throttle[0] = 1; s.m.c.throttle[1] = mode ? 1 : 0; } s.m.c.ground = true; const double ty = clampd(-5 * wrap(s.psi) - 2.5 * s.w.z, -1, 1); s.steer = steer_deg(k.y, s.gs(), false, false, true, true, 1); k.put(s, 0, 0, ty, .004); s.step(.004); dev = std::max(dev, std::fabs(s.east)); hd = std::max(hd, std::fabs(s.psi) / D2R); if (s.gs() < 3) break; x0 = s.north; } printf("   da %2.0f kt, %s: scarto %.1f m, prua %.1f gradi, pedale %.2f, arresto in %.0f ft\n", v, mode ? "tutte e due" : "solo sinistra", dev, hd, k.ymax, x0 / .3048); }
    printf("\n   PORTANZA E TIMONE in inversione piena a 80 kt, 10000 lb (assetto statico, flap 20): F e efficacia del timone (dMz/dpedale)\n");
    for (int pw = 0; pw < 4; pw++) { Vec a[3]; static double idle = 0; double L = 0; for (int k = -1; k <= 1; k++) { Model m = gmodel(20, pw == 0 ? 0 : pw == 1 ? 1 : pw == 2 ? 0 : 1, -1); m.c.reverse = pw >= 2; m.c.yaw = k; Env e; e.h_wing = 2.45; Result o; for (int i = 0; i < 4; i++) o = m.step(Vec(80 * KT, 0, 0), Vec(), CG, e, 20.0); a[k + 1] = o.M; L = -o.F.z; } printf("      %-14s portanza %6.0f N   timone %6.0f N*m\n", pw == 0 ? "GROUND IDLE" : pw == 1 ? "militare" : pw == 2 ? "GROUND START" : "inversione", L, (a[2].z - a[0].z) / 2); if (pw == 2) idle = L; if (pw == 3) need(L < .7 * idle, "in inversione piena l'ala dietro le eliche perde portanza: quota di quella a GROUND START", L / idle); }
}
// ---------------------------------------------------------------- 12. che cosa cambia nell'istante in cui la gamba sinistra tocca, leva a fondo corsa indietro
static void tocco() {
    printf("\n== CONTATTO, leva al minimo, T.O./LAND e NORMAL FLIGHT: spinta delle due eliche prima, al primo passo a terra, dopo 0.5 / 1 / 3 s a velocita' costante (N) e portanza\n");
    double jump = 0, late = 0; for (int tol = 1; tol >= 0; tol--) for (double kt : {70., 80., 87., 95., 101., 107., 115., 122., 131.}) { Model m = gmodel(kt > 104 ? 0 : 20, 0, -1, false); m.c.to_land[0] = m.c.to_land[1] = tol; Env e; e.h_wing = 2.45; const double V = kt * KT; Result o; for (int i = 0; i < 4000; i++) o = m.step(Vec(V, 0, 0), Vec(), CG, e, .01);
        auto T = [&] { return m.e[0].thrust + m.e[1].thrust; }; const double a = T(), L0 = -o.F.z; m.c.ground = true; double b[4]; for (int i = 0; i < 300; i++) { o = m.step(Vec(V, 0, 0), Vec(), CG, e, .01); if (i == 0) b[0] = T(); if (i == 49) b[1] = T(); if (i == 99) b[2] = T(); } b[3] = T();
        printf("   %-13s %3.0f kt: in volo %7.0f  | %7.0f  %7.0f  %7.0f  %7.0f   salto al primo passo %+6.0f N (%.3f g a 12000 lb)   portanza %6.0f -> %6.0f\n", tol ? "T.O./LAND" : "NORMAL FLIGHT", kt, a, b[0], b[1], b[2], b[3], b[0] - a, (b[0] - a) / (12000 * LB * G), L0, -o.F.z); jump = std::max(jump, std::fabs(b[0] - a)); late = std::max({late, std::fabs(b[1] - a), std::fabs(b[2] - a), std::fabs(b[3] - a)}); }
    need(jump < 50, "al contatto, leva sul fermo di volo: gradino di spinta, N", jump); need(late < 100, "3 s dopo il contatto la spinta e' ancora quella di FLIGHT IDLE [ND 1-15, 1-16]: scarto N", late);
}
// ---------------------------------------------------------------- 13. carte di decollo in quota e col caldo, lette sulla fig. 11-7 (pixel della pagina: +-3%)
static void carte() {
    printf("\n== CORSA DI DECOLLO flap 20 fuori dal giorno standard, ft: modello / ND fig. 11-7 letta sui pixel (+-4%%)\n");
    // carta di sinistra: ordinata del punto; a destra le rette dei pesi (x in basso a y 835, x in alto a y 248), con la curvatura misurata a meta'
    struct C { double ft, tc, y; const char* n; } c[] = {{0, 0, 835, "slm 0 C"}, {0, 15, 752, "slm 15 C"}, {0, 32, 608, "slm 32 C"}, {0, 40, 540, "slm 40 C"}, {5000, 5, 478, "5000 ft 5 C"}, {5000, 21, 305, "5000 ft 21 C"}};
    const double lb[] = {10000, 12000, 13000, 14000, 15000}, v[] = {80, 91, 98, 106, 114}, x0[] = {593, 636, 673, 723, 793}, xm[] = {621, 692, 754, 838, 940}, x1[] = {658, 758, 850, 983, 1080};      // y 835, 541, 248 (15000 lb si ferma a 330)
    for (auto& q : c) { printf("   %-13s", q.n); for (int i = 0; i < 5; i++) { const double top = i == 4 ? 330 : 248, mid = 541.5; const double x = q.y > mid ? xm[i] + (x0[i] - xm[i]) * (q.y - mid) / (835 - mid) : xm[i] + (x1[i] - xm[i]) * (mid - q.y) / (mid - top); const double ref = (x - 528) / .1176; Run r; r.lb = lb[i]; r.kias = v[i]; r.ft = q.ft; r.tc = q.tc; const double m = takeoff(r); printf("  %5.0f lb %5.0f/%4.0f (%.2f)", lb[i], m, ref, m / ref); } printf("\n"); }
}
// ---------------------------------------------------------------- 14. raffica 1-cos, vortice di scia, alettone tutto contro il vento
static void raffica2() {
    printf("\n== RAFFICA 1-cos lunga 25 corde, 5 m/s [NACA 1206, forma di Pratt], comandi fermi: carico massimo / formula di Pratt con la pendenza dell'aereo intero del modello\n");
    for (double lb : {9000., 12000.}) for (double kt : {130., 150., 200., 250.}) { Conf c; c.kt = kt; const Plane p = loaded(lb); Eq g = trim(c, p, true); const double V = kt * KT; Env e; Model m = g.m; Result r0, r1; m.step(Vec(V * std::cos(g.alpha), 0, V * std::sin(g.alpha)), Vec(), p.cg, e, 1000.); r0 = m.step(Vec(V * std::cos(g.alpha), 0, V * std::sin(g.alpha)), Vec(), p.cg, e, 1000.); m.step(Vec(V * std::cos(g.alpha + .01), 0, V * std::sin(g.alpha + .01)), Vec(), p.cg, e, 1000.); r1 = m.step(Vec(V * std::cos(g.alpha + .01), 0, V * std::sin(g.alpha + .01)), Vec(), p.cg, e, 1000.);
        const double a = -(r1.F.z - r0.F.z) / .01 / (.5 * RHO0 * V * V * geo::S), WS = p.m * G / geo::S, mu = 2 * WS / (RHO0 * geo::C * a * G), K = .88 * mu / (5.3 + mu), H = 25 * geo::C; double out[3]; int j = 0;
        for (double dt : {.002, .006, .02}) { Sim s; s.pl = p; s.g = gear0; s.from(g, 1000); double mx = 0; for (int i = 0; i < 2 / dt; i++) { const double x = (s.t - .2) * V; s.wind = Vec(0, 0, x > 0 && x < H ? -2.5 * (1 - std::cos(2 * PI * x / H)) : 0); s.step(dt); mx = std::max(mx, -s.acc.z - 1); } out[j++] = mx; }
        printf("   %5.0f lb %3.0f kt: %.3f %.3f %.3f g / Pratt %.3f (CLalfa %.2f, K %.2f) rapporto %.2f\n", lb, kt, out[0], out[1], out[2], K * RHO0 * V * a * 5 / (2 * WS), a, K, out[0] / (K * RHO0 * V * a * 5 / (2 * WS))); }
    printf("\n== VORTICE DI SCIA (Burnham-Hallock) attraversato in asse, 130 kt, 10000 lb, 3 s dentro: rollio con il vento di un punto solo (OV10_GUST_FIELD 1, com'e' ora) e coi quattro punti (2)\n");
    struct K { const char* n; double gam, rc; } ks[] = {{"C-130 60 t a 130 kt", 210, 1.4}, {"KC-135 100 t a 160 kt", 290, 1.4}, {"OV-10 5 t a 120 kt", 60, .43}};
    for (auto& k : ks) for (int use = 0; use < 2; use++) { Conf c; c.kt = 130; Eq g = trim(c, loaded(10000), true); Sim s; s.pl = loaded(10000); s.g = gear0; s.from(g, 300); Gust gu; gu.restart(5); GustIn in; double pk = 0, wmax = 0, praw = 0; for (int i = 0; i < 6 / .006; i++) { const bool ins = s.t > 1 && s.t < 4; auto up = [&](double y) { return ins ? k.gam * y / (2 * PI * (y * y + k.rc * k.rc)) : 0.0; }; double R[3][3]; s.body(R);
            in.V = s.keas() * KT; in.agl = 300; in.yaw = -s.psi; in.pitch = s.theta; in.roll = s.phi; in.field = true; in.use = use; const double y0 = s.east; const double ys[4] = {0, -Gust::PT_Y, Gust::PT_Y, 0}; for (int j = 0; j < 4; j++) { in.at[j][0] = in.at[j][2] = 0; in.at[j][1] = up(y0 + ys[j]); } in.wind[1] = up(y0); s.wind = Vec(0, 0, -up(y0)); praw = std::max(praw, std::fabs((in.at[2][1] - in.at[1][1]) / (2 * Gust::PT_Y))); s.env.gust = gu.step(in, .006); s.step(.006); pk = std::max(pk, std::fabs(s.w.x) / D2R); wmax = std::max(wmax, std::fabs(s.phi) / D2R); }
        printf("   %-22s %-13s: rollio massimo %5.1f gradi/s, inclinazione %5.1f gradi; rotazione dell'aria %.2f rad/s contro il tetto Gust::MAX %.2f\n", k.n, use ? "quattro punti" : "un punto", pk, wmax, praw, Gust::MAX); }
    printf("\n== CORSA DI DECOLLO COL VENTO DA DESTRA, alettone tutto nel vento: momento di rollio residuo a 10000 lb, flap 20, militare (N*m, + = ala destra giu'); peso che resta sulla ruota sopravento N\n");
    for (double w : {10., 20.}) for (double v : {10., 20., 40., 60., 75.}) { Vec M[2]; double Fz = 0, Fy = 0; for (int k = 0; k < 2; k++) { Model m = gmodel(20, 1, 1); m.c.roll = k; Env e; e.h_wing = 2.45; Result o; for (int i = 0; i < 3; i++) o = m.step(Vec(v * KT, w * KT, 0), Vec(), CG, e, 20.); M[k] = o.M; Fz = o.F.z; Fy = o.F.y; } const double Mg = M[0].x + Fy * 1.85; printf("   vento %2.0f kt, a terra %2.0f kt: senza alettone %7.0f, l'alettone ne toglie %7.0f (%.0f%%)\n", w, v, Mg, M[1].x - M[0].x, 100 * (M[1].x - M[0].x) / -Mg); (void)Fz; }
}
static void soglie() {
    printf("\n== URTO: continuita' delle soglie della DLL sull'assetto, contatto sulle ruote a 5 m/s: S\n   ");
    for (double b : {8., 9.9, 10.1, 12.}) { Crash c; c.settle = 0; Damage d; CrashIn i; i.gear = 1; i.pitch = b * D2R; i.agl = 1.95; i.v[0] = 45; i.v[1] = -5; i.wheels = true; double s = 0; for (int k = 0; k < 20; k++) { c.step(i, d, .006); s = std::max(s, c.s); } printf("assetto %.1f: S %.2f fusoliera %.2f;  ", b, s, d.cell[C_FUSE]); } printf("\n   ");
    for (double r : {0., 9., 11.}) { Crash c; c.settle = 0; Damage d; CrashIn i; i.gear = 1; i.pitch = 3 * D2R; i.roll = r * D2R; i.agl = 1.95; i.v[0] = 45; i.v[1] = -5; i.wheels = true; double s = 0; for (int k = 0; k < 20; k++) { c.step(i, d, .006); s = std::max(s, c.s); } printf("rollio %.0f: S %.2f fusoliera %.2f;  ", r, s, d.cell[C_FUSE]); } printf("\n");
}
int main(int argc, char** argv) {
    if (argc < 2) return 2; setvbuf(stdout, nullptr, _IONBF, 0); gear0 = load_gear(argv[1]); const char* only = argc > 2 ? argv[2] : ""; auto on = [&](const char* n) { return !*only || !strcmp(only, n); };
    printf("SUOLO E ARIA, %s\n", eng::VARIANT);
    if (on("rosa")) rosa(); if (on("fermo")) fermo(); if (on("corse")) corse(); if (on("tiene")) tiene(); if (on("effetto")) suolo_effetto(); if (on("traverso")) traverso(); if (on("raffica")) raffica(); if (on("turbolenza")) turbolenza(); if (on("duro")) duro(); if (on("nave")) nave(); if (on("inversione")) inversione(); if (on("tocco")) tocco(); if (on("carte")) carte(); if (on("raffica2")) raffica2(); if (on("soglie")) soglie();
    printf("\nSUOLO: soglie fuori %d\n", bad); return bad != 0;
}
