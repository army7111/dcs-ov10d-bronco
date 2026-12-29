"""Segue in diretta un volo dell'OV-10 dalla telemetria di Tacview (DCS > Opzioni > Special > Tacview, porta 42674, solo da questo PC).

    python tools/tacview_live.py volo.csv     scrive un campione ogni 0.1 s e riprova finche' DCS non e' aperto; a video una riga ogni 5 s
Colonne: tempo, quota m, rollio, beccheggio, prua, gradi, e tutte le grandezze numeriche che Tacview manda per l'aereo (IAS, AOA, G...)."""
import csv, os, socket, sys, time

HOST, PORT, NAME = "127.0.0.1", 42674, "OV-10"
HELLO = b"XtraLib.Stream.0\nTacview.RealTimeTelemetry.0\nOV10-bench\n0\0"
T = ("lon", "lat", "alt", "roll", "pitch", "yaw", "u", "v", "hdg")


def split(line):
    """virgole protette da barra inversa: ACMI 2.x"""
    out, cur, esc = [], "", False
    for c in line:
        if esc: cur += c; esc = False
        elif c == "\\": esc = True
        elif c == ",": out.append(cur); cur = ""
        else: cur += c
    return out + [cur]


class Flight:
    def __init__(self): self.t, self.obj, self.ours = 0.0, {}, None

    def feed(self, line):
        """vero quando comincia un nuovo istante"""
        if line.startswith("#"):
            self.t = float(line[1:]); return True
        if line.startswith("-"):
            self.obj.pop(line[1:], None)
            if self.ours == line[1:]: self.ours = None
            return False
        f = split(line)
        if len(f) < 2 or f[0] == "0": return False
        o = self.obj.setdefault(f[0], {})
        for kv in f[1:]:
            k, _, v = kv.partition("=")
            if k == "T":
                p = v.split("|")
                names = T if len(p) == 9 else T[:6] if len(p) == 6 else T[:3] + (("u", "v") if len(p) == 5 else ())
                for n, x in zip(names, p):
                    if x: o[n] = float(x)                   # campo vuoto = invariato
            else:
                try: o[k] = float(v)
                except ValueError: o[k] = v
        if NAME in str(o.get("Name", "")): self.ours = f[0]
        return False


def run(path):
    while True:
        try:
            s = socket.create_connection((HOST, PORT), 3); s.settimeout(30); s.sendall(HELLO); buf = b""
            while b"\0" not in buf:
                d = s.recv(4096)
                if not d: raise OSError("rifiutato")
                buf += d
            buf = buf.split(b"\0", 1)[1]; fl = Flight(); print("COLLEGATO a Tacview", flush=True)
            cols, wr, last, shown = None, None, -1.0, -9.0
            if os.path.exists(path) and os.path.getsize(path) > 1000: os.replace(path, f"{os.path.splitext(path)[0]}_{time.strftime('%H%M%S')}.csv")      # il volo di prima non si perde
            with open(path, "w", newline="", encoding="utf-8") as out:
                while True:
                    *lines, buf = buf.split(b"\n")
                    for l in lines:
                        if fl.feed(l.decode("utf-8", "replace").strip("\r\ufeff")) and fl.ours:
                            o = fl.obj[fl.ours]
                            if cols is None and len([1 for v in o.values() if isinstance(v, float)]) > 6:
                                cols = list(T) + [k for k, v in o.items() if isinstance(v, float) and k not in T]      # T intera: a terra il rollio manca nel primo istante
                                wr = csv.writer(out); wr.writerow(["t"] + cols)
                            if wr and fl.t - last >= .1:
                                last = fl.t; wr.writerow([fl.t] + [o.get(c, "") for c in cols])
                            if wr and fl.t - shown >= 5:
                                shown = fl.t; out.flush()
                                print(f"t {fl.t:.0f} quota {o.get('alt', 0) / .3048:.0f} ft, rollio {o.get('roll', 0):.0f}, beccheggio {o.get('pitch', 0):.0f}, IAS {o.get('IAS', 0) / .514444:.0f} kt", flush=True)
                    d = s.recv(65536)
                    if not d: raise OSError("chiuso")
                    buf += d
        except (OSError, ValueError) as e:
            print("in attesa:", e, flush=True) if "-v" in sys.argv else None
            time.sleep(3)


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    run(sys.argv[1])
