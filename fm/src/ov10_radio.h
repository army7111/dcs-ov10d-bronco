#pragma once
// Corrente alle radio di DCS (radio.cpp). radio_step: 0 niente di nuovo, 1 accesa, 2 spenta, -1 errore dentro DCS (quella radio non si riprova), -2 funzioni non trovate (poi non riprova piu').
// radio_name: di quale radio parla l'ultima risposta diversa da 0 (UHF, FM1, FM2, HF; "scelta" = errore nel passare da una all'altra).
int radio_step(double dt);
const char* radio_name();
void radio_release();
