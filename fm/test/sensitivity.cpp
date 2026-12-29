// Grandezze che sente il pilota, OV-10D a 10000 lb: una riga per grandezza. Le costanti si cambiano da riga di comando (nome=valore); chiamato da sensitivity.py.
#define OV10_CORE_T
#include "sim.h"
using namespace sim;
int main(int argc, char** argv) {
    Gear g0 = load_gear(argv[1]); Plane p; p.m = 10000 * LB; p.cg = Vec(geo::WING_X - .015 * geo::C, 0, -.045);
    for (int i = 2; i < argc; i++) {
        char* q = strchr(argv[i], '='); *q = 0; const double v = atof(q + 1); char* b = strchr(argv[i], '['); const int k = b ? atoi(b + 1) : 0; if (b) *b = 0; const std::string n = argv[i];
        if (n == "ixx") p.Ixx = v; else if (n == "iyy") p.Iyy = v; else if (n == "izz") p.Izz = v; else if (n == "mu_side") MU_SIDE = v;
        else if (n == "brake") g0.leg[1].brake = g0.leg[2].brake = v / .328; else { Tunable* t = tunable(n.c_str()); if (!t) { printf("manca %s\n", n.c_str()); return 2; } t->p[k] = v; }
    }
    auto P = [](const char* n, double v) { printf("%s %.5f\n", n, v); };
    Conf c; c.kt = 150; Eq g = trim(c, p, true); P("barra150", g.p);
    { Conf d = c; d.thr[0] = d.thr[1] = g.thr; Plane q = p; q.cg.x -= .02 * geo::C; const Eq z = trim(d, q, false, 0, false, 0, &g); Conf f = d; f.kt = 135; const Eq a = trim(f, p, false, 0, false, 0, &g); P("margine", (a.p - g.p) * 5); (void)z; }
    {   // richiamata: barra + .1 per 1 s e a regime; corto periodo: tempo in cui il beccheggio torna a zero dopo un colpo di barra
        Sim s; s.pl = p; s.from(g, 1500); double q1 = 0, nz = 0; for (int i = 0; i < 500; i++) { s.m.c.pitch = g.p + .1; s.step(.004); if (i == 249) q1 = s.w.y / D2R; } nz = -s.acc.z; P("beccheggio_1s", q1); P("barra_g", .1 / std::max(nz - 1, .01));
        s = Sim(); s.pl = p; s.from(g, 1500); double z = 0, tp = 0; for (int i = 0; i < 1500; i++) { s.m.c.pitch = g.p + (s.t < .1 ? .3 : 0); s.step(.002); if (s.t > .1 && z > 0 && s.w.y <= 0) { tp = s.t; break; } z = s.w.y; } P("corto_t", tp);
    }
    { Conf d = c; d.kt = 190; const Eq z = trim(d, p, true); Sim s; s.pl = p; s.from(z, 1500); double a = 0, pk = 0; for (int i = 0; i < 3000; i++) { s.m.c.roll = std::min(s.t / .3, 1.0); s.step(.004); pk = std::max(pk, s.w.x / D2R); a += s.w.x * .004; if (a > 2 * PI) break; } P("rollio190", pk); P("tonneau_t", s.t); }
    {   // rollio olandese a 125 kt, senza e con smorzatore nella misura del secondo picco
        for (int yd = 0; yd < 2; yd++) { Conf d = c; d.kt = 125; const Eq z = trim(d, p, true); Sim s; s.pl = p; s.from(z, 1500); s.m.c.yaw_damper = yd; std::vector<double> pv, tv; double a = 0, b = 0;
        for (int i = 0; i < 4000; i++) { s.m.c.yaw = z.y + (s.t < .5 ? .3 : 0); s.step(.004); const double x = s.v.y; if (s.t > .7 && (b - a) * (x - b) < 0) { pv.push_back(b); tv.push_back(s.t); } a = b; b = x; }
        if (pv.size() > 3) { const double e = std::log(std::fabs((pv[1] - pv[2]) / (pv[2] - pv[3]))), y = e / std::hypot(PI, e); P(yd ? "smorzato_wn" : "olandese_wn", PI / (tv[2] - tv[1]) / std::sqrt(1 - y * y)); P(yd ? "smorzato_z" : "olandese_z", y); } else { P("olandese_wn", 0); P("olandese_z", 1); } }
    }
    { Conf d = c; d.kt = 85; d.flap = 20; d.gear = 1; const Eq a = trim(d, p, true), z = trim(d, p, true, 0, true, 13.6 * D2R, &a); P("timone_v20", std::fabs(z.y)); P("alettone_v20", std::fabs(z.r)); Conf e = d; e.kt = 110; e.flap = 0; const Eq u = trim(e, p, true); e.flap = 20; const Eq v = trim(e, p, true); P("flap_trim", v.p - u.p); }
    { double v = 60; for (; v < 130; v += 1) { Conf d; d.kt = v; d.thr[0] = 1; d.run[1] = false; d.gear = 0; Eq q; q = trim(d, p, false, 0, false, -5 * D2R); if (q.ok) break; } P("vmc", v); }
    {   // decollo con barra fissa e frenata da 60 kt
        Sim s; s.g = g0; s.pl = p; s.ground = true; Conf d; d.flap = 20; d.gear = 1; s.m = make(d); s.m.c.ground = true; s.alt = 1.9; for (int i = 0; i < 500; i++) { s.brake[0] = s.brake[1] = 1; s.step(.004); } s.t = 0; const double x0 = s.north, th0 = s.theta; s.brake[0] = s.brake[1] = 0;
        for (int i = 0; i < 6000; i++) { s.m.c.throttle[0] = s.m.c.throttle[1] = std::min(1.0, s.t); s.m.c.pitch = s.keas() > 66 ? clampd(.25 + 4 * (th0 + 8 * D2R - s.theta) - 1.5 * s.w.y, -1, 1) : 0; s.step(.004); if (s.t > 2 && !s.g.on[1] && !s.g.on[2]) break; } P("stacco", s.keas()); P("corsa", (s.north - x0) / .3048);
        Sim r; r.g = g0; r.pl = p; r.ground = true; r.m = make(d); r.m.c.ground = true; r.alt = 1.9; r.theta = th0; r.v = Vec(70 * KT, 0, 0); for (int i = 0; i < 9000; i++) { r.brake[0] = r.brake[1] = .8; if (r.t > 1) { r.m.c.reverse = true; r.m.c.throttle[0] = r.m.c.throttle[1] = 1; } r.steer = steer_deg(clampd(-3 * r.psi, -1, 1), r.gs(), false, false, true, true, 1); r.step(.004); if (r.gs() < 5) break; } P("frenata", r.north / .3048);
    }
    { Conf d = c; d.kt = 95; d.rho = .85; const Eq z = trim(d, p, true); Sim s; s.pl = p; s.env.rho = .85; s.from(z, 3000); double h = 0; int n = 0; for (int i = 0; i < 4000; i++) { s.m.c.throttle[0] = s.m.c.throttle[1] = 0; s.m.c.pitch = std::min(1.0, z.p + s.t * .15); s.m.c.yaw = s.t > 5 ? 1 : 0; s.step(.004); if (s.t > 11) { h += std::sqrt(s.w.x * s.w.x + s.w.z * s.w.z) / D2R; n++; } } P("vite", h / n); }
    return 0;
}

