"""BDHI: a ogni prua il valore sotto l'indice deve essere la prua (rosa, arg 106) e le lancette 122 e 123 devono girare in senso orario.

    blender -b blender/ov10d_cockpit.blend --python tools/check_compass.py

La rosa e' disegnata col nord in alto e i valori in senso orario; vista dal pilota, una rotazione positiva attorno all'asse x del modello e' oraria.
"""
import bpy
from math import degrees
sc, bad = bpy.context.scene, 0
def turn(name, axis, arg):
    f = 100 + 100 * arg
    sc.frame_set(int(f), subframe=f % 1)
    return degrees(bpy.data.objects[name].rotation_euler[axis])
for hdg in (0, 30, 60, 90, 180, 270, 330):
    for name in ("HSI_card_front", "HSI_card_rear"):
        read = -turn(name, 0, hdg / 360) % 360              # rosa girata in senso orario di q: in alto si legge -q
        e = (read - hdg + 180) % 360 - 180
        if abs(e) > 1: bad += 1; print("ERRORE", name, "prua", hdg, "legge", round(read))
    for name in ("BDHI_ptr1_front", "BDHI_ptr2_front", "BDHI_ptr1_rear", "BDHI_ptr2_rear"):
        e = (turn(name, 0, hdg / 360) - hdg + 180) % 360 - 180   # rilevamento relativo: orario
        if abs(e) > 1: bad += 1; print("ERRORE", name, hdg)
print("BUSSOLE ERRORI", bad)
