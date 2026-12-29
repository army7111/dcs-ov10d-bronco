// Prova di danni, avarie, barre elettriche, luci esterne, porte, vibrazioni (non serve DCS)
#include <cstdio>
#include <functional>
#include "sim.h"                         // equilibrio completo e 6 gradi di liberta'
#include "../src/ov10_core.h"
#include "../src/ov10_cues.h"
#include "../src/ov10_compass.h"
#include "../src/ov10_damage.h"
#include "../src/ov10_crash.h"
#include "../src/ov10_electric.h"
#include "../src/ov10_exterior.h"
#include "../src/ov10_wiper.h"
#include "../src/ov10_panel.h"
#include "../src/ov10_systems.h"
#include "../src/ov10_tanks.h"
#include "../src/ov10_vibration.h"
using namespace ov10;
static int bad = 0;
static void ok(bool c, const char* t, double a = 0, double b = 0) { printf("%s  %-78s %10.2f %10.2f\n", c ? "ok  " : "ERR ", t, a, b); if (!c) bad++; }
static const Vec CG(0.03, 0, -0.05);
static bool finite(const Result& r) { for (double v : {r.F.x, r.F.y, r.F.z, r.M.x, r.M.y, r.M.z}) if (!(std::fabs(v) < 1e9)) return false; return true; }
// volo a 100 m/s stabilizzato per s secondi con i danni dati
static Result fly(const Damage& d, double pitch = 0, double roll = 0, double yaw = 0, double flap = 0, Model* keep = nullptr, double s = 15, double v = 80) {
    Model m; m.c.gear_down = false; m.gear = 0; m.c.yaw_damper = false;
    for (int k = 0; k < 2; k++) { m.c.throttle[k] = 0.8; m.set_running(k, true); }
    m.h = d.health(); m.c.pitch = pitch; m.c.roll = roll; m.c.yaw = yaw; m.c.flap_target = flap;
    Env e; for (int i = 0; i < s / 0.02; i++) m.step(Vec(v, 0, v * 0.05), Vec(), CG, e, 0.02);
    if (keep) *keep = m;
    return m.out;
}
// tempo che passa sui guasti: motori come in in, un passo di 0.02 s
static void wait(Damage& d, const DamageIn& in, double s) { for (int i = 0; i < s / .02; i++) d.step(in, .02); }
static DamageIn hot() { DamageIn i; for (int k = 0; k < 2; k++) { i.running[k] = i.lit[k] = true; i.rpm[k] = 1; i.egt[k] = 1000; } i.gear = 0; return i; }
// seme che al primo colpo da' il guasto voluto e solo quelli di cui c'e' bisogno
static Damage pick(int cell, double to, const std::function<bool(const Damage&)>& want) { for (std::uint64_t s = 1; s < 100000; s++) { Damage d; d.restart(s); d.hit(cell, to); if (want(d)) return d; } printf("ERR  nessun seme per la cella %d\n", cell); bad++; return Damage(); }
static bool mirror(const Result& a, const Result& b) {
    const double f = 1 + std::fabs(a.F.x) + std::fabs(a.F.z), m = 1 + std::fabs(a.M.x) + std::fabs(a.M.y) + std::fabs(a.M.z);
    return std::fabs(a.F.x - b.F.x) + std::fabs(a.F.y + b.F.y) + std::fabs(a.F.z - b.F.z) < 1e-7 * f && std::fabs(a.M.x + b.M.x) + std::fabs(a.M.y - b.M.y) + std::fabs(a.M.z + b.M.z) < 1e-7 * m;      // a derapata zero esatta section() sceglie il ramo negativo: 1e-9
}
// la D mostra la TIT, con la spia oltre 1125 C; la A solo lo scarico, piu' freddo: li' si guardano 100 C piu' dell'altro motore
#ifdef OV10_VARIANT_A
const bool HAS_TIT = false;
#else
const bool HAS_TIT = true;
#endif
static void damage_tests() {
    const Damage none; const Result r0 = fly(none);
    // --- celle
    { Damage d; d.hit(C_WING_L, 0); ok(d.torn(0) && d.cell[C_AIL_L] + d.cell[C_FLAP_L] + d.cell[C_FLAP_L_OUT] == 0 && !d.torn(1), "ala interna a 0: cadono esterna, alettone e i due flap"); Damage o; o.hit(C_WOUT_R, 0); ok(o.cell[C_AIL_R] + o.cell[C_FLAP_R_OUT] == 0 && o.cell[C_WING_R] == 1 && o.cell[C_FLAP_R] == 1, "ala esterna a 0: alettone e flap esterno, l'interna resta");
      Damage f; f.hit(C_FIN_L, 0); f.hit(C_TAIL, 0); ok(f.cell[C_RUD_L] + f.cell[C_ELEV] == 0 && f.cell[C_RUD_R] == 1, "deriva e piano di coda: con loro timone ed equilibratore"); }
    { const int L[] = {C_SPON_L, C_ENG_L, C_WOUT_L, C_AIL_L, C_FLAP_L_OUT, C_WING_L, C_FLAP_L, C_FIN_L, C_RUD_L, C_BOOM_L, C_WHEEL_L}; bool sym = true;
      for (int c : L) for (double x : {.6, 0.0}) { Damage a, b; a.dice.s = b.dice.s = 9; a.hit(c, x); b.hit(c + 1, x); a.step(hot(), .02); b.step(hot(), .02);
          const bool one = mirror(fly(a, .2, .5, .3, 20), fly(b, .2, -.5, -.3, 20)); if (!one) printf("     non simmetriche: celle %d e %d a %.1f\n", c, c + 1, x); sym = sym && one; }
      ok(sym, "sinistra e destra: forze e momenti speculari per 11 coppie di celle"); }
    { bool up = true; for (const Rough& g : ROUGH) { Damage h, z; h.cell[g.cell] = .5; z.cell[g.cell] = 0; Result a = fly(h), b = fly(z); if (g.cell == C_ENG_L || g.cell == C_ENG_R) continue; const double y = b.M.z * (g.where - 1);
          up = up && a.CD > r0.CD && std::fabs((b.CD - r0.CD) - 2 * (a.CD - r0.CD)) < 1e-6 && (g.where == 1 ? std::fabs(b.M.z) < 1e-2 : y > 100); }
      ok(up, "muso, cabina, fusoliera, sponsoni, travi: resistenza in proporzione, imbardata dal lato giusto"); }
    { double L[5], D[5], R[5]; int n = 0; for (double x : {1., .75, .5, .25, .01}) { Damage d; d.cell[C_WOUT_L] = x; const Result r = fly(d); L[n] = r.CL; D[n] = r.CD; R[n++] = -r.M.x; } bool m = true; for (int i = 1; i < 5; i++) m = m && L[i] < L[i - 1] && D[i] > D[i - 1] && R[i] > R[i - 1];
      ok(m, "ala esterna bucata: meno portanza, piu' resistenza, rollio che cresce, N*m a 0.01", R[4]); Damage t; t.cell[C_WOUT_L] = 0; const Result r = fly(t); ok(-r.M.x > 1.5 * R[4] && r.CD < D[4], "staccata: rollio maggiore ma via la resistenza degli squarci", -r.M.x); }
    { Damage a, b; a.hurt[K_ACAB_L] = 1; b.cell[C_AIL_L] = 0; const double all = fly(none, 0, 1).M.x, x = fly(a, 0, 1).M.x, y = fly(b, 0, 1).M.x; ok(std::fabs(x - y) < 1e-6 && x < all && std::fabs(fly(a, 0, -1).M.x) < .6 * all, "cavo dell'alettone sinistro: fermo quello e i suoi diruttori", x / all, -fly(a, 0, -1).M.x / all); }
    { Damage a; a.hurt[K_TCAB_L] = 1; ok(fly(a, 1, 0, 1).M.y == fly(none, 1, 0, 1).M.y, "una via dei comandi di coda tagliata: tutto come prima"); a.hurt[K_TCAB_R] = 1; ok(fly(a, 1, 0, 1).M.y == fly(a).M.y && fly(a, 1, 0, 1).M.z == fly(a).M.z && fly(a).M.y == r0.M.y, "tagliate tutte e due: barra e pedali non comandano la coda"); }
    { Damage p; p.hit(C_CREW_1, .5); Model m, n; fly(p, 1, 0, 0, 0, &m); fly(none, 1, 0, 0, 0, &n); ok(std::fabs(m.d_elev / n.d_elev - (1 - .5 * Damage::WEAK)) < 1e-9 && p.wound(0) == .5 && p.wound(1) == 0, "pilota ferito: meno forza sui comandi", m.d_elev / n.d_elev); p.hit(C_CREW_1, 0); fly(p, 1, 1, 1, 0, &m); ok(m.d_elev == 0 && m.d_ail == 0 && m.d_rud == 0, "pilota morto: comandi abbandonati"); }
    // --- volo senza un'ala esterna
    { using namespace sim; double lo[2] = {0, 0}, hands[2] = {0, 0}; bool same = true;
      for (int k = 0; k < 2; k++) { Damage d; d.cell[C_WOUT_L + k] = d.cell[C_AIL_L + k] = d.cell[C_FLAP_L_OUT + k] = 0; Conf c; c.h = d.health(); Plane pl; pl.m = 4480; pl.cg.y = (k ? -1 : 1) * 120 * 4.33 / 4480;
        for (int kt = 250; kt >= 90; kt -= 5) { c.kt = kt; const Eq t = trim(c, pl, true, 0, true, 0); if (t.ok) hands[k] = kt; bool any = t.ok; for (double b : {.1, .2}) any = any || trim(c, pl, true, 0, true, k ? b : -b).ok; if (!any && kt < 230) break; if (any) lo[k] = kt; }
        // pilota simulato a 200 kt con 3 gradi di scivolata, che scaricano gli alettoni: dritto 30 s, poi 20 gradi d'inclinazione in piu' da una parte e dall'altra
        c.kt = 200; const double sl = k ? .05 : -.05; const Eq t = trim(c, pl, true, 0, true, sl); Sim s; s.pl = pl; s.from(t, 1500); double off = 0, worst = 0, back = 0, vlo = 999, sum = 0, psi[4] = {0, 0, 0, 0};
        for (int i = 0; i < 90 / .01; i++) { const double T = i * .01, want = T < 30 ? t.phi : T < 55 ? t.phi - 20 * D2R : T < 85 ? t.phi + 20 * D2R : t.phi; sum = clampd(sum + (want - s.phi) * .01, -1, 1);
            s.m.c.roll = clampd(t.r + 1.2 * (want - s.phi) - .8 * s.w.x + .3 * sum, -1, 1); s.m.c.pitch = clampd(t.p + 1.5 * (t.theta - s.theta) - .8 * s.w.y - .01 * s.vs() + (1 / std::cos(s.phi) - 1) * .3, -1, 1); s.m.c.yaw = clampd(t.y - .5 * (s.w.z - G * std::tan(s.phi) / 103 * std::cos(s.phi) * (want != t.phi)) + 1.5 * (std::asin(s.vb_air.y / 103) - sl), -1, 1);
            for (double& h : s.m.c.throttle) h = clampd(t.thr + .03 * (200 - s.keas()) + (want != t.phi ? .05 : 0), 0, 1); s.step(.01);
            for (int j = 0; j < 4; j++) if (i == (j < 2 ? 4500 : 7000) + 500 * (j & 1)) psi[j] = s.psi;
            if (T > 20 && T < 30) off = std::max(off, std::fabs(s.phi - t.phi)); if (T > 45 && T < 55) worst = std::max(worst, std::fabs(s.phi - t.phi + 20 * D2R)); if (T > 75 && T < 85) back = std::max(back, std::fabs(s.phi - t.phi - 20 * D2R)); vlo = std::min(vlo, s.keas()); }
        const double tl = std::remainder(psi[1] - psi[0], 2 * PI) / D2R / 5, tr = std::remainder(psi[3] - psi[2], 2 * PI) / D2R / 5;
        printf("     virata %.1f e %.1f gradi/s; equilibrio %d: barra %.2f pedale %.2f inclinazione %.1f manetta %.2f; scarti %.1f %.1f %.1f gradi, minima %.0f kt\n", tl, tr, (int)t.ok, t.r, t.y, t.phi / D2R, t.thr, off / D2R, worst / D2R, back / D2R, vlo);
        ok(off < 3 * D2R && worst < 8 * D2R && back < 8 * D2R && vlo > 150 && s.alt > 500 && tl < -.8 && tr > .8, k ? "senza ala esterna destra: 90 s a 200 kt, dritto e virate dalle due parti; scarto, quota" : "senza ala esterna sinistra: 90 s a 200 kt, dritto e virate dalle due parti; scarto, quota", std::max(worst, back) / D2R, s.alt); }
      same = lo[0] == lo[1] && hands[0] == hands[1];
      ok(same && lo[0] >= 120 && lo[0] <= 160 && hands[0] >= 160, "senza un'ala esterna, 4600 kg: velocita' minima di controllo in scivolata e senza, kt", lo[0], hands[0]); }
    // --- coda e derive a zero: bucate ma al loro posto (contratto, cap. 1). Mani libere, disturbo di 0.02 rad/s, 20 s dall'equilibrio dell'aereo intero
    { using namespace sim; bool good = true; double wa = 0, wb = 0; for (int w = 0; w < 4; w++) for (int kt : {120, 160, 200}) { Conf c; c.kt = kt; Plane pl; pl.m = 4600; const Eq t = trim(c, pl, true); Damage d; if (w < 2) d.hit(C_TAIL, w ? 0 : .3); else { d.hit(C_FIN_L, 0); if (w == 3) d.hit(C_FIN_R, 0); }
          Sim s; s.pl = pl; s.from(t, 1500); s.m.h = d.health(); s.w = Vec(0, .02, .02); double a = 0, b = 0; for (int i = 0; i < 2000; i++) { s.step(.01); a = std::max(a, std::fabs(std::atan2(s.vb_air.z, s.vb_air.x) - t.alpha)); b = std::max(b, std::fabs(std::atan2(s.vb_air.y, s.vb_air.x))); }
          const bool one = t.ok && a < 20 * D2R && b < 3 * D2R; if (!one) printf("     caso %d a %d kt: alfa %.1f derapata %.1f gradi\n", w, kt, a / D2R, b / D2R); good = good && one; wa = std::max(wa, a / D2R); wb = std::max(wb, b / D2R); }
      ok(good, "piano di coda a 0.3 e a 0, una e due derive a 0: l'aereo resta stabile; scarti di alfa e derapata", wa, wb); }
    // --- guasti a caso
    { bool all = true; int n = 0; for (const Site& s : SITES) for (double D : {.2, .6}) { const int N = 4000; int hit = 0, other = 0; for (int i = 1; i <= N; i++) { Damage d; d.restart(i * 7919ull); d.hit(s.cell, 1 - D); hit += d.bad(s.part); for (int p = 0; p < K_COUNT; p++) { bool mine = false; for (const Site& q : SITES) mine = mine || (q.cell == s.cell && q.part == p); other += d.bad(p) && !mine; } }
          const double p = 1 - std::pow(1 - D, s.k), sd = std::sqrt(p * (1 - p) / N); n++; if (std::fabs(hit / (double)N - p) > 4 * sd || other) { all = false; printf("     cella %d %s: %.3f atteso %.3f, estranei %d\n", s.cell, PART_NAME[s.part], hit / (double)N, p, other); } }
      ok(all, "statistica su 4000 semi: ogni componente con la probabilita' del contratto e solo dalla sua cella; casi", n); }
    { Damage a, b, c; a.restart(42); b.restart(42); c.restart(43); int diff = 0; for (int cell : {C_NOSE, C_CABIN, C_FUSE, C_ENG_L, C_ENG_R, C_BOOM_L, C_BOOM_R, C_WING_L, C_WING_R, C_WOUT_L, C_WOUT_R}) { a.hit(cell, .5); b.hit(cell, .5); c.hit(cell, .5); } bool eq = true; for (int p = 0; p < K_COUNT; p++) { eq = eq && a.hurt[p] == b.hurt[p]; diff += a.bad(p) != c.bad(p); } ok(eq && diff > 0, "stesso seme stessi guasti, altro seme altri; componenti diversi", diff); }
    { int n = 0; for (int i = 1; i <= 2000; i++) { Damage d; d.restart(i); d.hit(C_WING_L, .4); d.step(hot(), .02); n += d.wfire[0] > 0; } ok(n > 5 && n < 100, "serbatoio con schiuma: incendio raro, su 2000 colpi da 0.6", n); }
    { int again = 0, first = 0; for (int i = 1; i <= 1000; i++) { Damage d, n; d.restart(i); n.restart(i); d.hurt[K_TANK_L] = .4; DamageIn in = hot(); in.lit[0] = false; wait(d, in, 200); d.hit(C_WING_L, .4); n.hit(C_WING_L, .4); again += d.tank_leak(K_TANK_L) > 0; first += n.tank_leak(K_TANK_L) > 0; } ok(again == first && first > 400, "foro richiuso: un colpo nuovo buca il serbatoio come se fosse sano, su 1000", again, first);
      Damage d; d.hurt[K_TANK_R] = .4; wait(d, hot(), 200); d.fail("R_FUEL_LEAK"); ok(std::fabs(d.tank_leak(K_TANK_R) - .8 * Damage::TANK_FLOW) < 1e-9, "e l'avaria R_FUEL_LEAK pure", d.tank_leak(K_TANK_R)); }
    { int gone = 0, dry = 0, wet = 0; for (int i = 1; i <= 1000; i++) { Damage d; d.restart(i); d.hit(C_WOUT_L, 0); gone += d.wfire[0] > 0; Damage a, b; a.hurt[K_TANK_L] = b.hurt[K_TANK_L] = 1; a.wfire[0] = b.wfire[0] = .5; if (i > 1) continue; DamageIn in = hot(); in.lit[0] = false; wait(a, in, 30); in.wet[0][0] = in.wet[0][1] = false; wait(b, in, 30); wet = a.wfire[0] == 1; dry = b.wfire[0] == 0; }
      ok(!gone && wet && dry, "il serbatoio caduto con l'ala o vuoto non alimenta fiamme"); }
    // --- olio
    for (double g : {.3, .5, 1.}) { Damage d; d.hurt[K_OIL_L] = g; sim::Conf c; c.kt = 150; c.thr[0] = c.thr[1] = .7; Model m = sim::make(c); Env e; e.h_wing = 1000; double feather = 0, lamp = 0, lo = 999, hi = 0, dead = 0, wob = 0, T0 = 0;
      for (int i = 0; i < 400 / .02; i++) { DamageIn in = hot(); for (int k = 0; k < 2; k++) { in.running[k] = m.e[k].running; in.lit[k] = m.e[k].lit; in.rpm[k] = m.e[k].rpm; in.egt[k] = m.e[k].egt; } d.step(in, .02); m.h = d.health(); m.step(Vec(150 * KT, 0, 5), Vec(), CG, e, .02); const double t = i * .02, p = d.oil_psi(0, m.e[0].rpm);
          if (d.oil[0] < .45 && d.oil[0] > .3) { if (!T0) T0 = t; lo = std::min(lo, p); hi = std::max(hi, p); wob = std::max(wob, std::fabs(m.e[0].torque_ind / m.e[1].torque_ind - 1)); } if (!feather && m.e[0].feather > .9) feather = t; if (!lamp && m.e[0].egt > (HAS_TIT ? 1125.0 : m.e[1].egt + 100)) lamp = t; if (!dead && d.seized[0]) dead = t; }
      printf("     olio, gravita' %.1f: oscilla da %.0f s (%.0f..%.0f psi, coppia +-%.0f%%), bandiera a %.0f s, calda a %.0f s, grippa a %.0f s\n", g, T0, lo, hi, wob * 100, feather, lamp, dead);
      ok(T0 > 0 && T0 < feather && feather < lamp && lamp < dead && hi - lo > 8 && wob > .03 && std::fabs(feather - 14 * .95 / g / g) < 14 / g / g * .1 + 3 && m.e[0].thrust < 0 && m.e[0].thrust > -1500 && !m.e[0].running && m.e[1].running && !d.bad(K_OIL_R), "olio: pressione che oscilla, bandiera da sola, temperatura che sale, grippaggio", feather, m.e[0].thrust); }
    { Damage d; d.hurt[K_OIL_R] = .5; DamageIn i = hot(); wait(d, i, 30); i.running[1] = i.lit[1] = false; i.rpm[1] = 0; wait(d, i, 600); ok(d.oil[1] > .4 && !d.seized[1] && d.oil[0] == 1, "leva su FEATHER in tempo: l'olio smette di uscire e il motore e' salvo", d.oil[1]); }
    // --- incendio di gondola
    auto light = [](int k) { Damage d; d.restart(3); d.fail(k ? "R_FIRE" : "L_FIRE"); return d; };
    for (int k = 0; k < 2; k++) { Damage d = light(k); d.luck[k] = .9; DamageIn i = hot(); ok(d.fire_lamp(k) && !d.fire_lamp(1 - k), k ? "incendio a destra: spia R FIRE" : "incendio a sinistra: spia L FIRE"); wait(d, i, 10); const double f = d.fire[k]; i.lit[k] = i.running[k] = false; i.sov[k] = true; i.rpm[k] = 0; wait(d, i, 60);
        ok(f > .3 && d.fire[k] == 0 && d.cell[C_ENG_L + k] >= .85, "FEATHER e FUEL EMERG SHUT OFF dopo 10 s: domato; integrita' del motore", d.cell[C_ENG_L + k], f); i.sov[k] = false; i.egt[k] = 40; wait(d, i, 60); ok(d.fire[k] == 0, "riaperta la valvola a motore freddo: perde ma non riprende"); }
    { Damage d = light(0); d.luck[0] = .9; DamageIn i = hot(); i.running[0] = i.lit[0] = false; wait(d, i, 30); ok(d.fire[0] > .7, "solo la leva di condizione: il tubo rotto continua ad alimentarlo", d.fire[0]); }
    { Damage d = light(0); DamageIn i = hot(); i.gear = 1; double e0 = 0, w0 = 0, lost = 0; for (int n = 0; n < 600 / .02 && !lost; n++) { d.step(i, .02); if (!e0 && d.cell[C_ENG_L] <= 0) e0 = n * .02; if (!w0 && d.cell[C_WING_L] < 1) w0 = n * .02; if (d.torn(0)) lost = n * .02; }
      printf("     incendio non combattuto, carrello giu': motore distrutto a %.0f s, ala intaccata da %.0f s, ala esterna persa a %.0f s\n", e0, w0, lost); ok(e0 > 40 && e0 < w0 && w0 < lost && lost < 240 && !d.tire[0] && d.cell[C_WHEEL_L] == 1, "non combattuto: prima il motore, poi l'ala; carrello giu', gomma salva", lost);
      Damage u = light(0); i.gear = 0; double boom = 0, l2 = 0; for (int n = 0; n < 600 / .02 && !l2; n++) { u.step(i, .02); if (!boom && u.tire[0]) { boom = n * .02; ok(u.cell[C_WHEEL_L] == 0 && u.cell[C_WING_L] <= .75 && u.cell[C_BOOM_L] <= .8, "carrello su: scoppia la gomma e rompe motore, ala e trave", boom); } if (u.torn(0)) l2 = n * .02; } ok(boom > 25 && l2 < lost, "e l'ala se ne va prima", l2, lost); }
    { int stay[2] = {0, 0}; const double when[2] = {8, 60}; for (int j = 0; j < 2; j++) for (int s = 1; s <= 1000; s++) { Damage d; d.restart(s); d.fail("L_FIRE"); DamageIn i = hot(); i.gear = 1; for (int n = 0; n < when[j] / .1; n++) d.step(i, .1); i.lit[0] = i.running[0] = false; i.sov[0] = true; for (int n = 0; n < 400; n++) d.step(i, .1); stay[j] += d.fire[0] > 0; }
      ok(stay[0] > 60 && stay[0] < 200 && stay[1] > 2 * stay[0] && stay[1] < 700, "puo' persistere: su 1000, intervento dopo 8 s e dopo 60 s", stay[0], stay[1]); }
    { Damage d; d.restart(5); d.hit(C_ENG_R, .2); DamageIn i = hot(); i.immortal = true; wait(d, i, 30); ok(d.fire[1] == 0, "immortale: niente incendio"); i.immortal = false; i.lit[1] = false; i.egt[1] = 20; wait(d, i, 30); ok(d.fire[1] == 0 && d.line_leak(1) > 0, "motore freddo: perde ma non brucia"); i.lit[1] = true; wait(d, i, .1); ok(d.fire_lamp(1), "acceso: incendio"); Damage n; n.hit(C_ENG_L, .2); i = hot(); i.has_fuel = false; wait(n, i, 30); ok(n.fire[0] == 0, "senza carburante non brucia"); }
    { int n = 0; double t = 0; for (int s = 1; s <= 400; s++) { Damage d; d.restart(s); d.hurt[K_LINE_L] = 1; DamageIn i = hot(); int k = 0; for (; k < 3000 && d.fire[0] <= 0; k++) d.step(i, .1); n += k < 3000; t += k * .1; } ok(n > 390 && std::fabs(t / 400 - Damage::LEAK_FIRE) < 6, "tubo tranciato sul motore caldo: attesa media dell'incendio, s", t / 400); }
    { Damage d = light(0); DamageIn i = hot(); wait(d, i, 30); ok(d.smoke > .4, "aria di spillamento aperta: fumo in cabina", d.smoke); i.bleed[0] = false; wait(d, i, 90); ok(d.smoke < .05, "BLEED AIR EMERG OFF: se ne va [ND 5-12]", d.smoke); }
    // --- eventi: DCS sa tutto una volta sola, e l'eco non fa altri danni
    { Damage d = light(1); DamageIn i = hot(); std::vector<DamageEvent> ev; int cells = 0, fires = 0; bool down = true; double last = 1; std::vector<double> before; DamageEvent e; double parts = 0;
      for (int n = 0; n < 200 / .02; n++) { d.step(i, .02); int guard = 0; while (d.next_event(e)) { if (++guard > 40) break; if (e.fire) { fires++; down = down && (e.index == 2 || e.index == 4) && e.pos[2] > 0; } else { cells++; if (e.index == C_ENG_R) { down = down && e.value < last; last = e.value; }
              const Dice dice = d.dice; Damage was = d; d.hit(e.index, (double)(float)e.value); down = down && d.dice.s == dice.s && !std::memcmp(was.cell, d.cell, sizeof d.cell) && !std::memcmp(was.hurt, d.hurt, sizeof d.hurt); } } if (guard > 40) { ok(false, "il giro degli eventi non finisce"); break; } }
      ok(down && last == 0 && cells >= 15 && cells < 60 && fires >= 5 && fires < 30 && !d.next_event(e), "incendio: eventi di danno e di fuoco; l'eco di DCS non tira i dadi e non toglie niente", cells, fires); (void)parts;
      d.repair(); int off = 0, dmg = 0; while (d.next_event(e)) { off += e.fire && e.value == 0; dmg += !e.fire; } ok(off >= 1 && dmg == 0 && !d.next_event(e), "riparazione: DCS riceve lo spegnimento e nessun danno", off); }
    { Damage d; DamageEvent e; d.hit(C_WHEEL_F, .3); ok(!d.next_event(e), "un colpo detto da DCS non gli torna indietro"); d.hit(C_WOUT_L, 0); int n = 0; while (d.next_event(e)) n += e.value == 0 && (e.index == C_AIL_L || e.index == C_FLAP_L_OUT); ok(n == 2, "ma i pezzi caduti con l'ala si'", n); }
    // --- idraulica, corrente
    { Damage d; d.hurt[K_HYD] = .5; DamageIn i = hot(); wait(d, i, 60); ok(!d.hyd_out() && d.health().hyd, "idraulica che perde: a meta' tempo c'e' ancora", d.fluid); wait(d, i, 65); ok(d.hyd_out() && !d.health().hyd && d.nws_out(), "poi niente carrello, flap e sterzo"); Damage n; n.fail("NWS"); ok(n.nws_out() && !n.hyd_out(), "NWS: solo lo sterzo"); }
    { auto run = [](Electric& e, const ElecIn& i, double s) { for (int k = 0; k < s / .02; k++) e.step(i, .02); }; ElecIn i; i.rpm[0] = i.rpm[1] = 1; i.inst = 1; i.handle_down = false; Electric e; i.gen_ok[0] = false; run(e, i, 1); ok(!e.gen[0] && e.gen[1] && e.mon && e.acp && e.volt == 28, "un generatore guasto: l'altro regge tutto [ND 5-13]"); i.gen[0] = 1; run(e, i, .1); i.gen[0] = 0; run(e, i, .1); ok(!e.gen[0], "RESET non lo riporta");
      i.gen_ok[1] = false; run(e, i, 1); ok(!e.mon && !e.acm && e.pri && e.acp && !e.sec, "tutti e due: resta la primaria con INV NO.1"); i.inst = -1; run(e, i, .1); ok(!e.acp, "INV NO.2 senza monitor non da' niente"); i.inst = 1; e.charge = 1; run(e, i, 1100); ok(e.pri, "due batterie: 18 minuti", e.charge); e.charge = 1; i.cell_ok[0] = false; run(e, i, 580); ok(e.pri, "una sola: 9.7 minuti", e.charge); run(e, i, 30); ok(!e.pri, "poi buio"); i.cell_ok[1] = false; e.charge = 1; run(e, i, .1); ok(!e.bat && !e.main, "nessuna batteria e nessun generatore: spento");
      Electric f; ElecIn j; j.rpm[0] = j.rpm[1] = 1; j.inv_ok[0] = false; run(f, j, 1); ok(!f.acp && f.acm, "invertitore 1: INST PWR"); j.inst = -1; run(f, j, .1); ok(f.acp, "INV NO.2 rimedia [ND 5-13]"); j.inv_ok[0] = true; j.inv_ok[1] = false; run(f, j, .1); ok(!f.acp && !f.acm, "invertitore 2: con INV NO.2 si riaccende INST PWR"); j.inst = 1; run(f, j, .1); ok(f.acp && !f.acm, "con INV NO.1 manca solo la c.a. del monitor (TACAN)"); }
    // --- serbatoi
    { Tanks t; t.fill(735.9); ok(std::fabs(t.wings() - (735.9 - Tanks::CENTER)) < .1 && t.skew() == 0, "pieno: ali e centrale, kg nelle ali", t.wings()); double tot = 735.9; for (int i = 0; i < 40000; i++) { tot -= .013; t.level(tot); } ok(t.skew() == 0 && std::fabs(tot - t.wings() - std::min(tot, Tanks::CENTER)) < 1e-6, "consumo normale: i due lati uguali al bit", t.wings()); t.level(50); ok(t.wings() == 0, "sotto 248 lb resta solo il centrale");
      t = Tanks(); t.fill(735.9); tot = 735.9; for (int i = 0; i < 60 / .02; i++) { tot -= t.lose(0, 0, .4 * .02); t.level(tot); } ok(std::fabs(t.heavy(1, 0) - 24) < .5 && t.heavy(0, 0) == 0 && std::fabs(735.9 - tot - 24) < 1e-6, "foro grande a sinistra, 60 s: destra piu' pesante, kg", t.heavy(1, 0)); for (int i = 0; i < 900 / .02; i++) { tot -= t.lose(0, 0, .4 * .02); t.level(tot); } ok(t.q[0][0] == 0 && t.q[1][0] > 0 && tot > 400, "si svuota solo quello", t.q[1][0], tot);
      Tanks w; w.fill(735.9); const double x = w.drop(0); ok(std::fabs(x - Tanks::CAP[1]) < .1 && w.missing() == Tanks::CAP[1], "ala esterna persa: via il suo serbatoio, kg", x); w.fill(735.9 - x); w.level(735.9 - x); ok(w.q[0][1] == 0 && w.wings() + Tanks::CENTER > 735 - x, "e non si riempie piu'"); }
    { Damage a, b; a.hurt[K_TANK_L] = .4; b.hurt[K_TANK_L] = .9; DamageIn i = hot(); i.lit[0] = false; const double a0 = a.tank_leak(K_TANK_L), b0 = b.tank_leak(K_TANK_L); wait(a, i, 40); wait(b, i, 40); ok(a.tank_leak(K_TANK_L) < .3 * a0 && b.tank_leak(K_TANK_L) == b0, "foro piccolo si chiude da solo, grande no [ND 1-20]", a.tank_leak(K_TANK_L), b0); wait(a, i, 160); ok(a.tank_leak(K_TANK_L) == 0, "chiuso del tutto"); }
    // --- strumenti
    { PitotFault p; ok(p.step(150, 90000, 0, .02) == 150, "Pitot sano: la stessa indicata, al bit"); double v = 0; for (int i = 0; i < 100; i++) v = p.step(150, 90000, .3, .02); ok(std::fabs(v - 150) < .01, "schiacciato: ferma", v); v = p.step(220, 90000, .3, .02); ok(std::fabs(v - 150) < .01, "anche se l'aereo accelera", v); v = p.step(150, 92000, .3, .02); ok(v < 120, "scendendo cala", v); v = p.step(150, 88000, .3, .02); ok(v > 180, "salendo cresce", v); v = p.step(150, 101000, .3, .02); ok(v == 0, "mai NaN sotto zero"); PitotFault q; for (int i = 0; i < 500; i++) v = q.step(i ? 200 : 200, 90000, i ? .9 : 0, .02); ok(v < 1, "strappato: la lancetta cade", v); ok(q.step(200, 90000, 0, .02) == 200, "riparato"); }
    { Topple t; t.step(false, .02); ok(t.bank == 0 && t.pitch == 0, "giroscopio sano"); for (int i = 0; i < 500; i++) t.step(true, .02); const double a = t.bank; for (int i = 0; i < 3000; i++) t.step(true, .02); ok(a > .02 && a < .15 && t.bank > 1 && t.pitch < -.3, "giroscopio colpito: gradi dopo 10 e 70 s", a / D2R, t.bank / D2R); t.step(false, .02); ok(t.bank == 0, "riparato"); }
    // --- avarie dell'editor, riparazione, scuotimento
    { bool all = true; for (const char* id : {"L_ENGINE", "R_ENGINE", "BOOST_PUMP", "FLAPS", "HYD", "L_OIL", "R_OIL", "L_GEN", "R_GEN", "L_FIRE", "R_FIRE", "INV1", "INV2", "INV3", "PITOT", "GYRO", "AOA", "FLIR", "UHF", "TACAN", "COMPASS", "FM1", "FM2", "HF", "IFF", "L_FUEL_LEAK", "R_FUEL_LEAK", "NWS", "L_AIL_CABLE", "R_AIL_CABLE", "L_TAIL_CABLE", "R_TAIL_CABLE"}) {
          Damage d; const bool took = d.fail(id), hurt = d.need_repair(); wait(d, hot(), 5); d.repair(); const Result r = fly(d); const bool good = took && hurt && !d.need_repair() && r.M.x == r0.M.x && r.F.x == r0.F.x && r.M.z == r0.M.z; if (!good) printf("     avaria %s\n", id); all = all && good; } ok(all, "le 32 avarie del contratto: accettate, da riparare, e riparate volano come nuove al bit"); }
    { bool all = true; for (int c = 0; c < C_COUNT; c++) { Damage d; d.restart(c + 1); d.hit(c, 0); wait(d, hot(), 20); d.repair(); const Result r = fly(d); all = all && !d.need_repair() && r.M.y == r0.M.y && r.F.x == r0.F.x && d.fire[0] + d.fire[1] + d.smoke == 0; } ok(all, "ogni cella distrutta e poi riparata: come nuova al bit"); }
    { const double on[2] = {1, 1}, off[2] = {0, 0}; Damage d; ok(d.shake(300, on) == 0, "aereo intero: nessuno scuotimento"); d.cell[C_WOUT_L] = .8; ok(d.shake(200, on) == 0, "danno piccolo: nemmeno"); d.cell[C_WOUT_L] = 0; const double a = d.shake(100, off), b = d.shake(200, off); ok(a > 0 && std::fabs(b - .15) < 1e-9 && std::fabs(a - b / 4) < 1e-9, "ala strappata: cresce con la pressione dinamica", a, b); Damage e; e.cell[C_ENG_L] = .2; ok(e.shake(100, on) > .05 && e.shake(100, off) == 0, "motore rovinato: vibra finche' gira", e.shake(100, on)); }
    // --- mille missioni a caso: colpi, tempo, comandi a caso. Mai un valore non finito, mai un'integrita' che risale
    { bool fine = true; Dice u; u.s = 77; for (int n = 0; n < 1000 && fine; n++) { Damage d; d.restart(n + 1); Model m = sim::make(sim::Conf()); Env e; DamageIn in; double last[C_COUNT]; std::memcpy(last, d.cell, sizeof last);
          for (int i = 0; i < 300; i++) { if (u.roll() < .05) d.hit((int)(u.roll() * 100), u.roll() * 1.2 - .1); for (int k = 0; k < 2; k++) { in.running[k] = m.e[k].running; in.lit[k] = m.e[k].lit; in.rpm[k] = m.e[k].rpm; in.egt[k] = m.e[k].egt; } in.gear = m.gear; d.step(in, .1); m.h = d.health(); m.c.pitch = 2 * u.roll() - 1; m.c.roll = 2 * u.roll() - 1; m.c.yaw = 2 * u.roll() - 1;
              fine = fine && finite(m.step(Vec(140 * u.roll(), 10 * u.roll(), 20 * u.roll() - 5), Vec(u.roll() - .5, u.roll() - .5, u.roll() - .5), CG, e, .1)) && d.smoke >= 0 && d.smoke <= 1 && std::isfinite(d.shake(200, in.rpm)) && std::isfinite(d.oil_psi(0, in.rpm[0])); for (int c = 0; c < C_COUNT; c++) { fine = fine && d.cell[c] <= last[c] && d.cell[c] >= 0; last[c] = d.cell[c]; } } } ok(fine, "1000 missioni a caso: tutto finito, l'integrita' non risale mai"); }
}
// un urto: l'aereo arriva a velocita' costante; dal contatto (ruote a 2.20 m, se ci sono, o cellula) l'affondata si spegne in 0.20 m, 0.40 con le gambe. Poi altri `after` secondi fermo sul suolo
struct Fall { double sink = 3, fwd = 40, pitch = 0, roll = 0, yaw = .7, after = 3, slope = 0; bool wheels = false, immortal = false, engines = true; int rip = 0; };      // rip: ali esterne che DCS stacca nell'urto; slope: pendio in salita, gradi
struct Hit { Damage d; Crash c; int wrecks = 0, agains = 0, touches = 0; double low = 100; std::vector<int> told; };      // told: celle mandate a zero
static Hit fall(const Fall& f, Damage d = Damage()) {
    Hit h; h.d = d; const double dt = .006, a = f.slope * D2R; DamageEvent e; while (h.d.next_event(e)) {}
    CrashIn i; i.yaw = f.yaw; i.pitch = f.pitch * D2R; i.roll = f.roll * D2R; i.gear = f.wheels; i.rpm[0] = i.rpm[1] = f.engines; i.immortal = f.immortal;
    const double ch = std::cos(-f.yaw), sh = std::sin(-f.yaw); i.n[0] = -std::sin(a) * ch; i.n[1] = std::cos(a); i.n[2] = -std::sin(a) * sh;
    const double vn = f.sink * std::cos(a) + f.fwd * std::sin(a); double v = f.sink, t = 0, hitat = -1; i.agl = 8 + 1.2 * vn / std::cos(a);
    for (int n = 0; n < 20000 && (hitat < 0 || t < hitat + f.after); n++, t += dt) {
        i.wheels = f.wheels && i.agl < 2.2; const bool on = i.wheels || (h.c.low <= 0 && n > 5);
        if (on && hitat < 0) { hitat = t; for (int k = 0; k < f.rip; k++) h.d.hit(C_WOUT_L + k, 0); }
        if (on) v = std::max(v - vn * vn / (f.wheels ? .8 : .4) * dt, 0.0);
        i.v[0] = f.fwd * ch * (on && f.slope ? 0 : 1); i.v[1] = -v; i.v[2] = f.fwd * sh * (on && f.slope ? 0 : 1);
        const int r = h.c.step(i, h.d, dt); h.wrecks += r == Crash::WRECKED; h.agains += r == Crash::AGAIN; h.touches += r == Crash::TOUCH; h.low = std::min(h.low, h.c.low);
        while (h.d.next_event(e)) if (!e.fire && e.value <= 0) h.told.push_back(e.index);
        i.agl -= (v + (on ? 0 : f.fwd * std::tan(a))) * dt;
    }
    return h;
}
static void crash_tests() {
    auto run = [](double sink, bool wheels, double fwd = 40, double pitch = 0, double roll = 0) { Fall f; f.sink = sink; f.wheels = wheels; f.fwd = fwd; f.pitch = pitch; f.roll = roll; return fall(f); };
    const std::vector<int> ALL = {C_NOSE, C_CABIN, C_SPON_L, C_SPON_R, C_ENG_L, C_ENG_R, C_FUSE, C_CREW_1, C_CREW_2};
    auto once = [&](const Hit& h) {                     // ogni cella dello schianto arriva a DCS una volta sola, e dopo un secondo ali e coda, una volta anche loro
        bool good = h.wrecks == 1 && h.agains == 1 && h.c.why; for (int c : ALL) good = good && h.d.cell[c] <= 0;
        std::vector<int> t = h.told; std::sort(t.begin(), t.end()); return good && std::adjacent_find(t.begin(), t.end()) == t.end() && std::includes(t.begin(), t.end(), ALL.begin(), ALL.end()); };
    const Damage fresh;
    { bool good = true; for (double v : {.5, 1.9, 3.05, 4.3, 6.0}) for (double p : {-2., 0., 5., 9.}) { const Hit h = run(v, true, 45, p, 3); good = good && !h.d.need_repair() && h.told.empty() && h.d.dice.s == fresh.dice.s && !h.c.why; if (h.d.need_repair()) printf("     danno a %.1f m/s, %.0f gradi\n", v, p); }
      for (double p : {-4., 12.}) good = good && !run(3.0, true, 45, p).d.need_repair(); ok(good, "sulle ruote fino a 6 m/s, e fino a 600 ft/min con qualunque assetto: nessun danno, dadi non tirati"); }
    { const Hit a = run(8, true), b = run(10, true), c = run(11, true); ok(a.d.cell[C_FUSE] < 1 && a.d.cell[C_FUSE] >= .5 && !a.wrecks && b.d.cell[C_FUSE] == .3 && !b.wrecks && once(c), "sulle ruote a 8 e 10 m/s: danni; a 11: distrutto", a.d.cell[C_FUSE], b.d.cell[C_FUSE]); }
    { const Hit z = run(.8, false), a = run(2.7, false), b = run(6, false), c = run(7, false), d = run(9.5, false);
      ok(!z.wrecks && z.d.cell[C_FUSE] == 1 && z.d.seized[0] && z.d.seized[1], "strisciata a 0.8 m/s: si fermano solo le eliche");
      ok(!a.wrecks && a.d.cell[C_FUSE] < 1 && a.d.cell[C_FUSE] > .85 && a.d.seized[0] && a.d.cell[C_CREW_1] == 1 && a.d.cell[C_WOUT_L] == 1 && a.d.fire[0] == 0, "pancia controllata, 2.7 m/s: ventre ammaccato, eliche ferme, non distrutto", a.d.cell[C_FUSE], a.c.hit);
      ok(!b.wrecks && b.d.cell[C_FUSE] >= .5 && !c.wrecks && c.d.cell[C_FUSE] == .3 && c.d.cell[C_CREW_1] == .7, "pancia a 6 e 7 m/s: danni, mai la cella 82 a danno 0.8", b.d.cell[C_FUSE], c.d.cell[C_FUSE]); ok(once(d), "pancia a 9.5 m/s: distrutto, ogni evento una volta sola", (double)d.told.size()); }
    { Fall f; f.engines = false; f.sink = 2.7; f.after = 1; const Hit h = fall(f); ok(!h.d.seized[0] && h.d.cell[C_ENG_L] == 1, "a eliche ferme i motori non soffrono"); }
    { Fall f; f.sink = 100; f.fwd = 5; f.pitch = -85; const Hit a = fall(f); const Hit b = run(26, false, 72, -20), c = run(15, false, 70, -10), d = run(28, false, 86, -10); f.pitch = 0; f.sink = 140; const Hit g = fall(f); ok(once(a) && once(b) && once(c) && once(d) && once(g), "verticale a 100 e 140 m/s, di muso a -10 e -20 gradi: distrutto una volta sola"); }
    { bool good = true; for (int k = 0; k < 2; k++) { Damage d; d.hit(C_WOUT_L + k, 0); Fall f; f.sink = 4; good = good && once(fall(f, d)); f.sink = 2.5; good = good && !fall(f, d).wrecks; Damage t; t.hit(C_TAIL, 0); f.sink = 4; good = good && once(fall(f, t)); }
      ok(good, "ala o coda gia' perse: distrutto oltre 600 ft/min, sotto no"); }
    { Fall f; f.rip = 2; f.sink = 4; const Hit a = fall(f); f.sink = 2.5; const Hit b = fall(f); f.rip = 1; f.sink = 4; const Hit c = fall(f); f.rip = 2; f.fwd = 10; const Hit d = fall(f); ok(once(a) && !b.wrecks && !c.wrecks && !d.wrecks, "ali strappate dall'urto a 80 kt e 4 m/s: distrutto; piano, lento o una sola no"); }
    { const Hit a = run(2, false, 30, 0, 175), b = run(2, false, 30, 0, 80), c = run(2, false, 10, 0, 30); ok(once(a) && once(b) && !c.wrecks, "capovolto e di taglio a 30 m/s: distrutto; l'ala che tocca piano no"); }
    { const Hit l = run(4, false, 40, 0, 12), r = run(4, false, 40, 0, -12); ok(l.d.cell[C_FUSE] == r.d.cell[C_FUSE] && l.c.hit == r.c.hit && l.low == r.low, "destra e sinistra uguali"); }
    { Fall f; f.slope = 20; f.sink = 0; f.fwd = 50; const Hit a = fall(f); Crash c; Damage d; CrashIn i; i.gear = 0; i.n[0] = std::sin(10 * D2R); i.n[1] = std::cos(10 * D2R); i.v[0] = 50; i.v[1] = -50 * std::tan(10 * D2R); i.pitch = -10 * D2R; i.agl = 2; int n = 0; for (int k = 0; k < 500; k++) n += c.step(i, d, .006) != 0;
      ok(once(a) && n == 0, "livellato contro un pendio di 20 gradi: distrutto; lungo un pendio che scende niente"); }
    { Crash c; Damage d; CrashIn i; i.v[0] = 20; i.v[1] = -3; int n = 0; auto go = [&](double agl, double s) { i.agl = agl; for (int k = 0; k < s / .006; k++) n += c.step(i, d, .006) != 0; }; go(8, 2); go(-6, 1); go(8, 1); ok(n == 0 && !d.need_repair(), "suolo che salta in su di 14 m (tetto, ponte): non e' un urto");
      i.n[0] = i.n[1] = i.n[2] = 0; i.v[1] = 0; go(1.9, 1); ok(n == 0 && std::fabs(c.low - .65) < 1e-9, "normale nulla: suolo in piano; sulle ruote la torretta sta a 0.65 m", c.low); }
    // suolo che inganna: normale inclinata per poco o in corsa, ciglio sotto il finale, oggetto basso sotto l'aereo fermo sulle ruote; e una parete ripida, che invece conta
    { auto roll = [](double deg, double len, double drop, double fwd, bool wheels, double agl, double vy) { Crash c; Damage d; CrashIn i; i.gear = 1; i.rpm[0] = i.rpm[1] = 1; i.wheels = wheels; i.v[0] = fwd; i.v[1] = vy; i.pitch = 3 * D2R; int n = 0;
          for (int k = 0; k < 500; k++) { const double x = fwd * (k * .006 - 1.5); const bool in = x >= 0 && x < len; i.n[0] = in ? -std::sin(deg * D2R) : 0; i.n[1] = in ? std::cos(deg * D2R) : 1; i.agl = agl - (in ? drop : 0); n += c.step(i, d, .006) != 0; } return n == 0 && !d.need_repair(); };
      bool good = true; for (double a : {5., 12., 20., 35.}) for (double l : {.3, 2., 30.}) good = good && roll(a, l, 0, 45, true, 1.9, 0); ok(good, "corsa a 45 m/s su un suolo che si inclina di colpo fino a 35 gradi: nessun danno");
      good = true; for (double a : {10., 25.}) for (double l : {1., 4.}) good = good && roll(a, l, 0, 43, false, 3, -2); ok(good, "finale a 3 m su un ciglio di 25 gradi lungo 4 m: nessun danno");
      good = true; for (double h : {.3, .6, .9, 1.2, 1.5, 3., 8.}) good = good && roll(0, 4, h, 8, true, 1.9, 0); ok(good, "oggetto alto da 0.3 a 8 m sotto l'aereo che rulla: niente");
      Crash c; Damage d; CrashIn i; i.v[0] = 60; i.n[0] = -std::sin(50 * D2R); i.n[1] = std::cos(50 * D2R); int n = 0; for (int k = 0; k < 300; k++) { i.agl = 1.2 + (300 - k) * .006 * 60 * std::tan(50 * D2R); n += c.step(i, d, .006) == Crash::WRECKED; } i.agl = 1; n += c.step(i, d, .006) == Crash::WRECKED; ok(n == 1, "livellato contro una parete di 50 gradi: distrutto"); }
    { Fall f; f.sink = 30; f.immortal = true; const Hit a = fall(f); ok(!a.wrecks && !a.d.need_repair() && a.touches > 0, "immortale: l'urto si vede ma non rompe"); Crash c; Damage d; CrashIn i; i.agl = 1.2; i.v[1] = -9; int n = 0; for (int k = 0; k < 160; k++) n += c.step(i, d, .006); ok(n == 0, "primo secondo di missione: assestamento, niente"); }
    { Hit h = run(12, false); h.d.repair(); h.c = Crash(); DamageEvent e; int n = 0; while (h.d.next_event(e)) n += !e.fire; ok(!h.d.need_repair() && n == 0 && !h.c.why, "riparato: niente resta e DCS non riceve altro"); }
    { bool good = true; Dice q; q.s = 77; for (int m = 0; m < 3000; m++) { Fall f; f.sink = 40 * q.roll() * q.roll(); f.fwd = 90 * q.roll(); f.pitch = 180 * q.roll() - 90; f.roll = 360 * q.roll() - 180; f.wheels = q.roll() < .3; f.after = 1.5; f.rip = (int)(3 * q.roll()); const Hit h = fall(f); good = good && h.wrecks <= 1 && h.agains <= 1 && std::isfinite(h.c.low) && (h.wrecks > 0 || h.d.cell[C_FUSE] >= .3);
          if (h.wrecks) good = good && (h.agains == 0 || once(h)); } ok(good, "3000 urti a caso: distrutto al massimo una volta, numeri finiti"); }
    // --- fiamme: indietro in volo, in su da fermo
    { FlameTrail f; const double still[3] = {0, 0, 0}, fast[3] = {80, -4, 0}, side[3] = {0, 0, 40}; const auto go = [&](const double v[3], double p, double r, bool own = false) { for (int k = 0; k < 500; k++) f.step(v, p * D2R, r * D2R, own, .006); };
      go(still, 0, 0); ok(std::fabs(f.angle() - .5) < 1e-6 && std::fabs(f.plane()) < 1e-6 && f.pull == 0, "fermo e livellato: in su", f.angle(), f.plane()); go(fast, 0, 0); ok(f.angle() < .04 && f.pull == 1, "a 80 m/s: indietro, tutta distesa", f.angle());
      go(still, 0, 179.99); ok(std::fabs(f.angle() - .5) < 1e-3 && std::fabs(f.plane()) > .99, "capovolto: verso il ventre", f.angle(), f.plane()); go(still, 0, 30); ok(std::fabs(f.plane() + 30 / 180.) < 1e-3, "ala destra giu' di 30 gradi: la verticale sta a sinistra", f.plane()); go(still, 90, 0); ok(f.angle() > .999, "muso in su: verso il muso", f.angle());
      go(side, 0, 0); ok(f.plane() < -.4, "aria da destra: scia a sinistra", f.plane()); ok(f.own == 1, "fuoco nostro acceso"); go(still, 0, 0, true); ok(f.own == 0, "quando brucia DCS il nostro si spegne"); bool in = true; double was = f.puff; int turns = 0; for (int k = 0; k < 2000; k++) { f.step(fast, 0, 0, false, .006); in = in && f.puff >= 0 && f.puff < 1; turns += f.puff < was; was = f.puff; } ok(in && turns > 25 && turns < 40, "fase del fumo fra 0 e 1, giri in 12 s", turns); }
}
int main() {
    Damage none; const Result r0 = fly(none);
    ok(std::fabs(r0.M.x) < 5e-3 && std::fabs(r0.M.z) < 5e-3, "aereo intero: nessun rollio ne' imbardata", r0.M.x, r0.M.z);
    ok(!none.hit(-1, 0) && !none.hit(200, 0) && !none.hit(35, std::nan("")) && !none.need_repair(), "celle fuori campo e NaN ignorati");
    { Damage d; d.hit(35, .5); d.hit(35, .9); ok(d.cell[35] == .5, "l'integrita' non risale da sola", d.cell[35]); d.repair(); ok(!d.need_repair() && fly(d).M.x == r0.M.x, "dopo la riparazione come nuovo"); }
    bool fin = true; for (int c = 0; c < 200; c++) for (double x : {0.0, 0.4}) { Damage d; d.hit(c, x); fin = fin && finite(fly(d, .2, .3, .2, 20, nullptr, 1)); }
    ok(fin, "ogni cella a 0 e a 0.4: forze finite");
    for (int k = 0; k < 2; k++) {
        const double s = k ? 1 : -1;                      // rollio e imbardata positivi a destra
        Damage w, e, a, r, f, ev, fl; w.hit(C_WING_L + k, 0); e.hit(C_ENG_L + k, 0); a.hit(C_AIL_L + k, 0); r.hit(C_RUD_L + k, 0); f.hit(C_FIN_L + k, 0); fl.hit(C_FLAP_L + k, 0); fl.hit(C_FLAP_L_OUT + k, 0);
        printf("   lato %s\n", k ? "destro" : "sinistro");
        double x = fly(w).M.x; ok(x * s > 20000, "ala persa: rollio da quella parte", x);
        x = fly(e).M.z; ok(x * s > 1000, "motore perso: imbardata da quella parte", x);
        x = fly(a, 0, 1).M.x / fly(none, 0, 1).M.x; ok(x > .3 && x < .95, "alettone perso: rollio ridotto, frazione", x);
        x = fly(r, 0, 0, 1).M.z / fly(none, 0, 0, 1).M.z; ok(x > .4 && x < .6, "timone perso: meta' imbardata, frazione", x);
        x = fly(f, 0, 0, 1).M.z / fly(none, 0, 0, 1).M.z; ok(x > .4 && x < .6, "deriva persa: meta' imbardata, frazione", x);
        x = fly(fl, 0, 0, 0, 40).M.x; ok(x * s > 5000, "flap persi da un lato a 40 gradi: rollio da quella parte", x);
        Model m; fly(e, 0, 0, 0, 0, &m); ok(!m.e[k].running && m.e[1 - k].running && m.e[k].feather > .6 && !m.start(k, true), "motore distrutto: spento, NTS verso la bandiera, non riparte", m.e[k].rpm, m.e[k].feather);
    }
    { Damage t, e, h; t.hit(C_TAIL, 0); e.hit(C_ELEV, 0); h.hit(C_ENG_L, .5); Model m0, m1; fly(none, 0, 0, 0, 0, &m0); fly(h, 0, 0, 0, 0, &m1);
      ok(std::fabs(fly(e, 1).M.y - fly(e, 0).M.y) < 1e-6 && fly(none, 1).M.y > fly(none, 0).M.y, "equilibratore perso: la barra non comanda");
      ok(std::fabs(fly(t).M.y - r0.M.y) > 1000, "piano di coda perso: beccheggio", fly(t).M.y, r0.M.y);
      ok(std::fabs(m1.e[0].power / m0.e[0].power - .5) < .02 && std::fabs(m1.e[0].torque_ind / m0.e[0].torque_ind - .5) < .02, "motore a meta': potenza e coppia indicata a meta'", m1.e[0].power / m0.e[0].power);
      Damage l; l.cell[C_ENG_L] = .5; ok(l.line_leak(0) == 0, "motore a meta' coi tubi sani: nessuna perdita"); l.cell[C_ENG_L] = .2; ok(std::fabs(l.line_leak(0) - .03) < 1e-9 && l.line_leak(1) == 0, "a 0.2: perdita, kg/s", l.line_leak(0)); }
    // avarie previste
    { Damage d; ok(!d.fail("BOH") && !d.fail(nullptr) && !d.need_repair(), "avaria sconosciuta ignorata"); d.fail("HYD"); ok(d.need_repair(), "HYD: da riparare");
      Env e; Model m; m.h = d.health(); for (int k = 0; k < 2; k++) m.set_running(k, true); m.gear = 1; m.c.gear_down = false; m.c.flap_target = 40;
      auto run = [&](double s, double kt) { for (int i = 0; i < s / .02; i++) m.step(Vec(kt * KT, 0, 0), Vec(), CG, e, .02); };
      run(12, 100); ok(m.gear == 1 && m.flap == 0, "HYD: carrello non rientra, flap fermi", m.gear, m.flap);
      m.gear = 0; m.c.gear_down = true; run(12, 150); ok(std::fabs(m.gear - .9) < 1e-9, "HYD: a 150 kt scende ma non si blocca", m.gear); run(3, 110); ok(m.gear == 1, "HYD: sotto 120 si blocca", m.gear);
      run(3, 150); ok(m.gear == 1, "una volta bloccato resta", m.gear);
      m.c.alt_flap = -1; run(30, 100); ok(std::fabs(m.flap - 20) < .1, "ALT FLAPS: 20 gradi in 30 s", m.flap);
      Damage n; n.fail("FLAPS"); m.h = n.health(); m.c.alt_flap = 0; m.c.flap_target = 0; run(10, 100); ok(std::fabs(m.flap - 20) < .1, "FLAPS: comando normale fermo", m.flap); }
    damage_tests(); crash_tests();
    // sovraccarico
    { Overstress o; Dice dice; OverIn i; int hit = -1;
      auto pull = [&](double n, double lb, double s, double p = 0, double ail = 0, double wing = 1) { o.reset(); i = OverIn(); i.mass = lb * LB; hit = -1; for (int k = 0; k < 150; k++) o.step(i, dice, .02);
          i.n = n; i.p = p; i.ail = ail; i.wing[0] = wing; for (double t = 0; t < s; t += .02) { const int h = o.step(i, dice, .02); if (h >= 0) { hit = h; i.torn[h] = true; } } return std::max(o.bent[0], o.bent[1]); };
      ok(limit_g(13142 * LB) == 4.5 && std::fabs(limit_g(14444 * LB) - 4) < 1e-9, "limite 4.5 g fino a 13142 lb, 4.0 a 14444");
      ok(airframe_g(9700 * LB) == 6.5 && airframe_g(8000 * LB) == 6.5 && std::fabs(airframe_g(11100 * LB) - 5.5) < 1e-9 && std::fabs(airframe_g(13142 * LB) - 4.5) < 1e-6 && std::fabs(airframe_g(14444 * LB) - 4) < 1e-9, "resistenza: 6.5 g a 9700 lb, 5.5 a 11100, 4.5 a 13142, 4.0 a 14444", airframe_g(11100 * LB));
      ok(pull(4.4, 11000, 5) == 0 && o.creak == 0, "4.4 g: niente"); ok(pull(5.5, 11000, 5) == 0 && (o.creak > .2) == (use_g(11000 * LB) == 4.5), "5.5 g a 11000 lb: la D scricchiola, l'A no", o.creak);
      { o.reset(); i = OverIn(); i.mass = 11000 * LB; hit = -1; for (int k = 0; k < 150; k++) o.step(i, dice, .02); i.n = 5.8; for (int k = 0; k < 100; k++) o.step(i, dice, .02); i.n = 8.8; i.ail = .2; for (int k = 0; k < 50; k++) { const int h = o.step(i, dice, .02); if (h >= 0) { hit = h; i.torn[h] = true; } } ok(hit == 0, "prima dritto, poi barra a destra: cede comunque la sinistra", hit); }
      ok(pull(-3.4, 11000, .6, 0, .2) > .04 && o.bent[1] > o.bent[0], "g negativi e barra a destra: cede la destra", o.bent[0], o.bent[1]);
      ok(pull(7.3, 11000, 2, 0, .2) > .08 && hit < 0 && o.bent[0] > 1.9 * o.bent[1], "7.3 g con barra a destra: storta la sinistra", o.bent[0], o.bent[1]); ok(pull(7.3, 11000, 2, 0, -.2) > .08 && o.bent[1] > o.bent[0], "7.3 g con barra a sinistra: storta la destra");
      ok(pull(8.6, 11000, 1, 0, .2) > .15 && hit == 0, "8.6 g a 11000 lb: si stacca una sola ala, la sinistra", hit); ok(pull(8.6, 9000, 1) > 0 && hit < 0, "gli stessi 8.6 g a 9000 lb: resta attaccata", o.bent[0]);
      ok(pull(6, 11000, 1, 1.2) > .04 && pull(6, 11000, 1) == 0, "6 g: danno solo rollando", o.bent[0]); ok(pull(5, 11000, 1, 0, 0, .1) > .1, "ala gia' colpita: cede prima");
      ok(pull(-2.1, 11000, 3) == 0 && o.creak > 0 && pull(-3.1, 11000, 1) > .05, "g negativi: -2.1 scricchiola, -3.1 storta"); ok(pull(20, 11000, .03) < .2 && hit < 0, "urto di un passo: resta attaccata", o.bent[0]);
      o.reset(); i = OverIn(); i.air = false; i.n = 20; for (int k = 0; k < 200; k++) o.step(i, dice, .02); ok(o.bent[0] == 0, "a terra non conta"); o.reset(); i.air = true; i.immortal = true; for (int k = 0; k < 400; k++) o.step(i, dice, .02); ok(o.bent[0] == 0 && o.bent[1] == 0 && o.creak == 1, "immortale: scricchiola e basta"); }
    // sforzo di barra: le due figure del costruttore [MIL-STD-1797A fig. 102 e 103] si controllano in flight.cpp; qui la forma della legge
    { Model m; m.c.gear_down = false; m.gear = 0; Env e; auto el = [&](double x, double t, double kt) { m.c.pitch = x; m.c.trim_pitch = t; for (int k = 0; k < 100; k++) m.step(Vec(kt * KT, 0, 0), Vec(), CG, e, .02); return m.d_elev / D2R; };
      ok(std::fabs(el(1, 0, 0) + 35) < .01 && std::fabs(el(-1, 0, 0) - 25) < .01 && std::fabs(el(1, -.1, 60) + 35) < .01, "da fermo e piano: corsa piena, col trim qualunque", el(1, -.1, 60));
      ok(std::fabs(el(0, .1, 250) + 1.76) < .01 && std::fabs(el(0, -.05, 350) - .38) < .01, "barra al centro: posizione del trim, 4 e 2 lb"); ok(el(1, 0, 250) > -19 && el(1, 0, 250) < -18 && el(1, 0, 350) > -8.5, "a tutta forza 18 gradi a 250 kt, 8 a 350", el(1, 0, 250), el(1, 0, 350));
      m.h.hands = .5; ok(el(1, 0, 250) > -10, "pilota ferito: meta' forza, meta' equilibratore", m.d_elev / D2R); }
    // barre
    auto el = [](Electric& e, const ElecIn& i, double s) { for (int k = 0; k < s / .02; k++) e.step(i, .02); };
    { Electric e; ElecIn i; i.battery = -1; i.inst = 0; el(e, i, 1); ok(e.bat && !e.main && !e.pri && !e.sec && e.volt == 0, "tutto spento: solo barra batteria");
      i.battery = 0; el(e, i, 1); ok(e.main && e.pri && e.sec && !e.mon && !e.acp && e.volt > 23.5, "BATTERY ON, leva carrello giu': fino alla secondaria", e.volt);
      i.starter[0] = true; i.rpm[0] = .3; el(e, i, 5); ok(e.main && !e.pri && !e.sec && e.volt == 0 && e.charge < .76, "avviamento a batteria: primaria staccata", e.volt, e.charge);
      i.starter[0] = false; i.rpm[0] = .7; el(e, i, 1); ok(e.mon && e.acm && !e.acp && e.volt == 28, "un generatore: monitor e 28 V", e.volt); i.inst = -1; el(e, i, .1); ok(e.acp, "INV NO.2 da' la primaria c.a."); i.inst = 1; el(e, i, .1); ok(e.acp, "INV NO.1");
      i.master_arm = true; el(e, i, .1); ok(!e.arm, "armamento: niente col carrello giu'"); i.handle_down = false; el(e, i, .1); ok(e.arm, "armamento: leva su, MASTER ARM, un generatore");
      i.gen[0] = -1; el(e, i, .1); i.gen[0] = 0; el(e, i, .1); ok(!e.mon && !e.arm && e.pri && !e.sec, "TRIP resta: via monitor, armamento e secondaria (carrello su)"); i.battery = 1; el(e, i, .1); ok(e.sec && !e.mon, "EMERG ridà la secondaria, non il monitor");
      i.gen[0] = 1; el(e, i, .1); i.gen[0] = 0; el(e, i, .1); ok(e.mon, "RESET"); i.rpm[0] = .49; el(e, i, .1); ok(e.mon, "isteresi 48-50%"); i.air[0] = 1; el(e, i, .1); ok(!e.mon, "AIR START ON stacca"); i.air[0] = 0; i.rpm[0] = .7; el(e, i, .1); ok(e.mon, "AUTO ricollega");
      i.rpm[0] = 0; i.battery = 0; e.charge = 1; el(e, i, 1100); ok(e.pri, "senza generatori 18 min: ancora corrente", e.charge); el(e, i, 120); ok(!e.pri && !e.bat, "oltre 20 min: scarica", e.charge); }
    // luci
    { ExtLights l; l.step(0, 1, -1, 1, true, true, false, true, 10); ok(l.nav == 1 && l.anti == 1 && l.form == ExtLights::DIM && l.landing == 0 && l.app[0] + l.app[1] + l.app[2] == 0, "EXT LTS: posizione, anticollisione, formazione DIM, niente faro");
      l.step(1, 1, 0, 0, true, true, true, false, 15); ok(l.landing == 1 && l.app[1] == ExtLights::DIM && l.app[0] == 0 && l.app[2] == 0, "EXT & LDG: faro; ambra attenuata"); l.step(-1, 1, 1, 1, true, true, true, false, 12); ok(l.nav + l.anti + l.form + l.landing == 0 && l.app[0] == 1, "OFF: resta la rossa (veloce), piena");
      l.step(-1, 1, 1, 1, true, true, true, false, 18); ok(l.app[2] == 1 && l.app[0] == 0, "lento: verde"); l.step(1, 1, 1, 1, false, true, true, true, 15); ok(l.nav + l.anti + l.form + l.landing + l.app[1] == 0, "senza secondaria e col peso a terra: tutto spento");
      // anticollisione: 90 lampi al minuto [MIL-L-6503H 3.3.1.3], alternati, fra 0 e 1, a qualunque passo
      for (const double dt : {.003, .02, .05}) { ExtLights b; int n[2] = {0, 0}; double lo[2] = {1, 1}, hi[2] = {0, 0}, was[2] = {1, 1}, both = 0, wide = 0;
          for (int i = 0; i < 60 / dt; i++) { b.step(0, 1, 0, 0, true, true, false, false, 10, dt); for (int k = 0; k < 2; k++) { const double v = b.beacon(k); n[k] += was[k] <= .5 && v > .5; was[k] = v; lo[k] = std::min(lo[k], v); hi[k] = std::max(hi[k], v); } both = std::max(both, std::min(was[0], was[1])); wide += was[0] > .5 ? dt / 90 : 0; }
          ok(std::abs(n[0] - 90) <= 1 && std::abs(n[1] - 90) <= 1, "anticollisione: 90 lampi al minuto", n[0], n[1]); ok(lo[0] < .001 && lo[1] < .001 && hi[0] > .94 && hi[1] > .94 && hi[0] <= 1, "da spenta a piena", hi[0], hi[1]);
          ok(both < .02 && std::fabs(wide - .146) < .01, "mai insieme, lampo di 0.15 s", both, wide); b.step(0, 0, 0, 0, true, true, false, false, 10, dt); ok(b.beacon(0) + b.beacon(1) == 0, "ANTI COLLISION OFF: spenta"); } }
    // porte
    { Doors q; q.set(true); const auto run = [&](const double (&h)[4], bool wow, double kt, double s) { for (int i = 0; i < s / .02; i++) { q.handles(h, wow, kt); q.step(.02); } };
      run({0, 1, 1, 1}, true, 0, 4); ok(q.d[0].pos == 0 && q.d[1].pos == .9 && q.d[2].pos == .9 && q.d[3].pos == .9, "maniglia destra davanti: chiude solo la sua porta");
      ok(q.pos() == .9, "per rumore e scuotimento vale la porta piu' aperta"); run({0, 0, 0, 0}, true, 0, 4); ok(q.pos() == 0, "tutte chiuse");
      run({0, 0, 1, 0}, false, 150, 4); ok(q.pos() == 0, "in volo la maniglia non apre"); run({0, 0, 1, 0}, true, 60, 4); ok(q.pos() == 0, "a terra a 60 kt nemmeno"); run({0, 0, 1, 0}, true, 5, 4); ok(q.d[2].pos == .9 && q.d[0].pos == 0, "quasi fermi si'");
      run({0, 0, 0, 0}, false, 120, 4); ok(q.d[2].pos == .9, "a 120 kt non si richiude [5-14]"); run({0, 0, 0, 0}, false, 80, 4); ok(q.d[2].pos == 0, "sotto 90 si'"); }
    { Wiper w; const auto cycles = [&](bool fast) { int n = 0; double was = w.phase; for (int i = 0; i < 6000; i++) { w.step(1, fast, true, .01); n += w.phase < was; was = w.phase; } return n; };
      const int f = cycles(true), s = cycles(false); ok(std::abs(f - 250) <= 1, "tergicristallo FAST: 250 cicli al minuto [1-39]", f); ok(std::abs(s - 125) <= 1, "SLOW: meta' [STIMA]", s);
      w.phase = 0; for (int i = 0; i < 15; i++) w.step(1, true, true, .01); const double at = w.pos(); ok(at > .5, "in corsa", at);
      w.step(0, true, true, .01); ok(w.pos() == at, "OFF: si ferma dov'e'"); w.step(-1, true, false, .01); ok(w.pos() == at, "senza barra primaria resta fermo");
      for (int i = 0; i < 100; i++) w.step(-1, false, true, .01); ok(w.pos() == 0, "PARK: a destra e fermo"); w.step(-1, true, true, .01); ok(w.pos() == 0, "PARK: non riparte"); }
    ok(door_ground(true, 9, 20) && door_ground(false, 1.2, 0) && !door_ground(false, 1.2, 40) && !door_ground(false, 300, 60), "porte: a terra anche fermo di pancia col carrello rotto, non in volo radente", 0);
    { Canopy c; c.toggle(true, 0); for (int i = 0; i < 74; i++) c.step(.02); ok(c.pos > .4 && c.pos < .5, "porte a meta' in 1.5 s", c.pos); for (int i = 0; i < 100; i++) c.step(.02); ok(c.pos == .9, "aperte in 3 s", c.pos);
      c.toggle(false, 120); ok(c.open, "a 120 KIAS non si chiudono"); c.toggle(false, 85); ok(!c.open, "a 85 KIAS si"); c.toggle(false, 85); ok(!c.open, "in volo non si aprono"); c.toggle(true, 40); ok(!c.open, "ne' in corsa a 40 kt"); }
    { CargoDoor c; c.toggle(false, 0); ok(!c.open, "portellone: in volo no"); c.toggle(true, 3); ok(!c.open, "ne' in rullaggio"); c.toggle(true, 0); for (int i = 0; i < 125; i++) c.step(true, 0, .02); ok(c.pos > .49 && c.pos < .51, "a meta' in 2.5 s", c.pos);
      for (int i = 0; i < 100; i++) c.step(true, 5, .02); ok(c.pos < .51, "l'aereo si muove: resta dov'e'", c.pos); for (int i = 0; i < 130; i++) c.step(true, 0, .02); ok(c.pos == 1, "aperto in 5 s", c.pos); c.toggle(true, 0); for (int i = 0; i < 260; i++) c.step(true, 0, .02); ok(c.pos == 0, "richiuso", c.pos); }
    { CargoDoor c; const auto run = [&](double s, double gs = 0) { for (int i = 0; i < s / .02; i++) c.step(true, gs, .02); };       // smontato per i lanci [TACMAN 10-98]
      c.remove(false, 0); c.remove(true, 3); ok(!c.off, "smontare: non in volo ne' in rullaggio"); c.remove(true, 0); run(5.1); ok(c.pos == 1 && !c.removed && c.leaf() == 1, "prima si apre"); run(4); run(20, 5); ok(!c.removed, "l'aereo si muove: il lavoro si ferma");
      run(6.2); ok(c.removed && c.pos == 1 && c.leaf() == 0, "smontato: 86 a 1, niente che sbatta"); c.toggle(true, 0); run(6); ok(c.pos == 1, "smontato non si chiude");
      c.remove(true, 0); run(5); c.toggle(true, 0); ok(c.removed && c.open, "durante il rimontaggio resta com'e'"); run(5.2); ok(!c.removed && c.pos == 1 && c.leaf() == 1, "rimontato, aperto"); c.toggle(true, 0); run(5.2); ok(c.pos == 0, "e si richiude");
      c.remove(true, 0); run(8); c.remove(true, 0); run(12); ok(!c.removed && c.work < .001 && c.pos == 1, "ripensamento a meta': resta montato e aperto"); CargoDoor q; q.strip(); ok(q.removed && q.pos == 1 && q.leaf() == 0, "gia' smontato alla partenza"); }
    { CargoOpen c; double lo = 0, hi = 0, up = 0, was = 0; for (int i = 0; i < 500; i++) { const double y = c.yaw(1, false, 1e6, .02); lo = std::min(lo, y); hi = std::max(hi, y); up += was <= 0 && y > 0; was = y; }
      ok(hi > 1900 && hi <= 2000 && lo < -1900 && up >= 19 && up <= 21, "portellone aperto in volo: imbardata alterna, 2 Hz", hi, up / 10); ok(c.yaw(1, true, 1e6, .02) == 0 && c.yaw(0, false, 1e6, .02) == 0, "a terra o chiuso: niente");
      ok(CargoOpen::shake(1, false, 150) == .05 && CargoOpen::shake(1, false, 75) == .0125 && CargoOpen::shake(1, true, 150) == 0 && CargoOpen::shake(0, false, 150) == 0 && CargoOpen::shake(1, false, 400) <= .15 + 1e-9, "scuotimento con la pressione dinamica, col tetto");
      int n = 0; unsigned r = 1; auto dice = [&] { r = r * 1103515245u + 12345u; return ((r >> 8) & 0xffff) / 65536.0; };
      for (int k = 0; k < 4000; k++) { CargoOpen q; for (int i = 0; i <= 400; i++) n += q.strike(1, false, i * .1, dice); } ok(n > 1880 && n < 2120, "flap da 0 a 40 in volo: danno in meta' dei casi, uno solo per volo", n / 4000.);
      auto sure = [] { return 0.0; }; CargoOpen q; bool any = false; for (int i = 0; i <= 40; i++) any |= q.strike(1, true, i, sure); ok(!any, "flap giu' a terra: niente"); for (int i = 40; i >= 0; i--) any |= q.strike(1, false, i, sure); ok(!any, "flap su in volo: niente");
      for (int i = 0; i <= 40; i++) any |= q.strike(0, false, i, sure); ok(!any, "portellone chiuso: niente"); }
    // strumenti minori e luci interne
    { auto go = [](Panel& p, const PanelIn& i, double s) { for (int k = 0; k < s / .02; k++) p.step(i, .02); }; const double D = 57.29577951308232;
      Panel p; PanelIn i; go(p, i, 1); ok(p.slip == 0 && p.gmax == 1 && p.gmin == 1 && p.cons + p.inst + p.flt + p.flood + p.high == 0 && p.dim == 1, "volo dritto: pallina al centro, luci spente");
      ok(std::fabs(p.oat - 85 / 110.) < 1e-9, "aria esterna 15 C", p.oat * 110 - 70); i.temp_c = -40; go(p, i, 200); ok(std::fabs(p.oat - 30 / 110.) < 1e-3, "aria esterna -40 C", p.oat * 110 - 70);
      i.f_right = -std::sin(7 / D); i.f_up = std::cos(7 / D); go(p, i, 3); ok(std::fabs(p.slip - .5) < 1e-3, "ala destra giu' di 7 gradi, senza virata: pallina a destra di mezza corsa", p.slip);
      i.f_right = 0; i.f_up = i.ny = 2; go(p, i, 3); ok(std::fabs(p.slip) < 1e-3 && p.gmax == 2, "virata coordinata a 60 gradi: al centro; massima 2 g", p.slip, p.gmax); i.f_right = 5; go(p, i, 3); ok(std::fabs(p.slip + 1) < 1e-3, "scarto a destra: fondo corsa a sinistra", p.slip); i.f_right = 0;
      i.ny = -.5; go(p, i, .1); i.ny = 1; go(p, i, .1); ok(p.gmax == 2 && p.gmin == -.5, "lancette di massima e minima restano", p.gmax, p.gmin); i.g_reset = true; go(p, i, .1); i.g_reset = false; ok(p.gmax == 1 && p.gmin == 1, "pulsante: tornano a 1 g");
      i.consoles = .6; i.instruments = .5; i.flt = 1; i.flood = 1; i.high = 1; i.r_consoles = .2; i.r_instr = .3; i.scomp = 1; go(p, i, 3); ok(std::fabs(p.cons - .6) + std::fabs(p.inst - .5) + std::fabs(p.flt - 1) + std::fabs(p.flood - .6) + std::fabs(p.high - 1) + std::fabs(p.rcons - .2) + std::fabs(p.rinst - .3) + std::fabs(p.scomp - 1) < 1e-3 && p.dim == Panel::CAUTION_DIM, "ogni manopola il suo circuito; FLOOD BRT segue CONSOLES");
      i.flood = -1; i.pri = false; go(p, i, 3); ok(p.flood < 1e-3 && p.high < 1e-3 && p.cons > .59 && p.aoa_flag, "senza primaria: riflettori spenti, console accese, bandierina AOA"); i.main = false; go(p, i, 3); ok(p.cons + p.inst + p.flt + p.rcons + p.rinst + p.scomp < 1e-3, "senza principale: tutto spento"); i.main = i.pri = true;
      i.wow = false; i.aoa = 18; go(p, i, .1); ok(p.idx[0] == 1 && p.idx[1] + p.idx[2] == 0, "indicatore: lenta"); i.aoa = 15; i.indexer = 0; go(p, i, .1); ok(p.idx[1] == Panel::DIM && p.idx[0] + p.idx[2] == 0, "giusta, attenuata"); i.aoa = 12; go(p, i, .1); ok(p.idx[2] > 0, "veloce"); i.wow = true; go(p, i, .1); ok(p.idx[0] + p.idx[1] + p.idx[2] == 0, "a terra spento");
      i.ralt_ft = 3000; go(p, i, .1); ok(!p.ralt_low && !p.ralt_flag && p.ralt > .5, "radar altimetro sopra l'indice", p.ralt); i.ralt_ft = 5; go(p, i, .1); ok(p.ralt_low, "sotto: spia LOW");
      { PanelIn t = i; t.ralt_ft = 0; t.ralt_knob = ralt_dial(50); go(p, t, .1); ok(p.ralt_low, "a terra, indice a 50 ft: LOW accesa"); t.ralt_test = true; go(p, t, 3);
        ok(std::fabs(p.ralt - ralt_dial(100)) < 1e-3 && !p.ralt_low, "PUSH TO TEST: 100 ft e LOW spenta [7-2]", p.ralt / ralt_dial(100) * 100);
        t.ralt_test = false; go(p, t, .02); ok(!p.ralt_low && p.ralt > t.ralt_knob, "rilasciato: la lancetta torna, LOW ancora spenta"); go(p, t, 3); ok(p.ralt_low && p.ralt < 1e-3, "passata sotto i 50 ft: LOW accesa"); }
      { Panel q; PanelIn t; t.ralt_warm = false; t.ralt_test = true; go(q, t, 5); ok(q.ralt_flag && q.ralt == 0, "PUSH TO TEST a freddo: niente"); }
      i.ralt_knob = 0; go(p, i, .1); ok(p.ralt_flag && !p.ralt_low && p.ralt == 0, "OFF: bandierina, lancetta coperta");
      i.acp = false; go(p, i, .1); ok(p.adi_flag, "senza c.a. primaria: bandierina dell'orizzonte"); i.acp = true; go(p, i, .1); ok(!p.adi_flag, "torna");
      go(p, i, 5); ok(std::fabs(p.amp * 400 - 30) < .5, "amperometro, due generatori: 30 A", p.amp * 400); i.gen[1] = false; i.hyd_pump = i.flir = true; go(p, i, 5); ok(std::fabs(p.amp * 400 - 230) < .5, "uno solo con pompa e FLIR", p.amp * 400); i.am_sel = 0; go(p, i, 5); ok(p.amp < 1e-3, "AM SEL su R fermo: zero");
      i.fuel_lb = 1623; go(p, i, 10); ok(std::fabs(p.fuel - 1750) < 1, "pieno: 1750 lb indicate", p.fuel); i.gage_sel = 0; go(p, i, 10); ok(p.fuel == 248, "FEED", p.fuel); i.gage_sel = 1; i.ctr_ext_lb = 900; go(p, i, 10); ok(p.fuel == 900, "CTR EXT", p.fuel); i.gage_test = true; go(p, i, 1); ok(std::fabs(p.fuel - 500) < 10, "TEST: scende di 400 lb/s", p.fuel); }
    ok(ground_shake(15, 0) == 0 && ground_shake(80, 0) == .1 && std::fabs(ground_shake(0, 1) - .05) < 1e-9 && ffb_factor(0) == .15 && ffb_factor(250) == 1 && ffb_factor(400) == 1, "vibrazione a terra, durezza della barra");
    // appoggio, vibrazione, pioggia
    {   GearTouch g; const double up[3] = {0, 0, 0}, main[3] = {0, .1, .1}, all[3] = {.1, .1, .1}, old[3] = {.3, .3, .3};
        const auto go = [&](const double* c, double agl, double sink, double s, bool calls = true) { double h = 0; for (int n = 0; n < std::lround(s / .006); n++) { if (calls) for (int i = 0; i < 3; i++) g.called(i); h = std::max(h, g.step(c, agl, sink, .006)); } return h; };
        ok(go(all, 1.9, 0, 2) == 0 && g.count == 0 && g.any(), "partenza a terra: nessun appoggio");
        go(old, 1.9, -2, 1, false); ok(!g.any(), "staccata: DCS non chiama piu', la compressione vecchia non conta"); go(up, 10, 3.05, 1);
        const double h = go(main, 1.9, 3.05, .02); ok(std::fabs(h - .532) < .001 && g.count == 2, "600 ft/min: due gambe, forza", h, g.count);
        go(main, 1.9, .1, .5); go(all, 1.9, .1, .1); ok(g.count == 3 && g.force < .05, "poi il ruotino, piano", g.count, g.force);
        go(up, 2.1, 0, .1); go(all, 1.9, 0, .1); ok(g.count == 3, "gamba scarica per un decimo: non e' un appoggio"); go(up, 2.4, 0, .5); ok(go(all, 1.9, 9, .1) == 1 && g.count == 6, "rimbalzo, oltre il progetto: forza 1", g.count);
        Vibration v; const auto total = [&](double hit, double shots, double guns, double s) { double t = 0; for (int n = 0; n < std::lround(s / .006); n++) { v.step(n ? 0 : hit, shots, .006); t = std::max(t, v.total(.007, guns)); } return t; };
        const double cruise = Vibration::engine(.995, .6, 1) * 2, idle = Vibration::engine(.65, .1, 1) * 2, mil = Vibration::engine(1.01, 1, 1) * 2;
        ok(idle < .0025 && cruise < .008 && mil < .0105, "eliche sane: minimo, militare", idle, mil); ok(Vibration::engine(1, 1, .3) > 4 * Vibration::engine(1, 1, 1) && Vibration::engine(0, 0, 0) == 0, "rovinata: oltre 4 volte; ferma: niente");
        ok(total(0, 12, 0, .1) == .007, "conta dei razzi rimasta dalla missione di prima: nessun colpo"); const double rk = total(0, 13, 0, .1); total(0, 13, 0, 1); ok(rk > .05 && rk < .06 && total(0, 13, 0, .1) < .0071, "un razzo, poi niente", rk);
        const double gun = total(0, 13, 1, 1), pods = total(0, 13, 6.4, 1); ok(gun > .03 && gun < .035 && pods < .08, "M60C; con due SUU-11", gun, pods);
        const double t1 = total(.53, 13, 0, .1); total(0, 13, 0, 2); const double t2 = total(1, 13, 0, .1); ok(t1 > .12 && t1 < .145 && t2 < .26, "appoggio a 600 ft/min e al progetto", t1, t2); ok(total(1, 14, 50, .1) <= Vibration::MAX, "mai oltre il massimo");
        ok(rain_on_glass(-1, 20) == 0 && rain_on_glass(NAN, 20) == 0 && rain_on_glass(5, 20) == 1 && rain_on_glass(.4, 20) == .4 && rain_on_glass(.4, -5) == 0, "pioggia: non valida, fuori scala, neve");
        RainFeed r; const bool none = r.step(1) == 0, took = r.say(.6) && !r.say(-1) && !r.say(NAN); const double soon = r.step(.5), late = (r.say(-1), r.step(2)); ok(none && took && soon == .6 && late == 0 && r.say(.3) && r.step(.1) == .3, "pioggia: un dato mancante regge, poi smette e riparte", soon, late); }
    // bussola AN/ASN-75 [7-1]: declinazione 5 E, latitudine 45
    { Compass c; CompassIn i; const auto go = [&](double s) { for (int n = 0; n < std::lround(s / .02); n++) c.step(i, .02); }; const auto deg = [&] { return c.hdg / D2R; }; const auto err = [&] { return wrap_pi(c.hdg - i.grid + i.var) / D2R; };
      i.grid = 90 * D2R; go(5); ok(std::fabs(deg() - 90) < 1e-9 && c.ann == 0, "senza declinazione: prua della griglia", deg());
      i.var = 5 * D2R; i.lat = 45 * D2R; i.known = true; go(.02); ok(std::fabs(deg() - 85) < .01, "arriva la declinazione, 5 E: 090 griglia = 085 magnetica, subito", deg());
      go(600); ok(std::fabs(err()) < .05, "SLAVED: resta in pari con la rotazione terrestre", err()); i.grid = -30 * D2R; go(.02); ok(std::fabs(deg() - 325) < .1, "virata: la rosa segue il giroscopio, senza ritardo", deg());
      i.slaved = false; go(3600); ok(std::fabs(err() + 15.041 * std::sin(45 * D2R)) < .1 && c.ann == 0, "FREE per un'ora a 45 N: cala di 10.6 gradi, annunciatore fermo", err());
      i.slaved = true; const double e0 = err(); go(120); ok(std::fabs(err() - e0 - 5 + .35) < .02 && c.ann == -1, "di nuovo SLAVED: 2.5 gradi al minuto (meno 0.18 della Terra), indice sul punto", err() - e0); go(300); ok(std::fabs(err()) < .05 && std::fabs(c.ann) < .05, "poi si ferma in pari", err());
      i.set = 1; go(2); i.set = 0; ok(std::fabs(err() + 10) < .3 && c.ann < 0, "PUSH TO SET verso +: la prua cala di 10 gradi in 2 s", err()); i.set = -1; go(2); i.set = 0; ok(std::fabs(err()) < .3, "verso il punto, dove sta l'indice: torna in pari", err());
      i.power = false; double was = deg(); i.grid += 20 * D2R; go(10); ok(deg() == was && c.ann == 0, "senza c.a. primaria: rosa ferma"); i.power = true; go(.02); ok(std::fabs(err()) < .1, "corrente dopo 10 s: il giroscopio gira ancora, rosa giusta", err());
      i.power = false; was = deg(); i.grid += 20 * D2R; go(90); i.power = true; go(.02); ok(std::fabs(deg() - was) < .01 && std::fabs(err() + 20) < .3, "dopo 90 s e una virata: riferimento perso, 20 gradi d'errore", err());
      i.ok = false; was = deg(); i.grid = 120 * D2R; go(60); ok(deg() == was, "centralina guasta: rosa ferma"); i.ok = true; go(.02); ok(std::fabs(deg() - 115) < .1, "riparata: allineata", deg()); }
    // bussola a liquido contro le formule di E. Williams: virata coordinata e accelerazione, inclinazione 60
    { double w1 = 0, w2 = 0, n1 = 0, a1 = 0, a3 = 0; const double mu = 60 * D2R;
      for (int h = 0; h < 360; h += 15) for (int k = -25; k <= 25; k += 5) {
          const double H = h * D2R, b = k * D2R; WetIn i; i.mag = H; i.dip = mu; i.bank = b;
          const double got = WetCompass::steady(i, 0, 0), want = std::atan2(std::sin(H) * std::cos(b) - std::tan(mu) * std::sin(b), std::cos(H));      // la verticale apparente e' quella dell'aereo
          w1 = std::max(w1, std::fabs(wrap_pi(got - want))); if (h == 0 && k == 15) n1 = got / D2R;
          const double a = k * .01, l = std::atan(a); i.bank = 0; const double g2 = WetCompass::steady(i, -a, 0), t2 = std::atan2(std::sin(H), std::cos(H) * std::cos(l) + std::tan(mu) * std::sin(l));
          w2 = std::max(w2, std::fabs(wrap_pi(g2 - t2))); if (k == 10) { if (h == 90) a1 = g2 / D2R; if (h == 0) a3 = g2 / D2R; } }
      ok(w1 < 1e-9, "virata coordinata, 24 prue x 11 inclinazioni: uguale alla formula", w1); ok(n1 < -20, "a nord, virata a destra di 15 gradi: segna verso ovest (ritardo)", n1);
      ok(w2 < 1e-9, "accelerazione +-0.25 g: uguale alla formula", w2); ok(a1 < 85 && std::fabs(a3) < 1e-9, "accelerando a est segna verso nord, a nord niente errore", a1, a3);
      WetCompass c; WetIn i; i.dip = mu; i.mag = 1; const auto go = [&](double s) { for (int n = 0; n < std::lround(s / .02); n++) c.step(i, .02); }; go(1); ok(std::fabs(c.hdg - 1) < 1e-9, "volo livellato: prua magnetica giusta");
      i.fx = .1; go(30); const double e1 = c.dev / D2R; i.fx = 0; go(30); ok(e1 < -3 && std::fabs(c.dev) < 1e-3, "0.1 g per 30 s, poi velocita' costante: errore e ritorno", e1, c.dev);
      bool fine = true; for (int n = 0; n < 200000; n++) { i.mag = n * .001; i.pitch = 1.5 * std::sin(n * .003); i.bank = n * .002; i.fx = 2 * std::sin(n * .01); i.fy = 3 * std::cos(n * .007); i.fz = 4 * std::sin(n * .005); c.step(i, .02); fine = fine && std::isfinite(c.hdg) && c.hdg >= 0 && c.hdg < 2 * PI + 1e-9; } ok(fine, "acrobazia qualunque: sempre un numero fra 0 e 360"); }
    printf("SISTEMI: errori %d\n", bad); return bad != 0;
}
