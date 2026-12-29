"""Controllo di sintassi dei file Lua del modulo con la lua.dll di DCS (carica soltanto, non esegue).
Uso: python tools/check_lua.py        (cartella di DCS: variabile DCS_DIR)"""
import ctypes, pathlib, sys
from dcs_lua import DCS
lua = ctypes.CDLL(str(DCS / "bin" / "lua.dll"))
lua.luaL_newstate.restype = ctypes.c_void_p
lua.luaL_loadfile.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
lua.lua_tolstring.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
lua.lua_tolstring.restype = ctypes.c_char_p
lua.lua_settop.argtypes = [ctypes.c_void_p, ctypes.c_int]
L = lua.luaL_newstate()
bad = 0
for f in sorted((pathlib.Path(__file__).parent.parent / "mod").rglob("*.lua")):
    rc = lua.luaL_loadfile(L, str(f).encode("mbcs"))
    msg = "" if rc == 0 else lua.lua_tolstring(L, -1, None).decode("utf-8", "replace")
    lua.lua_settop(L, 0)
    print(("ok   " if rc == 0 else "ERR  ") + str(f.name), msg)
    bad += rc != 0
sys.exit(1 if bad else 0)
