"""Esegue uno spezzone Lua 5.1 con la lua.dll di DCS (nessun DCS avviato) e ne restituisce il testo.
Serve a tutti i controlli che leggono file di DCS. La cartella del gioco e' nella variabile d'ambiente DCS_DIR: gli altri script la prendono da qui.
Lo spezzone riceve R (cartella di DCS) e M (mod/OV-10D) e
restituisce una stringa; print() finisce nello stesso testo."""
import ctypes, os, pathlib, sys
MOD = pathlib.Path(__file__).resolve().parent.parent / "mod" / "OV-10D"
DCS = pathlib.Path(os.environ.get("DCS_DIR", r"F:\DCS World OpenBeta"))
if not (DCS / "bin/lua.dll").is_file():
    sys.exit(f"Non trovo DCS World in {DCS}: imposta la variabile d'ambiente DCS_DIR con la cartella del gioco (quella che contiene bin).")

def run(code: str) -> str:
    lua = ctypes.CDLL(str(DCS / "bin" / "lua.dll"))
    P, S, I = ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
    for name, res, args in (("luaL_newstate", P, []), ("luaL_openlibs", None, [P]), ("luaL_loadstring", I, [P, S]),
                            ("lua_pcall", I, [P, I, I, I]), ("lua_tolstring", S, [P, I, P]), ("lua_close", None, [P])):
        f = getattr(lua, name); f.restype = res; f.argtypes = args
    pre = (f"R=[[{DCS.as_posix()}/]] M=[[{MOD.as_posix()}/]] local out={{}} "
           "print=function(...) local t={...} for i=1,select('#',...) do t[i]=tostring(t[i]) end out[#out+1]=table.concat(t,'\\t') end "
           "local function main() ")
    L = lua.luaL_newstate(); lua.luaL_openlibs(L)
    rc = lua.luaL_loadstring(L, (pre + code + "\nend local r=main() if r then out[#out+1]=r end return table.concat(out,'\\n')").encode("utf-8"))
    rc = rc or lua.lua_pcall(L, 0, 1, 0)
    txt = (lua.lua_tolstring(L, -1, None) or b"").decode("utf-8", "replace")
    lua.lua_close(L)
    if rc: raise RuntimeError(txt)
    return txt
