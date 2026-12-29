"""Registra l'uscita audio del PC mentre uno scenario gira in DCS, e segna quando comincia ogni fase. Serve pyaudiowpatch (WASAPI loopback, solo Windows), in un ambiente a parte.
Uso: python registra_audio.py SCENARIO CARTELLA_COLLAUDO USCITA [parte del nome del dispositivo]     (va lanciato insieme a run.ps1; aspetta che lo scenario parta e si ferma da solo)
Registra tutto quello che il PC suona: a PC fermo, senza altri programmi che fanno rumore. Il .wav resta in locale: contiene anche suoni di DCS, quindi non va nel progetto."""
import sys, time, wave, json, pathlib
import numpy as np, pyaudiowpatch as p

nome, cart, uscita = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
quale = sys.argv[4] if len(sys.argv) > 4 else None
a = p.PyAudio()
d = next((q for q in a.get_loopback_device_info_generator() if quale and quale.lower() in q["name"].lower()), None) or a.get_default_wasapi_loopback()
FS, N = int(d["defaultSampleRate"]), d["maxInputChannels"]
ev = lambda: next(iter(cart.rglob("eventi.txt")), None)
t0 = time.time()
while not (ev() and ev().stat().st_mtime > t0 and "PARTITA|" in ev().read_text("utf8", "replace") and nome in ev().read_text("utf8", "replace")):
    if time.time() - t0 > 300: sys.exit("lo scenario non e' partito")
    time.sleep(.2)
w = wave.open(str(uscita), "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(FS)
fatti = [0]
def cb(x, n, t, s):
    w.writeframes(np.frombuffer(x, np.int16).reshape(-1, N)[:, :2].tobytes()); fatti[0] += n; return None, p.paContinue
s = a.open(format=p.paInt16, channels=N, rate=FS, input=True, input_device_index=d["index"], frames_per_buffer=2048, stream_callback=cb)
fasi, visti, ultimo = [], 0, time.time()
finito = False
while not finito and time.time() - ultimo < 40 and time.time() - t0 < 600:      # finisce con "FINE" o quando il registro del gancio tace per 40 s (fra una fase e l'altra tace anche 10 s)
    try: righe = ev().read_text("utf8", "replace").splitlines()
    except Exception: break
    if len(righe) != visti:
        for r in righe[visti:]:
            q = r.split("|")
            finito = finito or len(q) > 2 and q[2] == "FINE"
            if len(q) > 3 and q[2] == "FASE": fasi.append((round(fatti[0] / FS, 2), q[3]))
        visti, ultimo = len(righe), time.time()
    time.sleep(.05)
s.stop_stream(); w.close()
uscita.with_suffix(".json").write_text(json.dumps(dict(dispositivo=d["name"], fs=FS, secondi=fatti[0] / FS, fasi=fasi), indent=1), "utf8")
print(uscita, round(fatti[0] / FS, 1), "s", fasi)
