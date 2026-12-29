# Contribuire / Contributing

[English below](#english)

## Italiano

Il modo più utile di aiutare è volare e [segnalare](https://github.com/army7111/dcs-ov10d-bronco/issues) quello che non va, oppure indicare una **fonte** che corregge un nostro numero. Per una modifica grossa apri prima una segnalazione: si decide insieme se e come farla.

### Le regole

1. **Ogni numero ha la fonte.** Manuale e pagina, rapporto, misura. Se la fonte non c'è, il valore va marcato `STIMA` nel codice e detto nella PR.
2. **Niente materiale di altri.** Nessun file, modello, texture, suono o pezzo di codice preso da altre mod, da moduli di DCS o da Eagle Dynamics, nemmeno modificato.
3. **Niente manuali riservati.** Dai NATOPS e dal manuale tattico si citano i dati con la pagina. Trascrizioni, scansioni e figure non si caricano.
4. **Armi solo storiche:** un carico entra se un Bronco lo ha portato davvero, con la fonte in `reference/armamento_storico.md`.
5. **Di' che cosa hai provato** e che cosa no, e con quale versione di DCS.
6. **Niente dati personali** nei file: nomi, email, percorsi con il tuo nome utente, registri di DCS non controllati.

Codice e commenti sono in italiano, ma puoi scrivere in inglese. Argomenti di animazione, comandi e parametri seguono il contratto, `reference/dcs/07_contratto.md`.

### Prima della PR

Come si compila è in [docs/COMPILARE.md](docs/COMPILARE.md); che cosa fa ogni controllo in [tools/README.md](tools/README.md). Lancia almeno:

```
python -X utf8 tools/check_lua.py
python -X utf8 tools/check_module.py
python -X utf8 tools/check_input.py
```

Se hai toccato `fm/` anche `pwsh -File fm/test.ps1`; se hai toccato il manuale `python -X utf8 tools/check_manual.py`, e le due lingue insieme.

### Come arriva la tua modifica

Il ramo `main` di GitHub non è quello in cui si lavora. Lo sviluppo avviene in un ramo locale, `master`, e uno script (`tools/pubblica.sh`) ne pubblica l'albero intero in un commit solo. Quindi:

- la tua PR viene letta e discussa su GitHub, poi **riportata in `master`** con il tuo nome come autore, e arriva in `main` con la pubblicazione successiva;
- una PR unita direttamente su GitHub va riportata in `master` prima di pubblicare di nuovo, altrimenti verrebbe annullata. Lo script se ne accorge e si ferma;
- nella cronologia di `main` non vedrai il tuo commit separato: per questo nelle note di versione si ringrazia chi ha contribuito.

### Licenza

Quello che mandi esce con le stesse licenze del progetto: codice GPL-3.0-or-later, modelli, texture, suoni e documenti CC BY-SA 4.0. Mandando una PR dichiari che il lavoro è tuo, o che la sua licenza lo permette.

---

## English

The most useful help is to fly and [report](https://github.com/army7111/dcs-ov10d-bronco/issues) what is wrong, or to point us to a **source** that corrects one of our figures. For a large change open an issue first, so we can agree on whether and how to do it.

### The rules

1. **Every number has a source.** Manual and page, report, measurement. Without one, the value must be marked `STIMA` (estimate) in the code and mentioned in the PR.
2. **Nobody else's material.** No file, model, texture, sound or piece of code taken from other mods, DCS modules or Eagle Dynamics, not even modified.
3. **No restricted manuals.** Data from the NATOPS and the tactical manual are quoted with the page number. Do not upload transcriptions, scans or figures.
4. **Historical weapons only:** a loadout goes in if a Bronco really carried it, with the source in `reference/armamento_storico.md`.
5. **Say what you tested** and what you did not, and with which DCS version.
6. **No personal data** in the files: names, emails, paths with your user name, unchecked DCS logs.

Code and comments are in Italian, but you can write in English. Animation arguments, commands and parameters follow the contract, `reference/dcs/07_contratto.md`.

### Before the PR

See [docs/COMPILARE.md](docs/COMPILARE.md) (English summary at the end) for building and [tools/README.md](tools/README.md) for the checks. Run at least:

```
python -X utf8 tools/check_lua.py
python -X utf8 tools/check_module.py
python -X utf8 tools/check_input.py
```

If you touched `fm/`, also `pwsh -File fm/test.ps1`; if you touched the manual, `python -X utf8 tools/check_manual.py`, and both languages together.

### How your change gets in

The `main` branch on GitHub is not where the work happens. Development takes place in a local branch, `master`, and a script (`tools/pubblica.sh`) publishes its whole tree as a single commit. So:

- your PR is read and discussed on GitHub, then **carried over to `master`** with you as the author, and reaches `main` with the next publication;
- a PR merged directly on GitHub must be carried over to `master` before publishing again, or it would be undone. The script notices and stops;
- you will not see your separate commit in the history of `main`: that is why the release notes thank contributors.

### Licence

What you send is released under the project's licences: code GPL-3.0-or-later; models, textures, sounds and documents CC BY-SA 4.0. By sending a PR you state that the work is yours, or that its licence allows this.
