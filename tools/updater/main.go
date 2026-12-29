// OV-10D Bronco per DCS World: controlla su GitHub se c'e' una versione nuova della mod e la installa.
// Codice GPL-3.0-or-later. Solo libreria standard di Go; non chiede password, non vuole permessi da amministratore, non manda dati a nessuno.
//
//	Finestra:         doppio clic
//	Senza finestra:   OV-10D_Updater.exe -silenzioso [-prova] [-cartella "...\Saved Games\DCS"] [-forza] [file.zip]
//	Livree:           OV-10D_Updater.exe -silenzioso -livree | -livrea nome-o-zip-o-cartella | -togli cartella
//
// Codici d'uscita: 0 fatto, 10 gia' aggiornata, 2 GitHub non raggiungibile, 3 DCS aperto, 4 file non valido, 5 cartella da non toccare, 1 altro errore.
package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"flag"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"runtime"
	"strings"
	"sync"
	"time"
)

type opzioni struct {
	cartella, zip            string
	prova, forza, silenzioso bool
	riavviato                bool
	livrea, togli            string
	livree                   bool
	// solo per tools/check_updater.py
	api, savedGames, guasto, foto string
	processi                      []string
}

// errore previsto: ha un codice d'uscita e un testo per l'utente.
type errore struct {
	codice int
	testo  string
}

func (e *errore) Error() string              { return e.testo }
func ferma(codice int, testo string) *errore { return &errore{codice, testo} }

// lavoro: quello che si sta facendo, letto anche dalla finestra mentre gira.
type lavoro struct {
	o     *opzioni
	ctx   context.Context
	basta context.CancelFunc
	rel   *release

	mu     sync.Mutex
	testo  string
	perc   int
	blocco bool // a meta' dello scambio non ci si ferma
	note   []string
	codice int
	esito  string
	dopo   func() // lo chiama la finestra, a lavoro finito
}

func nuovoLavoro(o *opzioni, rel *release) *lavoro {
	c, b := context.WithCancel(context.Background())
	return &lavoro{o: o, ctx: c, basta: b, rel: rel, perc: -1}
}

func (l *lavoro) annullato() bool { return l.ctx.Err() != nil }

// di aggiorna il testo e la barra (-1: non si sa quanto manca). Se si e' chiesto di annullare rende l'errore che ferma tutto.
func (l *lavoro) di(testo string, perc int) error {
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.annullato() && !l.blocco {
		return ferma(1, t("annullato"))
	}
	if l.o.silenzioso && testo != l.testo && perc < 0 {
		fmt.Println(testo)
	}
	l.testo, l.perc = testo, min(perc, 100)
	return nil
}

func (l *lavoro) nota(s string) { l.mu.Lock(); l.note = append(l.note, s); l.mu.Unlock() }
func (l *lavoro) sblocca()      { l.mu.Lock(); l.blocco = false; l.mu.Unlock() }
func (l *lavoro) blocca() error {
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.annullato() {
		return ferma(1, t("annullato"))
	}
	l.blocco = true
	return nil
}

// annulla: durante lo scambio non fa niente, finisce in un attimo.
func (l *lavoro) annulla() {
	l.mu.Lock()
	defer l.mu.Unlock()
	if !l.blocco {
		l.basta()
	}
}

// esegui riempie esito e codice, anche se qualcosa va storto davvero.
func (l *lavoro) esegui(cosa func() (string, error)) {
	defer l.basta()
	defer func() {
		if x := recover(); x != nil {
			l.codice, l.esito = 1, t("errore", x)
		}
	}()
	s, err := cosa()
	var e *errore
	switch {
	case err == nil:
		l.esito = s
	case errors.As(err, &e):
		l.codice, l.esito = e.codice, e.testo
	default:
		l.codice, l.esito = 1, t("errore", err)
	}
}

func (l *lavoro) faiInstalla(dcs string) (string, error) {
	if err := controllaDestinazione(dcs); err != nil {
		return "", err
	}
	if !l.o.prova {
		if err := l.o.dcsAperto(); err != nil {
			return "", err
		}
		if err := l.recupera(dcs); err != nil {
			return "", err
		}
	}
	ora, due := versioneQui(dcs), dueCopie(dcs)
	var i *infoZip
	var v string
	if l.o.zip != "" {
		if err := l.di(t("verifica"), -1); err != nil {
			return "", err
		}
		var err error
		if i, err = esaminaZip(l.o.zip); err != nil {
			return "", err
		}
		if l.rel == nil { // se GitHub risponde, anche lo zip locale si confronta
			l.rel, _ = l.leggiRelease()
		}
		if l.rel != nil && l.rel.Zip.Hash != "" && l.rel.Versione == i.versione {
			if err := l.controllaHash(l.o.zip, l.rel.Zip.Hash); err != nil {
				return "", err
			}
		} else {
			l.nota(t("nonverif"))
		}
		v = i.versione
	} else {
		if l.rel == nil {
			if err := l.di(t("controllo"), -1); err != nil {
				return "", err
			}
			var err error
			if l.rel, err = l.leggiRelease(); err != nil {
				return "", err
			}
		}
		v = l.rel.Versione
	}
	if c := confronta(v, ora); ora != "" && !l.o.forza && c <= 0 && !(c == 0 && (rotta(destinazione(dcs, nome)) != "" || (due && !esiste(percorsiDi(dcs, nome).segno)))) { // due copie: si reinstalla, e la vecchia si toglie
		l.codice = 10
		if due {
			l.nota(t("doppia", destinazione(dcs, nomePrima)))
		}
		if !l.o.prova {
			finita := false
			err := l.daSolo(func() error { // se ce n'e' gia' uno in corso ci pensa lui
				if err := l.blocca(); err != nil {
					return err
				}
				defer l.sblocca()
				if finita = esiste(percorsiDi(dcs, nome).segno); finita {
					l.finisci(dcs)
				} else {
					l.copiaTuoi(dcs, false)
				}
				return nil
			})
			if l.annullato() {
				return "", ferma(1, t("annullato"))
			}
			if err != nil {
				l.nota(err.Error())
			}
			l.aggiornaLivree(dcs)
			if finita {
				l.codice = 0
				return t("fatto", versioneQui(dcs)), nil
			}
		}
		if l.o.zip != "" {
			return t("vecchia", v, ora), nil
		}
		return t("aggiornata", ora), nil
	}
	if l.o.prova {
		return t("prova", v, destinazione(dcs, nome)), nil
	}
	if i == nil {
		tmp, err := cartellaTemporanea()
		if err != nil {
			return "", err
		}
		defer rimuovi(tmp)
		f := filepath.Join(tmp, l.rel.Zip.Nome)
		mb := (l.rel.Zip.Byte + 500000) / 1000000
		err = l.scarica(l.rel.Zip, f, l.o.pazienza(), func(n int64) {
			l.di(t("scarico", v, (n+500000)/1000000, mb), int(100*float64(n)/float64(max(l.rel.Zip.Byte, 1))))
		})
		if err != nil {
			return "", err
		}
		if i, err = esaminaZip(f); err != nil {
			return "", err
		}
		if i.versione != v {
			return "", ferma(4, t("zipversione", i.versione, v))
		}
	}
	if err := l.installa(dcs, i); err != nil {
		return "", err
	}
	l.aggiornaLivree(dcs)
	return t("fatto", i.versione), nil
}

var reTemporanea = regexp.MustCompile(`^OV-10D_[0-9a-f]{8}$`)

// cartellaTemporanea ne crea una nuova e toglie quelle lasciate da uno scaricamento ucciso a meta', se hanno piu' di un giorno.
func cartellaTemporanea() (string, error) {
	base := os.TempDir()
	e, _ := os.ReadDir(base)
	for _, x := range e {
		if s, err := x.Info(); err == nil && x.IsDir() && reTemporanea.MatchString(x.Name()) && time.Since(s.ModTime()) > 24*time.Hour {
			rimuovi(filepath.Join(base, x.Name()))
		}
	}
	b := make([]byte, 4)
	rand.Read(b)
	p := filepath.Join(base, "OV-10D_"+hex.EncodeToString(b))
	return p, os.Mkdir(p, 0o777)
}

// --- il programma aggiorna se stesso: quello nuovo sta nella stessa release della mod -----------------------------------------------------------

// aggiornaMe rende true se al posto di questo file ora c'e' quello nuovo, da avviare. Se non riesce si va avanti con questo.
func (l *lavoro) aggiornaMe() bool {
	f := l.rel.Programma
	io, err := os.Executable()
	if err != nil || l.o.riavviato || l.o.prova || f.Hash == "" || esiste(filepath.Join(filepath.Dir(io), "go.mod")) { // go.mod: e' appena stato compilato
		return false
	}
	if h, err := hashDi(io); err != nil || h == f.Hash {
		return false
	}
	if l.di(t("mestesso"), -1) != nil {
		return false
	}
	fatto := false
	defer func() {
		if !fatto && !l.annullato() {
			l.nota(t("nonme"))
		}
	}()
	nuovo, vecchio := io+".nuovo", io+".vecchio"
	rimuovi(nuovo)
	defer rimuovi(nuovo)
	if err := l.scarica(f, nuovo, min(l.o.pazienza(), 10*time.Second), nil); err != nil {
		return false
	}
	if rimuovi(vecchio) != nil || l.blocca() != nil {
		return false
	}
	defer l.sblocca()
	if sposta(io, vecchio, 5) != nil { // Windows lascia cambiare nome a un programma che gira, non cancellarlo
		return false
	}
	if sposta(nuovo, io, 25) != nil {
		sposta(vecchio, io, 25)
		return false
	}
	fatto = true
	return true
}

// tornaMe: Windows non fa partire il programma nuovo (o l'antivirus l'ha tolto): al suo posto torna quello di prima.
func (l *lavoro) tornaMe() {
	if io, err := os.Executable(); err == nil {
		if rimuovi(io) == nil {
			sposta(io+".vecchio", io, 25)
		}
	}
	l.nota(t("nonme"))
}

// riavvia con gli stessi argomenti, con la cartella scelta nella finestra e col file che vi e' stato lasciato sopra.
func riavvia(dcs, poi string) *exec.Cmd {
	io, _ := os.Executable()
	n := len(os.Args) - flag.NArg()
	x := append([]string{"-riavviato"}, os.Args[1:n]...)
	if dcs != "" { // dopo le altre opzioni, cosi' vince lei, e prima dello zip trascinato
		x = append(x, "-cartella", dcs)
	}
	if poi != "" {
		x = append(x, "-zip", poi)
	}
	c := exec.Command(io, append(x, os.Args[n:]...)...)
	c.Stdout, c.Stderr = os.Stdout, os.Stderr
	return c
}

func pulisci() { // quello di prima puo' essere ancora aperto per un attimo
	if io, err := os.Executable(); err == nil {
		for i := 0; i < 10 && rimuovi(io+".vecchio") != nil; i++ {
			time.Sleep(500 * time.Millisecond)
		}
	}
}

func main() {
	runtime.LockOSThread() // la finestra vive tutta su questo filo
	o := &opzioni{}
	var processi, l string
	flag.StringVar(&o.cartella, "cartella", "", "cartella di DCS nei salvataggi, quella che contiene Mods")
	flag.StringVar(&o.zip, "zip", "", "installa da uno zip gia' scaricato")
	flag.BoolVar(&o.prova, "prova", false, "controlla e dice che cosa farebbe, senza cambiare niente")
	flag.BoolVar(&o.forza, "forza", false, "reinstalla anche se la versione e' uguale o piu' vecchia")
	flag.BoolVar(&o.silenzioso, "silenzioso", false, "senza finestra")
	flag.StringVar(&l, "lingua", "", "it oppure en")
	flag.BoolVar(&o.riavviato, "riavviato", false, "uso interno: dopo aver aggiornato se stesso")
	flag.StringVar(&o.api, "api", "", "solo per le prove: http://127.0.0.1:PORTA")
	flag.StringVar(&o.savedGames, "savedgames", "", "solo per le prove")
	flag.StringVar(&o.guasto, "guasto", "", "solo per le prove")
	flag.StringVar(&o.livrea, "livrea", "", "installa una livrea: il suo nome nel catalogo, uno zip o una cartella")
	flag.StringVar(&o.togli, "togli", "", "sposta nel Cestino la livrea con questo nome di cartella")
	flag.BoolVar(&o.livree, "livree", false, "elenca le livree; con la finestra, apre quella pagina")
	flag.StringVar(&o.foto, "foto", "", "solo per le prove: disegna la finestra in un PNG")
	flag.StringVar(&processi, "processi", "DCS,DCS_server", "solo per le prove")
	flag.Parse()
	if l == "it" || (l == "" && italiano()) {
		lingua = 0
	}
	o.processi = strings.Split(processi, ",")
	if o.zip == "" && flag.NArg() > 0 { // lo zip trascinato sul programma
		o.zip = flag.Arg(0)
	}
	for _, p := range []*string{&o.zip, &o.cartella} {
		if *p != "" {
			if a, err := filepath.Abs(*p); err == nil {
				*p = a
			}
		}
	}
	if o.api != "" && !apiLocale(o.api) {
		os.Exit(1)
	}
	if !o.silenzioso {
		os.Exit(finestra(o))
	}
	console()
	pulisci()
	w := nuovoLavoro(o, nil)
	w.esegui(func() (string, error) {
		if o.cartella == "" {
			c := o.trovaDCS()
			if len(c) == 0 {
				return "", ferma(1, t("nocartella"))
			}
			o.cartella = c[0]
		}
		if o.livrea != "" || o.togli != "" || o.livree {
			return w.soloLivree(o.cartella)
		}
		if o.zip == "" && !o.prova {
			if err := w.di(t("controllo"), -1); err != nil {
				return "", err
			}
			err := w.recupera(o.cartella)
			if err != nil {
				return "", err
			}
			if w.rel, err = w.leggiRelease(); err != nil {
				return "", err
			}
			if w.aggiornaMe() {
				c := riavvia(o.cartella, "")
				if c.Run(); c.ProcessState != nil {
					os.Exit(c.ProcessState.ExitCode())
				}
				w.tornaMe()
			}
		}
		return w.faiInstalla(o.cartella)
	})
	fmt.Println(w.esito)
	for _, n := range w.note {
		fmt.Println(n)
	}
	os.Exit(w.codice)
}
