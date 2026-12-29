-- Livrea per l'OV-10D Bronco (open): modello da copiare. L'updater scrive questo file da solo: serve solo a chi installa a mano.
-- Livery for the OV-10D Bronco (open): template. The updater writes this file by itself: you only need it to install by hand.
--
-- Cartella / folder:  Saved Games\DCS\Liveries\OV-10D-Open\<nome della livrea>\
-- Dentro / inside:    description.lua + OV10_Paint.dds, OV10_Paint_B.dds, OV10_Paint_C.dds (BC1/DXT1, mipmap)
-- Nelle righe: materiale, tipo, nome del file senza .dds, false = il file e' in questa cartella (true = nelle texture della mod).
-- In each line: material, type, file name without .dds, false = the file is in this folder (true = in the mod's textures).

name = "La mia livrea / My livery"

livery = {
	{ "OV10_Paint",   DIFFUSE, "OV10_Paint",   false };		-- A: fusoliera / fuselage
	{ "OV10_Paint_B", DIFFUSE, "OV10_Paint_B", false };		-- B: ali e piano di coda / wings and tailplane
	{ "OV10_Paint_C", DIFFUSE, "OV10_Paint_C", false };		-- C: travi, derive, motori / booms, fins, engines
}

-- Se una tavola non l'hai fatta, cancella la sua riga: resta la vernice normale.
-- If you did not paint a sheet, delete its line: the normal paint stays.
