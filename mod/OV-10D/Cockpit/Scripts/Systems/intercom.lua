-- OV-10D Bronco (open source): interfono, creato solo con UHF_REAL o FMHF_REAL (controls.lua).
-- Il dispositivo e' di DCS (avIntercom): il menu radio lo interroga per sapere quale radio trasmette. A noi basta che esista:
-- la radio la aggancia ics_panel.lua, che legge il pannello ICS vero (C-6533). Qui c'e' solo lo scheletro minimo che un avIntercom deve avere.
need_to_be_closed = false        -- resta aperto dopo il caricamento
GUI = {}                         -- nessuna finestra propria
function post_initialize() end   -- niente da preparare
function SetCommand() end        -- nessun comando proprio
