// Banco del carrello: simula beccheggio e quota dell'aereo sulle tre gambe con la legge della molla di DCS, senza DCS.
// Legge DEDOTTA (reference/dcs/02, par. 2.5): x = basic_length - lunghezza; F = (static_force + spring * x^rate) * min(x / reduce_length, 1);
// smorzatore: direct * v in compressione, back * v in estensione. A riposo il registro di DCS del 15/12 la conferma (primo controllo).
// NON documentati, quindi STIMATI qui: comportamento oltre fine corsa (5e6 N/m), portanza al contatto (peso, svanisce in 2 s).
// I valori sono LETTI da Suspension.lua, OV-10D.lua ed entry.lua: si prova quello che DCS carica davvero.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <string>

static int bad = 0;
static void chk(bool ok, const char* what) { printf("   %-78s %s\n", what, ok ? "ok" : "*** FUORI ***"); if (!ok) bad++; }

static std::string slurp(const std::string& p) {
    std::ifstream f(p, std::ios::binary); std::stringstream s; s << f.rdbuf(); std::string t = s.str(), o;
    if (t.empty()) { printf("manca %s\n", p.c_str()); exit(2); }
    for (size_t i = 0; i < t.size(); i++) {                                 // via i commenti
        if (t[i] == '-' && i + 1 < t.size() && t[i + 1] == '-') while (i < t.size() && t[i] != '\n') i++;
        if (i < t.size()) o += t[i];
    }
    return o;
}
// n-esimo numero dopo "nome =" a partire da pos (parola intera); def se il nome manca
static double num(const std::string& t, const std::string& name, size_t from, size_t to, double def, int n = 0) {
    for (size_t p = from; (p = t.find(name, p)) != std::string::npos && p < to; p += name.size()) {
        if (p && (isalnum((unsigned char)t[p - 1]) || t[p - 1] == '_')) continue;
        size_t q = p + name.size();
        while (q < t.size() && isspace((unsigned char)t[q])) q++;
        if (t[q] != '=') continue;
        q++;
        for (int k = 0;; k++) {
            while (q < t.size() && !isdigit((unsigned char)t[q]) && t[q] != '-' && t[q] != '.') q++;
            char* e; const double v = strtod(t.c_str() + q, &e);
            if (k == n) return v;
            q = e - t.c_str();
        }
    }
    if (std::isnan(def)) { printf("manca %s\n", name.c_str()); exit(2); }
    return def;
}

struct Leg { double x, y, stroke, k, rate, pre, red, cd, cb; };            // x, y del punto di contatto a gamba estesa, assi DCS
static double spring(const Leg& l, double x) { return x <= 0 ? 0 : (l.pre + l.k * pow(x, l.rate)) * std::min(x / l.red, 1.0); }

struct Aircraft {
    Leg leg[3]; double m, cgx, cgy, iyy;                                   // baricentro in assi del modello
    double h = 0, vh = 0, th = 0, q = 0, t = 0;                            // quota del baricentro, beccheggio
    double x[3] = {}, v[3] = {}, F[3] = {}, xmax[3] = {}, Fmax[3] = {}; bool on[3] = {};
    void step(double dt, double lift, double mom, double (*ground)(double, double) = nullptr, double u = 0) {
        const double s = sin(th), c = cos(th);
        double fz = lift - m * 9.80665, my = mom;                          // my positivo a cabrare
        for (int i = 0; i < 3; i++) {
            const Leg& l = leg[i];
            const double rx = l.x - cgx, ry = l.y - cgy;
            const double g = ground ? ground(t, rx) : 0, g1 = ground ? ground(t + 1e-4, rx) : 0;
            const double gap = h + rx * s + ry * c - g;
            x[i] = std::max(0.0, -gap / c);
            v[i] = -(vh + q * (rx * c - ry * s)) + (g1 - g) / 1e-4;
            F[i] = 0; on[i] = x[i] > 0;
            if (on[i]) {
                F[i] = spring(l, std::min(x[i], l.stroke)) + (v[i] > 0 ? l.cd : l.cb) * v[i];
                if (x[i] > l.stroke) F[i] += 5e6 * (x[i] - l.stroke);
                F[i] = std::max(F[i], 0.0);
            }
            xmax[i] = std::max(xmax[i], x[i]); Fmax[i] = std::max(Fmax[i], F[i]);
            fz += F[i]; my += F[i] * (rx * c - ry * s);
        }
        (void)u;
        vh += fz / m * dt; q += my / iyy * dt; h += vh * dt; th += q * dt; t += dt;
    }
    void settle(double mom = 0) { h = -(leg[1].y - cgy) - leg[1].stroke * .5; for (int i = 0; i < 60000; i++) step(1e-3, 0, mom); reset_peaks(); }
    void reset_peaks() { for (int i = 0; i < 3; i++) xmax[i] = Fmax[i] = 0; }
};

static double bump(double t, double rx) { const double s = 10 * t + rx; return .03 * .5 * (1 - cos(2 * 3.14159265 * s / 6.0)) * std::min(1.0, t); }   // onda di 3 cm, 6 m, a 10 m/s

int main(int argc, char** argv) {
    const std::string mod = argc > 1 ? argv[1] : "mod/OV-10D";
    const std::string S = slurp(mod + "/Suspension.lua"), O = slurp(mod + "/OV-10D.lua"), E = slurp(mod + "/entry.lua");
    const double N = std::nan("");

    printf("CARRELLO\n1. Legge della molla contro il registro di DCS del 15/12 (fermo a t = 30 s, parametri di allora)\n");
    const Leg on{0, 0, .179, 2.5e6, 2, 15000, .16, 1.2e4, .72e4}, om{0, 0, .230, 2.0e6, 3, 30000, .20, 2.5e4, 1.5e4};
    const double fn = spring(on, .388 * .179), fm = spring(om, .434 * .230);
    printf("   naso %.0f N (DCS 11723), principale %.0f N (DCS 15980)\n", fn, fm);
    chk(fabs(fn / 11723 - 1) < .01 && fabs(fm / 15980 - 1) < .01, "forze a riposo entro 1%");

    Aircraft a{};
    size_t p = S.find("OV10D_suspension"), e[4]; e[0] = S.find("wheel{", p);
    for (int i = 1; i < 4; i++) { e[i] = S.find("wheel{", e[i - 1] + 5); if (e[i] == std::string::npos) e[i] = S.size(); }
    const char* pre[2] = {"nose_gear", "main_gear"};
    double nws[2];
    for (int i = 0; i < 3; i++) {
        Leg& l = a.leg[i]; auto g = [&](const char* n, double d) { return num(S, n, e[i], e[i + 1], d); };
        const std::string q = pre[i > 0];
        l.stroke = g("stroke", N); l.k = g("spring", N); l.rate = g("rate", N); l.pre = g("preload", N); l.red = g("reduce", N);
        l.cd = g("damper", N); l.cb = g("back", l.cd * .6);
        l.x = num(O, q + "_pos", 0, O.size(), N, 0); l.y = num(O, q + "_pos", 0, O.size(), N, 1);
        nws[i > 0] = -num(O, q + "_amortizer_normal_weight_stroke", 0, O.size(), N);
        if (i < 2) chk(fabs(l.stroke + num(O, q + "_amortizer_reversal_stroke", 0, O.size(), N)) < 1e-6, "corsa uguale in Suspension.lua e OV-10D.lua");
    }
    a.cgx = num(E, "center_of_mass", 0, E.size(), N, 0); a.cgy = num(E, "center_of_mass", 0, E.size(), N, 1);
    a.iyy = num(E, "moment_of_inertia", 0, E.size(), N, 2);
    const double empty = num(O, "M_empty", 0, O.size(), N), fuel = num(O, "M_fuel_max", 0, O.size(), N);
    const double ramp = empty + 19 + fuel;                                 // 19 colpi di massa: contratto 6.12
    auto cg = [&](double m) { return m > empty ? (a.cgx * empty - .23 * std::min(m - empty, fuel) + -.05 * std::max(m - empty - fuel, 0.0)) / m : a.cgx; };

    printf("2. Assetto da fermo\n   massa   baricentro x |  naso: schiacc.  forza |  principale: schiacc.  forza | quota origine  beccheggio | quota carico sul naso\n");
    const Aircraft base = a; Aircraft st{};
    for (double m : {4471.0, empty, ramp, 6552.0}) {
        a = base; a.cgx = cg(m); a.m = m; a.settle();
        const double h0 = a.h - (a.cgx * sin(a.th) + a.cgy * cos(a.th));
        printf("   %5.0f   %+.3f        |  %.3f m  %6.0f N    |  %.3f m  %6.0f N        | %.3f m   %+.2f gradi     | %.1f%%\n", m, a.cgx, a.x[0], a.F[0], a.x[1], a.F[1], h0, a.th * 57.2958, 100 * a.F[0] / (m * 9.80665));
        chk(fabs(a.vh) < 1e-5 && fabs(a.q) < 1e-5, "si ferma");
        if (m == ramp) {
            st = a;
            chk(fabs(a.x[0] - nws[0]) < .006 && fabs(a.x[1] - nws[1]) < .006, "normal_weight_stroke = schiacciamento d'equilibrio entro 6 mm");
            chk(fabs(h0 - 1.90) < .006 && fabs(a.th) < .003, "origine a 1.900 m dal suolo e aereo in piano (ruote del modello 3D)");
        }
        if (m > 6500) chk(a.x[0] < .95 * a.leg[0].stroke && a.x[1] < .95 * a.leg[1].stroke, "a 14444 lb resta corsa");
    }

    printf("3. Caduta di una gamba principale, 1770 kg [prova di volo NR70H-570: volo 221 a 5.09 m/s, ammortizzatore 8.85 in su 9.06;\n   volo 217 a 3.60 m/s, 60 e 44 kN]\n");
    auto drop = [&](const Leg& l, double m, double v0, double dt, double& pk, double& xm, double& xmin, double& xe) {
        double x = 0, v = v0, W = m * 9.80665; pk = xm = 0; xmin = 9;
        for (double t = 0; t < 4; t += dt) {
            double F = 0;
            if (x > 0) { F = std::max(0.0, spring(l, std::min(x, l.stroke)) + (v > 0 ? l.cd : l.cb) * v + 5e6 * std::max(0.0, x - l.stroke)); }
            v += (W - W * std::max(0.0, 1 - t / 2) - F) / m * dt; x += v * dt;
            pk = std::max(pk, F); xm = std::max(xm, x); if (t > .4) xmin = std::min(xmin, x);
        }
        xe = x;
    };
    double pk, xm, xn, xe, opk;
    drop(om, 1770, 5.09, 1e-4, opk, xm, xn, xe); printf("   parametri di prima, 5.09 m/s: picco %.1f kN, corsa %.3f m, minimo dopo %.3f m\n", opk / 1e3, xm, xn);
    for (double v : {5.09, 3.60, 3.05, 1.0}) {
        drop(base.leg[1], 1770, v, 1e-4, pk, xm, xn, xe);
        printf("   %.2f m/s: picco %.1f kN, corsa %.3f m (%.0f%%), minimo dopo il primo colpo %.3f m, riposo %.3f m\n", v, pk / 1e3, xm, 100 * xm / base.leg[1].stroke, xn, xe);
        if (v == 5.09) chk(pk > 55e3 && pk < 85e3 && xm > .90 * base.leg[1].stroke && xm < base.leg[1].stroke, "volo 221: 55-85 kN e corsa tra 90% e 100%");
        if (v == 3.60) chk(pk > 40e3 && pk < 62e3, "volo 217: 40-62 kN");
        chk(xn > 0, "non si stacca dal suolo");
    }
    // stesso conto col passo di DCS (0.006 s) e con uno piu' grosso: la gamba non deve diventare instabile
    for (double dt : {.006, .02}) { double p2, x2, n2, e2, p1; drop(base.leg[1], 1770, 3.6, 1e-4, p1, xm, xn, xe); drop(base.leg[1], 1770, 3.6, dt, p2, x2, n2, e2); printf("   passo %.3f s: picco %.1f contro %.1f kN\n", dt, p2 / 1e3, p1 / 1e3); chk(fabs(e2 - xe) < .01 && fabs(p2 / p1 - 1) < .20, "stabile col passo largo"); }

    printf("4. Atterraggio dell'aereo intero: portanza = peso che svanisce in 2 s, 5 gradi di cabrata, prima le principali\n");
    for (double m : {ramp, 6552.0}) for (double v : {1.0, 3.05, 4.32}) {      // 600 ft/min normale, 850 ft/min STOL [NATOPS OV-10D 1-67]
        if (m > 6500 && v > 4) continue;                                      // STOL solo fino a 10000 lb
        a = base; a.cgx = cg(m); a.m = m; a.th = 5 / 57.2958; a.h = 0;
        a.h = -((a.leg[1].x - a.cgx) * sin(a.th) + (a.leg[1].y - a.cgy) * cos(a.th)); a.vh = -v;
        int lifts = 0; bool was = false; double late = 0;
        for (int i = 0; i < 80000; i++) {
            const double L = m * 9.80665 * std::max(0.0, 1 - a.t / 2);
            a.step(1e-4, L, 0);
            if (was && !a.on[1]) lifts++;
            was = a.on[1];
            if (a.t > 6) late = std::max(late, fabs(a.vh));
        }
        printf("   %5.0f kg %.2f m/s: principali %.1f kN %.3f m, naso %.1f kN %.3f m, rimbalzi %d, residuo %.4f m/s\n", m, v, a.Fmax[1] / 1e3, a.xmax[1], a.Fmax[0] / 1e3, a.xmax[0], lifts, late);
        chk(lifts == 0 && late < .01, "nessun rimbalzo e oscillazione smorzata");
        chk(a.xmax[0] < a.leg[0].stroke && a.xmax[1] < a.leg[1].stroke, "nessun fine corsa");
    }

    printf("5. Rullaggio a 10 m/s su onde di 3 cm ogni 6 m, frenata a 0.35 g, piena potenza a freni tirati\n");
    a = st; a.t = 0; double vmax = 0, qmax = 0, off = 0;
    for (int i = 0; i < 200000; i++) { a.step(1e-4, 0, 0, bump); if (a.t > 5) { vmax = std::max(vmax, fabs(a.vh)); qmax = std::max(qmax, fabs(a.q)); } if (!a.on[0] || !a.on[1]) off++; }
    printf("   velocita' verticale %.3f m/s, beccheggio %.2f gradi/s\n", vmax, qmax * 57.2958);
    chk(off == 0 && vmax < .30 && qmax < .20, "le ruote restano a terra, moto limitato");
    const double hc = 1.90 + st.cgy;                                          // braccio tra baricentro e suolo
    a = st; for (int i = 0; i < 100000; i++) a.step(1e-4, 0, -.35 * st.m * 9.80665 * hc);
    printf("   frenata: naso %.3f m (%.0f%%), beccheggio %+.2f gradi\n", a.x[0], 100 * a.x[0] / a.leg[0].stroke, a.th * 57.2958);
    chk(a.x[0] < a.leg[0].stroke && a.on[1], "il naso non arriva a fine corsa");
    // colpo di 0.3 m/s da fermo: decremento dell'oscillazione
    a = st; a.vh = -.5; double lo = 0, hi = 0; for (int i = 0; i < 60000; i++) { a.step(1e-4, 0, 0); lo = std::min(lo, a.h - st.h); hi = std::max(hi, a.h - st.h); }
    printf("   colpo di 0.5 m/s da fermo: giu' %.3f m, risale di %.3f m\n", -lo, hi);
    chk(hi < .5 * -lo, "la prima risalita e' meno di meta' della discesa");
    printf("CARRELLO: %d fuori tolleranza\n", bad);
    return bad ? 1 : 0;
}
