package main

// Il catalogo delle livree: sta nella release "livree" del progetto, con le foto e gli zip. Si aggiorna senza toccare questo programma.

import (
	"bytes"
	"context"
	"encoding/json"
	"image"
	"image/jpeg"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"sync"
	"time"
)

type voceCatalogo struct {
	ID     string            `json:"id"` // anche il nome della cartella in DCS
	Nome   map[string]string `json:"nome"`
	Nota   map[string]string `json:"nota"`
	Autore string            `json:"autore"`
	Anno   string            `json:"anno"`
	Foto   string            `json:"foto"`
	Zip    string            `json:"zip"`
	Hash   string            `json:"sha256"`
	Byte   int64             `json:"byte"`
	Mod    string            `json:"mod"` // cartella di una livrea compresa nella mod: qui ci sono solo foto e testi
}

var (
	reID       = regexp.MustCompile(`^[a-z0-9][a-z0-9_-]{1,40}$`)
	reFileFoto = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]*\.jpg$`)
	reFileZip  = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]*\.zip$`)
	reSHA      = regexp.MustCompile(`^[0-9a-f]{64}$`)
)

func inLingua(m map[string]string) string {
	if s := m[[]string{"it", "en"}[lingua]]; s != "" {
		return s
	}
	return m["it"] + m["en"]
}

func (o *opzioni) indirizzoLivree() string {
	if o.inProva() {
		return o.api + "/livree/"
	}
	return pagina + "/releases/download/livree/"
}

func (l *lavoro) leggiURL(n string, limite int64) ([]byte, error) {
	ctx, basta := context.WithTimeout(l.ctx, 30*time.Second)
	defer basta()
	x, err := l.o.chiedi(ctx, l.o.indirizzoLivree()+n, 0)
	if err != nil {
		if l.annullato() {
			return nil, ferma(1, t("annullato"))
		}
		return nil, ferma(2, t("rete"))
	}
	defer x.Body.Close()
	if x.StatusCode != 200 {
		return nil, ferma(2, t("risposta", x.StatusCode))
	}
	b, err := io.ReadAll(io.LimitReader(x.Body, limite+1))
	if l.annullato() {
		return nil, ferma(1, t("annullato"))
	}
	if err != nil || int64(len(b)) > limite {
		return nil, ferma(2, t("rete"))
	}
	return b, nil
}

// leggiCatalogo tiene solo le voci scritte bene.
func (l *lavoro) leggiCatalogo() ([]voceCatalogo, error) {
	b, err := l.leggiURL("catalogo.json", 2<<20)
	if err != nil {
		return nil, err
	}
	var c struct {
		Livree []json.RawMessage `json:"livree"`
	}
	if json.Unmarshal(b, &c) != nil {
		return nil, ferma(2, t("livcatrotto"))
	}
	var r []voceCatalogo
	visti := map[string]bool{}
	for _, x := range c.Livree {
		var v voceCatalogo
		if json.Unmarshal(x, &v) != nil {
			continue
		}
		if !reID.MatchString(v.ID) || reMale.MatchString(v.ID) || visti[v.ID] || inLingua(v.Nome) == "" || (v.Foto != "" && !reFileFoto.MatchString(v.Foto)) {
			continue
		}
		if v.Mod == "" && (!reFileZip.MatchString(v.Zip) || !reSHA.MatchString(v.Hash) || v.Byte <= 0 || v.Byte > livreaMax) {
			continue
		}
		visti[v.ID] = true
		r = append(r, v)
	}
	return r, nil
}

func apriFoto(b []byte) image.Image {
	c, err := jpeg.DecodeConfig(bytes.NewReader(b))
	if err != nil || c.Width < 16 || c.Height < 16 || c.Width > 4096 || c.Height > 4096 || bytes.Count(b, []byte{0xFF, 0xDA}) > scansioniMax {
		return nil
	}
	im, err := jpeg.Decode(bytes.NewReader(b))
	if err != nil {
		return nil
	}
	return im
}

// fotoLocali: il file anteprima.jpg delle livree che ci sono gia'. La chiave e' "/" e la cartella; nil se la foto non c'e' o non si legge.
func (l *lavoro) fotoLocali(qui []livrea, arrivata func(k string, im image.Image)) {
	for _, v := range qui {
		if v.mod {
			continue
		}
		if l.annullato() {
			return
		}
		var im image.Image
		p := filepath.Join(v.dove, "anteprima.jpg")
		if s, err := os.Stat(p); err == nil && s.Size() < 8<<20 {
			if b, err := os.ReadFile(p); err == nil {
				im = apriFoto(b)
			}
		}
		arrivata("/"+v.cartella, im)
	}
}

// leggiFoto prende quelle del catalogo e le consegna man mano che arrivano. La chiave e' l'id.
func (l *lavoro) leggiFoto(c []voceCatalogo, arrivata func(k string, im image.Image)) {
	var g sync.WaitGroup
	posti := make(chan struct{}, 8)
	for _, v := range c {
		if v.Foto == "" {
			continue
		}
		g.Go(func() {
			posti <- struct{}{}
			defer func() { <-posti }()
			for range 3 {
				if b, err := l.leggiURL(v.Foto, 2<<20); err == nil {
					if im := apriFoto(b); im != nil {
						arrivata(v.ID, im)
					}
					return
				}
				select { // un attimo, e si riprova
				case <-l.ctx.Done():
					return
				case <-time.After(l.o.attesa(0) / 4):
				}
			}
		})
	}
	g.Wait()
}

// daCatalogo scarica una livrea, ne controlla l'impronta e la installa.
func (l *lavoro) daCatalogo(dcs string, v *voceCatalogo) (string, error) {
	if err := controllaPerLivree(dcs, v); err != nil {
		return "", err
	}
	tmp, err := cartellaTemporanea()
	if err != nil {
		return "", err
	}
	defer rimuovi(tmp)
	f, n, mb := filepath.Join(tmp, v.Zip), inLingua(v.Nome), max((v.Byte+500000)/1000000, 1)
	err = l.scarica(file{Nome: v.Zip, URL: l.o.indirizzoLivree() + v.Zip, Byte: v.Byte, Hash: v.Hash}, f, min(l.o.pazienza(), time.Minute), func(k int64) {
		l.di(t("livscarico", n, (k+500000)/1000000, mb), int(100*float64(k)/float64(v.Byte)))
	})
	if err != nil {
		return "", err
	}
	if _, err := l.faiLivrea(dcs, f, v); err != nil {
		return "", err
	}
	return t("livmesse", n), nil
}

// aggiornaLivree: insieme alla mod si aggiornano le livree prese dal catalogo. Se non riesce non e' un errore: restano quelle di prima.
func (l *lavoro) aggiornaLivree(dcs string) {
	var mie []livrea
	for _, v := range livreeDi(dcs) {
		if v.id != "" && !v.mod {
			mie = append(mie, v)
		}
	}
	if len(mie) == 0 {
		return
	}
	c, err := l.leggiCatalogo()
	if err != nil {
		return
	}
	var fatte []string
	for _, m := range mie {
		for i := range c {
			if c[i].ID != m.id || c[i].Mod != "" || c[i].Hash == m.hash {
				continue
			}
			n := inLingua(c[i].Nome)
			if ritoccata(m.dove) {
				l.nota(t("livritoccata", n))
				continue
			}
			if _, err := l.daCatalogo(dcs, &c[i]); err != nil {
				if l.annullato() {
					return
				}
				l.nota(t("livnonnuova", n, err))
				continue
			}
			fatte = append(fatte, n)
		}
	}
	if len(fatte) > 0 {
		l.nota(t("livaggiornate", strings.Join(fatte, ", ")))
	}
}
