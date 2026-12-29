// Urto col suolo: quanto e' forte, che cosa rompe, quando l'aereo e' distrutto. Senza dipendenze da DCS, provato da fm/test/systems.cpp, flight.cpp e dll.py.
// DCS non dice alla DLL quando tocca la fusoliera e nessun evento dell'API distrugge l'aereo: qui l'urto si ricava da quota, assetto e velocita', e la distruzione si chiede
// azzerando le celle che DCS stesso ha azzerato negli impatti veri [f_zu23 e d_danni, 27/12; reference/dcs/08_danni.md, cap. 8]. Che basti a terra e' DA PROVARE in DCS.
// S = energia che il carrello non ha assorbito, in unita' della sua energia di progetto: max(vn^2 - vc^2, 0) / DESIGN^2, vn = velocita' contro il suolo.
#pragma once
#include "ov10_damage.h"

namespace ov10 {

struct CrashIn {
    double agl = 100, v[3] = {0, 0, 0}, n[3] = {0, 1, 0};      // origine del modello sul suolo, m; velocita' e normale del suolo in assi terra di DCS (y in alto)
    double yaw = 0, pitch = 0, roll = 0;                       // rad, come li da' DCS: imbardata antioraria, rollio positivo a destra
    double gear = 0, rpm[2] = {0, 0};
    bool wheels = false, immortal = false;                     // wheels: una ruota principale porta peso
};

struct Crash {
    static constexpr double DESIGN = 20.0 * 0.3048;            // m/s, affondata di progetto del carrello [NR70H-570, tab. A4-2]
    static constexpr double LIMIT = 600.0 * 0.3048 / 60;       // m/s, affondata massima ammessa [ND 1-64, 3-17]
    // da qui in giu' tutto STIMA
    static constexpr double WRECK = 2.0;                       // S che distrugge: 8.6 m/s sulla pancia, 10.6 sulle ruote
    static constexpr double SCRAPE = 1.0;                      // m/s: sotto, la pancia striscia e basta
    static constexpr double MARGIN = 0.15;                     // m fra la sagoma di qui sotto e i gusci di collisione di DCS
    static constexpr double WINDOW = 0.05;                     // s: vale l'affondata piu' alta di poco prima, perche' DCS puo' frenare l'aereo prima di noi
    static constexpr double STEEP = 0.8;                       // sotto questa componente verticale (37 gradi) la normale non dice dov'e' il suolo a 6 m dal baricentro: la luce si misura sulla verticale, la velocita' no
    static constexpr double SMOOTH = 0.1, ROLLING = 0.3;       // s: la normale vale se dura, un ciglio o un fosso sotto un aereo che passa no; dopo tanto sulle ruote si sta correndo, e il suolo che si inclina non e' un urto
    static constexpr double SETTLE = 1.0, RETRY = 1.0;         // s: assestamento alla partenza; attesa prima di rompere anche ali e coda
    static constexpr double FAST = 20.0, ROLL_V = 15.0;        // m/s: ali strappate strisciando; capovolto o di taglio
    enum { NONE, TOUCH, WRECKED, AGAIN };

    const char* why = nullptr;                                 // perche' e' distrutto
    bool hull = false;                                         // la cellula tocca
    double low = 100, sink = 0, speed = 0, s = 0;              // m fra suolo e punto piu' basso, m/s contro il suolo, m/s, S di questo passo
    double peak = 0, peak_t = 0, soft[3] = {0, 1, 0}, ride = 0, settle = SETTLE, loaded = 100, off = 100, since = 100, hit = 0, fast = 0, lost = 0, told = 0, gone = 0;
    bool maimed = false, again = false;

    static bool ripped(const Damage& d) { return d.cell[C_WING_L] <= 0 || d.cell[C_WING_R] <= 0 || (d.torn(0) && d.torn(1)); }
    int step(const CrashIn& i, Damage& d, double dt) {
        if (why) {                                             // DCS smette di chiamarci quando l'aereo e' distrutto: se dopo un secondo siamo ancora qui non e' bastato
            gone += dt;
            if (again || gone < RETRY || i.immortal) return NONE;
            again = true; for (int c : {C_WING_L, C_WING_R, C_TAIL, C_BOOM_L, C_BOOM_R}) d.lower(c, 0);
            return AGAIN;
        }
        // normale del suolo, smorzata; poi in assi aereo: avanti, alto, destra
        double len = std::sqrt(i.n[0] * i.n[0] + i.n[1] * i.n[1] + i.n[2] * i.n[2]); const bool good = len > 0.5 && i.n[1] > 0;
        for (int k = 0; k < 3; k++) soft[k] += ((good ? i.n[k] / len : k == 1) - soft[k]) * std::min(dt / SMOOTH, 1.0);
        len = std::sqrt(soft[0] * soft[0] + soft[1] * soft[1] + soft[2] * soft[2]); const bool flat = soft[1] <= STEEP * len;
        const double nx = flat ? 0 : soft[0] / len, ny = flat ? 1 : soft[1] / len, nz = flat ? 0 : soft[2] / len;
        const double ch = std::cos(i.yaw), sh = -std::sin(i.yaw), cp = std::cos(i.pitch), sp = std::sin(i.pitch), cr = std::cos(i.roll), sr = std::sin(i.roll);
        const double fwd = nx * ch * cp + ny * sp + nz * sh * cp, u = -nx * ch * sp + ny * cp - nz * sh * sp, r = -nx * sh + nz * ch, up = u * cr + r * sr, right = r * cr - u * sr;
        // punti bassi della sagoma (x avanti, y alto, z destra), misurati su ov10d_exterior.blend: torretta, muso, ventre, sponsoni, derive sotto e sopra, tettuccio; le estremita' alari finche' ci sono
        static const double P[][3] = {{5.16, -1.25, 0}, {5.73, -0.71, 0}, {3.97, -1.03, 0}, {0.3, -1.04, 0.92}, {-0.8, -0.95, 0.99}, {-5.2, 0.36, 2.2}, {-7.1, 2.5, 2.2}, {2.5, 0.75, 0.3}};
        const double base = i.agl * ny; low = base + 100;
        for (const double* p : P) low = std::min(low, base + p[0] * fwd + p[1] * up - p[2] * std::fabs(right));
        for (int k = 0; k < 2; k++) low = std::min(low, base + 0.44 * up + (k ? 1 : -1) * (d.torn(k) ? 2.56 : 6.09) * right);

        loaded = i.wheels ? 0 : loaded + dt; ride = loaded < ROLLING ? ride + dt : 0;
        sink = -(i.v[0] * soft[0] + i.v[1] * soft[1] + i.v[2] * soft[2]) / len; if (ride > ROLLING) sink = std::min(sink, -i.v[1]);
        speed = std::sqrt(i.v[0] * i.v[0] + i.v[1] * i.v[1] + i.v[2] * i.v[2]);
        peak_t += dt; if (sink >= peak || peak_t > std::max(WINDOW, 1.5 * dt)) { peak = sink; peak_t = 0; }
        since += dt; off += dt;
        const bool broken = ripped(d) || d.torn(0) || d.torn(1) || d.cell[C_TAIL] <= 0;
        lost = broken ? lost + dt : 0;
        const double b = i.pitch * 180 / PI; const bool level = i.gear > 0.999 && b > -3 && b < 10 && std::fabs(i.roll) < 10 * PI / 180;      // assetto da atterraggio
        // piu' sotto di cosi' il "suolo" e' saltato in su: tetto di un hangar, ponte. E dritto sulle ruote la cellula non puo' toccare: e' un oggetto basso sotto l'aereo
        hull = low <= MARGIN && low > -(1 + 2 * speed * dt) && !(i.wheels && level);
        s = 0;
        if (settle > 0) { settle -= dt; return NONE; }
        const bool fresh = hull && off > 1;                    // un urto nuovo, non un rimbalzo
        if (hull) {
            const double v = loaded < 1 ? sink : peak;         // se hanno toccato prima le ruote conta quel che resta
            if (fresh) { since = 0; hit = 0; fast = speed; maimed = lost > 0.3; }
            off = 0; hit = std::max(hit, v); if (v > SCRAPE) s = v * v / (DESIGN * DESIGN);
        }
        if (i.wheels) {                                        // assetto fuori da quello dell'atterraggio: del carrello si conta solo il limite d'impiego
            const auto fade = [](double x, double a, double z) { return std::max(0.0, std::min((z - x) / (z - a), 1.0)); };       // a poco a poco fra 9 e 13 gradi d'assetto (sotto, fra -2 e -6) e fra 8 e 12 di rollio: niente gradino [STIMA]
            const double k = i.gear > 0.999 ? fade(b, 9, 13) * fade(-b, 2, 6) * fade(std::fabs(i.roll) * 180 / PI, 8, 12) : 0, vc = LIMIT + (DESIGN - LIMIT) * k;
            if (peak > vc) s = std::max(s, (peak * peak - vc * vc) / (DESIGN * DESIGN));
        }
        if (off > 1 && loaded > 1) told = 0;
        if (i.immortal) return fresh ? TOUCH : NONE;

        why = s >= WRECK ? "urto" : hull && maimed && hit >= LIMIT ? "ala o coda gia' persa" : since < 1 && fast > FAST && hit >= LIMIT && ripped(d) ? "ali strappate dall'urto"
            : hull && up < 0.5 && speed > ROLL_V ? "capovolto o di taglio" : nullptr;
        if (why) { for (int c : {C_NOSE, C_CABIN, C_SPON_L, C_SPON_R, C_ENG_L, C_ENG_R, C_FUSE, C_CREW_1, C_CREW_2}) d.lower(c, 0); return WRECKED; }
        if (s > 0) {                                           // FUSELAGE_BOTTOM mai a danno 0.8: li' DCS incendia l'aereo e lo fa esplodere dopo 10 s [g_eventi, 27/12]
            const double left = s < 1 ? 1 - 0.5 * s : 0.3;
            for (int c : {C_FUSE, C_SPON_L, C_SPON_R}) d.lower(c, left);
            if (i.wheels && peak > DESIGN) for (int c : {C_WHEEL_L, C_WHEEL_R}) d.lower(c, left);      // oltre l'affondata di progetto cede anche il carrello [STIMA: stessa legge della fusoliera; DA PROVARE in DCS]
            if (s >= 1) for (int c : {C_CREW_1, C_CREW_2}) d.lower(c, 0.7);
        }
        // pale nel terreno: disco di raggio 1.295 m a (1.20, 0, +-2.20)
        if (hull) for (int k = 0; k < 2; k++) if (!d.seized[k] && i.rpm[k] > 0.1 && base + 1.20 * fwd + (k ? 2.2 : -2.2) * right - 1.295 * std::sqrt(std::max(1 - fwd * fwd, 0.0)) <= 0) { d.seized[k] = true; d.lower(C_ENG_L + k, 0.6); }
        if (!fresh && s <= told + 0.1) return NONE;
        told = s; return TOUCH;
    }
};

}  // namespace ov10
