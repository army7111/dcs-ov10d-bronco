// Rumore riproducibile: stesso seme, stessa sequenza su ogni compilatore (splitmix64, dominio pubblico, come Dice in ov10_damage.h). Senza dipendenze da DCS.
#pragma once
#include <cmath>
#include <cstdint>

namespace ov10 {

struct Noise {
    std::uint64_t s = 1;
    double u() { std::uint64_t z = (s += 0x9E3779B97F4A7C15ull); z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; return (double)((z ^ (z >> 31)) >> 11) / 9007199254740992.0; }
    double pm() { return 2 * u() - 1; }                                                                          // -1..1 uniforme
    double gauss() { const double a = u(); return std::sqrt(-2 * std::log(1 - a)) * std::cos(6.283185307179586 * u()); }      // media 0, scarto 1
    // un passo di rumore filtrato a scarto unitario con costante di tempo T: discretizzazione esatta, non dipende dai fotogrammi
    void walk(double& x, double dt, double T) { const double k = std::exp(-dt / T); x = k * x + std::sqrt(1 - k * k) * gauss(); }
};

}  // namespace ov10
