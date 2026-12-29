// Prova della logica delle spie (non serve DCS)
#include <cstdio>
#include "../src/ov10_lights.h"
#include "../src/ov10_dials.h"
using namespace ov10;
static int bad = 0;
static void ok(bool c, const char* t) { printf("%s  %s\n", c ? "ok  " : "ERR ", t); if (!c) bad++; }
static double seen(Lights& l, const LightsIn& i, int k) { double s = 0; for (int n = 0; n < 200; n++) { l.step(i, 0.01); s += l.out[k]; } return s / 200; }
int main() {
    LightsIn n; Lights l; l.step(n, 0.01); int lit = 0; for (double v : l.out) lit += v > 0;
    ok(lit == 2 && l.out[L_TRIM_R] && l.out[L_TRIM_A], "a terra a motori accesi: solo i due trim neutri");
    LightsIn w = n; w.gear = 0; w.gear_down = false;
    double f = seen(l, w, L_WHEELS); ok(f > 0.4 && f < 0.6, "WHEELS lampeggia: carrello su, T.O./LAND, manette indietro");
    w.throttle[0] = 0.8; ok(seen(l, w, L_WHEELS) == 0, "WHEELS spenta con una manetta avanti");
    w.flap = w.flap_target = 40; ok(seen(l, w, L_WHEELS) > 0, "WHEELS con flap a 40 e manetta avanti");
    w.to_land[0] = w.to_land[1] = false; ok(seen(l, w, L_WHEELS) == 0, "WHEELS spenta in NORMAL FLIGHT");
    LightsIn t = n; t.tit[0] = 1126; l.step(t, .01); ok(l.out[L_TIT_L] && !l.out[L_TIT_R], "TIT sinistra oltre 1125");
    t.tit[0] = 1121; l.step(t, .01); ok(l.out[L_TIT_L], "TIT resta accesa a 1121"); t.tit[0] = 1118; l.step(t, .01); ok(!l.out[L_TIT_L], "TIT spenta a 1118");
    t.torque_lbft[1] = 3300; l.step(t, .01); ok(l.out[L_TOR_R] && !l.out[L_TOR_L], "TOR destra oltre 3282");
    LightsIn g = n; g.gear = 0.5; l.step(g, .01); ok(l.out[L_GEAR] && l.out[L_PUMP], "carrello in movimento: maniglia rossa e pompa");
    LightsIn e = n; e.rpm[0] = 0.3; e.ign[0] = true; e.gen[0] = false; l.step(e, .01); ok(l.out[L_IGN] && l.out[L_GEN_L] && !l.out[L_GEN_R], "avviamento sinistro");
    e.rpm[0] = 0.55; e.ign[0] = false; e.gen[0] = true; l.step(e, .01); ok(!l.out[L_IGN] && !l.out[L_GEN_L], "oltre 50% si spengono START IGN e L GEN");
    LightsIn u = n; u.fuel_lb = 200; l.step(u, .01); ok(l.out[L_LOW] && !l.out[L_FEED], "FUEL LOW"); u.fuel_lb = 40; l.step(u, .01); ok(l.out[L_FEED] > 0, "FUEL FEED");
    LightsIn p = n; p.test = true; l.step(p, .01); lit = 0; for (double v : l.out) lit += v > 0; ok(lit == L_COUNT - 2 && !l.out[L_PUMP] && !l.out[L_HYDP], "prova luci: tutte meno pompa e pressione, che si premono");
    p.pri = false; l.step(p, .01); lit = 0; for (double v : l.out) lit += v > 0; ok(lit == 0, "senza barra primaria la prova non funziona");
    LightsIn c = n; for (int k = 0; k < 2; k++) { c.gen[k] = false; c.rpm[k] = 0; } c.acp = false; l.step(c, .01); ok(l.out[L_GEN_L] && l.out[L_GEN_R] && l.out[L_BOOST] && l.out[L_INST] && l.out[L_MTV_L], "a batteria: GEN, BOOST PUMP, INST PWR, MTV");
    c.pri = false; l.step(c, .01); ok(!l.out[L_GEN_L] && !l.out[L_INST] && l.out[L_BOOST], "col motorino a batteria le GEN si spengono, BOOST PUMP no"); c.main = c.bat = false; c.fire[0] = true; l.step(c, .01); lit = 0; for (double v : l.out) lit += v > 0; ok(lit == 0, "tutto spento senza corrente");
    c.gen[0] = c.main = c.pri = true; l.step(c, .01); ok(!l.out[L_BOOST] && !l.out[L_GEN_L] && l.out[L_GEN_R], "primo generatore: BOOST PUMP spenta");
    LightsIn d = n; l.step(d, .01); ok(!l.out[L_DOOR], "portellone chiuso: DOOR OPEN spenta"); d.door = true; l.step(d, .01); ok(l.out[L_DOOR] == 1, "portellone non chiuso: DOOR OPEN");
    d.pri = false; l.step(d, .01); ok(!l.out[L_DOOR], "DOOR OPEN sta sulla barra primaria");
    LightsIn x = n; l.step(x, .01); ok(!l.out[L_IFF], "IFF spenta"); x.iff = true; l.step(x, .01); ok(l.out[L_IFF] == 1, "codici azzerati: IFF"); x.pri = false; l.step(x, .01); ok(!l.out[L_IFF], "IFF sta sulla barra primaria");
    LightsIn h = n; h.gear_down = false; h.ground = true; l.step(h, .01); ok(l.out[L_GEAR] && !l.out[L_PUMP], "maniglia su a terra: rossa accesa, pompa ferma");
    auto shows = [](double ft, int k, int h) { AltDrums a = alt_drums(ft); return std::fabs(a.ten_thousands * 10 - k) < 1e-6 && std::fabs(a.thousands * 10 - h) < 1e-6; };
    ok(shows(0, 0, 0) && shows(890, 0, 0) && shows(1000, 0, 1) && shows(9500, 0, 9) && shows(10000, 1, 0) && shows(23456, 2, 3), "tamburi dell'altimetro: cifre ferme fuori dallo scatto");
    double jump = 0; AltDrums o = alt_drums(0);
    for (double ft = 1; ft < 38000; ft += 1) { AltDrums a = alt_drums(ft); for (double d : {a.hundreds - o.hundreds, a.thousands - o.thousands, a.ten_thousands - o.ten_thousands}) { d -= std::floor(d + 0.5); jump = std::max(jump, std::fabs(d)); } o = a; }
    ok(jump < 0.0021, "tamburi: nessun salto fino a 38000 ft");
    ok(ralt_dial(-5) == 0 && ralt_dial(9999) == 1 && std::fabs(ralt_dial(200) * 323.4 - 199) < 0.01 && std::fabs(ralt_dial(600) * 323.4 - 230) < 0.01, "radar altimetro: angoli della foto");
    printf("spie %d, errori %d\n", (int)L_COUNT, bad); return bad;
}
