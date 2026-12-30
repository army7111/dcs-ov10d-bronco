# Lancio di truppe dall'OV-10D: istruzioni per chi fa missioni e server

Provato in DCS in giocatore singolo; in multiplayer e con CTLD o MOOSE non ancora. Qualunque fanteria a bordo si lancia, comunque sia salita; a terra arriva lo stesso gruppo, vivo: stessi uomini, stessi tipi, stesso paese, stesso nome. Non serve nessun carico nell'armamento.

## Installare

Trigger ONCE, condizione TIME MORE 3, azione DO SCRIPT FILE `OV10_troops.lua`, dopo CTLD o MOOSE se ci sono. Non serve MIST. La mod OV-10D deve essere installata anche sul server. I giocatori non installano altro.

Il pilota smonta il portellone a terra, poi in volo accende la luce verde o usa F10 > Paradrop. Gli uomini saliti col menu Airborne Troops di DCS funzionano gia' cosi'.

## CTLD e MOOSE

```lua
-- ciribob CTLD, dopo averlo caricato
table.insert(ctld.aircraftTypeTable, 'OV-10D-Open')
ctld.unitLoadLimits['OV-10D-Open'] = 3
ctld.unitActions['OV-10D-Open'] = { crates = false, troops = true }
table.insert(ctld.loadableGroups, { name = 'Recon (3)', inf = 3, total = 3 })

-- MOOSE Ops.CTLD, prima di Start; il nome del gruppo deve avere uno dei prefissi di CTLD
my_ctld.enableFixedWing = true
my_ctld:AddAllowedFixedWingType('OV-10D-Open')
my_ctld:SetUnitCapabilities('OV-10D-Open', false, true, 0, 3, 13, 600)
-- se l'istanza e' una variabile locale; takeover: anche il suo comando di sbarco in volo passa da qui
OV10_TROOPS.use(my_ctld, { takeover = true })
```

Le squadre lanciate restano nelle tabelle di CTLD: si possono riprendere a bordo, e i JTAC partono. In MOOSE i genieri non si lanciano, e un carico esce sempre tutto insieme.
Il CTLD di VEAF ha un lancio suo: usare quello. I piloti soccorsi con CSAR (ciribob; MOOSE con `OV10_TROOPS.csar = { my_csar }`) restano a bordo.

## Script propri

Prima si carica `OV10_troops.lua`, poi il vostro script. Gira tutto solo sul server.

```lua
-- 'Bronco 1' e' il nome dell'UNITA' dell'aereo nell'editor, non del gruppo ne' del giocatore; va bene anche l'oggetto Unit
-- un gruppo vivo nella missione: chiamare board() prima di toglierlo
local alpha = Group.getByName('Alpha')
local id = OV10_TROOPS.board('Bronco 1', alpha)
alpha:destroy()                         -- se lo dimenticate, lo toglie lo script quando saltano

-- oppure uomini che esistono solo nelle vostre tabelle
OV10_TROOPS.board('Bronco 1', { name = 'Alpha', country = country.id.USA, weight = 270, units = {
  { type = 'Soldier M4', name = 'Alpha-1' }, { type = 'Soldier M4', name = 'Alpha-2' }, { type = 'Soldier M249', name = 'Alpha-3' } } })

OV10_TROOPS.unboard('Bronco 1', id)     -- scesi in altro modo: lo script li dimentica e basta
OV10_TROOPS.unload('Bronco 1', id)      -- aereo parcheggiato: scendono dietro la coda
OV10_TROOPS.aboard('Bronco 1')          -- elenco: id, source, name, country, units, jump
OV10_TROOPS.drop('Bronco 1')            -- true, oppure false e il motivo (tabella sotto)
OV10_TROOPS.on_landed(function(group, info)      -- info: aircraft, id, source, name, country, coalition, road, men, alive, lost, points; group e' nil se non e' vivo nessuno
  env.info(info.name .. ': ' .. info.alive .. ' / ' .. info.lost)
end)
```

| Motivo | Significato |
|---|---|
| door | il portellone e' ancora montato |
| ground | l'aereo non e' in volo |
| nobody | a bordo non c'e' nessuno che si possa lanciare |
| not released | lo script che li trasporta non li ha lasciati |
| limits | troppo basso o troppo veloce, solo con `strict = true` |
| no aircraft | nessun aereo vivo ha quel nome di unita' |

`weight` in kg: se c'e', lo script scrive il peso con setUnitInternalCargo e lo toglie al lancio; se manca, il peso resta affare vostro. Quella funzione scrive il totale: non usarla insieme a un altro script che pesa lo stesso aereo.

Se il server tiene gia' una sua tabella:

```lua
OV10_TROOPS.provider{ name = 'myserver',
  list = function(unitName, unit) return { { id = 1, name = 'Alpha', country = country.id.USA, units = { { type = 'Soldier M4', name = 'Alpha-1' } } } } end,
  take = function(unitName, load, men) return true end,      -- togliere questi uomini e il loro peso; true se fatto
  landed = function(group, info) end }
```

## Impostazioni

```lua
OV10_TROOPS.set{ stick = 3, road = 'auto', strict = false, menu = true, flag = 'landed' }      -- dopo aver caricato lo script
```

| Nome | Di serie | Significato |
|---|---|---|
| stick | 3 | uomini per lancio |
| road | auto | auto: aereo d'appoggio con le calotte di DCS, poi discesa calcolata per chi non e' uscito; virtual: solo discesa calcolata |
| run_in | 400 | metri volati dall'aereo d'appoggio prima del punto (STIMA) |
| behind, below | 60, 25 | dove nasce, metri dietro e sotto (STIMA) |
| near | 35 | metri: niente aereo d'appoggio con un altro aereo cosi' vicino. Tenerlo sotto `behind` (STIMA) |
| own_types | false | true: ognuno scende col suo tipo; false: chi non e' Soldier M4 scende come Soldier M4 e a terra torna se stesso |
| strict | false | true: fuori dai limiti il lancio e' rifiutato |
| flag | nessuno | flag aumentata di uno a ogni squadra a terra |
| types | OV-10D-Open | aerei serviti; per un altro: `types = { ['OV-10D-Open'] = { door = 437, signal = 438 }, ['UH-1H'] = {} }` |

## Da sapere

- **Nomi.** Chi salta tiene il nome del gruppo e quello di ogni uomo. Se un gruppo o un'unita' viva lo usa gia', prende il primo libero (`Alpha -2`): altrimenti DCS sostituirebbe quella viva. Usare sempre `group` e `info.name` ricevuti.
- **Perdite.** Chi muore in aria o cade in acqua e' perso, e `info.lost` lo conta. Chi e' ancora a bordo quando l'aereo e' distrutto e' perso con lui. Se l'aereo e' distrutto dopo la luce verde, chi stava saltando arriva lo stesso.
- **Piu' passaggi.** Con cinque uomini a bordo ne saltano tre e due restano per il passaggio dopo. Dopo l'atterraggio quei due scendono con F10 > Paradrop > `Parked: the men left over get out`: il menu di DCS non li vede piu'.
- **Aereo d'appoggio.** Per circa 25 secondi un lancio aggiunge un gruppo dell'IA di nome `OV10 jump 1`, `OV10 jump 2` e cosi' via. Saltare quel prefisso se il vostro script conta gli aerei, da' loro compiti o tiene i punti. Se un altro aereo gli arriva entro `near` metri, sparisce e vale la discesa calcolata.
- **Due aerei.** Possono lanciare insieme. Stare a piu' di 100 m dietro quello davanti, se no il suo lancio usa la discesa calcolata.
- **Senza questo script** le luci in cabina si accendono lo stesso, ma non esce nessuno.

## Se qualcosa non va

In dcs.log cercare `OV10TROOPS|`. `REFUSED` da' il motivo; `CARRIER ... FAILED` dice che la prima strada non ha lanciato e la seconda l'ha sostituita; `LANDED` chiude ogni squadra.
