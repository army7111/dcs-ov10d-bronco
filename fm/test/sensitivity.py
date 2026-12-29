# Graduatoria delle costanti STIMA: ognuna spostata ai due estremi del suo intervallo plausibile, effetto su quello che sente il pilota
# in unita' di soglia percepibile. Uso: sensitivity.py sens.exe cartella_mod  (sens.exe = sensitivity.cpp col nucleo di tunable.py)
import subprocess, sys, re
exe, mod = sys.argv[1:3]
R = {  # nome: (minimo, massimo) plausibili
    "aero::A_W": (4.2, 4.6), "aero::ALPHA0": (-.052, -.035), "aero::CLMIN": (-1.2, -.8), "aero::CD0_W": (.007, .0095), "aero::CM0": (-.08, -.05), "aero::FLAP_DCL[1]": (.75, .95), "aero::FLAP_DCM[1]": (-.24, -.14),
    "aero::TAU_AIL": (.32, .40), "aero::SPL_DCL": (.30, .60), "aero::SPL_DCD": (.03, .06), "aero::A_T": (3.4, 4.1), "aero::TAU_ELEV": (.31, .41), "aero::K_EPS": (.6, 1.0), "aero::K_EPS_T": (.3, .9), "aero::EPS0": (-.045, 0),
    "aero::EPS_SAT": (.06, .2), "aero::ETA_T": (.9, 1.0), "aero::A_V": (1.9, 2.5), "aero::TAU_RUD": (.50, .60), "aero::CY_BODY": (.35, .75), "aero::CM_BODY": (.6, 1.0), "aero::CM_MUNK": (.3, .5), "aero::CLMIN_FLAP": (.3, .6), "aero::CN_BODY": (-.10, -.03), "aero::CL_BETA": (-.17, -.08),
    "aero::PROP_CN": (.24, .38), "damper::KR": (.12, .35), "damper::WASHOUT": (1, 4), "eng::REV": (.35, .55), "eng::PITCH_TAU": (.4, 1.2), "eng::TAU": (.4, 1.2), "eng::CD_WINDMILL": (.05, .2), "eng::GI_THRUST": (.1, .25), "eng::BLOW": (.8, 1.2), "eng::SWIRL": (.2, .5), "eng::PFAC": (.0075, .013), "geo::FIN_WAKE": (.8, .92), "geo::FIN_RISE": (2, 4), "eng::PROP_I": (10, 22), "LAT_TAU": (.08, .25), "V_RUD": (113, 127),
    "mu_side": (.5, .8), "brake": (3500, 5500), "ixx": (14000, 17500), "iyy": (16000, 19500), "izz": (28500, 33500),
}
S = {"barra150": .06, "margine": .03, "barra_g": .02, "rollio190": 10, "tonneau_t": .2, "beccheggio_1s": 1.5, "corto_t": .05, "olandese_wn": .2, "olandese_z": .03, "smorzato_z": .05, "timone_v20": .1, "alettone_v20": .1, "flap_trim": .06, "vmc": 3, "stacco": 2, "corsa": 50, "frenata": 80, "vite": 20}
def run(*a):
    o = subprocess.run([exe, mod, *a], capture_output=True, text=True).stdout
    return {k: float(v) for k, v in re.findall(r"^(\w+) (\S+)$", o, re.M)}
base = run(); print("BASE  " + "  ".join(f"{k} {v:.3g}" for k, v in base.items())); rows = []
for n, (lo, hi) in R.items():
    d = {k: 0.0 for k in S}
    for x in (lo, hi):
        r = run(f"{n}={x}")
        for k in S:
            if k in r and abs(r[k] - base[k]) > abs(d[k]): d[k] = r[k] - base[k]
    e = sorted(((abs(d[k]) / S[k], k) for k in S), reverse=True); rows.append((sum(x * x for x, _ in e) ** .5, n, lo, hi, e, d))
for q, n, lo, hi, e, d in sorted(rows, reverse=True): print(f"{q:6.1f}  {n:18s} {lo:8g} .. {hi:<8g} " + "  ".join(f"{k} {d[k]:+.3g}" for x, k in e[:4] if x > .3))
