// Banco dell'immagine FLIR, senza aprire il gioco: carica le librerie di DCS in questo processo, registra il nostro schermo nella loro fabbrica,
// lo crea e lo distrugge come fa DCS, e controlla dove guarda la telecamera con un aereo finto.  Uso: bench.exe "<cartella di DCS>\bin" (lo lancia test.ps1)
#include "../src/flir_camera.cpp"
static int bad = 0;
static void check(bool ok, const char* fmt, ...) { va_list a; va_start(a, fmt); printf(ok ? "ok  " : "ERR "); vprintf(fmt, a); puts(""); va_end(a); bad += !ok; }
static Pose plane;                                                  // aereo finto
static void* fake_context(const void*) { return &plane; }
static Pose* fake_pose(void*, Pose* r) { *r = plane; return r; }
static void set(const char* n, double v) { const auto& a = params(); a.pfn_ed_cockpit_update_parameter_with_number(a.pfn_ed_cockpit_get_parameter_handle(n), v); }
static void attitude(double head, double pitch, double roll) {      // gradi: prua da nord verso est, cabrata +, ala destra giu' +
    const double h = head * DEG, t = pitch * DEG, r = roll * DEG;
    const double f[3] = { cos(t) * cos(h), sin(t), cos(t) * sin(h) }, u0[3] = { -sin(t) * cos(h), cos(t), -sin(t) * sin(h) }, r0[3] = { -sin(h), 0, cos(h) };
    for (int i = 0; i < 3; i++) { plane.x[i] = f[i]; plane.y[i] = u0[i] * cos(r) + r0[i] * sin(r); plane.z[i] = r0[i] * cos(r) - u0[i] * sin(r); }
}
int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IONBF, 0);
    if (argc < 2) { puts("Uso: bench.exe \"<cartella di DCS>\\bin\""); return 1; }
    SetDllDirectoryA(argv[1]);
    if (!LoadLibraryA("CockpitBase.dll")) { printf("ERR CockpitBase.dll non si carica: %lu\n", GetLastError()); return 1; }
    ed_module_initialize();
    check(factory != nullptr, "schermo registrato nella fabbrica di DCS");
    if (!factory) TerminateProcess(GetCurrentProcess(), 1);
    void* m = nullptr; registry(&m);
    for (const char* n : { "class OV10FlirCamera", "class cockpit::OV10FlirCamera" }) { Id id; id_make(&id, n); void* o = man_create(m, id); check(o != nullptr, "DCS crea \"%s\"", n); if (o) man_destroy(m, o); }
    Id id; id_make(&id, "class OV10FlirCamera"); void* o = man_create(m, id);
    void** t = *static_cast<void***>(o);
    auto camera = reinterpret_cast<unsigned char* (*)(void*)>(t[SLOT_CAMERA]); auto cond = reinterpret_cast<int (*)(void*)>(t[SLOT_COND]);
    auto point = reinterpret_cast<V3d* (*)(void*, V3d*)>(t[SLOT_POINT]); auto always = reinterpret_cast<bool (*)(void*)>(t[SLOT_ALWAYS]);
    auto regola = reinterpret_cast<void (*)(void*, Params*)>(t[SLOT_PARAMS]);
    check(cond(o) == SCREEN_BLACK && !always(o), "sensore spento: schermo nero e nessuna ripresa in piu'");
    check(camera(o) != nullptr, "sensore spento e aereo assente: una telecamera valida, non un puntatore vuoto");
    get_context = fake_context; world_pose = fake_pose;
    set("OV10_FLIR_VIDEO", 1); check(cond(o) == SCREEN_IR && always(o), "sensore acceso: ripresa infrarossa");
    { double w[18]{}; Params v{ reinterpret_cast<decltype(Params::data)>(w), 18, 18, 1 }; auto f = [&](int i) { return reinterpret_cast<float*>(w + i)[0]; };
      set("OV10_FLIR_IR_GAIN", .2); set("OV10_FLIR_IR_BLUR", .5); set("OV10_FLIR_WHOT", 1); regola(o, &v); const bool bianco = f(1) == 0 && f(2) == .2f && f(3) == .5f && f(5) == 0;
      set("OV10_FLIR_WHOT", 0); regola(o, &v); check(bianco && f(5) == 1 && f(4) == 0 && f(6) == 0, "guadagno, fuoco e polarita' al loro posto");
      Params vuoto{ nullptr, 0, 0, 0 }; regola(o, &vuoto); double due[2]{}; Params corto{ reinterpret_cast<decltype(Params::data)>(due), 2, 2, 1 }; regola(o, &corto); check(due[0] == 0 && due[1] == 0, "elenco vuoto o corto: non si tocca"); }
    plane.p[0] = -290000; plane.p[1] = 1500; plane.p[2] = 620000;
    const struct { double h, th, r, az, el, wx, wy, wz; const char* n; } k[] = {
        { 0, 0, 0, 0, 0, 1, 0, 0, "prua nord, avanti -> nord" }, { 0, 0, 0, 90, 0, 0, 0, 1, "torretta a destra -> est" }, { 90, 0, 0, 0, 0, 0, 0, 1, "prua est, avanti -> est" },
        { 90, 0, 0, -90, 0, 1, 0, 0, "prua est, torretta a sinistra -> nord" }, { 0, 0, 0, 0, -30, .8660254, -.5, 0, "giu' di 30" }, { 0, 20, 0, 0, -20, 1, 0, 0, "cabrata 20, torretta giu' 20 -> orizzonte" },
        { 0, 0, 90, 90, 0, 0, -1, 0, "ala destra a piombo, torretta a destra -> terra" }, { 0, 0, 0, 200, 0, -.9396926, 0, -.3420201, "fine corsa 200 gradi" }, { 0, 0, 0, 0, -84, .1045285, -.9945219, 0, "fine corsa -84" } };
    for (const auto& c : k) {
        attitude(c.h, c.th, c.r); set("OV10_FLIR_AZ", c.az); set("OV10_FLIR_EL", c.el); set("OV10_FLIR_FOV", 12);
        const float* f = reinterpret_cast<const float*>(camera(o) + 0x230);     // assi e posizione dentro Graphics::Camera, visti dal banco: servono solo qui
        const double e = fabs(f[0] - c.wx) + fabs(f[1] - c.wy) + fabs(f[2] - c.wz), pd = hypot(hypot(f[12] - plane.p[0], f[13] - plane.p[1]), f[14] - plane.p[2]);
        const double det = f[8] * (f[1] * f[6] - f[2] * f[5]) + f[9] * (f[2] * f[4] - f[0] * f[6]) + f[10] * (f[0] * f[5] - f[1] * f[4]);
        check(e < 1e-4 && fabs(det - 1) < 1e-4 && pd > 4.8 && pd < 5.7, "%s: errore %.1e, a %.2f m dall'origine", c.n, e, pd);
    }
    attitude(37, 8, -25); set("OV10_FLIR_AZ", 0); set("OV10_FLIR_EL", 0); set("OV10_FLIR_PX", -288000); set("OV10_FLIR_PY", 40); set("OV10_FLIR_PZ", 621500); set("OV10_FLIR_PT", 1);
    { const float* f = reinterpret_cast<const float*>(camera(o) + 0x230); double d[3] = { -288000 - f[12], 40 - f[13], 621500 - f[14] }, n = sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
      const double c = (d[0] * f[0] + d[1] * f[1] + d[2] * f[2]) / n; check(c > 0.99999, "punto agganciato al centro, in virata: %.4f gradi di scarto", acos(c > 1 ? 1 : c) / DEG); }
    V3d e{}; point(o, &e); check(fabs(e.x - plane.p[0]) < 6 && fabs(e.z - plane.p[2]) < 6, "punto di ripresa vicino all'aereo");
    if (auto proj = reinterpret_cast<float* (*)(const void*, float*)>(GetProcAddress(GetModuleHandleA("GraphicsVista.dll"), "?getProjectionDesc@Camera@Graphics@@QEBA?AUProjectionDesc@ed@@XZ"))) {
        float p[64]{}; proj(camera(o), p); check(fabs(p[1] / DEG - 12) < 0.01 && fabs(p[2] - ASPECT) < 1e-3, "campo orizzontale %.2f gradi per 12 chiesti, proporzioni %.3f", p[1] / DEG, p[2]); }
    set("OV10_FLIR_VIDEO", 0); check(cond(o) == SCREEN_BLACK, "spento di nuovo");
    man_destroy(m, o); check(true, "schermo distrutto da DCS senza errori");
    for (int i = 0; i < 200; i++) { void* q = man_create(m, id); camera(q); man_destroy(m, q); } check(true, "200 creazioni e distruzioni");
    printf("ERRORI %d\n", bad); TerminateProcess(GetCurrentProcess(), bad != 0);
}
