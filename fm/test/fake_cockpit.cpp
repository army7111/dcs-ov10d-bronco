// CockpitBase.dll finta: i parametri dell'abitacolo senza DCS, per fm/test/dll.py
#include <map>
#include <string>
static std::map<std::string, double> P;
#define X extern "C" __declspec(dllexport)
X void* ed_cockpit_get_parameter_handle(const char* n) { return &P[n]; }
X void ed_cockpit_update_parameter_with_number(void* h, double v) { *(double*)h = v; }
X bool ed_cockpit_parameter_value_to_number(const void* h, double& v, bool) { v = *(const double*)h; return true; }
// voce: si ricorda chi parla. Registrate solo le radio 9-12, come nel dcs.log
static int voice_calls = 0;
X bool ed_cockpit_voip_start_stop_transmission(unsigned id, bool on) { voice_calls++; if (id < 9 || id > 12) return false; P["FAKE_TALK"] = on ? id : 0; P["FAKE_CALLS"] = voice_calls; return true; }
X void ed_cockpit_voip_enable_for_transmission(unsigned id, bool on) { P["FAKE_ALLOW"] = on ? id : 0; }
X void fake_set(const char* n, double v) { P[n] = v; }
X double fake_get(const char* n) { return P[n]; }
X int fake_has(const char* n) { return (int)P.count(n); }
