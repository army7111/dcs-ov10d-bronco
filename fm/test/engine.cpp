// Prova di inversione e calo di giri, calore (freni, turbina, motorino), blocchi di passo piatto e FUEL SHUT-OFF (non serve DCS)
#include <cstdio>
#include <functional>
#include "../src/ov10_core.h"
#include "../src/ov10_heat.h"
using namespace ov10;
static int bad = 0;
static void ok(bool c, const char* t, double a = 0, double b = 0) { printf("%s  %-92s %10.2f %10.2f\n", c ? "ok  " : "ERR ", t, a, b); if (!c) bad++; }
static const Vec CG(0.03, 0, -0.05);
#ifdef OV10_VARIANT_A
const bool IS_A = true;
#else
const bool IS_A = false;
#endif

struct Roll { double kt = 100, degc = 15, wind = 0, push = 1, gate = 1e9, fix_at = 1e9, lb = 11000, brake = 15000; bool to_land = true, hold = false; double T = 12, alt = 0; };      // push: s per portare la leva da GROUND START a fondo; fix_at: rimedio
struct Seen { double rpm = 9, tit = 0, torque = 0, over = 0, feet = 0, end_rpm = 0, dose = 0; bool on = false; };      // over: s oltre 1125 C
static Seen roll(const Roll& r) {
    Model m; m.c.ground = true; m.gear = 1; for (int k = 0; k < 2; k++) { m.c.to_land[k] = r.to_land; m.set_running(k, true); }
    Env e; e.p = 101325 * std::pow(1 - r.alt / 145442.0, 5.2559); e.t = r.degc + 273.15; e.rho = e.p / 287.053 / e.t;
    const double dt = .01, kg = r.lb * LB; double V = r.kt * KT / std::sqrt(e.rho / RHO0), x = 0; Seen s; HotSection h;
    for (int i = 0; i < 300; i++) m.step(Vec(V + r.wind * KT, 0, 0), Vec(), CG, e, dt);
    double lever = 0;
    for (double t = 0; t < r.T; t += dt) {
        const bool rv = t < r.fix_at; const double kias = (V + r.wind * KT) * std::sqrt(e.rho / RHO0) / KT;
        lever = rv && kias <= r.gate ? std::min(lever + dt / std::max(r.push, .01), 1.0) : 0;
        m.c.reverse = true; m.c.throttle[0] = m.c.throttle[1] = lever;
        const Result f = m.step(Vec(V + r.wind * KT, 0, 0), Vec(), CG, e, dt);
        if (!r.hold) { const double N = std::max(kg * 9.81 + f.F.z, 0.0); V = std::max(0.0, V + (f.F.x - .025 * N - (V > .5 ? std::min(r.brake, .5 * N) : 0)) / kg * dt); x += V * dt; }
        const Engine& g = m.e[0]; s.rpm = std::min(s.rpm, g.rpm); s.tit = std::max(s.tit, g.egt); s.torque = std::max(s.torque, g.torque_ind); s.over += g.egt > 1125 ? dt : 0; h.step(g.egt, g.running, g.lit, dt);
    }
    s.on = m.e[0].running; s.end_rpm = m.e[0].rpm; s.feet = x / .3048; s.dose = h.dose; return s;
}
static void still(Model& m, double s, double V = 0) { Env e; for (int i = 0; i < std::lround(s / .02); i++) m.step(Vec(V, 0, 0), Vec(), CG, e, .02); }
static Model parked(bool run) { Model m; m.c.ground = true; m.gear = 1; for (int k = 0; k < 2; k++) { m.c.to_land[k] = false; m.c.condition[k] = run; m.c.shut[k] = !run; m.set_running(k, run); } return m; }

int main() {
    printf("== PROGRAMMA DEI GIRI IN INVERSIONE [ND fig. 1-9]\n");
    const double PLA[] = {0, 4, 7, 9, 11.5, 12.5, 13.5, 17}, NF[] = {100.3, 100, 96, 90, 80, 70, 65, 65}; double worst = 0;
    for (int i = 0; i < 8; i++) worst = std::max(worst, std::fabs(100 * eng::usg_reverse(false, 1 - PLA[i] / 17) - NF[i]));
    ok(worst < 1, "NORMAL FLIGHT: scarto massimo sulla curva, punti di giri", worst); ok(eng::usg_reverse(true, 0) == .96 && eng::usg_reverse(true, 1) > 1, "T.O./LAND: 96% a GROUND START, 100.0-100.5 a fondo", eng::usg_reverse(true, 1) * 100);
    printf("== EQUILIBRIO [ND 1-62, 1-28]\n");
    { Model m = parked(true); m.c.to_land[0] = m.c.to_land[1] = true; still(m, 5); m.c.reverse = true; m.c.throttle[0] = m.c.throttle[1] = 1; still(m, 20); const Engine& g = m.e[0];
      ok(g.rpm > .995 && g.rpm < 1.01, "da fermo a fondo: giri %, coppia", g.rpm * 100, g.torque_ind); if (!IS_A) ok(g.torque_ind < 2300 && g.egt < 1000, "coppia sotto 2300 lb*ft e TIT sotto 999 C (regime ammesso)", g.torque_ind, g.egt);
      const double t0 = g.thrust; Env e; for (int i = 0; i < 500; i++) m.step(Vec(80 * KT, 0, 0), Vec(), CG, e, .02); ok(m.e[0].thrust < 1.25 * t0, "a 80 nodi frena di piu' che da fermo, N", t0, m.e[0].thrust);
      m.c.throttle[0] = m.c.throttle[1] = .5; still(m, 10); ok(m.e[0].thrust > .75 * t0 && m.e[0].thrust < .3 * t0, "mezza corsa: circa meta' spinta, N", m.e[0].thrust); }
    printf("== IMPIEGO CORRETTO: T.O./LAND, inversione sotto i 100 KIAS (75 oltre 37.8 C) [ND 1-62]: minimo dei giri, TIT massima\n");
    const struct { const char* t; Roll r; } GOOD[] = {{"15 C, contatto a 95 KIAS", {95, 15}}, {"15 C, contatto a 115, leva a fondo da 100", {115, 15, 0, 1, 100}}, {"37 C, contatto a 110, leva a fondo da 100", {110, 37, 0, 1, 100}}, {"45 C, contatto a 100, leva a fondo da 75", {100, 45, 0, 1, 75}},
                                                      {"15 C, vento di prua 20 nodi, 14000 lb", {110, 15, 20, 1, 100, 1e9, 14000}}, {"15 C, leva a fondo di colpo", {100, 15, 0, 0}}};
    for (auto& g : GOOD) { const Seen s = roll(g.r); ok(s.on && s.rpm > .925 && s.tit < HotSection::SAFE && s.dose == 0, g.t, s.rpm * 100, s.tit); }
    // il limite di velocita' non dipende dalla quota, e i diagrammi con FULL REVERSE THRUST vanno da 0 a 5000 ft [ND 1-62, fig. 11-57]
    { double lo = 9, hot = 0; bool on = true; for (double ft : {0., 1000., 2000., 3000., 4000., 5000.}) for (double c : {-15., 15., 28., 37.8, 45.}) for (double push : {0., 1.}) for (double lb : {9500., 14000.}) { Roll r; r.kt = c > 37.8 ? 75 : 100; r.degc = c; r.alt = ft; r.push = push; r.lb = lb; const Seen s = roll(r); lo = std::min(lo, s.rpm); hot = std::max(hot, s.tit); on = on && s.on; }
      ok(on && lo > .925 && hot < HotSection::SAFE, "da 0 a 5000 ft, da -15 a 45 C, 9500 e 14000 lb: il caso peggiore", lo * 100, hot); }
    if (!IS_A) {
        printf("== CALO DI GIRI [ND 1-20, 3-15]: minimo dei giri, TIT massima\n");
        Roll r; r.to_land = false; r.kt = 100; r.push = 0; Seen a = roll(r); ok(!a.on && a.rpm < .5 && a.tit > 1125, "NORMAL FLIGHT, leva a fondo di colpo a 100 nodi: si pianta e si spegne", a.rpm * 100, a.tit);
        r.fix_at = 2; Seen c = roll(r); ok(c.on && c.end_rpm > .6 && c.dose < 1, "lo stesso, ma leve a GROUND START dopo 2 s: si salva, giri finali e TIT", c.end_rpm * 100, c.tit); r.fix_at = 1e9;
        r.kt = 80; Seen b = roll(r); ok(b.tit > 1125 && b.over > 1 && b.on, "a 80 nodi: arranca, spia di sovratemperatura, si riprende da se' rallentando", b.tit, b.over); ok(b.dose < 1, "una volta sola non lascia danni: dose", b.dose);
        r.wind = 15; Seen g = roll(r); ok(g.tit > b.tit || !g.on, "col vento di prua va peggio [ND 3-15]", b.tit, g.tit);
        r = Roll(); r.to_land = false; r.kt = 80; r.push = 4; Seen f = roll(r); ok(f.on && f.tit < 1100, "NORMAL FLIGHT a 80 nodi, leva portata indietro in 4 s: regge", f.rpm * 100, f.tit);
        // rullaggio in NORMAL FLIGHT: il manuale lo ammette, sorvegliando la TIT [ND 3-15]: niente motori spenti
        r = Roll(); r.to_land = false; r.kt = 20; r.push = 0; Seen d = roll(r); ok(d.on && d.tit < 1125, "rullaggio a 20 nodi, 15 C, leva a fondo di colpo: regge senza spia, giri e TIT", d.rpm * 100, d.tit);
        r.degc = 30; d = roll(r); ok(d.on, "lo stesso a 30 C: regge, TIT e secondi oltre 1125", d.tit, d.over); r.degc = 40; r.push = 1; d = roll(r); ok(d.on, "a 40 C con la leva a fondo in 1 s: regge, TIT e secondi oltre 1125", d.tit, d.over);
        r = Roll(); r.hold = true; r.kt = 125; r.degc = 37; r.alt = 5000; Seen h = roll(r); ok(h.rpm < .9 && h.tit > 1125, "T.O./LAND tenuta a fondo a 125 nodi, 5000 ft e 37 C: cala anche cosi' [ND 1-20]", h.rpm * 100, h.tit);
        r = Roll(); r.hold = true; Seen i = roll(r); ok(i.rpm > .925 && i.tit < 1115, "e a 100 nodi, giornata standard, tiene per sempre", i.rpm * 100, i.tit);
    }
    printf("== PASSO NULLO E ARRESTO\n");
    { Model m = parked(true); m.c.to_land[0] = m.c.to_land[1] = true; still(m, 5); m.c.reverse = true; m.c.throttle[0] = m.c.throttle[1] = 1; still(m, 10); const double t0 = m.e[0].thrust; Env e; m.step(Vec(), Vec(), CG, e, 0); ok(std::fabs(m.e[0].thrust - t0) < 50, "passo da 0 s: l'inversione non sparisce, N", t0, m.e[0].thrust);
      m = parked(true); m.c.to_land[0] = m.c.to_land[1] = true; still(m, 5); double push = 0, jump = 0, last = m.out.F.x; for (int k = 0; k < 2; k++) { m.c.condition[k] = false; m.c.shut[k] = m.c.props[k] = true; } for (int i = 0; i < 2000; i++) { still(m, .02); push += m.out.F.x * .02; jump = std::max(jump, std::fabs(m.out.F.x - last)); last = m.out.F.x; }
      ok(push > -2500 && jump < 400, "arresto da tasto in T.O./LAND: nessuna spinta all'indietro, N*s e salto N", push, jump); }
    printf("== UNA LEVA SOLA IN INVERSIONE [ND 3-14, 5-7]\n");
    { Model m = parked(true); m.c.to_land[0] = m.c.to_land[1] = true; still(m, 5, 30); m.c.rev_side[0] = true; m.c.throttle[0] = 1; still(m, 10, 30); const Result r = m.out;
      ok(m.e[0].thrust < -2000 && m.e[1].thrust > -1500 && r.M.z < -5000, "sinistra: spinta N e imbardata verso sinistra N*m", m.e[0].thrust, r.M.z); ok(m.gate[0] && !m.gate[1] && m.past_gate, "un fermo per leva");
      m = parked(true); m.c.ground = false; m.c.rev_side[1] = true; still(m, 5, 60); ok(m.e[1].thrust > -1500 && !m.gate[1], "chiesta in volo non fa niente", m.e[1].thrust); }
    printf("== PASSI ENORMI: niente numeri impazziti\n");
    { Model m = parked(true); m.c.reverse = true; m.c.throttle[0] = m.c.throttle[1] = 1; Env e; bool f = true; for (int i = 0; i < 20; i++) { m.step(Vec(i * 5, 0, 0), Vec(), CG, e, i % 2 ? 1000.0 : .3); f = f && std::isfinite(m.e[0].thrust) && std::isfinite(m.e[0].egt) && m.e[0].rpm >= 0 && m.e[0].rpm < 1.1; } ok(f, "20 passi da 0.3 a 1000 s fino a 95 m/s"); }

    printf("== FRENI: temperatura C, efficacia\n");
    // corsa coi freni: quota di carico 0.4 per ruota principale
    const auto stop = [](Brake& b, double lb, double kt, bool reverse, double cmd = 1) {
        Model m = parked(true); m.c.to_land[0] = m.c.to_land[1] = true; m.c.reverse = reverse; Env e; double V = kt * KT, x = 0, t = 0; const double kg = lb * LB, dt = .01;
        for (; V > .3 && t < 120; t += dt) { m.c.throttle[0] = m.c.throttle[1] = reverse && V < 100 * KT ? 1 : 0; const Result r = m.step(Vec(V, 0, 0), Vec(), CG, e, dt); const double N = std::max(kg * 9.81 + r.F.z, 0.0) * .4;
            const double F = std::min(cmd * Brake::TORQUE / Brake::RADIUS * b.fade(), Brake::GRIP * N); b.step(cmd, N, V, 15, dt); V += (r.F.x - .05 * N * 1.25 - 2 * F) / kg * dt; x += V * dt; }
        return x / .3048; };
    { Brake b; stop(b, 13000, 60, false); ok(b.t < 300 && b.fade() == 1, "13000 lb da 60 nodi, solo freni [ND 3-14: consigliato]", b.t, b.fade()); }
    { Brake b; stop(b, 11000, 100, true); ok(b.fade() == 1, "11000 lb da 100 nodi con inversione: atterraggio normale", b.t, b.fade()); }
    { Brake b, c; const double n = stop(c, 13000, 60, false); stop(b, 14000, 120, false); const double t1 = b.t, f1 = b.fade(); ok(f1 < .85 && f1 > .4, "14000 lb da 120 nodi, solo freni: calano", t1, f1);
      const double again = stop(b, 13000, 60, false); ok(again > 1.1 * n, "e la frenata dopo e' piu' lunga, piedi", n, again); for (int i = 0; i < 60 * 20; i++) b.step(0, 0, 5, 15, 1); ok(b.fade() == 1 && b.t < 300, "dopo 20 minuti di rullaggio e' tornata", b.t); }
    { Brake b; for (int i = 0; i < 100000; i++) b.step(1, 20000, 0, 15, .01); ok(std::fabs(b.t - 15) < .1, "freno di stazionamento da fermo: non scalda", b.t); for (int i = 0; i < 60000; i++) b.step(.04, 20000, 8, 15, .01); ok(b.fade() == 1, "10 minuti di rullaggio a 15 nodi frenando la spinta del minimo, 1100 N", b.t, b.fade()); }

    printf("== TURBINA E MOTORINO\n");
    { HotSection h; for (int i = 0; i < 36000; i++) h.step(1108, true, true, .1); ok(h.dose == 0 && h.left() == 1, "un'ora a potenza militare, 1108 C", h.dose); for (int i = 0; i < 600; i++) h.step(1129, true, true, .1); ok(std::fabs(h.dose - 1) < .01 && h.left() > .999, "un minuto a 1129 C: limite del manuale", h.dose, h.left());
      for (int i = 0; i < 300; i++) h.step(1230, true, true, .1); ok(h.left() < .8 && h.left() > .4, "altri 30 s a 1230 C: potenza persa", h.dose, h.left()); }
    { Model m = parked(false); HotSection h; StarterHeat s; Env e; m.start(0); double pk = 0; for (int i = 0; i < 3000; i++) { if (m.e[0].rpm > .1) { m.c.condition[0] = true; m.c.shut[0] = false; } m.step(Vec(), Vec(), CG, e, .02); h.step(m.e[0].egt, m.e[0].running, m.e[0].lit, .02); s.step(m.e[0].starter, .02); pk = std::max(pk, m.e[0].egt); }
      ok(m.e[0].running && h.dose == 0 && !s.burnt, "avviamento regolare: nessuna dose; secondi di motorino", h.dose, s.on); ok(m.e[0].lock && m.e[0].thrust < 200, "resta sui blocchi di passo piatto, spinta N", m.e[0].thrust);
      m.c.throttle[0] = .4; still(m, 8); ok(m.e[0].rpm > 1.0 && m.e[0].rpm < 1.05 && m.e[0].thrust < 300, "manetta avanti sui blocchi: regolatore di fuorigiri, niente spinta [ND 1-17: 103.8-104.3%]", m.e[0].rpm * 100, m.e[0].thrust);
      m.c.throttle[0] = .3; m.c.reverse = true; still(m, .6); m.c.reverse = false; m.c.throttle[0] = .4; still(m, 8); ok(!m.e[0].lock && m.e[0].thrust > 1000, "leva un momento in inversione: sbloccata, spinta N [ND 1-19]", m.e[0].thrust); }
    { StarterHeat s; int n = 0; const double rest[] = {60, 120, 600}; for (int k = 0; k < 4; k++) { for (int i = 0; i < 150; i++) n += s.step(true, .1); if (k < 3) for (int i = 0; i < rest[k] * 10; i++) s.step(false, .1); } ok(!n, "quattro prove da 15 s con le pause giuste [ND 1-59]", s.on); for (int i = 0; i < 1300; i++) n += s.step(true, .1); ok(n == 1 && s.burnt, "due minuti di fila: bruciato, una volta sola", n);
      Model m = parked(false); m.h.starter[0] = false; ok(!m.start(0) && m.start(1), "e il motore non si avvia piu', l'altro si'"); }

    printf("== FUEL SHUT-OFF, BANDIERA E BLOCCHI [ND 1-19, 1-20, 3-8, 3-16, 3-28, 5-4]\n");
    { Model m = parked(true); m.c.condition[0] = m.c.condition[1] = false; m.c.shut[0] = m.c.shut[1] = true; m.c.reverse = true; m.c.throttle[0] = m.c.throttle[1] = 1; double t = 0; while (m.e[0].rpm > 0 && t < 90) { still(m, .1); t += .1; }
      ok(t > 5 && t < 40, "arresto regolare, leva in FULL REVERSE fino a eliche ferme: secondi, passo", t, m.e[0].pitch); m.c.reverse = false; m.c.throttle[0] = m.c.throttle[1] = 0; still(m, 5); ok(m.e[0].lock && m.e[0].feather == 0, "poi GROUND IDLE: pale sui blocchi", m.e[0].feather); }
    { Model m = parked(true); m.c.condition[0] = false; m.c.shut[0] = true; still(m, 60); ok(m.e[0].rpm == 0 && !m.e[0].lock && m.e[0].feather > .9, "FUEL SHUT-OFF senza inversione: le molle la portano quasi in bandiera", m.e[0].feather);
      m.start(0); double pk = 0, up = 0; HotSection h; for (int i = 0; i < 1500; i++) { if (m.e[0].rpm > .1) { m.c.condition[0] = true; m.c.shut[0] = false; } still(m, .02); pk = std::max(pk, m.e[0].egt); up = std::max(up, m.e[0].rpm); h.step(m.e[0].egt, m.e[0].running, m.e[0].lit, .02); }
      ok(!m.e[0].running && up < .5 && pk > 815, "avviamento con l'elica in bandiera: appeso e troppo caldo", up * 100, pk); ok(h.dose < 1.5, "trenta secondi cosi' non rompono ancora niente: dose, potenza", h.dose, h.left());
      m.c.condition[0] = false; m.c.shut[0] = true; m.abort(0); still(m, 60); ok(m.e[0].rpm < .01, "leva su FUEL SHUT-OFF e ABORT: si ferma");
      m.c.air_start[0] = -1; m.c.reverse = true; m.c.throttle[0] = 1; still(m, 5); ok(m.e[0].pitch < -.9 && m.e[0].feather == 0, "CRANK con la leva in FULL REVERSE: passo tutto inverso", m.e[0].pitch); m.c.air_start[0] = 0; m.c.reverse = false; m.c.throttle[0] = 0; still(m, 5); ok(m.e[0].lock, "leva avanti: sui blocchi");
      m.start(0); for (int i = 0; i < 2000; i++) { if (m.e[0].rpm > .1) { m.c.condition[0] = true; m.c.shut[0] = false; } still(m, .02); } ok(m.e[0].running, "e adesso si avvia", m.e[0].rpm * 100);
      m.c.condition[0] = false; m.c.shut[0] = false; still(m, 30); ok(m.e[0].feather == 0 && m.e[0].rpm < .3, "FEATHER con le pale ancora sui blocchi: non va in bandiera [ND 5-4]", m.e[0].feather, m.e[0].rpm * 100); }
    { Model a = parked(true); a.c.ground = false; a.c.to_land[1] = true; a.c.throttle[0] = a.c.throttle[1] = 1; still(a, 20, 65); Model b = a; a.c.condition[1] = b.c.condition[1] = false; a.c.shut[1] = true; still(a, 3, 65); still(b, 3, 65);
      ok(b.e[1].feather == 1 && b.e[1].rpm < .05, "in volo FEATHER & FUEL SHUT-OFF: ferma in bandiera, resistenza N", b.e[1].feather, b.e[1].thrust); ok(a.e[1].feather < .8 && a.e[1].thrust < b.e[1].thrust, "in volo FUEL SHUT-OFF: la tiene l'NTS, piu' resistenza N", a.e[1].feather, a.e[1].thrust);
      still(a, 27, 65); ok(a.e[1].rpm < .4, "e i giri sotto il 40% in 30 s [ND 3-28]", a.e[1].rpm * 100); a.c.condition[1] = true; a.c.shut[1] = false; a.c.air_start[1] = 1; still(a, 40, 65); ok(a.e[1].running && !a.e[1].lock, "riaccesa con AIR START", a.e[1].rpm * 100); }
    printf("MOTORI: errori %d\n", bad); return bad != 0;
}
