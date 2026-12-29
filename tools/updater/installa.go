package main

// L'installazione: cartelle, zip, scambio con copia di riserva, passaggio dal nome vecchio della mod.
// Scrive solo in Mods\aircraft\OV-10D-Open, OV-10D_Aggiorna, Missions\OV10_*.miz e, una volta sola, copia tasti e livree dal nome vecchio.

import (
	"archive/zip"
	"bytes"
	"errors"
	"fmt"
	"hash/crc32"
	"io"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"syscall"
	"time"
)

const (
	nome        = "OV-10D-Open"
	nomePrima   = "OV-10A-Open" // fino alla 0.2.0
	modulo      = "OV-10D Bronco (open source)"
	moduloPrima = "OV-10A Bronco (open source)"
	lavori      = "OV-10D_Aggiorna" // fuori da Mods: DCS non la guarda
)

// --- versioni ----------------------------------------------------------------------------------------------------------------------------------

var reVersione = regexp.MustCompile(`^v?\d{1,6}(\.\d{1,6}){1,3}$`)

func versioneValida(s string) bool { return reVersione.MatchString(s) }

// confronta come numeri: 0.1.10 viene dopo 0.1.9, 0.2 e' uguale a 0.2.0. Un testo che non e' una versione vale zero.
func confronta(a, b string) int {
	x, y := numeri(a), numeri(b)
	for i := range x {
		if x[i] != y[i] {
			if x[i] < y[i] {
				return -1
			}
			return 1
		}
	}
	return 0
}

func numeri(s string) (n [4]int) {
	if versioneValida(s) {
		for i, p := range strings.Split(strings.TrimPrefix(s, "v"), ".") {
			n[i], _ = strconv.Atoi(p)
		}
	}
	return n
}

var (
	reModulo = regexp.MustCompile(`(?m)^\s*local\s+self_ID\s*=\s*"([^"]+)"`)
	reVer    = regexp.MustCompile(`(?m)^\s*version\s*=\s*"([^"]+)"`)
)

// leggiEntry rende la versione se il testo e' l'entry.lua della nostra mod, altrimenti "".
func leggiEntry(b []byte) string {
	m, v := reModulo.FindSubmatch(b), reVer.FindSubmatch(b)
	if m == nil || v == nil || (string(m[1]) != modulo && string(m[1]) != moduloPrima) {
		return ""
	}
	return string(v[1])
}

func installata(cartella string) string {
	b, err := os.ReadFile(filepath.Join(cartella, "entry.lua"))
	if err != nil {
		return ""
	}
	return leggiEntry(b)
}

func destinazione(dcs, nome string) string { return filepath.Join(dcs, "Mods", "aircraft", nome) }

func versioneQui(dcs string) string {
	if v := installata(destinazione(dcs, nome)); v != "" {
		return v
	}
	return installata(destinazione(dcs, nomePrima))
}

// dueCopie: la nuova messa a mano senza togliere la vecchia.
func dueCopie(dcs string) bool {
	return installata(destinazione(dcs, nome)) != "" && installata(destinazione(dcs, nomePrima)) != ""
}

// --- cartelle ----------------------------------------------------------------------------------------------------------------------------------

// trovaDCS: prima le cartelle che hanno gia' la mod, poi quella usata per ultima.
func (o *opzioni) trovaDCS() []string {
	base := o.savedGames
	if base == "" {
		base = cartellaNota(idSavedGames, "Saved Games")
	}
	type c struct {
		p   string
		mod bool
		uso time.Time
	}
	var tutte []c
	for _, n := range []string{"DCS", "DCS.openbeta"} {
		p := filepath.Join(base, n)
		if !cartellaEsiste(p) {
			continue
		}
		x := c{p: p, mod: esiste(destinazione(p, nome)) || versioneQui(p) != ""}
		if s, err := os.Stat(filepath.Join(p, "Logs", "dcs.log")); err == nil {
			x.uso = s.ModTime()
		}
		tutte = append(tutte, x)
	}
	sort.SliceStable(tutte, func(i, j int) bool {
		if tutte[i].mod != tutte[j].mod {
			return tutte[i].mod
		}
		return tutte[i].uso.After(tutte[j].uso)
	})
	var r []string
	for _, x := range tutte {
		r = append(r, x.p)
	}
	return r
}

func controllaDestinazione(dcs string) error {
	if !cartellaEsiste(dcs) {
		return ferma(1, t("nonvalida", dcs))
	}
	// non la cartella del programma, che ha anche lei Mods\aircraft, ne' Saved Games stessa: li' DCS non vedrebbe la mod
	for _, x := range []string{`bin\DCS.exe`, `bin-mt\DCS.exe`, `bin\DCS_updater.exe`} {
		if fileEsiste(filepath.Join(dcs, x)) {
			return ferma(5, t("sbagliata", dcs))
		}
	}
	if !strings.HasPrefix(strings.ToUpper(filepath.Base(dcs)), "DCS") && !cartellaEsiste(filepath.Join(dcs, "Config")) && !cartellaEsiste(filepath.Join(dcs, "Logs")) {
		return ferma(5, t("sbagliata", dcs))
	}
	d := destinazione(dcs, nome)
	for _, p := range []string{filepath.Join(dcs, "Mods"), filepath.Join(dcs, "Mods", "aircraft"), d} {
		if collegamento(p) {
			return ferma(5, t("collegata", p))
		}
		if esiste(filepath.Join(p, ".git")) {
			return ferma(5, t("git", p))
		}
	}
	if fileEsiste(d) {
		return ferma(5, t("altramod", d))
	}
	if e, _ := os.ReadDir(d); len(e) > 0 && installata(d) == "" {
		return ferma(5, t("altramod", d))
	}
	if d = destinazione(dcs, nomePrima); installata(d) != "" {
		if collegamento(d) {
			return ferma(5, t("collegata", d))
		}
		if esiste(filepath.Join(d, ".git")) {
			return ferma(5, t("git", d))
		}
	}
	return nil
}

func (o *opzioni) dcsAperto() error {
	si, err := inEsecuzione(o.processi)
	if err != nil {
		return ferma(1, t("errore", err))
	}
	if si {
		return ferma(3, t("dcsaperto"))
	}
	return nil
}

func spazio(dir string, serve int64) error {
	for !cartellaEsiste(dir) && filepath.Dir(dir) != dir {
		dir = filepath.Dir(dir)
	}
	libero, ok := spazioLibero(dir)
	if ok && (serve < 0 || libero < uint64(serve)) {
		return ferma(1, t("spazio", filepath.VolumeName(dir), (serve+1<<20-1)>>20))
	}
	return nil
}

// rimuovi cancella senza mai entrare nei collegamenti: di quelli toglie solo il collegamento.
func rimuovi(p string) error {
	a, ok := attributi(p)
	if !ok {
		return nil
	}
	const solaLettura, cartella, rinvio = 1, 0x10, 0x400
	if a&solaLettura != 0 {
		os.Chmod(p, 0o666)
	}
	if a&cartella != 0 && a&rinvio == 0 {
		e, err := os.ReadDir(p)
		if err != nil {
			return err
		}
		for _, x := range e {
			if err := rimuovi(filepath.Join(p, x.Name())); err != nil {
				return err
			}
		}
	}
	return os.Remove(p)
}

// sposta una cartella o un file, mai sopra qualcosa che c'e' gia'. L'antivirus puo' tenere un file per un attimo: si riprova.
func sposta(da, a string, prove int) error {
	if esiste(a) {
		return fmt.Errorf("%s: %w", a, os.ErrExist)
	}
	if err := os.MkdirAll(filepath.Dir(a), 0o777); err != nil {
		return err
	}
	for i := 1; ; i++ {
		err := os.Rename(da, a)
		if err == nil || i >= prove {
			return err
		}
		time.Sleep(400 * time.Millisecond)
	}
}

// libero: il percorso, o lo stesso con un numero in fondo se c'e' gia' qualcosa.
func libero(p string) string {
	q := p
	for i := 2; esiste(q); i++ {
		q = fmt.Sprintf("%s (%d)", p, i)
	}
	return q
}

// elencoFile: percorsi relativi dei file, senza entrare nelle cartelle collegate, che finiscono nel secondo elenco.
func elencoFile(dir string) (r, collegate []string, err error) {
	var giu func(rel string) error
	giu = func(rel string) error {
		e, err := os.ReadDir(filepath.Join(dir, rel))
		if err != nil {
			return err
		}
		for _, x := range e {
			q := filepath.Join(rel, x.Name())
			a, ok := attributi(filepath.Join(dir, q))
			switch {
			case !ok:
			case a&0x10 != 0 && a&0x400 != 0:
				collegate = append(collegate, q)
			case a&0x10 != 0:
				if err := giu(q); err != nil {
					return err
				}
			default:
				r = append(r, q)
			}
		}
		return nil
	}
	err = giu("")
	return r, collegate, err
}

func copiaFile(da, a string) error {
	if err := os.MkdirAll(filepath.Dir(a), 0o777); err != nil {
		return err
	}
	in, err := os.Open(da)
	if err != nil {
		return err
	}
	defer in.Close()
	out, err := os.OpenFile(a, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o666)
	if err != nil {
		return err
	}
	_, err = io.Copy(out, in)
	return errors.Join(err, out.Close())
}

// --- zip ---------------------------------------------------------------------------------------------------------------------------------------

type infoZip struct {
	file, versione, mod, radice string
	byte                        int64
}

var (
	reMale  = regexp.MustCompile(`(?i)^\.\.?$|[<>:"|?*\x00-\x1f]|[ .]$|^(con|prn|aux|nul|com\d|lpt\d)(\.|$)`)
	reEntry = regexp.MustCompile(`^([^/]+/)?` + regexp.QuoteMeta(nome) + `/entry\.lua$`)
	reMiz   = regexp.MustCompile(`^OV10_[\w-]+\.miz$`)
)

func voce(f *zip.File) string { return strings.ReplaceAll(f.Name, `\`, "/") }

// esaminaZip legge l'indice: percorsi tutti ammessi, la nostra mod una volta sola, la versione, quanto occupa.
func esaminaZip(p string) (*infoZip, error) {
	z, err := zip.OpenReader(p)
	if err != nil {
		return nil, ferma(4, t("ziprotto"))
	}
	defer z.Close()
	var entry *zip.File
	quante := 0
	for _, f := range z.File {
		n := voce(f)
		for _, s := range strings.Split(strings.TrimSuffix(n, "/"), "/") {
			if s == "" || reMale.MatchString(s) {
				return nil, ferma(4, t("zipmale", n))
			}
		}
		if !filepath.IsLocal(filepath.FromSlash(n)) {
			return nil, ferma(4, t("zipmale", n))
		}
		if reEntry.MatchString(n) {
			entry = f
			quante++
		}
	}
	if quante != 1 {
		return nil, ferma(4, t("zipaltro"))
	}
	r, err := entry.Open()
	if err != nil {
		return nil, ferma(4, t("ziprotto"))
	}
	b, err := io.ReadAll(io.LimitReader(r, 1<<20))
	r.Close()
	if err != nil {
		return nil, ferma(4, t("ziprotto"))
	}
	i := &infoZip{file: p, versione: leggiEntry(b), mod: strings.TrimSuffix(voce(entry), "entry.lua")}
	i.radice = strings.TrimSuffix(i.mod, nome+"/")
	dll := false
	for _, f := range z.File {
		if n := voce(f); strings.HasPrefix(n, i.mod) {
			if f.UncompressedSize64 > math.MaxInt64/4 || i.byte > math.MaxInt64/4 {
				return nil, ferma(4, t("ziprotto"))
			}
			i.byte += int64(f.UncompressedSize64)
			dll = dll || (n == i.mod+"bin/OV10D_FM.dll" && f.UncompressedSize64 > 0)
		}
	}
	if i.versione == "" || !dll {
		return nil, ferma(4, t("zipaltro"))
	}
	return i, nil
}

func (l *lavoro) estrai(i *infoZip, dove string) error {
	z, err := zip.OpenReader(i.file)
	if err != nil {
		return ferma(4, t("ziprotto"))
	}
	defer z.Close()
	var tot int64
	buf := make([]byte, 1<<20)
	for _, f := range z.File {
		n := voce(f)
		if !strings.HasPrefix(n, i.mod) || n == i.mod {
			continue
		}
		rel := filepath.FromSlash(strings.TrimPrefix(n, i.mod))
		if !filepath.IsLocal(rel) {
			return ferma(4, t("zipmale", n))
		}
		p := filepath.Join(dove, rel)
		if strings.HasSuffix(n, "/") {
			if err := os.MkdirAll(p, 0o777); err != nil {
				return ferma(1, t("nonmessa", err))
			}
			continue
		}
		if err := l.estraiUno(f, p, buf, &tot, i.byte); err != nil {
			return err
		}
	}
	return nil
}

func (l *lavoro) estraiUno(f *zip.File, p string, buf []byte, tot *int64, tutto int64) error {
	if err := os.MkdirAll(filepath.Dir(p), 0o777); err != nil {
		return ferma(1, t("nonmessa", err))
	}
	in, err := f.Open()
	if err != nil {
		return ferma(4, t("ziprotto"))
	}
	defer in.Close()
	out, err := os.OpenFile(p, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o666)
	if err != nil {
		return ferma(1, t("nonmessa", err))
	}
	defer out.Close()
	var fatti uint64
	for {
		n, err := in.Read(buf)
		fatti += uint64(n)
		if fatti > f.UncompressedSize64 { // piu' grande di quanto dichiara
			return ferma(4, t("ziprotto"))
		}
		if _, e := out.Write(buf[:n]); e != nil {
			return ferma(1, t("nonmessa", e))
		}
		*tot += int64(n)
		if e := l.di(t("estraggo"), int(100*float64(*tot)/float64(max(tutto, 1)))); e != nil {
			return e
		}
		if err == io.EOF {
			break
		}
		if err != nil { // compresi i byte che non tornano col CRC
			return ferma(4, t("ziprotto"))
		}
	}
	if fatti != f.UncompressedSize64 {
		return ferma(4, t("ziprotto"))
	}
	if err := errors.Join(out.Sync(), out.Close()); err != nil { // sul disco davvero, prima di spostare la versione vecchia
		return ferma(1, t("nonmessa", err))
	}
	return nil
}

// mancante rende il primo file della mod che non c'e' o non ha la sua misura: l'antivirus puo' toglierne uno appena estratto.
func mancante(i *infoZip, dove string) (string, error) {
	z, err := zip.OpenReader(i.file)
	if err != nil {
		return "", ferma(4, t("ziprotto"))
	}
	defer z.Close()
	for _, f := range z.File {
		n, ok := strings.CutPrefix(voce(f), i.mod)
		if !ok || n == "" || strings.HasSuffix(n, "/") {
			continue
		}
		s, err := os.Lstat(filepath.Join(dove, filepath.FromSlash(n)))
		if err != nil || (n != "entry.lua" && uint64(s.Size()) != f.UncompressedSize64) { // in entry.lua si riporta FLIR_DLL
			return n, nil
		}
	}
	return "", nil
}

// --- scambio -----------------------------------------------------------------------------------------------------------------------------------

type percorsi struct{ base, mod, nuova, riserva, uscita, elenco, tuoi, buttare, missioni, segno, nostre string }

const timbri = "file_installati.txt" // dentro la mod: i file messi da questo programma con data, misura e impronta, per riconoscere quelli cambiati dal pilota e quelli spariti

func percorsiDi(dcs, nome string) percorsi {
	b := filepath.Join(dcs, lavori)
	return percorsi{b, destinazione(dcs, nome), filepath.Join(b, "nuova", nome), filepath.Join(b, "copia_di_riserva", nome), filepath.Join(b, "in_uscita", nome),
		filepath.Join(b, "file_della_mod.txt"), filepath.Join(b, "file_tuoi"),
		filepath.Join(b, "da_buttare"), filepath.Join(b, "missioni"), filepath.Join(b, "da_finire.txt"), filepath.Join(b, "missioni_nostre.txt")} // l'elenco raccoglie i file di tutte le versioni installate da qui
}

var nomeNuovo = strings.NewReplacer("OV-10A", "OV-10D", "OV10A_", "OV10D_", "ov10a_", "ov10d_").Replace // un file nostro col nome di prima

func crcDi(p string) (string, error) {
	f, err := os.Open(p)
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := crc32.NewIEEE()
	_, err = io.Copy(h, f)
	return fmt.Sprintf("%08x", h.Sum32()), err
}

// segnaFile scrive dentro la mod appena estratta la versione e quali file ci sono, e li aggiunge all'elenco di tutti i nostri.
func segnaFile(p percorsi, i *infoZip) error {
	z, err := zip.OpenReader(i.file) // le impronte ci sono gia'
	if err != nil {
		return err
	}
	defer z.Close()
	crc := map[string]string{}
	for _, f := range z.File {
		crc[strings.ToLower(filepath.FromSlash(strings.TrimPrefix(voce(f), i.mod)))] = fmt.Sprintf("%08x", f.CRC32)
	}
	if crc["entry.lua"], err = crcDi(filepath.Join(p.nuova, "entry.lua")); err != nil { // puo' essere cambiata: FLIR_DLL
		return err
	}
	file, _, err := elencoFile(p.nuova)
	if err != nil {
		return err
	}
	var b strings.Builder
	fmt.Fprintf(&b, "versione %s\r\n", i.versione)
	for _, r := range file {
		s, err := os.Lstat(filepath.Join(p.nuova, r))
		if err != nil {
			return err
		}
		fmt.Fprintf(&b, "%d %d %s %s\r\n", s.ModTime().Unix(), s.Size(), crc[strings.ToLower(r)], r)
	}
	if err := os.WriteFile(filepath.Join(p.nuova, timbri), []byte(b.String()), 0o666); err != nil {
		return err
	}
	f, err := os.OpenFile(p.elenco, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o666)
	if err != nil {
		return err
	}
	_, err = f.WriteString(strings.Join(file, "\r\n") + "\r\n")
	return errors.Join(err, f.Close())
}

type timbro struct {
	nome          string
	quando, lungo int64
	crc           string
}

// leggiTimbri rende niente se la mod non l'ha messa questo programma, o se dopo ci hanno copiato sopra a mano un'altra versione.
func leggiTimbri(dir string) map[string]timbro {
	b, _ := os.ReadFile(filepath.Join(dir, timbri))
	righe := strings.Split(strings.ReplaceAll(string(b), "\r", ""), "\n")
	if righe[0] != "versione "+installata(dir) {
		return nil
	}
	r := map[string]timbro{}
	for _, x := range righe[1:] {
		if c := strings.SplitN(x, " ", 4); len(c) == 4 {
			q, e1 := strconv.ParseInt(c[0], 10, 64)
			n, e2 := strconv.ParseInt(c[1], 10, 64)
			if e1 == nil && e2 == nil {
				r[strings.ToLower(c[3])] = timbro{c[3], q, n, c[2]}
			}
		}
	}
	return r
}

// rotta rende un file della mod che non c'e' piu', se ne manca uno: di solito l'ha tolto l'antivirus.
func rotta(dir string) string {
	m := ""
	for _, x := range leggiTimbri(dir) {
		if !esiste(filepath.Join(dir, x.nome)) && (m == "" || x.nome < m) {
			m = x.nome
		}
	}
	return m
}

// cambiato: la data da sola non basta, un altro disco o una copia la spostano.
func (x timbro) cambiato(p string) (bool, error) {
	s, err := os.Lstat(p)
	if err != nil {
		return false, err
	}
	if s.Size() != x.lungo {
		return true, nil
	}
	if d := s.ModTime().Unix() - x.quando; d >= -2 && d <= 2 {
		return false, nil
	}
	h, err := crcDi(p)
	return h != x.crc, err
}

// ritoccati: in una mod copiata a mano non ci sono timbri, ma un file modificato sul posto e' piu' recente di quando e' stato creato.
func ritoccati(dir string, file []string) map[string]bool {
	r := map[string]bool{}
	for _, f := range file {
		s, err := os.Lstat(filepath.Join(dir, f))
		if err != nil {
			continue
		}
		if w, ok := s.Sys().(*syscall.Win32FileAttributeData); ok && s.ModTime().UnixNano()-w.CreationTime.Nanoseconds() > int64(2*time.Minute) {
			r[f] = true
		}
	}
	if len(r) > len(file)/2 { // quasi tutti: le date non dicono niente
		return nil
	}
	return r
}

// salvaTuoi: prima di buttare una cartella della mod, i file aggiunti o cambiati dal pilota (una livrea, entry.lua) si mettono da parte.
func (l *lavoro) salvaTuoi(p percorsi, da, ora string) error {
	if !cartellaEsiste(da) {
		return nil
	}
	nostri := map[string]bool{timbri: true}
	if b, err := os.ReadFile(p.elenco); err == nil {
		for _, r := range strings.Split(string(b), "\n") {
			nostri[strings.ToLower(strings.TrimSpace(r))] = true
		}
	}
	messi := leggiTimbri(da)
	file, _, err := elencoFile(da)
	if err != nil {
		return err
	}
	var toccati map[string]bool
	if len(messi) == 0 {
		toccati = ritoccati(da, file)
	}
	v := installata(da)
	if v == "" {
		v = "altro"
	}
	dove := libero(filepath.Join(p.tuoi, v)) // ogni volta una cartella nuova: niente si sovrappone
	n := 0
	for _, r := range file {
		q := nomeNuovo(r)
		if strings.EqualFold(r, timbri) {
			continue
		}
		if x, si := messi[strings.ToLower(r)]; si {
			if si, err = x.cambiato(filepath.Join(da, r)); err != nil {
				return err
			} else if !si {
				continue
			}
		} else if len(messi) > 0 || toccati[r] { // non l'abbiamo messo noi, o ci ha messo le mani
		} else if nostri[strings.ToLower(r)] || nostri[strings.ToLower(q)] || esiste(filepath.Join(p.mod, r)) || esiste(filepath.Join(ora, q)) || (da != p.uscita && esiste(filepath.Join(p.uscita, r))) {
			continue
		}
		if err := sposta(filepath.Join(da, r), filepath.Join(dove, r), 5); err != nil {
			return err
		}
		n++
	}
	if n > 0 {
		l.nota(t("tuoi", n, dove))
	}
	return nil
}

// butta: prima si toglie di mezzo tutta insieme, poi si cancella. Se un file e' in uso resta intera dov'era.
func butta(p percorsi, dir string, volte int) error {
	if !cartellaEsiste(dir) {
		return nil
	}
	if err := sposta(dir, libero(filepath.Join(p.buttare, filepath.Base(dir))), volte); err != nil {
		return err
	}
	rimuovi(p.buttare) // quello che resta si riprova la prossima volta
	return nil
}

// conserva: la versione uscita diventa la copia di riserva. Se e' la stessa appena rimessa, o le manca un file, vale di piu' la riserva che c'e'.
func (l *lavoro) conserva(p percorsi) error {
	if !cartellaEsiste(p.uscita) {
		return nil
	}
	if v := installata(p.uscita); v == "" || ((v == installata(p.mod) || rotta(p.uscita) != "") && installata(p.riserva)+installata(filepath.Join(filepath.Dir(p.riserva), nomePrima)) != "") {
		if err := l.salvaTuoi(p, p.uscita, p.mod); err != nil {
			return err
		}
		return butta(p, p.uscita, 5)
	}
	if err := l.salvaTuoi(p, p.riserva, p.mod); err != nil {
		return err
	}
	if err := butta(p, p.riserva, 5); err != nil {
		return err
	}
	return sposta(p.uscita, p.riserva, 5)
}

// riprendi un aggiornamento interrotto (PC spento a meta'). altra: c'e' gia' la mod col nome nuovo, quindi questa non torna in Mods.
func (l *lavoro) riprendi(p percorsi, altra bool) error {
	rimuovi(p.buttare)
	if err := rimuovi(filepath.Dir(p.nuova)); err != nil {
		return ferma(1, t("cartinuso", filepath.Dir(p.nuova)))
	}
	if !cartellaEsiste(p.uscita) {
		return nil
	}
	if rotta(p.mod) != "" { // quella nuova e' rimasta a meta': si torna a quella di prima
		if l.salvaTuoi(p, p.mod, p.uscita) != nil || butta(p, p.mod, 5) != nil {
			return ferma(1, t("cartinuso", p.mod))
		}
	}
	if esiste(p.mod) || altra {
		if l.conserva(p) != nil {
			return ferma(1, t("cartinuso", p.base))
		}
		return nil
	}
	if err := sposta(p.uscita, p.mod, 5); err != nil {
		return ferma(1, t("cartinuso", p.uscita))
	}
	l.nota(t("ripresa"))
	return nil
}

// daSolo: un'installazione alla volta, anche fra due programmi aperti.
func (l *lavoro) daSolo(cosa func() error) error {
	lascia, ok := unico(`Local\OV10D_Bronco_aggiorna` + l.o.api) // api: vuoto, tranne nelle prove
	if !ok {
		return ferma(1, t("occupato"))
	}
	defer lascia()
	return cosa()
}

// recupera: se l'ultima volta il PC si e' spento a meta' dello scambio, la mod di prima torna subito al suo posto, anche senza rete.
func (l *lavoro) recupera(dcs string) error {
	p, v := percorsiDi(dcs, nome), percorsiDi(dcs, nomePrima)
	if (!cartellaEsiste(p.uscita) || (esiste(p.mod) && rotta(p.mod) == "")) && (!cartellaEsiste(v.uscita) || esiste(v.mod) || esiste(p.mod)) {
		return nil
	}
	if err := controllaDestinazione(dcs); err != nil {
		return err
	}
	if collegamento(p.base) {
		return ferma(5, t("collegata", p.base))
	}
	if err := l.o.dcsAperto(); err != nil {
		return err
	}
	return l.daSolo(func() error {
		if err := l.riprendi(p, false); err != nil {
			return err
		}
		return l.riprendi(v, esiste(p.mod))
	})
}

// daFinire: la versione nuova e' al suo posto, ma mancano tasti, livree o missioni.
func daFinire(dcs string) bool {
	if installata(destinazione(dcs, nome)) == "" {
		return false
	}
	return esiste(percorsiDi(dcs, nome).segno) || daCopiare(dcs, `Config\Input`, "tasti") || daCopiare(dcs, "Liveries", "livree")
}

// giaCopiati: una volta sola. Chi dopo cancella le livree copiate non se le ritrova.
func giaCopiati(dcs, chiave string) (string, bool) {
	f := filepath.Join(dcs, lavori, "nome_nuovo.txt")
	b, _ := os.ReadFile(f)
	return f, strings.Contains(string(b), chiave)
}

func segnaCopiati(dcs, chiave string) {
	f, gia := giaCopiati(dcs, chiave)
	if gia {
		return
	}
	os.MkdirAll(filepath.Dir(f), 0o777)
	if h, err := os.OpenFile(f, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o666); err == nil {
		h.WriteString(chiave + "\r\n")
		h.Close()
	}
}

func daCopiare(dcs, dentro, chiave string) bool {
	if _, gia := giaCopiati(dcs, chiave); gia || !cartellaEsiste(filepath.Join(dcs, dentro, nomePrima)) {
		return false
	}
	file, _, err := elencoFile(filepath.Join(dcs, dentro, nomePrima))
	return err == nil && len(file) > 0 && vuota(filepath.Join(dcs, dentro, nome))
}

// vuota: non c'e', o ha dentro solo cartelle vuote. Un collegamento conta come qualcosa.
func vuota(p string) bool {
	if !esiste(p) {
		return true
	}
	if collegamento(p) {
		return false
	}
	file, collegate, err := elencoFile(p)
	return err == nil && len(file)+len(collegate) == 0
}

// togliPrima: la cartella col nome vecchio diventa copia di riserva, accanto all'altra. Due copie in Mods DCS le caricherebbe tutte e due.
func (l *lavoro) togliPrima(p, v percorsi) (bool, error) {
	c := installata(v.mod) != ""
	if !c && !(cartellaEsiste(p.riserva) && cartellaEsiste(v.riserva)) { // dall'aggiornamento dopo basta una riserva
		return false, nil
	}
	if err := l.salvaTuoi(v, v.riserva, p.mod); err != nil {
		return false, err
	}
	if err := butta(v, v.riserva, 5); err != nil || !c {
		return false, err
	}
	return true, sposta(v.mod, v.riserva, 5)
}

// copiaNome porta una cartella dal nome vecchio al nuovo, tutto o niente, e solo se li' non c'e' ancora niente. L'originale resta.
func (l *lavoro) copiaNome(dcs, dentro, chiave string, avvisa bool) {
	da, a := filepath.Join(dcs, dentro, nomePrima), filepath.Join(dcs, dentro, nome)
	tmp := a + ".copia_in_corso" // nella stessa cartella: Liveries puo' stare su un altro disco
	if _, gia := giaCopiati(dcs, chiave); gia || !cartellaEsiste(da) {
		return
	}
	err := func() error {
		file, collegate, err := elencoFile(da)
		if err != nil || len(file)+len(collegate) == 0 {
			return err
		}
		if !vuota(a) {
			if avvisa && chiave == "tasti" {
				l.nota(t("giatasti", da))
			}
			segnaCopiati(dcs, chiave)
			return nil
		}
		if len(collegate) > 0 && (avvisa || len(file) > 0) {
			l.nota(t("collegate", da, strings.Join(collegate, ", ")))
		}
		if len(file) == 0 {
			return nil
		}
		if err := rimuovi(tmp); err != nil {
			return err
		}
		for i, r := range file {
			l.di(t("copio"+chiave), 100*i/len(file))
			if err := copiaFile(filepath.Join(da, r), filepath.Join(tmp, r)); err != nil {
				return err
			}
		}
		if fatti, _, err := elencoFile(tmp); err != nil || len(fatti) != len(file) {
			return errors.New("copia incompleta")
		}
		if err := rimuovi(a); err != nil { // qui e' vuota, o non c'e'
			return err
		}
		if err := sposta(tmp, a, 5); err != nil {
			return err
		}
		l.nota(t(chiave))
		segnaCopiati(dcs, chiave)
		return nil
	}()
	if err != nil {
		l.nota(t("nocopia", da, a))
		rimuovi(tmp)
	}
}

func (l *lavoro) copiaTuoi(dcs string, avvisa bool) {
	l.copiaNome(dcs, `Config\Input`, "tasti", avvisa)
	l.copiaNome(dcs, "Liveries", "livree", avvisa)
}

// preparaMissioni le mette accanto prima dello scambio: se poi ci si interrompe, si finisce senza riscaricare lo zip.
func preparaMissioni(i *infoZip, p percorsi) error {
	if err := rimuovi(p.missioni); err != nil {
		return err
	}
	z, err := zip.OpenReader(i.file)
	if err != nil {
		return err
	}
	defer z.Close()
	for _, e := range z.File {
		m, ok := strings.CutPrefix(voce(e), i.radice+"Missioni/")
		if !ok || !reMiz.MatchString(m) {
			continue
		}
		r, err := e.Open()
		if err != nil {
			return err
		}
		b, err := io.ReadAll(io.LimitReader(r, 64<<20))
		r.Close()
		if err != nil {
			return err
		}
		if err := os.MkdirAll(p.missioni, 0o777); err != nil {
			return err
		}
		if err := os.WriteFile(filepath.Join(p.missioni, m), b, 0o666); err != nil {
			return err
		}
	}
	return nil
}

// le missioni delle versioni uscite prima di questo programma: chi non le ha toccate non ne deve ritrovare la copia
const missioniPrima = "a1f50687 142c0b91 f35f5bd3 ea616ccd b0b60054 34452e7e"

// copiaMissioni: se la tua copia l'hai cambiata tu resta accanto, col nome .miz.vecchia.
func (l *lavoro) copiaMissioni(dcs string, p percorsi) {
	dir := filepath.Join(dcs, "Missions")
	pronte, _ := os.ReadDir(p.missioni)
	n := 0
	mie, _ := os.ReadFile(p.nostre)
	nostre := missioniPrima + " " + string(mie)
	segna := func(b []byte) error {
		h := fmt.Sprintf("%08x", crc32.ChecksumIEEE(b))
		if strings.Contains(nostre, h) {
			return nil
		}
		nostre += " " + h
		f, err := os.OpenFile(p.nostre, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0o666)
		if err != nil {
			return err
		}
		_, err = f.WriteString(h + "\r\n")
		return errors.Join(err, f.Close())
	}
	err := func() error {
		for _, e := range pronte {
			m := e.Name()
			if !reMiz.MatchString(m) {
				continue
			}
			b, err := os.ReadFile(filepath.Join(p.missioni, m))
			if err != nil {
				return err
			}
			if err := os.MkdirAll(dir, 0o777); err != nil {
				return err
			}
			f := filepath.Join(dir, m)
			qui, err := os.ReadFile(f)
			if err == nil && bytes.Equal(qui, b) {
				if err := segna(b); err != nil {
					return err
				}
				n++
				continue
			}
			nostra := err == nil && strings.Contains(nostre, fmt.Sprintf("%08x", crc32.ChecksumIEEE(qui)))
			if err := os.WriteFile(f+".nuova", b, 0o666); err != nil {
				return err
			}
			if nostra {
				if err := rimuovi(f); err != nil {
					return err
				}
			} else if esiste(f) {
				q := f + ".vecchia"
				for k := 2; esiste(q); k++ { // mai sopra una conservata prima: puo' essere del pilota
					q = fmt.Sprintf("%s.vecchia%d", f, k)
				}
				if err := sposta(f, q, 5); err != nil {
					return err
				}
				l.nota(t("missionetua", m, filepath.Base(q)))
			}
			if err := errors.Join(sposta(f+".nuova", f, 5), segna(b)); err != nil {
				return err
			}
			n++
		}
		return nil
	}()
	if err != nil {
		l.nota(t("nomissioni", dir))
	} else if n > 0 {
		l.nota(t("missioni", dir))
	}
}

func (l *lavoro) installa(dcs string, i *infoZip) error {
	defer l.sblocca()
	return l.daSolo(func() error {
		p, v := percorsiDi(dcs, nome), percorsiDi(dcs, nomePrima)
		if err := controllaDestinazione(dcs); err != nil {
			return err
		}
		if err := l.o.dcsAperto(); err != nil {
			return err
		}
		if collegamento(p.base) {
			return ferma(5, t("collegata", p.base))
		}
		if err := l.riprendi(p, false); err != nil {
			return err
		}
		if err := l.riprendi(v, esiste(p.mod)); err != nil {
			return err
		}
		if err := spazio(dcs, i.byte+100<<20); err != nil {
			return err
		}
		err := l.scambia(dcs, p, v, i)
		rimuovi(filepath.Dir(p.nuova))
		if err != nil {
			if !esiste(p.segno) {
				rimuovi(p.missioni)
			}
			return err
		}
		if l.o.guasto == "ucciso" {
			os.Exit(9)
		}
		l.finisci(dcs)
		if m, err := mancante(i, p.mod); err == nil && m != "" {
			return ferma(1, t("sparito", m))
		}
		return nil
	})
}

// finisci: la versione nuova e' al suo posto. Quello che qui non riesce si dice, ma non e' un errore.
func (l *lavoro) finisci(dcs string) {
	p, v := percorsiDi(dcs, nome), percorsiDi(dcs, nomePrima)
	if cartellaEsiste(p.uscita) {
		dove := p.riserva
		if l.conserva(p) != nil { // ci pensa riprendi la prossima volta
			dove = p.uscita
		}
		if x := installata(dove); x != "" {
			l.nota(t("riserva", x, dove))
		}
	}
	tolta, err := l.togliPrima(p, v)
	if err != nil && installata(v.mod) != "" {
		tolta = false
		l.nota(t("restata", v.mod))
	}
	if tolta {
		l.nota(t("riserva", installata(v.riserva), v.riserva))
	}
	l.copiaTuoi(dcs, tolta)
	l.copiaMissioni(dcs, p)
	rimuovi(p.missioni)
	rimuovi(p.segno)
	altre, _ := os.ReadDir(filepath.Dir(p.mod))
	for _, x := range altre {
		if d := filepath.Join(filepath.Dir(p.mod), x.Name()); !strings.EqualFold(d, p.mod) && !strings.EqualFold(d, v.mod) && installata(d) != "" {
			l.nota(t("doppia", d))
		}
	}
	for _, d := range l.o.trovaDCS() {
		if x := versioneQui(d); !strings.EqualFold(d, dcs) && x != "" && confronta(x, installata(p.mod)) < 0 {
			l.nota(t("altraDCS", d))
		}
	}
}

var (
	reFLIRno = regexp.MustCompile(`(?m)^\s*local\s+FLIR_DLL\s*=\s*false\b`)
	reFLIRsi = regexp.MustCompile(`(?m)^(\s*local\s+FLIR_DLL\s*=\s*)true\b`)
)

// riportaFLIR: chi aveva spento l'immagine del FLIR, come spiega il manuale, la ritrova spenta.
func (l *lavoro) riportaFLIR(p, v percorsi) error {
	prima := p.mod
	if !esiste(prima) {
		prima = v.mod
	}
	b, err := os.ReadFile(filepath.Join(prima, "entry.lua"))
	if err != nil || !reFLIRno.Match(b) {
		return nil
	}
	f := filepath.Join(p.nuova, "entry.lua")
	n, err := os.ReadFile(f)
	if err != nil {
		return err
	}
	if m := reFLIRsi.ReplaceAll(n, []byte("${1}false")); !bytes.Equal(m, n) {
		if err := os.WriteFile(f, m, 0o666); err != nil {
			return err
		}
		l.nota(t("flir"))
	}
	return nil
}

// scambia estrae accanto, poi due spostamenti: fuori la vecchia, dentro la nuova. Se il secondo non riesce, rimette la vecchia.
func (l *lavoro) scambia(dcs string, p, v percorsi, i *infoZip) error {
	if err := l.estrai(i, p.nuova); err != nil {
		return err
	}
	if installata(p.nuova) != i.versione {
		return ferma(4, t("ziprotto"))
	}
	if err := errors.Join(l.riportaFLIR(p, v), segnaFile(p, i), preparaMissioni(i, p)); err != nil {
		return ferma(1, t("nonmessa", err))
	}
	if err := controllaDestinazione(dcs); err != nil { // lo scaricamento dura minuti: si ricontrolla
		return err
	}
	if err := l.o.dcsAperto(); err != nil {
		return err
	}
	if l.o.guasto == "antivirus" {
		rimuovi(filepath.Join(p.nuova, "bin", "OV10D_FM.dll"))
	}
	if m, err := mancante(i, p.nuova); err != nil {
		return err
	} else if m != "" {
		return ferma(1, t("mancafile", m)+" "+t("nulla"))
	}
	if err := l.blocca(); err != nil {
		return err
	}
	l.di(t("scambio"), -1)
	gia := esiste(p.segno)
	if err := os.WriteFile(p.segno, []byte(i.versione), 0o666); err != nil {
		return ferma(1, t("nonmessa", err))
	}
	uscita := false
	if esiste(p.mod) {
		if err := sposta(p.mod, p.uscita, 5); err != nil {
			if !gia {
				rimuovi(p.segno)
			}
			return ferma(1, t("inuso"))
		}
		uscita = true
	}
	var err error
	if l.o.guasto == "scambio" {
		err = errors.New("guasto di prova")
	} else {
		err = sposta(p.nuova, p.mod, 25) // file appena scritti: l'antivirus li sta ancora leggendo
	}
	if err == nil {
		if l.o.guasto == "antivirus dopo" {
			rimuovi(filepath.Join(p.mod, "bin", "OV10D_FM.dll"))
		}
		var m string
		if m, err = mancante(i, p.mod); err == nil && m != "" {
			err = errors.New(t("mancafile", m))
		}
	}
	if err == nil {
		return nil
	}
	if !gia {
		rimuovi(p.segno)
	}
	if esiste(p.mod) { // via tutta insieme, cosi' in Mods non restano pezzi
		if e := butta(p, p.mod, 25); e != nil {
			if !uscita {
				return ferma(1, t("restarotta", err))
			}
			return ferma(1, t("nonrimessa", p.uscita, err))
		}
	}
	if !uscita {
		return ferma(1, t("nonmessa", err))
	}
	if sposta(p.uscita, p.mod, 25) != nil {
		return ferma(1, t("nonrimessa", p.uscita, err))
	}
	return ferma(1, t("ripristino", err))
}
