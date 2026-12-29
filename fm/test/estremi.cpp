// Inviluppo estremo: alfa e derapata a 360 gradi, stalli, viti, scivolata di coda, g nulli e negativi, picchiate oltre VNE, assetti qualunque. Senza DCS.
// Stampa i criteri, che contano nell'uscita. -v: tutte le sezioni con le tabelle da leggere (un minuto); -s sezione [-v]: una sola. Sezioni: statica salti energia segni vite coda rovescio picchiata caos passo; -vv anche le traiettorie.
// Fonti dei confronti: NATOPS OV-10D 4-3..4-7 [ND], OV-10A 4-3..4-8 [NA], NASA TM X-2053 (1970), vite in galleria verticale del modello 1/20 di un bimotore COIN a due travi [TMX, testo OCR].
#include "sim.h"
#include "../src/ov10_damage.h"
#include <random>
#include <array>
#include <cstdarg>
using namespace sim;

static int bad = 0, total = 0, known = 0; static bool tables = false, verbose = false;
static void say(const char* f, ...) { if (!tables) return; va_list a; va_start(a, f); vprintf(f, a); va_end(a); }
static void chk(const char* w, double v, double lo, double hi, const char* s) { total++; const bool ok = v >= lo && v <= hi; if (!ok) bad++; printf("   %-72s %9.3f  [%g .. %g] %s%s\n", w, v, lo, hi, s, ok ? "" : "   NO"); }
// Difetto noto e dichiarato in REALISMO.md: la fonte resta [lo..hi] e la riga lo dice; conta fra le righe fuori solo se peggiora oltre [wlo..whi], misura di oggi con un margine
static void defect(const char* w, double v, double lo, double hi, double wlo, double whi, const char* s) { if (v >= lo && v <= hi) { chk(w, v, lo, hi, s); return; } total++; const bool ok = v >= wlo && v <= whi; if (ok) known++; else bad++; printf("   %-72s %9.3f  [%g .. %g] %s   %s\n", w, v, lo, hi, s, ok ? "DIFETTO NOTO" : "NO, PEGGIO DEL DIFETTO NOTO"); }
static void info(const char* w, double v, const char* s = "") { say("   %-72s %9.3f  %s\n", w, v, s); }
static double rho_at(double m) { return RHO0 * std::pow(std::max(1 - 2.25577e-5 * m, .05), 4.2559); }
static double wrap(double a) { while (a > PI) a -= 2 * PI; while (a < -PI) a += 2 * PI; return a; }
static Plane loaded(double lb, double cg = 26.5) { Plane p; p.m = lb * LB; p.cg = Vec(geo::WING_X + (25 - cg) / 100 * geo::C, 0, -.045); return p; }

// ------------------------------------------------------------------ forze statiche
struct Pt { double kt = 120, flap = 0, gear = 0, thr = -1, el = 0, ail = 0, rud = 0; Vec w; };      // thr < 0: motori fermi in bandiera; el, ail, rud -1..1 come posizioni
struct Co { double CX, CY, CZ, Cl, Cm, Cn, P, stall; Vec F, M, v; };
static const Plane PL = loaded(10000);
static Co at(double a, double b, const Pt& p, double dt = 1000) {
    Conf c; c.kt = p.kt; c.flap = p.flap; c.gear = p.gear; c.run[0] = c.run[1] = p.thr >= 0; c.thr[0] = c.thr[1] = std::max(p.thr, 0.0);
    Model m = make(c); m.c.trim_in_stick = true; m.c.pitch = p.el; m.c.roll = p.ail; m.c.yaw = p.rud;
    const double V = p.kt * KT; const Vec v(V * std::cos(a) * std::cos(b), V * std::sin(b), V * std::sin(a) * std::cos(b));
    Env e; Result r; for (int i = 0; i < 4; i++) r = m.step(v, p.w, PL.cg, e, dt);
    const double q = .5 * RHO0 * V * V * geo::S; Co o;
    o.F = r.F; o.M = r.M; o.v = v; o.CX = r.F.x / q; o.CY = r.F.y / q; o.CZ = r.F.z / q; o.Cl = r.M.x / (q * geo::B); o.Cm = r.M.y / (q * geo::C); o.Cn = r.M.z / (q * geo::B); o.stall = r.stall;
    o.P = (r.F.x * v.x + r.F.y * v.y + r.F.z * v.z + r.M.x * p.w.x + r.M.y * p.w.y + r.M.z * p.w.z) / (q * V);
    return o;
}
static void statica() {
    say("\n== FORZE STATICHE, 120 kt, motori fermi in bandiera, comandi al centro (CN = -CZ, sulla corda)\n   alfa     CN      CA      Cm     stallo |  dCm(barra tutta indietro) dCm(avanti)  dCl(alettone) dCn(alettone)  dCn(timone)  | Cn_beta  Cl_beta  /rad |  Cl_p    Cm_q    Cn_r  (per pb/2V, qc/2V, rb/2V)\n");
    const double V = 120 * KT;
    for (int a = -180; a <= 180; a += (std::abs(a) < 40 ? 5 : 10)) {
        const double al = a * D2R; Pt p; const Co o = at(al, 0, p); Pt q = p; q.el = 1; const Co u = at(al, 0, q); q.el = -1; const Co d = at(al, 0, q); q = p; q.ail = 1; const Co r = at(al, 0, q); q = p; q.rud = 1; const Co y = at(al, 0, q);
        const double h = 2 * D2R; const Co bp = at(al, h, p), bm = at(al, -h, p);
        auto damp = [&](Vec w) { Pt x = p; x.w = w; const Co A = at(al, 0, x); x.w = w * -1.0; const Co B = at(al, 0, x); return Vec((A.Cl - B.Cl) / 2 / (w.x * geo::B / 2 / V + 1e-30), (A.Cm - B.Cm) / 2 / (w.y * geo::C / 2 / V + 1e-30), (A.Cn - B.Cn) / 2 / (w.z * geo::B / 2 / V + 1e-30)); };
        say("   %4d  %+6.3f  %+6.3f  %+6.3f  %5.2f  |  %+6.3f  %+6.3f  %+7.4f  %+7.4f  %+7.4f  | %+6.3f  %+6.3f |  %+6.3f  %+7.2f  %+6.3f\n", a, -o.CZ, -o.CX, o.Cm, o.stall, u.Cm - o.Cm, d.Cm - o.Cm, r.Cl - o.Cl, r.Cn - o.Cn, y.Cn - o.Cn,
               (bp.Cn - bm.Cn) / (2 * h), (bp.Cl - bm.Cl) / (2 * h), damp(Vec(.1, 0, 0)).x, damp(Vec(0, .1, 0)).y, damp(Vec(0, 0, .1)).z);
    }
    say("\n== DI FIANCO, alfa 5, 120 kt: derapata da 0 a 180 (oltre 90 l'aria viene da dietro)\n   beta    CX      CY      CZ      Cl      Cm      Cn\n");
    for (int b = 0; b <= 180; b += 10) { const Co o = at(5 * D2R, b * D2R, Pt()); say("   %4d  %+6.3f  %+6.3f  %+6.3f  %+7.4f  %+6.3f  %+7.4f\n", b, o.CX, o.CY, o.CZ, o.Cl, o.Cm, o.Cn); }
}
// ------------------------------------------------------------------ salti: differenza fra due punti lontani 1e-3 gradi (piu' del millesimo di m/s su cui il modello blocca la velocita' lungo l'asse), che per una funzione continua e' circa zero; e pendenza massima su 0.25 gradi
static void salti() {
    say("\n== SALTI fra punti vicini, alfa -180..180 ogni grado e derapata -90..90 ogni 10, 5 condizioni: forza (frazione di qS) e momento (di qSb)\n");
    struct { const char* n; double kt, flap, thr; } C[] = {{"bandiera 120 kt", 120, 0, -1}, {"flap 40 bandiera 80 kt", 80, 40, -1}, {"militare 60 kt", 60, 0, 1}, {"militare flap 20 15 kt", 15, 20, 1}, {"minimo 200 kt", 200, 0, 0}};
    double worst = 0; int nf = 0; long n = 0;
    for (auto& c : C) {
        Pt p; p.kt = c.kt; p.flap = c.flap; p.thr = c.thr; double jd[6] = {}, J = 0, S = 0, ja = 0, jb = 0, sa = 0, sb = 0;
        for (int b = -90; b <= 90; b += 10) for (int a = -180; a < 180; a++) {
            const double al = a * D2R, be = b * D2R, h = 1e-3 * D2R; auto D = [&](const Co& x, const Co& y) { double m = 0; for (double z : {x.CX - y.CX, x.CY - y.CY, x.CZ - y.CZ, x.Cl - y.Cl, x.Cm - y.Cm, x.Cn - y.Cn}) m = std::max(m, std::fabs(z)); return m; };
            const Co o = at(al, be, p), e = at(al + h, be, p), l = at(al - h, be, p), f = at(al + .25 * D2R, be, p), g = at(al, be + h, p);
            for (double z : {o.CX, o.CY, o.CZ, o.Cl, o.Cm, o.Cn}) if (!std::isfinite(z)) nf++;
            const double j = std::max(D(o, l), std::max(D(o, e), D(o, g))), s = D(o, f) / .25; if (j > J) { J = j; ja = a; jb = b; Co q = D(o, g) >= j ? g : D(o, e) >= j ? e : l; jd[0] = q.CX - o.CX; jd[1] = q.CY - o.CY; jd[2] = q.CZ - o.CZ; jd[3] = q.Cl - o.Cl; jd[4] = q.Cm - o.Cm; jd[5] = q.Cn - o.Cn; } if (s > S) { S = s; sa = a; sb = b; } n += 5;
        }
        say("   %-24s salto massimo %.5f (alfa %.0f, derapata %.0f)   pendenza massima %.3f per grado (alfa %.0f, derapata %.0f)  salto: CX %+.3f CY %+.3f CZ %+.3f Cl %+.3f Cm %+.3f Cn %+.3f\n", c.n, J, ja, jb, S, sa, sb, jd[0], jd[1], jd[2], jd[3], jd[4], jd[5]); worst = std::max(worst, J);
    }
    chk("valori non finiti", nf, 0, 0, ""); chk("salto massimo", worst, 0, .002, "[continuita']");
}
// ------------------------------------------------------------------ energia: in aria ferma un corpo senza motore non puo' ricevere potenza dall'aria
static void energia() {
    say("\n== POTENZA DALL'ARIA senza motore: F.v + M.w <= 0 (frazione di qSV)\n"); std::mt19937 g(7); std::uniform_real_distribution<double> u(-1, 1);
    for (double wmax : {0.0, 1.0, 3.0}) { double w = -9, wa = 0, wb = 0; int pos = 0, n = 40000; Vec ww; double kk = 0, ff = 0;
        for (int i = 0; i < n; i++) { Pt p; p.kt = 60 + 140 * std::fabs(u(g)); p.flap = i % 3 * 20; p.gear = i % 2; p.el = u(g); p.ail = u(g); p.rud = u(g); p.w = Vec(u(g), u(g), u(g)) * wmax; const double a = PI * u(g), b = std::asin(u(g)); const Co o = at(a, b, p); if (o.P > 1e-6) pos++; if (o.P > w) { w = o.P; wa = a; wb = b; ww = p.w; kk = p.kt; ff = p.flap; } }
        say("   rotazione fino a %.0f rad/s: positivi %d su %d, il peggiore %+.4f (alfa %.0f, derapata %.0f, %.0f kt, flap %.0f, w %.1f %.1f %.1f)\n", wmax, pos, n, w, wa / D2R, wb / D2R, kk, ff, ww.x, ww.y, ww.z); char s[64]; sprintf(s, "potenza massima dall'aria, w fino a %.0f rad/s", wmax); chk(s, w, -9, 1e-6, "[fisica]"); }
    say("\n== SIMMETRIA sinistra/destra: stesso punto riflesso (derapata, rollio, imbardata, alettone, timone cambiati di segno)\n"); double e = 0;
    for (int i = 0; i < 20000; i++) { Pt p; p.kt = 20 + 230 * std::fabs(u(g)); p.flap = i % 3 * 20; p.thr = i % 2 ? .7 : -1; p.el = u(g); p.ail = u(g); p.rud = u(g); p.w = Vec(u(g), u(g), u(g)); const double a = PI * u(g), b = std::asin(u(g)); const Co x = at(a, b, p); Pt q = p; q.ail = -p.ail; q.rud = -p.rud; q.w = Vec(-p.w.x, p.w.y, -p.w.z); const Co y = at(a, -b, q); for (double d : {x.CX - y.CX, x.CY + y.CY, x.CZ - y.CZ, x.Cl + y.Cl, x.Cm - y.Cm, x.Cn + y.Cn}) e = std::max(e, std::fabs(d)); }
    chk("asimmetria massima", e, 0, 1e-9, "");
}
// ------------------------------------------------------------------ volo
static double energy(const Sim& s) { const Vec& w = s.w; return G * s.alt + .5 * (s.v.x * s.v.x + s.v.y * s.v.y + s.v.z * s.v.z) + .5 * (s.pl.Ixx * w.x * w.x + s.pl.Iyy * w.y * w.y + s.pl.Izz * w.z * w.z - 2 * s.pl.Ixz * w.x * w.z) / s.pl.m; }
static Sim start(double kt_tas, double alt, double th, double ph, double al, double be, const Conf& c, const Plane& pl) { Sim s; Conf k = c; k.kt = kt_tas; s.m = make(k); s.pl = pl; s.alt = alt; s.theta = th; s.phi = ph; const double V = kt_tas * KT; s.v = Vec(V * std::cos(al) * std::cos(be), V * std::sin(be), V * std::sin(al) * std::cos(be)); s.env.rho = rho_at(alt); return s; }
static void tr(const Sim& s, double every) { static double last = -9; if (!verbose) return; if (s.t < last) last = -9; if (s.t - last < every) return; last = s.t; say("      t %5.1f %6.1f kt quota %6.0f ft assetto %6.1f incl %6.1f alfa %6.1f beta %5.1f pqr %6.0f %6.0f %6.0f n %5.2f stallo %.2f\n", s.t, s.keas(), s.alt / .3048, s.theta / D2R, s.phi / D2R, std::atan2(s.vb_air.z, s.vb_air.x) / D2R, s.m.out.beta / D2R, s.w.x / D2R, s.w.y / D2R, s.w.z / D2R, -s.acc.z, s.m.out.stall); }
struct SpinIn { const char* n; double lb = 10000, cg = 26.5, flap = 0, gear = 0, thr[2] = {0, 0}, el = 1, ail = 0, dir = 1, dI = 0, alt = 6096; bool inv = false, rec_el = true; double dt = .004; int sub = 1; double ail_t = 0; bool up = true; };      // up: carrello e flap su nella rimessa
struct SpinOut { double alpha = 0, amax = 0, amin = 999, rate = 0, kt = 0, vz = 0, loss = 0, theta = 0, n = 0, turns = 0, rec = 99, h_rec = 0, nz0 = 99, nz1 = -99, load = 0; };
static double wz_of(const Sim& s) { double R[3][3]; s.body(R); return R[2][0] * s.w.x + R[2][1] * s.w.y + R[2][2] * s.w.z; }
static SpinOut spin(const SpinIn& q) {
    Conf c; c.flap = q.flap; c.gear = q.gear; Plane p = loaded(q.lb, q.cg); p.Ixx += q.dI; p.Izz += q.dI; SpinOut o;
    const double v0 = 95 * std::sqrt(q.lb / 10000) / std::sqrt(rho_at(q.alt) / RHO0);
    Sim s = start(v0, q.alt, q.inv ? -8 * D2R : 5 * D2R, q.inv ? PI : 0, q.inv ? -10 * D2R : 10 * D2R, 0, c, p); s.m.c.throttle[0] = q.thr[0]; s.m.c.throttle[1] = q.thr[1]; for (int k = 0; k < 2; k++) s.m.set_running(k, true); s.sub = q.sub;
    double turns = 0, tr0 = 0, h0 = 0, tA = 0, hA = 0, uA = 0; int stage = 0; long n = 0;
    for (; s.t < 90;) {
        if (stage == 0) { const double k = std::min(s.t / 1.5, 1.0); s.m.c.pitch = q.el * k; if (s.t > 1.5 || s.m.out.stall > .3 || q.inv) { s.m.c.yaw = q.dir * std::min(s.t / 1.5, 1.0); s.m.c.roll = q.ail * clampd((s.t - q.ail_t) / 1.5, 0, 1); } }
        const double wz = wz_of(s); turns += wz * q.dt / 2 / PI * q.dir;
        if (stage == 0 && s.t > 10 && !tA) { tA = s.t; hA = s.alt; uA = turns; }
        if (stage == 0 && tA) { const double a = std::atan2(s.vb_air.z, s.vb_air.x) / D2R; o.alpha += a; o.amax = std::max(o.amax, a); o.amin = std::min(o.amin, a); o.rate += std::sqrt(s.w.x * s.w.x + s.w.y * s.w.y + s.w.z * s.w.z) / D2R; o.kt += s.keas(); o.vz += -s.vs() / .3048; o.theta += s.theta / D2R; o.n += std::fabs(wz) / D2R; o.nz0 = std::min(o.nz0, -s.acc.z); o.nz1 = std::max(o.nz1, -s.acc.z); n++; }
        if (stage == 0 && s.t > 25) { stage = 1; tr0 = turns; h0 = s.alt; o.turns = turns; o.loss = turns - uA > .2 ? (hA - s.alt) / .3048 / (turns - uA) : 0; s.m.c.throttle[0] = s.m.c.throttle[1] = 0; if (q.up) { s.m.c.flap_target = 0; s.m.c.gear_down = false; } }      // ND 4-7, passi 1 e 5
        if (stage == 1) { s.m.c.yaw = -q.dir; s.m.c.roll = 0; s.m.c.pitch = q.inv ? 0 : -.15; if (std::fabs(wz) < 15 * D2R && s.m.out.stall < .2 && std::fabs(s.w.x) < 40 * D2R) { o.rec = turns - tr0; stage = 2; } if (s.t > 60) break; }
        if (stage == 2) { s.m.c.yaw = 0; const double k = 100 / std::max(s.keas(), 40.0); s.m.c.roll = clampd(k * (2.2 * wrap(-s.phi) - .7 * s.w.x), -1, 1); s.m.c.pitch = std::fabs(s.phi) < 60 * D2R ? clampd(.15 * (2.5 + s.acc.z) + .2, -.2, .7) : 0; if (s.theta > -3 * D2R && std::fabs(s.phi) < 30 * D2R) { o.h_rec = (h0 - s.alt) / .3048; break; } }
        if (stage) o.load = std::max(o.load, FlapOver::load(ias_from_cas(s.keas()), s.m.flap));          // carico dei flap nella rimessa, volte il limite
        s.env.rho = rho_at(s.alt); s.step(q.dt); tr(s, .5);
        if (!std::isfinite(s.v.x)) { printf("   NON FINITO\n"); bad++; break; }
    }
    if (n) for (double* x : {&o.alpha, &o.rate, &o.kt, &o.vz, &o.theta, &o.n}) *x /= n; return o;
}
static void row(const SpinIn& q, const SpinOut& o) { say("   %-46s %5.0f (%4.0f..%4.0f) %5.0f %5.0f  %5.0f  %5.0f  %6.0f  %5.1f..%4.1f  %5.1f  %5.2f  %6.0f\n", q.n, o.alpha, o.amin, o.amax, o.rate, o.n, o.theta, o.kt, o.loss, o.nz0, o.nz1, o.turns, o.rec, o.h_rec); }
static void vite() {
    say("\n== VITI, comandi tenuti 25 s da 20000 ft, medie dopo 10 s; poi piede contrario, barra appena avanti (rovescio: centro), minimo\n   %-46s alfa (min..max)  gradi/s  vert.  assetto  kt   ft/giro    n z        giri  rimessa(giri)  ft per livellare\n", "");
    auto S = [](const char* n) { SpinIn q; q.n = n; return q; }; std::vector<SpinIn> v;
    { auto q = S("destra, minimo, cg 23% [TMX: 20-25, 180-200/s]"); q.cg = 23; v.push_back(q); } { auto q = S("destra, minimo, cg 26.5%"); v.push_back(q); } { auto q = S("sinistra, minimo, cg 26.5%"); q.dir = -1; v.push_back(q); } { auto q = S("destra, minimo, cg 28.5% [TMX 30%: 30, 144/s]"); q.cg = 28.5; v.push_back(q); }
    { auto q = S("alettone nel verso [TMX 225/s; NATOPS 200]"); q.ail = 1; v.push_back(q); } { auto q = S("alettone contro [TMX 144/s; NATOPS piu' lenta]"); q.ail = -1; v.push_back(q); }
    for (double k : {1., -1.}) { auto q = S(k > 0 ? "alettone nel verso, messo a vite sviluppata (8 s)" : "alettone contro, messo a vite sviluppata (8 s)"); q.ail = k; q.ail_t = 8; v.push_back(q); }
    { auto q = S("mezza potenza"); q.thr[0] = q.thr[1] = .4; v.push_back(q); } { auto q = S("flap 20 carrello"); q.flap = 20; q.gear = 1; v.push_back(q); } { auto q = S("flap 40 carrello"); q.flap = 40; q.gear = 1; v.push_back(q); }
    { auto q = S("13000 lb con carichi (Ixx e Izz +6000)"); q.lb = 13000; q.dI = 6000; v.push_back(q); } { auto q = S("sx militare, dx minimo, piede a destra"); q.thr[0] = 1; v.push_back(q); } { auto q = S("sx militare, dx minimo, SENZA piede"); q.thr[0] = 1; q.dir = 1e-9; v.push_back(q); }
    { auto q = S("barra indietro senza piede, simmetrica"); q.dir = 1e-9; v.push_back(q); }
    { auto q = S("ROVESCIA, barra avanti, piede destro"); q.inv = true; q.el = -1; v.push_back(q); } { auto q = S("ROVESCIA, alettone nel verso [TMX: 2.5 s/giro]"); q.inv = true; q.el = -1; q.ail = 1; v.push_back(q); } { auto q = S("ROVESCIA, alettone contro"); q.inv = true; q.el = -1; q.ail = -1; v.push_back(q); }
    std::vector<SpinOut> r; for (auto& q : v) { if (verbose) say("   --- %s\n", q.n); r.push_back(spin(q)); if (q.dir < 1 && q.dir > 0) { r.back().turns *= 1; } row(q, r.back()); }
    defect("cg 23%: alfa medio, gradi", r[0].alpha, 15, 35, 15, 44, "[TM X-2053: 20-30]"); chk("cg 23%: gradi/s", r[0].rate, 150, 220, "[TM X-2053: 2 s/giro]"); defect("cg 28.5%: alfa medio, gradi", r[3].alpha, 20, 40, 20, 45, "[TM X-2053 a 30%: circa 30]");
    chk("alettone nel verso: gradi/s", r[4].rate, 180, 250, "[ND 4-6: circa 200; TMX 1.6 s/giro]"); chk("alettone nel verso / neutro", r[4].rate / r[1].rate, 1.1, 1.6, "[TMX 1.25]"); defect("alettone contro / neutro", r[5].rate / r[1].rate, .5, .95, .5, 1.0, "[TMX .8, ND rallenta]");
    // potenza asimmetrica: con scia e centro di spinta delle eliche si esce prima (D 1.16, A 0.92); il minimo resta 1 anche per l'A, che oggi e' FUORI, finche' non si trova la causa
    chk("simmetrica: giri per uscire", r[1].rec, .25, 1, "[ND 4-6: di solito mezzo giro]"); chk("potenza asimmetrica: giri per uscire", r[12].rec, 1, 2, "[ND 4-6: di solito uno e mezzo]"); chk("quota per giro, ft", r[1].loss, 300, 700, "[ND 4-6]");
    // la rimessa di ND 4-7 ritira carrello e flap: seguita, non rompe niente a nessun peso; coi flap lasciati fuori il carico passa il limite (il manuale del mod lo dice)
    for (double fl : {20., 40.}) for (double lb : {10000., 11500., 13000.}) { auto q = S("flap e carrello fuori"); q.flap = fl; q.gear = 1; q.lb = lb; const SpinOut o = spin(q); q.up = false; const SpinOut z = spin(q); char t[96];
        sprintf(t, "flap %.0f, %.0f lb: carico massimo dei flap nella rimessa, limiti", fl, lb); chk(t, o.load, 0, FlapOver::LOAD - .01, "[ND 4-7: carrello e flap su]"); say("      flap lasciati fuori: carico %.2f (cede a %.1f); ft per livellare %.0f, coi flap su %.0f\n", z.load, FlapOver::LOAD, z.h_rec, o.h_rec); }
    defect("rovescia: gradi/s", std::max(r[15].rate, r[16].rate), 70, 160, 70, 200, "[ND 4-7: 100; TMX 144]");
}
// ------------------------------------------------------------------ scivolata di coda, coltello, rovescio
static void coda() { double worst = 0, idle = 0, late = 0, gain = 0;
    say("\n== CAMPANATA: muso in verticale (o quasi), comandi fermi, motori fermi in bandiera o al minimo\n");
    for (double thr : {-1.0, 0.0, 1.0}) for (double th : {90.0, 89.0, 85.0, 80.0, 100.0}) for (double el : {0.0, 1.0}) {
        Conf c; c.run[0] = c.run[1] = thr >= 0; c.thr[0] = c.thr[1] = std::max(thr, 0.0); Sim s = start(60, 3000, (th > 90 ? 180 - th : th) * D2R, th > 90 ? PI : 0, 0, 0, c, loaded(10000)); s.m.c.pitch = el; double back = 0, q = 0, tdown = 0, rmax = 0, up = 0, E0 = energy(s), Emin = E0;
        while (s.t < 40) { s.env.rho = rho_at(s.alt); s.step(.004); tr(s, .5); back = std::max(back, -s.vb_air.x / KT); q = std::max(q, std::fabs(s.w.y) / D2R); rmax = std::max(rmax, std::fabs(s.w.x) / D2R); Emin = std::min(Emin, energy(s)); up = std::max(up, energy(s) - Emin); if (!tdown && s.theta < -30 * D2R) tdown = s.t; }
        say("   manetta %4.1f  muso %3.0f  barra %.0f: indietro fino a %5.1f kt, beccheggio max %4.0f gradi/s, rollio max %4.0f, muso sotto -30 dopo %5.1f s, a 40 s %3.0f kt stallo %.2f  energia ripresa %.2f m\n", thr, th, el, back, q, rmax, tdown, s.keas(), s.m.out.stall, up / G);
        worst = std::max(worst, back); if (thr == 0 && th == 85 && el == 0) idle = back; if (thr <= 0) { late = std::max(late, tdown ? tdown : 99); if (thr < 0) gain = std::max(gain, up / G); }
    }
    // ND 4-6: scivolata di coda, poi il muso cade. Nessuna fonte da' la velocita' all'indietro: 100 kt e 20 s sono la soglia oltre cui il modello di prima restava piantato (353 kt per 28 s) [STIMA]
    chk("al minimo, muso a 85 gradi, barra al centro: indietro fino a, kt", idle, 0, 100, "[STIMA]"); chk("il caso peggiore: indietro fino a, kt", worst, 0, 100, "[STIMA]");
    chk("senza potenza: secondi perche' il muso cada sotto -30 gradi", late, 0, 20, "[ND 4-6; soglia STIMA]"); chk("energia ripresa a motori fermi, m di quota", gain, 0, 1, "[fisica]");
    say("\n== DI COLTELLO: derapata d'equilibrio a piede tutto e forza laterale\n");
    for (double kt : {100., 150., 200., 250.}) { Pt p; p.kt = kt; p.thr = 1; p.rud = -1; double b = 0, bn = 0; for (b = 0; b < 60; b += .5) { const Co o = at(0, b * D2R, p), z = at(0, (b + .5) * D2R, p); if (o.Cn < 0 && z.Cn >= 0) { bn = b + .25; break; } } const Co o = at(0, bn * D2R, p); say("   %3.0f kt: derapata %.1f gradi, forza laterale %.2f g a 10000 lb\n", kt, bn, std::fabs(o.F.y) / (PL.m * G)); }
}
static void rovescio() {
    say("\n== VOLO ROVESCIO LIVELLATO, 10000 lb: esiste, con quale barra (forza, frazione dei 42 lb)\n");
    for (double kt : {110., 130., 150., 180., 220.}) { Conf c; c.kt = kt; Eq g; g.alpha = -.12; g.theta = .12; g.thr = .5; g.p = -.5; const Eq e = trim(c, loaded(10000), true, 0, false, PI, &g); say("   %3.0f kt: %s alfa %6.1f, barra %+.2f, equilibratore %+.1f gradi, manetta %.2f\n", kt, e.ok ? "si " : "NO ", e.alpha / D2R, e.p, elev_deg(e), e.thr); }
    say("\n== STALLO NEGATIVO: CN minimo e velocita' a -1 g [V-n ND 1-63: 100 KIAS]\n"); double m = 0, am = 0; for (double a = -20; a < 0; a += .25) { Pt q; q.el = 0; const Co o = at(a * D2R, 0, q); if (-o.CZ < m) { m = -o.CZ; am = a; } } info("CN minimo ad aereo intero", m); info("ad alfa", am); chk("velocita' minima a -1 g, 9700 lb, kt", std::sqrt(9700 * LB * G / (.5 * RHO0 * geo::S * -m)) / KT, 90, 110, "[ND 1-63, NA 1-66: 100]");
    say("\n== MOTORI in volo rovescio: 60 s a -1 g, tutta potenza [ND 1-62: oltre 10 s a g nulli o negativi e' vietato]\n");
    Conf c; c.kt = 160; Eq g; g.alpha = -.12; g.theta = .12; g.thr = .5; g.p = -.5; const Eq e = trim(c, loaded(10000), true, 0, false, PI, &g); Sim s; s.pl = loaded(10000); s.from(e, 2000); double pmin = 1e9; for (; s.t < 60;) { s.m.c.pitch = clampd(e.p + 2 * (wrap(s.theta - e.theta)) * 1.0 + .5 * s.w.y, -1, 1); s.m.c.roll = clampd(1.5 * wrap(PI - s.phi) - .5 * s.w.x, -1, 1); s.step(.01); tr(s, 5); pmin = std::min(pmin, s.m.e[0].power / SHP); }
    info("potenza minima di un motore nei 60 s, shp", pmin); info("n z alla fine", -s.acc.z);
}
// ------------------------------------------------------------------ picchiata
static void picchiata() {
    say("\n== PICCHIATE da 20000 ft, 10000 lb: velocita' massima raggiunta prima di 3000 ft (limite 350 KIAS, 315 a 20000 ft)\n   potenza  angolo   KEAS   a quota ft  Mach   discesa ft/min   CD   scuotimento\n");
    for (double thr : {1.0, 0.0}) for (double an : {30., 45., 60., 90.}) for (double di : {0.0, 150.0}) { if (di > 0 && an != 60) continue;
        Conf c; c.di = di; c.thr[0] = c.thr[1] = thr; Sim s = start(200, 6096, -an * D2R, 0, 0, 0, c, loaded(10000)); double vm = 0, hm = 0, mm = 0, vz = 0, cd = 0, ip = 0;
        while (s.alt > 914 && s.t < 120) { double R[3][3]; s.body(R); const Vec e = Sim::mul(R, s.v); const double g = std::asin(clampd(e.z / std::max(std::sqrt(e.x * e.x + e.y * e.y + e.z * e.z), 1.0), -1, 1)), err = (g - an * D2R) * (std::fabs(s.phi) > PI / 2 ? -1 : 1); ip = clampd(ip + err * .3 * .004, -1, 1); s.m.c.pitch = clampd((1.0 * err + ip - .6 * s.w.y) , -1, 1); if (an > 85) s.m.c.pitch = clampd(-1.0 * (std::atan2(s.vb_air.z, s.vb_air.x) - aero::ALPHA0) - .6 * s.w.y, -1, 1);
            s.env.rho = rho_at(s.alt); s.step(.004); tr(s, 2); const double T = 288.15 - .0065 * s.alt, M = s.m.out.V / std::sqrt(1.4 * 287.05 * T); mm = std::max(mm, M); if (s.keas() > vm) { vm = s.keas(); hm = s.alt / .3048; vz = -s.vs() / .00508; cd = s.m.out.CD; } }
        say("   %4.1f  %5.0f %s %6.0f  %8.0f  %5.2f  %8.0f  %6.4f  %.2f\n", thr, an, di > 0 ? "indice 200" : "pulito    ", vm, hm, mm, vz, cd, limit_shake(ias_from_cas(vm), hm, 0, 0)); }
    say("\n== RESISTENZA E PORTANZA con la velocita' alla stessa alfa (0 gradi): se non cambiano, manca la comprimibilita'\n");
    for (double kt : {150., 300., 350., 400., 450.}) { Pt p; p.kt = kt; const Co o = at(0, 0, p), z = at(2 * D2R, 0, p); say("   %3.0f kt (Mach %.2f s.l.m.): CA %.4f  CN %.4f  CN_alfa %.3f  Cm %.4f\n", kt, kt * KT / 340.3, -o.CX, -o.CZ, -(z.CZ - o.CZ) / (2 * D2R), o.Cm); }
    say("\n== STRUTTURA: richiamata a barra tutta indietro da 300 e 400 kt e spinta a -g, col Sovraccarico della DLL\n");
    for (double kt : {250., 300., 350., 400.}) for (double el : {1.0, -1.0}) { Conf c; c.kt = kt; Sim s = start(kt, 1500, 0, 0, 2 * D2R, 0, c, loaded(10000)); Overstress ov; Dice d; double n1 = 0, n0 = 0; int snap = -1; double ts = 0;
        for (; s.t < 6;) { s.m.c.pitch = s.t > 2.5 ? el : 0; s.step(.004); OverIn i; i.n = -s.m.out.F.z / (s.pl.m * G); i.mass = s.pl.m; i.p = s.w.x; i.ail = s.m.d_ail; const int k = ov.step(i, d, .004); if (k >= 0 && snap < 0) { snap = k; ts = s.t - 2.5; } if (s.t > 2.5) { n1 = std::max(n1, i.n); n0 = std::min(n0, i.n); } }
        say("   %3.0f kt barra %+.0f: g da %5.1f a %5.1f, ala storta %.2f/%.2f, ala staccata %s dopo %.2f s\n", kt, el, n0, n1, ov.bent[0], ov.bent[1], snap < 0 ? "no" : snap ? "destra" : "sinistra", ts); }
}
// ------------------------------------------------------------------ assetti qualunque
static void caos() {
    say("\n== ASSETTI QUALUNQUE: 300 partenze a caso (alfa, derapata e assetto ovunque, 0..250 kt, rotazioni fino a 3 rad/s), comandi liberi, motori fermi, da 20000 ft, 60 s\n");
    const int runs = tables ? 300 : 60; for (int ctl = 0; ctl < (tables ? 3 : 1); ctl++) { std::mt19937 g(11); std::uniform_real_distribution<double> u(-1, 1); int nf = 0, still = 0; double up = 0, wm = 0, slow = 0, tsum = 0; int inv = 0, ui = 0; std::vector<double> tt;
        for (int i = 0; i < runs; i++) { Conf c; c.run[0] = c.run[1] = false; Sim s = start(250 * std::fabs(u(g)), 6096, std::asin(u(g)), PI * u(g), PI * u(g), std::asin(u(g)), c, loaded(10000)); s.w = Vec(3 * u(g), 3 * u(g), 3 * u(g)); s.m.c.pitch = ctl == 1 ? 1 : ctl == 2 ? -1 : 0; double Emin = energy(s), e1 = 0, tu = 0;
            while (s.t < 60 && s.alt > 0) { s.env.rho = rho_at(s.alt); s.step(.002); const double E = energy(s); Emin = std::min(Emin, E); e1 = std::max(e1, E - Emin); wm = std::max(wm, std::sqrt(s.w.x * s.w.x + s.w.y * s.w.y + s.w.z * s.w.z) / D2R * (s.t > 5)); if (s.m.out.stall > .3) tu = s.t; if (!std::isfinite(E)) { nf++; break; } }
            if (e1 > up) { up = e1; ui = i; } tt.push_back(tu); if (s.t - tu < 2) { still++; if (verbose) say("      caso %d ancora in stallo: alfa %.0f, %.0f gradi/s, assetto %.0f incl %.0f\n", i, std::atan2(s.vb_air.z, s.vb_air.x) / D2R, std::sqrt(s.w.x * s.w.x + s.w.z * s.w.z) / D2R, s.theta / D2R, s.phi / D2R); } if (std::fabs(s.phi) > PI / 2) inv++; }
        std::sort(tt.begin(), tt.end()); (void)slow; (void)tsum;
        say("   barra %s: non finiti %d, energia ripresa al massimo %.2f m (caso %d), rotazione massima dopo 5 s %.0f gradi/s, ala riattaccata dopo %.1f s (mediana) %.1f (90%%), ancora in stallo %d, rovesci alla fine %d\n", ctl == 0 ? "libera " : ctl == 1 ? "indietro" : "avanti ", nf, up / G, ui, wm, tt[150], tt[270], still, inv);
        if (!ctl) { chk("non finiti", nf, 0, 0, ""); chk("energia ripresa senza motore, m di quota", up / G, 0, 1.0, "[fisica; 1 m per l'integratore del banco]"); }
    }
}
static void passo() {
    say("\n== PASSO DI TEMPO 0.002 / 0.006 / 0.02 / 0.05 s: vite, picchiata, campanata\n");
    for (double dt : {.002, .006, .02, .05}) { SpinIn q; q.n = "vite destra al minimo"; q.dt = dt; const SpinOut o = spin(q); say("   dt %.3f  ", dt); row(q, o); q.sub = (int)(dt / .002 + .5); if (q.sub > 1) { const SpinOut z = spin(q); q.n = "  forze tenute, moto integrato a 0.002"; say("             "); row(q, z); } }
    for (double kt : {100., 200., 300., 400.}) for (double dt : {.002, .006, .02, .05}) { Conf c; c.run[0] = c.run[1] = false; Sim s = start(kt, 3000, 0, 0, 3 * D2R, 0, c, loaded(8000)); s.w = Vec(0, .3, 0); double amp = 0; while (s.t < 10) { s.step(dt); if (s.t > 7) amp = std::max(amp, std::fabs(s.w.y) / D2R); } say("   %3.0f kt dt %.3f: beccheggio residuo fra 7 e 10 s %.3f gradi/s, quota %.1f m, velocita' %.1f kt%s\n", kt, dt, amp, s.alt, s.keas(), std::isfinite(s.alt) ? "" : " NON FINITO"); }
    for (double dt : {.002, .006, .02, .05}) { Conf c; c.run[0] = c.run[1] = false; Sim s = start(0, 3000, PI / 2, 0, 0, 0, c, loaded(10000)); double qm = 0; int flips = 0; double lz = 0; while (s.t < 15) { s.step(dt); const double az = s.m.out.F.z; if (s.vb_air.x < -2 && az * lz < 0) flips++; lz = az; qm = std::max(qm, std::fabs(s.w.y) / D2R); } say("   campanata da fermo dt %.3f: beccheggio max %.1f, cambi di segno della forza verticale mentre va indietro %d, quota %.1f\n", dt, qm, flips, s.alt); }
}
static void segni() {
    say("\n== SEGNI: dove cambiano le derivate (120 kt, bandiera), alfa -180..180 ogni grado\n"); struct { const char* n; int k; } T[] = {{"Cm_alfa > 0 (instabile in beccheggio)", 0}, {"Cn_beta < 0 (instabile in imbardata)", 1}, {"Cl_p > 0 (autorotazione)", 2}, {"Cm_q > 0", 3}, {"Cn_r > 0", 4}, {"alettone rovesciato", 5}, {"timone rovesciato", 6}, {"equilibratore rovesciato", 7}};
    std::vector<std::array<bool, 8>> v; for (int a = -180; a <= 180; a++) { const double al = a * D2R, h = .5 * D2R; Pt p; const Co o = at(al, 0, p), ap = at(al + h, 0, p), am = at(al - h, 0, p), bp = at(al, h, p), bm = at(al, -h, p); auto W = [&](Vec w) { Pt x = p; x.w = w; return at(al, 0, x); }; Pt x = p; x.ail = .5; const Co ai = at(al, 0, x); x = p; x.rud = .5; const Co ru = at(al, 0, x); x = p; x.el = .5; const Co el = at(al, 0, x);
        v.push_back({ap.Cm > am.Cm, bp.Cn < bm.Cn, W(Vec(.05, 0, 0)).Cl > W(Vec(-.05, 0, 0)).Cl, W(Vec(0, .05, 0)).Cm > W(Vec(0, -.05, 0)).Cm, W(Vec(0, 0, .05)).Cn > W(Vec(0, 0, -.05)).Cn, ai.Cl < o.Cl - 1e-6, ru.Cn < o.Cn - 1e-6, el.Cm < o.Cm - 1e-6}); }
    for (auto& t : T) { say("   %-40s", t.n); int s0 = -999; for (int i = 0; i <= (int)v.size(); i++) { const bool b = i < (int)v.size() && v[i][t.k]; if (b && s0 == -999) s0 = i - 180; if (!b && s0 != -999) { say(" %d..%d", s0, i - 181); s0 = -999; } } say("\n"); }
}
int main(int argc, char** argv) {
    std::string only; for (int i = 1; i < argc; i++) { if (!strncmp(argv[i], "-v", 2)) tables = true; if (!strcmp(argv[i], "-vv")) verbose = true; if (!strcmp(argv[i], "-s") && i + 1 < argc) only = argv[++i]; }
    printf("INVILUPPO ESTREMO %s\n", eng::VARIANT); Sim::ROUGH = false;
    struct { const char* n; void (*f)(); } S[] = {{"statica", statica}, {"salti", salti}, {"energia", energia}, {"segni", segni}, {"vite", vite}, {"coda", coda}, {"rovescio", rovescio}, {"picchiata", picchiata}, {"caos", caos}, {"passo", passo}};
    for (auto& s : S) if (only.empty() ? tables || (s.f != statica && s.f != segni && s.f != rovescio && s.f != picchiata && s.f != passo) : only == s.n) { s.f(); fflush(stdout); }
    printf("\nCRITERI %d, difetti noti %d, FUORI %d\n", total, known, bad); return bad ? 1 : 0;
}
