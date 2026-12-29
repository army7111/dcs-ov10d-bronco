// Banco YOV-10A della NASA: lo stesso nucleo con la geometria dell'aereo di prova [CR-2135 pag. 20-24, TM X-62,320 tab. I], flap 0 e cilindri fermi,
// contro le misure di volo. Fusoliera, travi, impennaggi e catene di comando sono quelli dell'OV-10: qui si pesano le costanti che i NATOPS non danno
// (deflessione di scia, equilibratore, fusoliera, elica, diedro, derive). NON e' un confronto con l'OV-10D: ala di 34 ft, motori T53, eliche di 9.42 ft.
// Compilare con la copia modificabile del nucleo (tunable.py). Argomenti: nome=valore cambia una costante. Letture dei grafici a circa +-0.5 gradi.
#define OV10_CORE_T
#define OV10_STICK_FORCE 0      // qui si confrontano gradi di equilibratore, non sforzi
#include "sim.h"
using namespace sim;

static void yov10() {
    const double rs = geo::S / 22.67, rb = rs * geo::B / 10.363;                                   // fusoliera e travi uguali, coefficienti riferiti a un'altra ala
    aero::CM_BODY *= rs; aero::CM_MUNK *= rs; aero::CY_BODY *= rs; 
    geo::S = 22.67; geo::B = 10.363; geo::AR = 4.74; geo::DY = geo::B / 12;
    geo::ST = 6.503; geo::TAIL_DX = -6.119; geo::TAIL_DZ = -1.929;
    geo::TAIL_INC = (4 - 3 - 0.8) * D2R;          // calettamento +4, ala +3; profilo 64(1)A412 rovesciato: portanza nulla a +2.9 gradi dai dati di profilo, +0.8 dagli equilibri qui sotto
    geo::SV = 3.316; geo::FIN_DX = -5.451; geo::FIN_DZ = -.959;
    geo::PROP_D = 2.87; geo::PROP_RPM = 1225; eng::P_MAX = 1100 * SHP; eng::CD0_BODY = .0127;       // muso corto, come l'OV-10A
    const double fl[6] = {0, 0, 0, 0, 0, 0}, ai[6] = {0, 0, 0, 0, .742, .262}, sp[6] = {0, 0, .147, 1, .215, 0}, bl[6] = {.07, 1, 1, 1, .23, 0};
    for (int i = 0; i < 6; i++) { geo::F_FLAP[i] = fl[i]; geo::F_AIL[i] = ai[i]; geo::F_SPL[i] = sp[i]; geo::F_BLOW[i] = bl[i]; }
    aero::A_W *= 4.17 / 4.40; aero::A_T *= 3.11 / 3.375; aero::A_V = 1.64; aero::CN_BODY = -.115 * rb;           // derive e timone del prototipo, dalle fig. 35 e 41a: NON valgono per l'OV-10 di serie
    aero::TAU_AIL *= .55 / .48; aero::TAU_RUD *= .434 / .56;                                        // alettone al 20%, timone al 30% su 72 dei 88 pollici
    aero::CLMAX = 2.25;                                                                            // stallo misurato a 82 kt, 10910 lb [fig. 23e]
}
static Plane plane(double lb, double cg_pct) {
    Plane p; p.m = lb * LB; p.cg = Vec(geo::WING_X + (25 - cg_pct) / 100 * geo::C, 0, -.045);
    p.Ixx = 16866; p.Iyy = 18629; p.Izz = 32865; p.Ixz = 2793; return p;                          // [TM X-62,320 tab. I]
}
static double se = 0; static int ne = 0;
static double cmp(double v, double ref, double tol) { se += (v - ref) * (v - ref) / (tol * tol); ne++; return v; }

int main(int argc, char** argv) {
    bool quiet = false;
    for (int i = 1; i < argc; i++) { char* e = strchr(argv[i], '='); if (!e) { quiet = true; continue; } *e = 0; Tunable* t = tunable(argv[i]); if (!t) { printf("manca %s\n", argv[i]); return 2; } t->p[0] = atof(e + 1); }
    yov10(); (void)quiet;
    printf("BANCO YOV-10A (NASA CR-2135), flap 0. Equilibratore in gradi, + = bordo d'uscita in basso\n");
    {   // fig. 23e: verso lo stallo, motori al minimo
        const double kt[] = {101, 93, 88, 84}, d[] = {-14.5, -16, -18.5, -20};
        printf(" 1. Minimo, 10910 lb, 25.4%%, modello / volo:"); const Plane p = plane(10910, 25.4); Eq g; g.ok = false;
        for (int i = 0; i < 4; i++) { Conf c; c.kt = kt[i]; c.gear = 1; g = trim(c, p, false, 0, false, 0, i && g.ok ? &g : nullptr); printf("  %3.0f kt %.1f / %.1f%s", kt[i], cmp(elev_deg(g.p), d[i], 1.5), d[i], g.ok ? "" : " (nessun equilibrio)"); }
        printf("\n");
    }
    {   // fig. 23a: potenza fissa, quella del volo livellato a 110 kt
        const double kt[] = {102, 94, 86, 80, 76, 70}, d[] = {-9.3, -9.2, -9.2, -9.8, -9.5, -10.2}; const Plane p = plane(10950, 25.4);
        Conf c; c.gear = 1; c.kt = 110; Eq g = trim(c, p, true); c.thr[0] = c.thr[1] = g.thr;
        printf(" 2. Potenza fissa del livellato a 110 kt (manetta %.2f):", g.thr);
        for (int i = 0; i < 6; i++) { c.kt = kt[i]; g = trim(c, p, false, 0, false, 0, &g); printf("  %3.0f kt %.1f / %.1f%s", kt[i], cmp(elev_deg(g.p), d[i], 1.5), d[i], g.ok ? "" : " (nessun equilibrio)"); }
        printf("\n");
    }
    {   // fig. 10a: potenza fissa del livellato a 101, 120, 134 kt; 11400 lb, 6000 ft
        const double at[] = {101, 120, 134}, kt[3][3] = {{90, 101, 109.5}, {109, 118, 130}, {118, 134, 144.5}}, d[3][3] = {{-10, -9.7, -9.2}, {-8, -8.2, -7.5}, {-8.4, -7.9, -7.4}};
        const Plane p = plane(11400, 25.4); printf(" 3. Stabilita' statica, 6000 ft, 11400 lb:");
        for (int j = 0; j < 3; j++) {
            Conf c; c.gear = 1; c.rho = 1.024; c.kt = at[j]; Eq g = trim(c, p, true); c.thr[0] = c.thr[1] = g.thr;
            for (int i = 0; i < 3; i++) { c.kt = kt[j][i]; const Eq q = trim(c, p, false, 0, false, 0, &g); printf("  %.0f kt %.1f / %.1f", kt[j][i], cmp(elev_deg(q.p), d[j][i], 1.5), d[j][i]); }
            printf(" |");
        }
        printf("\n");
    }
    {   // fig. 14a: deflessione di scia in coda. CTs = T1 / (T1 + q Sp); alfa della linea di fusoliera (ala +3)
        const double a[] = {6.2, 10.5, 14.8, 18.3, 23.7}, ct[] = {.385, .44, .515, .575, .635}, e[] = {-1.3, 1.2, 3.9, 8.3, 10.9};
        printf(" 4. Scia in coda con potenza, gradi, modello / volo:"); double lo = 0, hi = 0;
        for (int i = 0; i < 5; i++) {
            const double V = 45, q = .5 * RHO0 * V * V, T = ct[i] / (1 - ct[i]) * q * PI * geo::PROP_D * geo::PROP_D / 4; double l = 0, h = 1.5;
            Conf c; Model m; Env en; const double al = (a[i] + 3) * D2R;
            for (int k = 0; k < 30; k++) { m = make(c); const double f = .5 * (l + h); for (int j = 0; j < 3; j++) { m.e[0].frac = m.e[1].frac = f; m.step(Vec(V * cos(al), 0, V * sin(al)), Vec(), Vec(.05, 0, -.045), en, 1e-9); } if (m.e[0].thrust > T) h = f; else l = f; }
            m.eps_f = 0; for (int j = 0; j < 400; j++) { m.e[0].frac = m.e[1].frac = .5 * (l + h); m.step(Vec(V * cos(al), 0, V * sin(al)), Vec(), Vec(.05, 0, -.045), en, .02); m.c.throttle[0] = m.c.throttle[1] = (.5 * (l + h) - eng::IDLE) / (1 - eng::IDLE); }
            const double ep = m.eps_f / D2R; if (i == 0) lo = ep; hi = ep; printf("  %.1f: %.1f / %.1f", a[i], ep, e[i]);
        }
        printf("   pendenza %.2f / 0.70 (galleria senza spinta 0.68, stima del costruttore 0.42)\n", (hi - lo) / 17.5);
    }
    {   // fig. 34a, 34b e 35: derapate a prua costante
        const double r[2][3] = {{1.30, 1.75, .78}, {1.22, 1.27, 1.40}}; int i = 0;
        for (double kt : {100.0, 125.0}) {
            Conf c; c.gear = 1; c.kt = kt; const Plane p = plane(11000, 25.4); const Eq z = trim(c, p, true), g = trim(c, p, true, 0, true, 8 * D2R, &z);
            const double q[3] = {-8 / ((g.m.d_rud - z.m.d_rud) / D2R), -(g.r - z.r) * 25 / 8, (g.phi - z.phi) / D2R / 8};
            printf(" 5. Derapata di 8 gradi a %.0f kt%s: derapata/timone %.2f / %.2f  alettone/derapata %.2f / %.2f  inclinazione/derapata %.2f / %.2f\n", kt, g.ok ? "" : " (NESSUN EQUILIBRIO)",
                   cmp(std::fabs(q[0]), r[i][0], .3), r[i][0], cmp(std::fabs(q[1]), r[i][1], .5), r[i][1], cmp(std::fabs(q[2]), r[i][2], .3), r[i][2]); i++;
        }
    }
    {   // fig. 36a: rollio a 112 kt con 15.5 gradi di alettone, piedi fermi; fig. 41a: rollio olandese a 125 kt
        Conf c; c.gear = 1; c.kt = 112; const Plane p = plane(11000, 25.4); Eq g = trim(c, p, true); Sim s; s.from(g, 1500); s.pl = p; double pk = 0, b0 = 0; const double r0 = s.m.c.roll;
        for (int i = 0; i < 440; i++) { s.m.c.roll = r0 + 15.5 / 25 * std::min(s.t / .3, 1.0); s.step(.005); pk = std::max(pk, s.w.x); b0 = std::max(b0, std::asin(s.v.y / (112 * KT))); }
        printf(" 6. Rollio, 15.5 gradi di alettone, 112 kt: %.0f / 28 gradi/s\n", cmp(pk / D2R, 28, 6));
        c.kt = 125; g = trim(c, p, true); s = Sim(); s.from(g, 1500); s.pl = p; std::vector<double> pv, tv; double a = 0, b = 0;
        for (int i = 0; i < 6000; i++) { s.m.c.yaw = g.y + (s.t < .5 ? .3 : 0); s.step(.005); const double x = s.v.y; if (s.t > .8 && (b - a) * (x - b) < 0) { pv.push_back(b); tv.push_back(s.t); } a = b; b = x; }
        if (pv.size() > 3) { const double d = std::log(std::fabs((pv[1] - pv[2]) / (pv[2] - pv[3]))), z = d / std::hypot(PI, d), wn = PI / (tv[2] - tv[1]) / std::sqrt(1 - z * z);
            printf(" 7. Rollio olandese a 125 kt: %.2f / 1.42 rad/s, smorzamento %.3f / 0.10-0.14\n", cmp(wn, 1.42, .2), cmp(z, .12, .04)); }
        else printf(" 7. Rollio olandese a 125 kt: nessuna oscillazione\n");
    }
    {   // fig. 19: gradino d'equilibratore a 64 kt con flap 40/20 e cilindri: la nostra ala non li ha. Solo la coda: pressione 1.33 volte quella libera [fig. 15]
        const double V = 64 * KT, q = .5 * RHO0 * V * V * 1.33, l = -geo::TAIL_DX - .05, Md = q * geo::ST * aero::A_T * aero::TAU_ELEV * l / 18629, Mq = q * geo::ST * aero::A_T * l * l / V / 18629;
        double w = 0; for (double t = 0; t < 1; t += .001) w += (Md * std::min(t / .4, 1.0) - 1.4 * Mq * w) * .001;    // 1.4: ritardo di scia e discesa dell'ala [STIMA]
        printf(" 8. Gradino d'equilibratore a 64 kt (sola coda): %.2f / 0.82-0.95 gradi/s per grado dopo 1 s\n", cmp(w, .88, .1));
    }
    {   // fig. 10b, cilindri fermi: flap 30/15. Il confronto e' largo: flap di altra corda e fessura, fermi i cilindri. Strisce coi flap [STIMA]. Fuori dallo scarto medio
        const double was[4] = {geo::F_FLAP[0], geo::F_FLAP[1], geo::F_FLAP[2], geo::F_FLAP[3]}; geo::F_FLAP[0] = .35; geo::F_FLAP[1] = geo::F_FLAP[2] = geo::F_FLAP[3] = 1; geo::F_FLAP[4] = .2;
        Conf c; c.gear = 1; c.rho = 1.024; c.kt = 89; const Plane p = plane(11400, 25); const Eq a = trim(c, p, true); c.flap = 30; const Eq b = trim(c, p, true); const double flap = elev_deg(b.p) - elev_deg(a.p);
        printf(" 9. Flap da 0 a 30, livellato a 89 kt: equilibratore %+.1f / +7 gradi (informativo), alfa %+.1f / -8\n", flap, (b.alpha - a.alpha) / D2R); for (int i = 0; i < 4; i++) geo::F_FLAP[i] = was[i]; geo::F_FLAP[4] = 0;
    }
    {   // fig. 23e e 23f: lo stallo. Si rallenta come nel volo; al massimo dell'equilibratore parte la storia dell'equilibratore letta dal grafico
        const Plane p = plane(10910, 25.4); Conf c; c.kt = 100; c.gear = 1; c.rho = .966; const Eq g = trim(c, p, false); const double e0 = -elev_deg(g.p);
        const double tt[] = {32.5, 33.4, 33.9, 34.2, 35, 35.5, 36.5}, ee[] = {22, 19, 5.5, -1.5, 10, 12, 14}, vt[] = {0, 10, 20, 26, 30, 33, 60}, vv[] = {100, 92.5, 87, 83.8, 83, 81.5, 70};
        auto at = [](const double* x, const double* y, int n, double q) { for (int i = 1; i < n; i++) if (q < x[i]) return y[i - 1] + (y[i] - y[i - 1]) * (q - x[i - 1]) / (x[i] - x[i - 1]); return y[n - 1]; };
        Sim s; s.from(g, 2400); s.pl = p; s.env.rho = c.rho; double I = 0, te = 0, e = e0, top = 0, hi = -99, lo = 99, nz = 9, vmin = 999;
        while (s.t < 80 && (!te || s.t < te + 5)) {
            if (!te) { const double er = s.keas() - at(vt, vv, 7, s.t); I = clampd(I + .12 * er * .004, -4, 25); e = clampd(e0 + er + I - 30 * s.w.y, 0, 35); if (e >= e0 + 8 || s.t > 45) { te = s.t; top = e; } }
            else e = at(tt, ee, 7, 32.5 + s.t - te) + top - 22;
            s.m.c.pitch = e / 35; s.m.c.roll = clampd(g.r - s.phi - .5 * s.w.x, -.3, .3); s.step(.004); vmin = std::min(vmin, s.keas());
            if (te) { hi = std::max(hi, s.theta / D2R); lo = std::min(lo, s.theta / D2R); nz = std::min(nz, -s.acc.z); }
        }
        printf(" 10. Stallo al minimo, 10910 lb: %.1f / 82 kt, muso giu' di %.1f / 20 gradi, fattore di carico minimo %.2f / 0.40\n", cmp(vmin, 82, 2), cmp(hi - lo, 20, 4), cmp(nz, .4, .15));
    }
    printf("SCARTO medio quadratico, in unita' di tolleranza: %.2f su %d confronti\n", std::sqrt(se / ne), ne);
    return std::sqrt(se / ne) < 1.7 ? 0 : 1;          // oggi 1.5: gli scarti sono sotto 76 kt e al minimo
}
