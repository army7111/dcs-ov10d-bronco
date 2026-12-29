// OV-10D Bronco (open source): immagine vera del sensore FLIR sugli schermi della cabina. GPL-3.0-or-later.
//
// COSA FA. Registra in DCS uno schermo di cabina, "OV10FlirCamera", uguale al ccIndicator di serie ma con una telecamera propria:
// DCS riprende il mondo dalla torretta e scrive l'immagine nel render target dichiarato da FLIR/cam_init.lua; le pagine Lua la mostrano.
//
// COME. DCS non documenta questa strada. Qui si usano solo funzioni che le sue DLL esportano per nome, cercate una per una all'avvio:
// se ne manca una, o se la tabella delle funzioni non e' fatta come ci si aspetta, lo schermo non si registra e la mod vola con la sola
// simbologia. Nessun file di DCS e' modificato o copiato; niente e' preso da altre mod. L'ordine delle classi base (Common::Factory) e' quello
// descritto dal progetto pubblico DCS-Avionics di P. Jarosz (GPL-3.0), ricontrollato a ogni avvio. Puo' smettere di funzionare a ogni aggiornamento.
//
// COMANDI: parametri scritti da Cockpit/Scripts/Systems/flir.lua
//   OV10_FLIR_VIDEO 0/1, OV10_FLIR_AZ / _EL gradi (+ destra, + alto), OV10_FLIR_FOV campo orizzontale in gradi, OV10_FLIR_PT 0/1 con _PX _PY _PZ
//   punto del mondo tenuto in mira: lo si punta a ogni fotogramma dall'assetto vero, cosi' in campo stretto l'immagine non trema.
//   OV10_FLIR_WHOT 1 = caldo bianco, OV10_FLIR_IR_GAIN contrasto (x16^valore attorno al grigio medio), OV10_FLIR_IR_BLUR 0..1
#include <windows.h>
#include <cmath>
#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <list>
#include "Cockpit/ccParametersAPI.h"        // intestazione ufficiale, dalla cartella API di DCS
#ifndef OV10_DEBUG
#define OV10_DEBUG 1                        // come nel modello di volo: a 0 niente registro (build.ps1 -Release)
#endif

// ---------------------------------------------------------------- registro: Saved Games\DCS.openbeta\Logs\ov10_av.log
static void say(const char* fmt, ...) {
#if OV10_DEBUG
    static FILE* f = nullptr; static int lines = 0;
    if (!f) {
        char path[600]; const char* up = getenv("USERPROFILE"); const char* to = getenv("OV10_AV_LOG");
        if (to) snprintf(path, sizeof path, "%s", to);
        else snprintf(path, sizeof path, "%s\\Saved Games\\DCS.openbeta\\Logs\\ov10_av.log", up ? up : ".");
        f = fopen(path, "w");
        if (!f && !to) { snprintf(path, sizeof path, "%s\\Saved Games\\DCS\\Logs\\ov10_av.log", up ? up : "."); f = fopen(path, "w"); }      // versione stabile di DCS
    }
    if (!f || ++lines > 4000) return;
    va_list a; va_start(a, fmt); vfprintf(f, fmt, a); va_end(a); fputc('\n', f); fflush(f);
#else
    (void)fmt;
#endif
}

// ---------------------------------------------------------------- tipi di DCS che passano per valore o per puntatore
struct Id { void* v = nullptr; };                                   // Common::Identifier
struct V3d { double x, y, z; };                                     // osg::Vec3d
struct Params { struct { alignas(8) float f; }* data; unsigned n, room; int kind; };   // HeapVector<Graphics::DynamicParam>
struct Pose { double x[4], y[4], z[4], p[4]; };                     // wPosition3<double>: assi avanti, alto, destra e posizione, con riempitivo

struct Shared {                                                     // Common::ISharedObject
    virtual void FinalRelease() {}                                  // la fabbrica vive quanto il processo
    virtual ~Shared() {}
    int count = 0;
};
struct Factory : Shared {                                           // Common::Factory
    virtual void* create(const Id&) = 0;
    virtual void destroy(void*) = 0;
    std::list<Id> ids;
};
static_assert(sizeof(Factory) == 0x20, "Common::Factory");

// ---------------------------------------------------------------- funzioni esportate da DCS
#define FUNCS(F) \
 F(CockpitBase, void,   ind_ctor,  (void*),                       "??0ccIndicator@cockpit@@QEAA@XZ") \
 F(CockpitBase, void,   ind_dtor,  (void*),                       "??1ccIndicator@cockpit@@UEAA@XZ") \
 F(CockpitBase, void*,  ind_camera,(void*),                       "?get_camera@ccIndicator@cockpit@@UEAAAEBVCamera@Graphics@@XZ") \
 F(CockpitBase, V3d*,   ind_point, (void*, V3d*),                 "?get_camera_point@ccIndicator@cockpit@@UEAA?AVVec3d@osg@@XZ") \
 F(CockpitBase, int,    ind_cond,  (void*),                       "?get_screen_condition@ccIndicator@cockpit@@UEAA?AW4TVScreenCondition@@XZ") \
 F(CockpitBase, void,   ind_params,(void*, Params*),              "?get_screen_params@ccIndicator@cockpit@@UEAAXAEAV?$HeapVector@UDynamicParam@Graphics@@@@@Z") \
 F(CockpitBase, bool,   ind_always,(const void*),                 "?get_render_target_always@ccIndicator@cockpit@@UEBA_NXZ") \
 F(CockpitBase, void*,  get_context,(const void*),                "?get_context@ccContextRelatedObject@cockpit@@QEBAPEAVccCockpitContext@2@XZ") \
 F(CockpitBase, Pose*,  world_pose,(void*, Pose*),                "?get_cockpit_position_world_space@ccCockpitContext@cockpit@@QEAA?AV?$wPosition3@N@@XZ") \
 F(CockpitBase, int,    flir_look, (),                            "?GET_FLIR_TECHNIQUE@cockpit@@YA?AW4TVScreenCondition@@XZ") \
 F(Visualizer,  void,   cam_ctor,  (void*, int, int),             "??0smCamera_Implement@@QEAA@W4vCameraType_e@@W4vCameraSubType_e@@@Z") \
 F(Visualizer,  void,   cam_dtor,  (void*),                       "??1smCamera_Implement@@UEAA@XZ") \
 F(Visualizer,  void*,  cam_get,   (void*),                       "?GetCamera@smCamera_Implement@@UEAAAEBVCamera@Graphics@@XZ") \
 F(Visualizer,  void,   cam_half,  (void*, float),                "?SetHorAngle@smCamera_Implement@@UEAAXM@Z") \
 F(Visualizer,  void,   cam_aspect,(void*, float),                "?SetAspect@smCamera_Implement@@UEAAXM@Z") \
 F(Visualizer,  void,   cam_clip,  (void*, float, float),         "?SetClipDistances@smCamera_Implement@@UEAAXMM@Z") \
 F(Visualizer,  void,   cam_pose,  (void*, const Pose&),          "?SetPosition@smCamera_Implement@@UEAAXAEBV?$wPosition3@N@@@Z") \
 F(edCore,      void*,  id_make,   (Id*, const char*),            "??0Identifier@Common@@QEAA@PEBD@Z") \
 F(edCore,      void*,  id_none,   (Id*),                         "??0Identifier@Common@@QEAA@XZ") \
 F(edCore,      void,   fac_id,    (Factory*, const Id&),         "?addIdentifier@Factory@Common@@QEAAXAEBVIdentifier@2@@Z") \
 F(edCore,      void,   man_add,   (void*, Factory*),             "?addFactory@FactoryManager@Common@@IEAAXPEAVFactory@2@@Z") \
 F(edCore,      void,   man_remove,(void*, Factory*),             "?removeFactory@FactoryManager@Common@@QEAAXPEAVFactory@2@@Z") \
 F(edCore,      void,   registry,  (void**),                      "?getRegistry@@YAXPEAPEAVFactoryManager@Common@@@Z") \
 F(edCore,      void*,  man_create,(void*, const Id&),            "?createInstance@FactoryManager@Common@@UEAAPEAVIdentifiable@2@AEBVIdentifier@2@@Z") \
 F(edCore,      void,   man_destroy,(void*, void*),               "?destroyInstance@FactoryManager@Common@@UEAAXPEAVIdentifiable@2@@Z")
#define DECL(dll, ret, name, args, sym) static ret (*name) args;
FUNCS(DECL)
static void** ind_vtable;                                           // tabella pubblica di ccIndicator

static bool resolve() {
    int missing = 0;
#define FIND(dll, ret, name, args, sym) if (HMODULE m = GetModuleHandleA(#dll ".dll")) name = reinterpret_cast<ret (*) args>(GetProcAddress(m, sym)); \
    if (!name) { say("manca %s: %s", #dll, sym); missing++; }
    FUNCS(FIND)
    ind_vtable = reinterpret_cast<void**>(GetProcAddress(GetModuleHandleA("CockpitBase.dll"), "??_7ccIndicator@cockpit@@6BccContextRelatedObject@1@@"));
    if (!ind_vtable) { say("manca la tabella di ccIndicator"); missing++; }
    return !missing;
}

// ---------------------------------------------------------------- telecamera della torretta
static constexpr float  ASPECT = 4.0f / 3.0f;                       // immagine televisiva; le pagine Lua ritagliano il quadro sullo schermo
static constexpr double DEG = 3.14159265358979323846 / 180.0;
// centro della torretta negli assi del modello (blender/scripts/build_exterior.py) e distanza dell'obiettivo dal centro, fuori dalla sfera
static constexpr double TURRET[3] = { 5.16, -1.035, 0.0 }, LENS = 0.35;
static constexpr float  NEAR_CLIP = 0.2f, FAR_CLIP = 60000.0f;
enum { SCREEN_BLACK = 0, SCREEN_IR = 7 };                           // TVScreenCondition

static const cockpit_param_api& params() { static const cockpit_param_api a = ed_get_cockpit_param_api(); return a; }
struct Param {
    const char* name; void* h = nullptr;
    void set(double v) {
        const auto& a = params();
        if (!a.pfn_ed_cockpit_get_parameter_handle || !a.pfn_ed_cockpit_update_parameter_with_number) return;
        if (!h) h = a.pfn_ed_cockpit_get_parameter_handle(name);
        if (h) a.pfn_ed_cockpit_update_parameter_with_number(h, v);
    }
    double get(double none = 0) {
        const auto& a = params();
        if (!a.pfn_ed_cockpit_get_parameter_handle || !a.pfn_ed_cockpit_parameter_value_to_number) return none;
        if (!h) h = a.pfn_ed_cockpit_get_parameter_handle(name);
        double v = none;
        return h && a.pfn_ed_cockpit_parameter_value_to_number(h, v, false) && std::isfinite(v) ? v : none;
    }
};

static constexpr size_t IND_ROOM = 0x4000, CAM_ROOM = 0x2000;       // riserve larghe: le dimensioni vere (banco) sono 0x6xx e 0x908
struct FlirCamera {
    alignas(16) unsigned char ind[IND_ROOM];                        // cockpit::ccIndicator, costruito da DCS
    alignas(16) unsigned char cam[CAM_ROOM];                        // smCamera_Implement, costruita da DCS
    void* vt[80];                                                   // copia della tabella con le nostre voci
    Param video{ "OV10_FLIR_VIDEO" }, az{ "OV10_FLIR_AZ" }, el{ "OV10_FLIR_EL" }, fov{ "OV10_FLIR_FOV" }; Param gain{ "OV10_FLIR_IR_GAIN" }, blur{ "OV10_FLIR_IR_BLUR" }, whot{ "OV10_FLIR_WHOT" }, ready{ "OV10_FLIR_READY" };
    Param pt{ "OV10_FLIR_PT" }, px{ "OV10_FLIR_PX" }, py{ "OV10_FLIR_PY" }, pz{ "OV10_FLIR_PZ" };
    V3d eye{};
    unsigned frames = 0;

    // ritmo di gioco nel registro, a sensore acceso e spento: quanto costa la ripresa
    ULONGLONG tick = GetTickCount64(); unsigned shown = 0;
    void count() {
        shown++;
        const ULONGLONG t = GetTickCount64();
        if (t - tick >= 5000) { say("ritmo: %.0f richieste al secondo, sensore %s", shown * 1000.0 / (t - tick), on() ? "acceso" : "spento"); tick = t; shown = 0; }
    }

    bool on() { return video.get() > 0.5; }

    // punta la telecamera dall'assetto dell'aereo in questo fotogramma
    bool aim() {
        void* ctx = get_context(ind);
        if (!ctx) return false;
        Pose b{}; world_pose(ctx, &b);
        if (!std::isfinite(b.p[0] + b.p[1] + b.p[2] + b.x[0]) || std::fabs(b.x[0] * b.x[0] + b.x[1] * b.x[1] + b.x[2] * b.x[2] - 1) > 0.01) return false;
        double a = az.get() * DEG, e = el.get() * DEG, c[3];
        for (int i = 0; i < 3; i++) c[i] = b.p[i] + b.x[i] * TURRET[0] + b.y[i] * TURRET[1] + b.z[i] * TURRET[2];
        double d[3];
        for (int i = 0; i < 3; i++) d[i] = (b.x[i] * cos(a) + b.z[i] * sin(a)) * cos(e) + b.y[i] * sin(e);
        if (pt.get() > 0.5) {
            const double w[3] = { px.get() - c[0], py.get() - c[1], pz.get() - c[2] }, n = std::sqrt(w[0] * w[0] + w[1] * w[1] + w[2] * w[2]);
            if (n > 1) for (int i = 0; i < 3; i++) d[i] = w[i] / n;
        }
        // l'immagine ruota con la torretta: l'alto dello schermo e' l'asse di azimut, cioe' la verticale dell'aereo
        double up[3], k = d[0] * b.y[0] + d[1] * b.y[1] + d[2] * b.y[2];
        for (int i = 0; i < 3; i++) up[i] = b.y[i] - k * d[i];
        const double m = std::sqrt(up[0] * up[0] + up[1] * up[1] + up[2] * up[2]);
        if (m < 1e-3) return false;                                 // a piombo lungo l'asse: la torretta si ferma a 84 gradi, non succede
        Pose q{};
        for (int i = 0; i < 3; i++) { q.x[i] = d[i]; q.y[i] = up[i] / m; }
        q.z[0] = q.x[1] * q.y[2] - q.x[2] * q.y[1]; q.z[1] = q.x[2] * q.y[0] - q.x[0] * q.y[2]; q.z[2] = q.x[0] * q.y[1] - q.x[1] * q.y[0];
        eye = { c[0] + d[0] * LENS, c[1] + d[1] * LENS, c[2] + d[2] * LENS };
        q.p[0] = eye.x; q.p[1] = eye.y; q.p[2] = eye.z;
        double f = fov.get(20); if (f < 0.5 || f > 90) f = 20;
        cam_aspect(cam, ASPECT); cam_clip(cam, NEAR_CLIP, FAR_CLIP); cam_half(cam, float(f / 2)); cam_pose(cam, q);
        if (frames++ % 1000 == 0)
            say("ripresa %u: aereo %.1f %.1f %.1f avanti %.3f %.3f %.3f | az %.1f el %.1f campo %.1f | mira %.3f %.3f %.3f punto %d", frames, b.p[0], b.p[1], b.p[2],
                b.x[0], b.x[1], b.x[2], a / DEG, e / DEG, f, d[0], d[1], d[2], int(pt.get()));
        return true;
    }
};
static FlirCamera* self(const void* o) { return reinterpret_cast<FlirCamera*>(const_cast<void*>(o)); }

// le voci sostituite nella tabella: chiamate da DCS con l'oggetto come primo argomento
// (mai quelle di serie: vogliono un abitacolo vero dietro. A sensore spento resta l'ultima ripresa, che nessuno guarda.)
static void* my_camera(void* o) { auto* s = self(o); if (s->on()) s->aim(); return cam_get(s->cam); }
static V3d*  my_point(void* o, V3d* r) { auto* s = self(o); if (s->on()) s->aim(); *r = s->eye; return r; }
static int   my_cond(void* o) {
    auto* s = self(o); s->count();
    if (!s->on()) return SCREEN_BLACK;
    const int f = flir_look();                                      // la ripresa infrarossa che DCS usa per i suoi FLIR
    return f > 0 && f < 32 ? f : SCREEN_IR;
}
// regolazioni della ripresa infrarossa: DCS passa un elenco gia' pronto, a zero; si riempiono solo le voci riconosciute provandole una a una in DCS
static void  my_params(void* o, Params* v) {
    auto* s = self(o);
    if (!s->on() || !v->data || v->n != 18) return;                 // 18 voci da 8 byte, come visto in DCS: con altre misure non si scrive
    const double p[6] = { 0.001, 0, s->gain.get(), s->blur.get(), 0, s->whot.get(1) > 0.5 ? 0.0 : 1.0 };     // finezza, - (effetto quasi nullo), guadagno, sfocatura, -, nero caldo
    for (int i = 0; i < 6; i++) v->data[i].f = float(p[i]);
}
static bool  my_always(const void* o) { return self(o)->on(); }
static void* my_delete(void* o, unsigned flags) { auto* s = self(o); say("schermo tolto dopo %u riprese", s->frames); s->ready.set(0); ind_dtor(o); cam_dtor(s->cam); if (flags & 1) delete s; return o; }

// ---------------------------------------------------------------- fabbrica
enum { SLOT_DELETE = 1, SLOT_CAMERA = 21, SLOT_POINT = 22, SLOT_COND = 23, SLOT_PARAMS = 24, SLOT_ALWAYS = 25, OFF_ID = 0x10 };
struct CameraFactory : Factory {
    void* create(const Id& id) override {
        auto* s = new (std::nothrow) FlirCamera{};
        if (!s) return nullptr;
        ind_ctor(s->ind); cam_ctor(s->cam, 0, 0);
        void**& vp = *reinterpret_cast<void***>(s->ind);
        memcpy(s->vt, vp - 1, sizeof s->vt);                        // -1: informazioni sul tipo, che DCS puo' leggere
        void** t = s->vt + 1;
        t[SLOT_DELETE] = reinterpret_cast<void*>(my_delete); t[SLOT_CAMERA] = reinterpret_cast<void*>(my_camera); t[SLOT_POINT] = reinterpret_cast<void*>(my_point);
        t[SLOT_COND] = reinterpret_cast<void*>(my_cond);     t[SLOT_PARAMS] = reinterpret_cast<void*>(my_params); t[SLOT_ALWAYS] = reinterpret_cast<void*>(my_always);
        vp = t;
        memcpy(s->ind + OFF_ID, &id, sizeof id);
        s->ready.set(1);                                            // le pagine mostrano l'immagine solo se c'e' chi la riprende
        say("schermo creato; ripresa che DCS usa per i FLIR: %d", flir_look());
        return s->ind;
    }
    void destroy(void* o) override { if (o) my_delete(o, 1); }
};
static CameraFactory* factory;

// l'interfaccia e' quella attesa? Ogni voce che sostituiamo deve contenere proprio la funzione pubblica con quel nome.
static bool layout_ok(void* manager) {
    const struct { int slot; void* f; const char* n; } want[] = { { SLOT_CAMERA, ind_camera, "get_camera" }, { SLOT_POINT, ind_point, "get_camera_point" },
        { SLOT_COND, ind_cond, "get_screen_condition" }, { SLOT_PARAMS, ind_params, "get_screen_params" }, { SLOT_ALWAYS, ind_always, "get_render_target_always" } };
    for (const auto& w : want) if (ind_vtable[w.slot] != w.f) { say("voce %d diversa da %s", w.slot, w.n); return false; }
    void** mt = *static_cast<void***>(manager);                     // FactoryManager deriva da Factory: stesso ordine delle nostre voci
    if (mt[2] != reinterpret_cast<void*>(man_create) || mt[3] != reinterpret_cast<void*>(man_destroy)) { say("Common::Factory diversa"); return false; }
    Id none; id_none(&none);
    alignas(16) static unsigned char probe[IND_ROOM];               // un ccIndicator di prova: posto dell'identificatore e dimensione
    memset(probe, 0xCC, sizeof probe); ind_ctor(probe);
    size_t used = sizeof probe; while (used && probe[used - 1] == 0xCC) used--;
    const bool id_ok = !memcmp(probe + OFF_ID, &none, sizeof none) && *reinterpret_cast<void***>(probe) == ind_vtable;
    // la voce 1 non ha un nome pubblico: si prova. Con 0 distrugge senza liberare, e l'oggetto deve restare come dopo il distruttore pubblico.
    alignas(16) static unsigned char probe2[IND_ROOM];
    ind_ctor(probe2); reinterpret_cast<void* (*)(void*, unsigned)>(ind_vtable[SLOT_DELETE])(probe2, 0);
    ind_dtor(probe);
    if (memcmp(probe, probe2, sizeof(void*)) || *reinterpret_cast<void***>(probe) == ind_vtable) { say("voce %d: non e' il distruttore", SLOT_DELETE); return false; }
    alignas(16) static unsigned char cprobe[CAM_ROOM];
    memset(cprobe, 0xCC, sizeof cprobe); cam_ctor(cprobe, 0, 0);
    size_t cused = sizeof cprobe; while (cused && cprobe[cused - 1] == 0xCC) cused--;
    cam_dtor(cprobe);
    say("ccIndicator 0x%zx byte, telecamera 0x%zx", used, cused);
    if (!id_ok) { say("identificatore non a 0x%x", OFF_ID); return false; }
    return used + 0x400 < IND_ROOM && cused + 0x400 < CAM_ROOM;
}

// un errore di memoria durante le prove vuol dire interfaccia cambiata: si rinuncia, senza chiudere DCS
static bool layout_safe(void* manager) { __try { return layout_ok(manager); } __except (EXCEPTION_EXECUTE_HANDLER) { say("errore durante le prove"); return false; } }

extern "C" __declspec(dllexport) void ed_module_initialize() {
    if (factory) return;
    say("OV10_AV: avvio");
    if (!resolve()) { say("schermo FLIR non registrato: interfaccia di DCS cambiata"); return; }
    void* manager = nullptr; registry(&manager);
    if (!manager || !layout_safe(manager)) { say("schermo FLIR non registrato"); return; }
    auto* f = new CameraFactory;
    for (const char* n : { "class OV10FlirCamera", "class cockpit::OV10FlirCamera" }) { Id id; id_make(&id, n); fac_id(f, id); }
    if (f->ids.size() != 2) { say("elenco degli identificatori diverso: schermo FLIR non registrato"); return; }
    man_add(manager, f); factory = f;
    say("schermo FLIR registrato");
}

BOOL APIENTRY DllMain(HMODULE, DWORD why, LPVOID exiting) {
    // DLL scaricata a gioco aperto: DCS non deve piu' chiamarci. A processo in chiusura non si tocca niente.
    if (why == DLL_PROCESS_DETACH && !exiting && factory) { void* m = nullptr; registry(&m); if (m) man_remove(m, factory); }
    return TRUE;
}
