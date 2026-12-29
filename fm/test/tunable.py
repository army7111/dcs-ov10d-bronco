# Copia ov10_core.h con le costanti modificabili a programma in corso: "const double X = ..." a inizio riga diventa "inline double X = ...",
# piu' un elenco nome -> indirizzo. Serve a sensitivity.cpp e yov10.cpp; il nucleo vero non cambia. Uso: tunable.py uscita.h
import re, sys, pathlib
here = pathlib.Path(__file__).resolve().parent.parent / "src"
src = (here / "ov10_core.h").read_text(encoding="utf-8").replace('#include "ov10_', f'#include "{here.as_posix()}/ov10_')      # la copia sta in obj
names, out, ns, body = [], [], "", False
for line in src.splitlines():
    m = re.match(r"namespace (\w+) \{", line)
    if m and m[1] != "ov10": ns = m[1]
    if line.startswith("inline ") and not line.rstrip().endswith("}"): body = True
    if line.startswith("}"):
        if body: body = False
        else: ns = ""
    if line.startswith("const double "):
        code = line.split("//")[0]
        for n, arr in re.findall(r"(\w+)(\[\w+\])?\s*=", code):
            full = (ns + "::" if ns else "") + n
            if ("PI", "D2R").count(n) == 0 and full not in [x[0] for x in names]: names.append((full, bool(arr)))
        line = "inline" + line[5:]
    out.append(line)
out.append("namespace ov10 {\nstruct Tunable { const char* name; double* p; int n; };\ninline Tunable TUNABLES[] = {")
for n, a in names: out.append(f'    {{"{n}", {n if a else "&" + n}, {f"(int)(sizeof({n}) / sizeof(double))" if a else 1}}},')
out.append("};\ninline Tunable* tunable(const char* n) { for (Tunable& t : TUNABLES) if (std::string(t.name) == n) return &t; return nullptr; }\n}")
pathlib.Path(sys.argv[1]).write_text("#include <string>\n" + "\n".join(out) + "\n", encoding="utf-8")
print(len(names), "costanti")
