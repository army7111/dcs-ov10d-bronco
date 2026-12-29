package main

// Le livree fatte dagli altri: elenco, installazione da zip, cartella o immagini, rimozione nel Cestino.
// Scrive solo in Liveries\OV-10D-Open. Di un pacchetto prende soltanto description.lua, texture e testi: mai programmi.

import (
	"archive/zip"
	"errors"
	"fmt"
	"image"
	"io"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"unicode/utf8"
	"unsafe"
)

const (
	segnoLivrea = "livrea.txt" // dentro una livrea del catalogo: quale e', l'impronta del suo zip e poi i suoi file, per capire se li hai ritoccati
	livreaMax   = 2 << 30      // un pacchetto piu' grande di 2 GB non e' una livrea
	livreaFile  = 3000
)

type livrea struct {
	nome, cartella, dove string
	mod                  bool   // compresa nella mod: non si toglie
	id, hash             string // se viene dal catalogo
	byte                 int64
}

func cartellaLivree(dcs string) string { return filepath.Join(dcs, "Liveries", nome) }

// livreeDi: prima quelle dell'utente, poi quelle della mod.
func livreeDi(dcs string) (r []livrea) {
	for _, b := range []string{cartellaLivree(dcs), filepath.Join(destinazione(dcs, nome), "Liveries", nome)} {
		e, _ := os.ReadDir(b)
		for _, x := range e {
			d := filepath.Join(b, x.Name())
			l, err := os.ReadFile(filepath.Join(d, "description.lua"))
			if err != nil {
				continue
			}
			v := livrea{nome: x.Name(), cartella: x.Name(), dove: d, mod: b != cartellaLivree(dcs)}
			if s, err := leggiLua(l); err == nil && s.nome() != "" {
				v.nome = s.nome()
			}
			if s, err := os.ReadFile(filepath.Join(d, segnoLivrea)); err == nil && !v.mod {
				riga, _, _ := strings.Cut(strings.ReplaceAll(string(s), "\r", ""), "\n")
				if id, hash, _ := strings.Cut(strings.TrimSpace(riga), " "); strings.EqualFold(id, x.Name()) { // una copia con un altro nome e' dell'utente
					v.id, v.hash = id, hash
				}
			}
			file, _, _ := elencoFile(d)
			for _, f := range file {
				if s, err := os.Lstat(filepath.Join(d, f)); err == nil {
					v.byte += s.Size()
				}
			}
			r = append(r, v)
		}
	}
	return r
}

// segnaLivrea scrive da dove viene la livrea e com'erano i suoi file.
func segnaLivrea(dir string, v *voceCatalogo) error {
	file, _, err := elencoFile(dir)
	if err != nil {
		return err
	}
	righe := []string{v.ID + " " + v.Hash}
	for _, f := range file {
		s, err := os.Stat(filepath.Join(dir, f))
		if err != nil {
			return err
		}
		c, err := crcDi(filepath.Join(dir, f))
		if err != nil {
			return err
		}
		righe = append(righe, fmt.Sprintf("%d %s %s", s.Size(), c, f))
	}
	return os.WriteFile(filepath.Join(dir, segnoLivrea), []byte(strings.Join(righe, "\r\n")+"\r\n"), 0o666)
}

// ritoccata: una livrea del catalogo a cui l'utente ha cambiato, tolto o aggiunto dei file.
func ritoccata(dir string) bool {
	b, err := os.ReadFile(filepath.Join(dir, segnoLivrea))
	if err != nil {
		return true
	}
	suoi := map[string][2]string{}
	for _, r := range strings.Split(strings.ReplaceAll(string(b), "\r", ""), "\n")[1:] {
		if c := strings.SplitN(r, " ", 3); len(c) == 3 {
			suoi[strings.ToLower(c[2])] = [2]string{c[0], c[1]}
		}
	}
	file, collegate, err := elencoFile(dir)
	if err != nil || len(collegate) > 0 { // una cartella collegata ce l'ha messa lui
		return true
	}
	for _, f := range file {
		k := strings.ToLower(f)
		if k == segnoLivrea || k == "desktop.ini" || k == "thumbs.db" {
			continue
		}
		v, ok := suoi[k]
		if !ok {
			return true
		}
		delete(suoi, k)
		s, err := os.Stat(filepath.Join(dir, f))
		if err != nil || strconv.FormatInt(s.Size(), 10) != v[0] {
			return true
		}
		if c, err := crcDi(filepath.Join(dir, f)); err != nil || c != v[1] {
			return true
		}
	}
	return len(suoi) > 0
}

// --- pacchetti ---------------------------------------------------------------------------------------------------------------------------------

type filePacco struct {
	nome string // con le barre / e senza la cartella del pacchetto
	byte int64
	apri func() (io.ReadCloser, error)
}

// pacco: una cartella o uno zip, visti allo stesso modo.
type pacco struct {
	nome   string
	file   []filePacco
	indice map[string]int // nome minuscolo -> posto
	tutto  int64
	strani int    // collegamenti e simili: non si copiano
	solo   string // si e' scelto un file: vale la sua cartella, senza guardare le altre
	chiudi func() error
}

var errGrande = errors.New("troppo grande")

func (p *pacco) metti(f filePacco) error {
	k := strings.ToLower(f.nome)
	if _, ok := p.indice[k]; ok {
		return nil
	}
	if p.tutto += f.byte; p.tutto > livreaMax || len(p.file) >= livreaFile {
		return errGrande
	}
	p.indice[k] = len(p.file)
	p.file = append(p.file, f)
	return nil
}

// daCartella aggiunge i file di una cartella e delle sue sottocartelle. La prima puo' essere un collegamento (i Download spostati su un altro disco), le altre no.
func (p *pacco) daCartella(base, dentro string) error {
	e, err := os.ReadDir(filepath.Join(base, filepath.FromSlash(dentro)))
	if err != nil {
		return err
	}
	for _, x := range e {
		if n := path.Join(dentro, x.Name()); x.IsDir() {
			err = p.daCartella(base, n)
		} else if !x.Type().IsRegular() {
			p.strani++
		} else {
			err = p.daDisco(base, n)
		}
		if err != nil {
			return err
		}
	}
	return nil
}

func (p *pacco) daDisco(base, n string) error {
	q := filepath.Join(base, filepath.FromSlash(n))
	i, err := os.Stat(q)
	if err != nil {
		return err
	}
	if !i.Mode().IsRegular() {
		return errors.New("non e' un file")
	}
	return p.metti(filePacco{n, i.Size(), func() (io.ReadCloser, error) { return os.Open(q) }})
}

// daFile: l'utente ha scelto un file solo. Della sua cartella, che puo' essere quella dei Download, contano la descrizione e le tavole del kit;
// le texture che la descrizione nomina le aggiunge cerca.
func (p *pacco) daFile(q string) error {
	scelto := filepath.Base(q)
	p.solo = filepath.Dir(q)
	p.nome = filepath.Base(p.solo)
	e, err := os.ReadDir(p.solo)
	if err != nil {
		return err
	}
	for _, x := range e {
		n := x.Name()
		lua := strings.EqualFold(n, "description.lua")
		if x.IsDir() || !lua && !reTavola.MatchString(n) && !strings.EqualFold(n, "anteprima.jpg") {
			continue
		}
		if lua && reTavola.MatchString(scelto) && !nomina(filepath.Join(p.solo, n), scelto) {
			continue // la descrizione di un'altra livrea, rimasta li'
		}
		if err := p.daDisco(p.solo, n); err != nil {
			return err
		}
	}
	return nil
}

// nomina: la descrizione q usa l'immagine scelta.
func nomina(q, scelto string) bool {
	b, err := leggiTutto(filePacco{apri: func() (io.ReadCloser, error) { return os.Open(q) }}, 1<<20)
	if err != nil {
		return false
	}
	d, err := leggiDescrizione(b)
	if err != nil {
		return false
	}
	return slices.ContainsFunc(d.voci(), func(v voceLivrea) bool {
		return !v.comune && strings.EqualFold(pulisciTexture(v.texture()), pulisciTexture(scelto))
	})
}

func apriPacco(q string) (*pacco, error) {
	p := &pacco{nome: filepath.Base(q), indice: map[string]int{}, chiudi: func() error { return nil }}
	if cartellaEsiste(q) {
		if p.daCartella(q, ".") != nil {
			return nil, ferma(4, t("livzip"))
		}
		return p, nil
	}
	if fileEsiste(q) && !strings.EqualFold(filepath.Ext(q), ".zip") {
		if p.daFile(q) != nil {
			return nil, ferma(4, t("livzip"))
		}
		return p, nil
	}
	z, err := zip.OpenReader(q)
	if err != nil {
		return nil, ferma(4, t("livzip"))
	}
	p.nome, p.chiudi = strings.TrimSuffix(p.nome, filepath.Ext(p.nome)), z.Close
	for _, f := range z.File {
		n := f.Name
		if f.NonUTF8 && !utf8.ValidString(n) { // gli zip fatti da Windows scrivono gli accenti alla vecchia maniera
			n = daPagina(n, 1)
		}
		n = strings.ReplaceAll(n, `\`, "/")
		cartella := strings.HasSuffix(n, "/")
		for strings.HasPrefix(n, "./") { // chi comprime "la cartella di adesso" mette ./ davanti a tutto
			n = n[2:]
		}
		if n = strings.TrimSuffix(n, "/"); n == "" && cartella {
			continue
		}
		for _, s := range strings.Split(n, "/") {
			if s == "" || reMale.MatchString(s) {
				z.Close()
				return nil, ferma(4, t("livmale", n))
			}
		}
		if cartella || strings.HasPrefix(strings.ToUpper(n), "__MACOSX/") {
			continue
		}
		if !f.Mode().IsRegular() {
			p.strani++
			continue
		}
		if f.UncompressedSize64 > livreaMax || p.metti(filePacco{n, int64(f.UncompressedSize64), f.Open}) != nil {
			z.Close()
			return nil, ferma(4, t("livzip"))
		}
	}
	return p, nil
}

var (
	reTavola  = regexp.MustCompile(`(?i)^(OV10_Paint(?:_B|_C)?)(_RoughMet|_Normal)?\.(png|jpe?g|dds)$`)
	reLivFile = regexp.MustCompile(`(?i)\.(dds|png|jpe?g|tga|bmp)$`)
	reImm     = regexp.MustCompile(`(?i)\.(png|jpe?g)$`)
	reTexture = regexp.MustCompile(`(?i)\.(dds|tga|bmp)$`)
	reLeggimi = regexp.MustCompile(`(?i)^(leggimi|read[ _-]?me|licen[sz]a|licen[sc]e|crediti|credits)[^/]*\.(txt|md)$`)
	reVernice = regexp.MustCompile(`^OV10_Paint(_B|_C)?$`)
)

// dentro trova le livree di un pacchetto: le cartelle con description.lua, oppure quelle con le tavole del kit.
func (p *pacco) dentro() ([]string, error) {
	var conLua, conTavole []string
	for _, f := range p.file {
		dir, n := path.Dir(f.nome), path.Base(f.nome)
		if strings.EqualFold(n, "description.lua") {
			conLua = append(conLua, dir)
		} else if reTavola.MatchString(n) && !slices.Contains(conTavole, dir) {
			conTavole = append(conTavole, dir)
		}
	}
	r := conLua
	for _, d := range conTavole { // le tavole dentro una livrea che ha gia' la sua descrizione sono sue
		if !slices.ContainsFunc(conLua, func(x string) bool { return sotto(x, d) }) {
			r = append(r, d)
		}
	}
	if len(r) == 0 {
		return nil, ferma(4, t("livniente"))
	}
	return r, nil
}

// sotto: q e' la cartella d o sta dentro di lei.
func sotto(d, q string) bool {
	_, dentro := resto(d, q)
	return dentro || strings.EqualFold(d, q)
}

// resto: il percorso di q a partire dalla cartella d, se sta davvero dentro di lei.
func resto(d, q string) (string, bool) {
	if d == "." {
		return q, true
	}
	n, p := strings.Count(d, "/")+1, strings.Split(q, "/")
	if len(p) <= n || !strings.EqualFold(strings.Join(p[:n], "/"), d) {
		return "", false
	}
	return strings.Join(p[n:], "/"), true
}

// cerca una texture partendo dalla cartella d. Il nome nella descrizione puo' avere l'estensione, delle sottocartelle o ../
func (p *pacco) cerca(d, tex string) (int, bool) {
	q := path.Join(d, tex)
	if strings.HasPrefix(tex, "/") || strings.Contains(tex, ":") || q == ".." || strings.HasPrefix(q, "../") {
		return 0, false
	}
	for _, e := range []string{".dds", ".tga", ".bmp", ".png", ".jpg", ".jpeg"} { // fra x.dds e x.png vince il DDS
		if p.solo != "" && !slices.ContainsFunc(strings.Split(q+e, "/"), reMale.MatchString) {
			p.daDisco(p.solo, q+e)
		}
		if i, ok := p.indice[strings.ToLower(q+e)]; ok {
			return i, true
		}
	}
	return 0, false
}

func pulisciTexture(s string) string {
	s = strings.ReplaceAll(leggibile(s), `\`, "/")
	if reLivFile.MatchString(s) {
		s = strings.TrimSuffix(s, path.Ext(s))
	}
	return s
}

var reNonNome = regexp.MustCompile(`[<>:"/\\|?*\x00-\x1f]`)

func nomeCartella(s string) string {
	s = strings.Trim(reNonNome.ReplaceAllString(s, " "), " .")
	if r := []rune(s); len(r) > 80 {
		s = strings.Trim(string(r[:80]), " .")
	}
	if s == "" || reMale.MatchString(s) {
		s = "Livrea " + s
	}
	return strings.TrimSpace(s)
}

// faiLivrea installa le livree di uno zip o di una cartella. v: la voce del catalogo da cui viene, se viene da li'.
func (l *lavoro) faiLivrea(dcs, da string, v *voceCatalogo) (string, error) {
	if err := controllaPerLivree(dcs, v); err != nil {
		return "", err
	}
	if err := l.di(t("livleggo"), -1); err != nil {
		return "", err
	}
	p, err := apriPacco(da)
	if err != nil {
		return "", err
	}
	defer p.chiudi()
	dove, err := p.dentro()
	if err != nil {
		return "", err
	}
	if len(dove) > 30 { // una cartella intera trascinata per sbaglio
		return "", ferma(4, t("livtroppe", len(dove)))
	}
	if v != nil && len(dove) != 1 {
		return "", ferma(4, t("livzip"))
	}
	var messe, incomplete, scartate []string
	saltati := 0
	err = l.daSolo(func() error {
		tmp := filepath.Join(cartellaLivree(dcs), "OV-10D_in_corso") // qui dentro, sullo stesso disco: Liveries puo' essere un collegamento
		defer rimuovi(tmp)
		usati := map[string]bool{}
		for _, d := range dove {
			n := path.Base(d)
			if d == "." {
				n = p.nome
			}
			if v != nil {
				n = v.ID
			}
			if n = nomeCartella(n); usati[strings.ToLower(n)] { // due cartelle con lo stesso nome nello stesso pacchetto
				if s := path.Base(path.Dir(d)); s != "." {
					n = nomeCartella(s + " " + n)
				}
				for i, b := 2, n; usati[strings.ToLower(n)]; i++ {
					n = fmt.Sprintf("%s (%d)", b, i)
				}
			}
			usati[strings.ToLower(n)] = true
			if err := rimuovi(tmp); err != nil {
				return ferma(1, t("cartinuso", tmp))
			}
			x := filepath.Join(tmp, n)
			r, err := l.preparaLivrea(p, d, dove, dcs, x, n)
			var e *errore
			if errors.As(err, &e) && e.codice == 4 && len(dove) > 1 { // le altre dello stesso pacchetto possono andare bene
				scartate = append(scartate, e.testo)
				continue
			} else if err != nil {
				return err
			}
			if v != nil {
				if err := segnaLivrea(x, v); err != nil {
					return ferma(1, t("livnonmessa", n, err))
				}
			}
			if err := l.blocca(); err != nil {
				return err
			}
			fine := filepath.Join(cartellaLivree(dcs), n)
			err = l.scambiaLivrea(x, fine, n, v == nil || ritoccata(fine))
			l.sblocca()
			if err != nil {
				return err
			}
			messe = append(messe, r.nome)
			if saltati += r.saltati; len(r.mancano) > 0 {
				s := strings.Join(r.mancano, ", ")
				if len(dove) > 1 {
					s = r.nome + " (" + s + ")"
				}
				incomplete = append(incomplete, s)
			}
		}
		return nil
	})
	if err == nil && len(messe) == 0 {
		err = ferma(4, strings.Join(scartate, " "))
		scartate = nil
	}
	if len(incomplete) > 0 {
		l.nota(t("livmancano", strings.Join(incomplete, ", ")))
	}
	for _, s := range scartate {
		l.nota(s)
	}
	if err != nil {
		if len(messe) > 0 {
			if l.annullato() {
				return "", ferma(1, t("livameta", strings.Join(messe, ", ")))
			}
			l.nota(t("livmesse", strings.Join(messe, ", ")))
		}
		return "", err
	}
	if saltati += p.strani; saltati > 0 && p.solo == "" {
		l.nota(t("livsaltati", saltati))
	}
	if si, _ := inEsecuzione(l.o.processi); si {
		l.nota(t("livriavvia"))
	}
	return t("livmesse", strings.Join(messe, ", ")), nil
}

// scambiaLivrea: dillo se quella di prima era dell'utente o l'aveva ritoccata. Quella di prima si mette da parte col nome cambiato, e va nel Cestino solo quando quella nuova e' al suo posto.
func (l *lavoro) scambiaLivrea(nuova, fine, n string, dillo bool) error {
	prima := ""
	if esiste(fine) {
		if collegamento(fine) {
			return ferma(5, t("collegata", fine))
		}
		prima = libero(fine + t("livprima"))
		if err := sposta(fine, prima, 10); err != nil {
			return ferma(1, t("livinuso", n))
		}
	}
	if err := sposta(nuova, fine, 10); err != nil {
		if prima != "" {
			if e := sposta(prima, fine, 25); e != nil {
				return ferma(1, t("livnonmessa", n, err)+" "+t("livdaparte", filepath.Base(prima)))
			}
		}
		return ferma(1, t("livnonmessa", n, err))
	}
	if prima != "" {
		if nelCestino(prima) != nil {
			l.nota(t("livdaparte", filepath.Base(prima)))
		} else if dillo {
			l.nota(t("livsostituita", filepath.Base(prima)))
		}
	}
	return nil
}

// controllaPerLivree: la mod c'e', e una livrea del catalogo non va sopra una cartella fatta dall'utente.
func controllaPerLivree(dcs string, v *voceCatalogo) error {
	if dcs == "" {
		return ferma(1, t("nocartella"))
	}
	if versioneQui(dcs) == "" {
		return ferma(1, t("livmod"))
	}
	if fileEsiste(cartellaLivree(dcs)) {
		return ferma(1, t("cartinuso", cartellaLivree(dcs)))
	}
	if v == nil {
		return nil
	}
	if d := filepath.Join(cartellaLivree(dcs), v.ID); collegamento(d) {
		return ferma(5, t("collegata", d))
	} else if esiste(d) {
		for _, x := range livreeDi(dcs) {
			if !x.mod && x.id == v.ID {
				return nil
			}
		}
		return ferma(5, t("livtuaqui", v.ID))
	}
	return nil
}

type esitoLivrea struct {
	nome    string // quello che si vedra' in DCS
	mancano []string
	saltati int
}

type daCopiareLivrea struct {
	da   int
	a    string      // con le barre /
	voce *voceLivrea // immagine da convertire: a che cosa serve
}

// preparaLivrea scrive in dove la livrea pronta. tutte: le altre livree del pacchetto, i cui file non sono suoi.
func (l *lavoro) preparaLivrea(p *pacco, d string, tutte []string, dcs, dove, n string) (*esitoLivrea, error) {
	r := &esitoLivrea{nome: n}
	var desc *descrizione
	if i, ok := p.indice[strings.ToLower(path.Join(d, "description.lua"))]; ok {
		b, err := leggiTutto(p.file[i], 1<<20)
		if err != nil {
			return nil, ferma(4, t("livzip"))
		}
		if desc, err = leggiDescrizione(b); err == errComandi {
			return nil, ferma(4, t("livcomandi", n))
		} else if err != nil {
			return nil, ferma(4, t("livaltro", n))
		}
		if s := desc.nome(); s != "" {
			r.nome = s
		}
		for _, x := range desc.righe {
			if x.nome == "name" && x.v.tipo == luaTesto {
				x.v.s = leggibile(x.v.s)
			}
		}
	} else {
		desc = p.descriviTavole(d, n)
	}

	var piano []daCopiareLivrea
	type uso struct { // la stessa immagine puo' servire in due modi, e allora si converte due volte
		da             int
		genere, sfondo string
	}
	posti, presi, usati := map[string]bool{}, map[uso]string{}, map[int]bool{} // presi: il nome nella livrea, senza estensione
	voci := desc.voci()
	for k := range voci {
		v := &voci[k]
		tex := pulisciTexture(v.texture())
		if tex == "" || v.comune {
			continue
		}
		i, ok := p.cerca(d, tex)
		if !ok {
			if !slices.Contains(r.mancano, tex) {
				r.mancano = append(r.mancano, tex)
			}
			continue
		}
		k := uso{da: i}
		if reImm.MatchString(p.file[i].nome) {
			if k.genere = genere(v.tipo); k.genere == "colore" && strings.EqualFold(path.Ext(p.file[i].nome), ".png") { // sotto le parti trasparenti si vede la vernice di quel materiale
				k.sfondo = v.materiale
			}
		}
		a, gia := presi[k]
		if !gia {
			q := path.Join(d, tex)
			suo := false
			if a, suo = resto(d, q); !suo { // sta in una cartella comune a piu' livree: ognuna ha la sua copia
				a = path.Base(q)
			}
			if !suo || posti[strings.ToLower(a)] {
				for b, j := a, 2; ; j++ {
					if _, y := p.cerca(d, a); !y && !posti[strings.ToLower(a)] {
						break
					}
					a = fmt.Sprintf("%s_%d", b, j)
				}
			}
			presi[k], posti[strings.ToLower(a)], usati[i] = a, true, true
			c := daCopiareLivrea{da: i, a: a + strings.ToLower(path.Ext(p.file[i].nome))}
			if k.genere != "" {
				c.a, c.voce = a+".dds", v
			}
			piano = append(piano, c)
		}
		v.v.s = a
	}
	for i, f := range p.file { // il resto: texture non nominate, leggimi, anteprima
		a, suo := resto(d, f.nome)
		if usati[i] || !suo || slices.ContainsFunc(tutte, func(x string) bool {
			return len(x) > len(d) && sotto(x, f.nome) || d == "." && x != "." && sotto(x, f.nome)
		}) {
			continue
		}
		k := strings.ToLower(a)
		if k == "description.lua" || k == segnoLivrea || posti[strings.TrimSuffix(k, path.Ext(k))] {
			continue
		}
		if k == "anteprima.jpg" || p.solo == "" && (reTexture.MatchString(k) || reLeggimi.MatchString(k)) {
			piano = append(piano, daCopiareLivrea{da: i, a: a})
		} else {
			r.saltati++
		}
	}

	if err := scriviFile(filepath.Join(dove, "description.lua"), desc.testo()); err != nil {
		return nil, ferma(1, t("livnonmessa", n, err))
	}
	for _, c := range piano {
		if err := l.di(t("livcopio", n), -1); err != nil {
			return nil, err
		}
		a := filepath.Join(dove, filepath.FromSlash(c.a))
		if !filepath.IsLocal(filepath.FromSlash(c.a)) || slices.ContainsFunc(strings.Split(c.a, "/"), reMale.MatchString) {
			return nil, ferma(4, t("livmale", c.a))
		}
		if err := os.MkdirAll(filepath.Dir(a), 0o777); err != nil {
			return nil, ferma(1, t("livnonmessa", n, err))
		}
		if c.voce != nil {
			if err := l.converti(p.file[c.da], a, dcs, c.voce); err != nil {
				return nil, err
			}
		} else if err := estraiDa(p.file[c.da], a); err != nil {
			return nil, ferma(1, t("livnonmessa", n, err))
		}
	}
	return r, nil
}

// descriviTavole: solo le immagini del kit, riconosciute dal nome. La descrizione si scrive qui.
func (p *pacco) descriviTavole(d, n string) *descrizione {
	testo := func(s string) *luaValore { return &luaValore{tipo: luaTesto, s: s} }
	righe := &luaValore{tipo: luaTabella}
	for _, mat := range []string{"OV10_Paint", "OV10_Paint_B", "OV10_Paint_C"} {
		for _, x := range [][2]string{{"DIFFUSE", ""}, {"ROUGHNESS_METALLIC", "_RoughMet"}, {"NORMAL_MAP", "_Normal"}} {
			if _, ok := p.cerca(d, mat+x[1]); ok {
				righe.campi = append(righe.campi, luaCampo{v: &luaValore{tipo: luaTabella, campi: []luaCampo{{v: testo(mat)}, {v: &luaValore{tipo: luaNome, s: x[0]}}, {v: testo(mat + x[1])}, {v: &luaValore{tipo: luaNumero, s: "false"}}}}})
			}
		}
	}
	return &descrizione{[]luaRiga{{"name", testo(n)}, {"livery", righe}}}
}

func scriviFile(p string, b []byte) error {
	if err := os.MkdirAll(filepath.Dir(p), 0o777); err != nil {
		return err
	}
	return os.WriteFile(p, b, 0o666)
}

func leggiTutto(x filePacco, limite int64) ([]byte, error) {
	f, err := x.apri()
	if err != nil {
		return nil, err
	}
	defer f.Close()
	b, err := io.ReadAll(io.LimitReader(f, limite+1))
	if err == nil && int64(len(b)) > limite {
		err = errGrande
	}
	return b, err
}

func estraiDa(x filePacco, a string) error {
	f, err := x.apri()
	if err != nil {
		return err
	}
	defer f.Close()
	out, err := os.OpenFile(a, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o666)
	if err != nil {
		return err
	}
	s, err := io.Copy(out, io.LimitReader(f, x.byte+1))
	if err == nil && s > x.byte { // piu' grande di quanto dice l'indice dello zip
		err = errGrande
	}
	return errors.Join(err, out.Close())
}

func genere(tipo string) string {
	switch tipo {
	case "NORMAL_MAP", "1":
		return "normali"
	case "ROUGHNESS_METALLIC", "13", "SPECULAR", "2":
		return "ruvido"
	}
	return "colore"
}

const scansioniMax = 100 // un JPEG vero ne ha una decina; uno fatto apposta ne ripete migliaia, e ognuna ripassa tutta l'immagine

// lettore si ferma se si preme Annulla o se il JPEG ha troppe scansioni.
type lettore struct {
	r      io.Reader
	l      *lavoro
	jpeg   bool
	ff     bool
	quante int
}

func (x *lettore) Read(b []byte) (int, error) {
	if x.l.annullato() {
		return 0, ferma(1, t("annullato"))
	}
	n, err := x.r.Read(b)
	for _, c := range b[:n] {
		if x.ff && c == 0xDA && x.jpeg {
			if x.quante++; x.quante > scansioniMax {
				return 0, errGrande
			}
		}
		x.ff = c == 0xFF
	}
	return n, err
}

// converti un'immagine nella texture DDS che DCS si aspetta. Che cosa sia (colore, normali, ruvidita') lo dice la descrizione, non il nome.
func (l *lavoro) converti(x filePacco, a, dcs string, v *voceLivrea) error {
	b := path.Base(x.nome)
	f, err := x.apri()
	if err != nil {
		return ferma(4, t("livzip"))
	}
	c, tipo, err := image.DecodeConfig(f)
	f.Close()
	if err != nil {
		return ferma(4, t("livimmagine", b))
	}
	if c.Width&(c.Width-1) != 0 || c.Height&(c.Height-1) != 0 || c.Width < 256 || c.Height < 256 || c.Width > 8192 || c.Height > 8192 {
		return ferma(4, t("livmisura", b, c.Width, c.Height))
	}
	if err := l.di(t("livconverto", b), 0); err != nil {
		return err
	}
	if f, err = x.apri(); err != nil {
		return ferma(4, t("livzip"))
	}
	im, _, err := image.Decode(&lettore{r: f, l: l, jpeg: tipo == "jpeg"})
	f.Close()
	if l.annullato() {
		return ferma(1, t("annullato"))
	}
	if err != nil {
		return ferma(4, t("livimmagine", b))
	}
	normale, colore := genere(v.tipo) == "normali", genere(v.tipo) == "colore"
	var vernice *tavola
	q := aNRGBA(im)
	if m := reVernice.FindStringSubmatch(v.materiale); m != nil && colore && !q.Opaque() {
		vernice = leggiBC1(filepath.Join(destinazione(dcs, nome), "Textures", "ov10d_open"+strings.ToLower(m[1])+"_diff.dds"))
	}
	passi, quale := 0, 0
	for s := max(c.Width, c.Height); s > 0; s /= 2 {
		passi++
	}
	if err := scriviDDS(a, daImmagine(q, vernice, colore), colore, normale, func() error {
		quale++
		return l.di(t("livconverto", b), 100*quale/passi)
	}); err != nil {
		var e *errore
		if errors.As(err, &e) {
			return e
		}
		return ferma(1, t("livnonmessa", b, err))
	}
	return nil
}

// --- togliere --------------------------------------------------------------------------------------------------------------------

// nelCestino: da li' si puo' riprendere. Se il Cestino non c'e' (disco di rete) Windows chiede prima di cancellare.
func nelCestino(p string) error {
	if collegamento(p) {
		return errors.New("collegamento")
	}
	da := append(utf16s(p), 0)
	op := struct {
		h      uintptr
		cosa   uint32
		da, a  *uint16
		flag   uint16
		no     int32
		mappe  uintptr
		titolo *uint16
	}{cosa: 3, da: &da[0], flag: 0x40 | 0x10 | 0x4 | 0x400 | 0x4000} // cestino, senza domande ne' finestre, ma avvisa se cancellerebbe davvero
	r, _, _ := shell32.NewProc("SHFileOperationW").Call(uintptr(unsafe.Pointer(&op)))
	if r != 0 || op.no != 0 || esiste(p) {
		return fmt.Errorf("SHFileOperation %d", r)
	}
	return nil
}

func (l *lavoro) togliLivrea(v livrea) (string, error) {
	if v.mod {
		return "", ferma(5, t("livdellamod"))
	}
	if collegamento(v.dove) {
		return "", ferma(5, t("collegata", v.dove))
	}
	if err := nelCestino(v.dove); err != nil {
		return "", ferma(1, t("livinuso", v.nome))
	}
	return t("livtolta", v.nome), nil
}

// soloLivree: le stesse cose senza finestra.
func (l *lavoro) soloLivree(dcs string) (string, error) {
	if l.o.livrea != "" {
		if reID.MatchString(l.o.livrea) && !esiste(l.o.livrea) { // il nome di una del catalogo
			c, err := l.leggiCatalogo()
			for i := range c {
				if c[i].ID == l.o.livrea && c[i].Mod == "" {
					return l.daCatalogo(dcs, &c[i])
				}
			}
			if err != nil {
				return "", err
			}
			return "", ferma(1, t("livnessuna", l.o.livrea))
		}
		return l.faiLivrea(dcs, l.o.livrea, nil)
	}
	var righe []string
	for _, v := range livreeDi(dcs) {
		if !v.mod && v.cartella == l.o.togli {
			return l.togliLivrea(v)
		}
		righe = append(righe, fmt.Sprintf("%s\t%s\t%d MB", v.cartella, v.nome, v.byte>>20))
	}
	if l.o.togli != "" {
		return "", ferma(1, t("livnessuna", l.o.togli))
	}
	return strings.Join(righe, "\n"), nil
}
