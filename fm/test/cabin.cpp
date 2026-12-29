// Prova degli impianti dell'abitacolo (ov10_systems.h) e di cio' che nel nucleo dipende dalla corrente (non serve DCS)
#include <cstdio>
#include "../src/ov10_core.h"
#include "../src/ov10_electric.h"
#include "../src/ov10_systems.h"
using namespace ov10;
static int bad = 0;
static void ok(bool c, const char* t, double a = 0, double b = 0) { printf("%s  %-78s %10.2f %10.2f\n", c ? "ok  " : "ERR ", t, a, b); if (!c) bad++; }
struct Tanks {                                                   // serbatoi L, CTR, R e interni, in libbre
    AuxFuel a; double q[3], in, burn = 0; bool on[3], has[3];
    Tanks(double l, double c, double r, double i) : q{l * LB, c * LB, r * LB}, in(i * LB), on{true, true, true}, has{l > 0, c > 0, r > 0} {}
    double sum() const { return (q[0] + q[1] + q[2] + in) / LB; }
    void run(double s, bool pri = true, bool automatic = false) {
        for (int n = 0; n < std::lround(s / .02); n++) { in -= burn * LB / 3600 * .02; a.step(on, has, q, 1622.3 * LB - in, pri, automatic, .02); for (int k = 0; k < 3; k++) { q[k] -= a.moved[k]; in += a.moved[k]; } }
    }
};
int main() {
    { Tanks t(600, 1000, 600, 300); const double s = t.sum(); t.run(60); ok(std::fabs(t.in / LB - 300 - 3 * 735 / 60.) < .1 && std::fabs(t.sum() - s) < 1e-6, "tre pompe: 735 lb/h l'una, bilancio esatto", t.in / LB - 300, t.sum() - s); ok(!t.a.lamp[0] && !t.a.lamp[1] && !t.a.lamp[2], "in portata: spie spente");
      t.on[1] = false; const double c = t.q[1]; t.run(60); ok(t.q[1] == c && !t.a.lamp[1], "CTR su OFF: fermo, spia spenta"); t.run(60, false); ok(std::fabs(t.a.moved[0]) == 0 && !t.a.lamp[0], "senza barra primaria: fermo"); }
    { Tanks t(600, 1000, 600, 1622.3); t.burn = 900; t.run(600); ok(std::fabs(600 - t.q[0] / LB - 50) < .5 && std::fabs(1000 - t.q[1] / LB - 50) < .5, "interni pieni: il consumo si divide in parti uguali, lb in 10 min", 600 - t.q[0] / LB, 1000 - t.q[1] / LB);
      ok(t.a.lamp[0] && !t.a.cut[0], "300 lb/h: sotto 1 gal/min, spia accesa ma pompa in moto"); t.on[0] = t.on[2] = false; t.run(30); ok(!t.a.lamp[1] && std::fabs(t.a.flow[1] / LB * 3600 - 735) < 1, "uno solo: 735 lb/h, spia spenta", t.a.flow[1] / LB * 3600); }
    { Tanks t(0, 2, 0, 500); t.run(9.8 + 5); ok(t.q[1] < 1e-9 && !t.a.cut[1] && t.a.lamp[1], "vuotato: spia accesa, pompa ancora in moto"); t.run(6); ok(t.a.cut[1] && t.a.cut[0] && !t.a.lamp[0], "dopo 10 s senza portata si ferma; senza serbatoio niente spia");
      t.q[1] = 100 * LB; t.run(30); ok(std::fabs(t.q[1] / LB - 100) < 1e-6, "resta ferma anche col serbatoio di nuovo pieno"); t.on[1] = false; t.run(50); t.on[1] = true; t.run(20); ok(t.a.cut[1], "OFF per 50 s non basta"); t.on[1] = false; t.run(61); t.on[1] = true; t.run(58); ok(!t.a.cut[1] && std::fabs(t.q[1] / LB - 100) < 1e-6 && t.a.lamp[1], "OFF 60 s: ripristinata, adescamento di 60 s"); t.run(20); ok(t.q[1] / LB < 98, "poi travasa", t.q[1] / LB); }
    { Tanks t(300, 300, 300, 1622.3); t.run(60, true, true); ok(!t.a.cut[0], "senza SYSTEMS: nessuna fermata"); t.burn = 600; t.run(60, true, true); ok(t.q[0] / LB < 298, "e travasa da sola", t.q[0] / LB); }
    // strumenti
    { Gauges g; GaugeIn i; auto go = [&](double s) { for (int n = 0; n < s / .02; n++) g.step(i, .02); }; i.tit[0] = i.tit[1] = 850; i.oil[0] = 90; i.tq[0] = 1500; i.aoa = 15; i.trim = .1; i.flaps = 20; i.pitch = .2;
      go(.02); ok(g.tit[0] == 850 && g.oil[0] == 90 && g.pitch == .2, "alla nascita le lancette sono gia' a posto"); i.acp = false; go(5); ok(std::fabs(g.tit[0] - 650) < 1, "INST PWR OFF: scarico, non ingresso turbina", g.tit[0]); i.pitch = .5; go(1); ok(g.pitch == .2, "senza c.a. primaria orizzonte fermo");
      i.acp = true; i.air_on[1] = true; go(5); ok(std::fabs(g.tit[0] - 850) < 1 && std::fabs(g.tit[1] - 650) < 1 && g.pitch == .5, "AIR START ON: scarico, solo quel motore"); i.running[0] = false; i.tit[0] = 600; go(5); ok(std::fabs(g.tit[0] - 600) < 1, "sotto il 50%: scarico", g.tit[0]);
      i.pri = i.acp = false; i.trim = .4; i.flaps = 40; go(3); ok(g.tq[0] < 1 && g.aoa < .1 && g.trim == .1 && g.flaps == 20 && g.gear == .5 && std::fabs(g.oil[0] - 90) < 1, "senza primaria: coppia e AOA a zero, trim e flap fermi, finestrelle a strisce");
      i.bat = false; i.oil[0] = 0; go(5); ok(g.tit[0] < 1 && std::fabs(g.oil[0] - 90) < 1, "batteria morta: TIT a zero, olio fermo"); }
    // motorino
    { StarterDuty d; auto go = [&](bool on, bool lit, double s) { int r = 0; for (int n = 0; n < s / .02; n++) r = std::max(r, d.step(on, lit, .02)); return r; };
      ok(go(true, false, 14) == 0 && go(false, false, 61) == 0 && go(true, false, 14) == 0, "due prove da 14 s con un minuto di pausa: in regola"); ok(go(false, false, 61) == 0 && go(true, false, 5) == 2, "terza dopo un minuto invece di due: segnalata", d.tries); ok(go(true, false, 12) == 1, "oltre 15 s senza accensione: segnalata"); ok(go(false, false, 3601) == 0 && go(true, true, 30) == 0 && d.tries == 1, "dopo un'ora si riparte da capo; acceso non conta il tempo"); }
    // comandi
    ok(gear_command(false, true, 1) && !gear_command(false, false, 1) && !gear_command(false, true, 0) && gear_command(true, false, 0), "maniglia su a terra: il carrello resta giu'");
    ok(flap_command(0, true, 20) == 0 && flap_command(1 / 3., true, 12) == 12 && flap_command(2 / 3., true, 0) == 20 && flap_command(1, true, 0) == 40 && flap_command(1, false, 7) == 7, "leva dei flap: UP, HOLD, T/O, DOWN, senza corrente ferma");
    ok(std::fabs(baro_alt_ft(101325, 29.92)) < 2 && baro_alt_ft(101325, 0) == 0 && std::fabs(baro_alt_ft(101325, 30.92) - 920) < 20, "regolazione: 1 inHg in piu' = circa 920 ft", baro_alt_ft(101325, 30.92));
    // nucleo: idraulica, TEST dello smorzatore, TEMP
    { Model m; m.c.ground = false; for (int k = 0; k < 2; k++) m.set_running(k, true); m.c.gear_down = false; m.c.flap_target = 40; m.c.hyd_power = false; Env e; auto go = [&](double s) { for (int n = 0; n < s / .02; n++) m.step(Vec(50, 0, 0), Vec(0, 0, .1), Vec(), e, .02); };
      go(12); ok(m.gear == 1 && m.flap == 0, "senza primaria carrello e flap non si muovono"); m.c.hyd_power = true; go(12); ok(m.gear == 0 && m.flap == 40, "con la corrente si'"); m.c.hyd_power = false; m.c.gear_down = true; go(8); ok(m.gear == 1, "senza corrente il carrello scende da solo sotto 120 KIAS"); }
    { Model m; m.c.ground = true; Env e; auto rud = [&] { m.yaw_lp = 0; m.step(Vec(), Vec(0, 0, .2), Vec(), e, .02); return m.d_rud; }; const double a = rud(); m.c.yaw_test = true; const double b = rud(); ok(a == 0 && b != 0, "YAW DAMP: a terra solo su TEST", a, b * 57.3); }
    { double tq[2], tit[2]; for (int j = 0; j < 2; j++) { Model m; m.c.ground = true; m.c.bleed_heat = j; for (int k = 0; k < 2; k++) { m.c.throttle[k] = 1; m.set_running(k, true); } Env e; e.p = 101325; for (int n = 0; n < 1500; n++) m.step(Vec(), Vec(), Vec(), e, .02); tq[j] = m.e[0].torque_ind; tit[j] = m.e[0].egt; } ok(std::fabs(tq[0] - tq[1] - 150) < 12 && std::fabs(tit[0] - tit[1]) < 1, "TEMP tutto fuori a militare: circa 150 lb*ft in meno, stessa TIT", tq[0], tq[1]); }
    // batteria
    { Electric e; ElecIn i; i.ground = true; auto go = [&](double s) { for (int n = 0; n < s / .02; n++) e.step(i, .02); }; go(4000); ok(std::fabs(e.charge - Electric::GROUND) < .01 && e.pri, "a terra un'ora senza generatori: resta la carica per un avviamento", e.charge);
      for (int n = 0; n < 3; n++) { i.starter[0] = true; go(10); i.starter[0] = false; go(90); } ok(e.main && e.charge > .3, "tre avviamenti a vuoto: c'e' ancora corrente", e.charge); i.rpm[0] = .7; go(1); ok(e.surge > .9 && e.volt == 28, "dopo l'avviamento ricarica forte", e.surge); go(60); ok(e.surge < .01, "che si spegne in un minuto", e.surge); }
    printf("ABITACOLO: errori %d\n", bad); return bad != 0;
}
