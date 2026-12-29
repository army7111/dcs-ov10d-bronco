package main

// GitHub: quale versione c'e', lo scaricamento e il controllo dell'impronta SHA-256.

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"time"
)

const (
	pagina    = "https://github.com/army7111/dcs-ov10d-bronco"
	repo      = "army7111/dcs-ov10d-bronco"
	programma = "OV-10D_Updater.exe" // il nome di questo programma fra i file della release
)

type file struct {
	Nome string `json:"name"`
	URL  string `json:"browser_download_url"`
	Byte int64  `json:"size"`
	Hash string `json:"digest"`
	Come string `json:"state"`
}

type release struct {
	Tag   string `json:"tag_name"`
	Note  string `json:"body"`
	Bozza bool   `json:"draft"`
	File  []file `json:"assets"`

	Versione  string `json:"-"`
	Zip       file   `json:"-"`
	Programma file   `json:"-"`
}

var (
	reDigest = regexp.MustCompile(`^sha256:([0-9a-fA-F]{64})$`)
	reHash   = regexp.MustCompile(`\b[0-9a-fA-F]{64}\b`)
)

// inProva: il server finto di tools/check_updater.py, solo su questo PC.
func (o *opzioni) inProva() bool { return o.api != "" }

func (o *opzioni) indirizzoAPI() string {
	if o.inProva() {
		return o.api
	}
	return "https://api.github.com"
}

// permesso: si scarica solo dalle release del progetto, e solo in https.
func (o *opzioni) permesso(u string) bool {
	return strings.HasPrefix(u, pagina+"/releases/download/") || (o.inProva() && strings.HasPrefix(u, o.api+"/"))
}

func (o *opzioni) client() *http.Client {
	tr := http.DefaultTransport.(*http.Transport).Clone()
	tr.ResponseHeaderTimeout = 30 * time.Second
	if !o.inProva() {
		tr.Proxy = func(r *http.Request) (*url.URL, error) {
			if u, err := http.ProxyFromEnvironment(r); u != nil || err != nil {
				return u, err
			}
			if p := proxyWindows(); p != "" {
				if !strings.Contains(p, "://") {
					p = "http://" + p
				}
				return url.Parse(p)
			}
			return nil, nil
		}
	}
	return &http.Client{Transport: tr, CheckRedirect: func(r *http.Request, prima []*http.Request) error {
		if len(prima) >= 5 {
			return errors.New("troppi rinvii")
		}
		if r.URL.Scheme != "https" && !o.inProva() {
			return errors.New("rinvio fuori da https")
		}
		return nil
	}}
}

func (o *opzioni) chiedi(ctx context.Context, u string, da int64) (*http.Response, error) {
	r, err := http.NewRequestWithContext(ctx, "GET", u, nil)
	if err != nil {
		return nil, err
	}
	r.Header.Set("User-Agent", "OV-10D-Bronco-updater")
	if da > 0 {
		r.Header.Set("Range", fmt.Sprintf("bytes=%d-", da))
	}
	return o.client().Do(r)
}

// leggiRelease trova la versione piu' alta che abbia il suo zip. Valgono anche le "pre-release".
func (l *lavoro) leggiRelease() (*release, error) {
	ctx, basta := context.WithTimeout(l.ctx, 60*time.Second)
	defer basta()
	x, err := l.o.chiedi(ctx, l.o.indirizzoAPI()+"/repos/"+repo+"/releases?per_page=50", 0)
	if err != nil {
		if l.annullato() {
			return nil, ferma(1, t("annullato"))
		}
		return nil, ferma(2, t("rete"))
	}
	defer x.Body.Close()
	if x.StatusCode == 404 {
		return nil, ferma(2, t("norelease"))
	}
	if x.StatusCode != 200 {
		return nil, ferma(2, t("risposta", x.StatusCode))
	}
	var tutte []release
	if err := json.NewDecoder(io.LimitReader(x.Body, 32<<20)).Decode(&tutte); err != nil {
		return nil, ferma(2, t("rete")) // la pagina di accesso di un Wi-Fi pubblico, non GitHub
	}
	var scelta *release
	for i := range tutte {
		r := &tutte[i]
		v := strings.TrimPrefix(r.Tag, "v")
		if r.Bozza || !versioneValida(v) || (scelta != nil && confronta(v, scelta.Versione) <= 0) {
			continue
		}
		for _, f := range r.File {
			if f.Come == "starter" { // caricamento non finito
				continue
			}
			f.Hash = impronta(f.Hash)
			switch f.Nome {
			case "OV-10D_Bronco_" + v + ".zip":
				if f.Hash == "" {
					f.Hash = strings.ToLower(reHash.FindString(r.Note))
				}
				r.Zip = f
			case programma:
				r.Programma = f
			}
		}
		if r.Zip.Nome != "" {
			r.Versione = v
			scelta = r
		}
	}
	if scelta == nil {
		return nil, ferma(2, t("norelease"))
	}
	return scelta, nil
}

func impronta(s string) string {
	if m := reDigest.FindStringSubmatch(s); m != nil {
		return strings.ToLower(m[1])
	}
	return ""
}

// scarica un file della release in dove. Se la linea cade riprende da dove era arrivato; alla fine controlla misura e impronta.
func (l *lavoro) scarica(f file, dove string, pazienza time.Duration, dico func(fatti int64)) error {
	zitto := dico == nil
	if zitto {
		dico = func(int64) {}
	}
	if f.Hash == "" {
		return ferma(4, t("nohash"))
	}
	if !l.o.permesso(f.URL) {
		return ferma(4, t("zipaltro"))
	}
	if err := spazio(filepath.Dir(dove), f.Byte+50<<20); err != nil {
		return err
	}
	out, err := os.OpenFile(dove, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o644)
	if err != nil {
		return ferma(1, t("errore", err))
	}
	defer out.Close()
	var fatti int64
	buono := time.Now() // l'ultima volta che e' arrivato qualcosa: ci si arrende col tempo, non col numero di cadute
	for prova := 0; fatti < f.Byte; prova++ {
		n, err := l.pezzo(f, out, fatti, dico)
		if l.annullato() {
			return ferma(1, t("annullato"))
		}
		if n > fatti {
			buono, prova = time.Now(), 0
		}
		fatti = n
		if fatti >= f.Byte {
			break
		}
		if err == nil {
			err = io.ErrUnexpectedEOF
		}
		if time.Since(buono) > pazienza || errors.Is(err, errDefinitivo) {
			return ferma(2, t("interrotto"))
		}
		if !zitto {
			l.di(t("riprovo"), -1)
		}
		select {
		case <-l.ctx.Done():
		case <-time.After(l.o.attesa(prova)):
		}
	}
	if err := out.Close(); err != nil {
		return ferma(1, t("errore", err))
	}
	return l.controllaHash(dove, f.Hash)
}

func (o *opzioni) pazienza() time.Duration {
	if o.inProva() {
		return time.Second
	}
	return 4 * time.Minute
}

func (o *opzioni) attesa(prova int) time.Duration {
	if o.inProva() {
		return 20 * time.Millisecond
	}
	return time.Duration(min(2+prova*2, 15)) * time.Second
}

var errDefinitivo = errors.New("inutile riprovare")

// pezzo scarica finche' puo' e rende quanti byte del file sono a posto.
func (l *lavoro) pezzo(f file, out *os.File, da int64, dico func(int64)) (int64, error) {
	ctx, basta := context.WithCancel(l.ctx)
	defer basta()
	x, err := l.o.chiedi(ctx, f.URL, da)
	if err != nil {
		return da, err
	}
	defer x.Body.Close()
	switch {
	case x.StatusCode == 206 && da > 0 && strings.HasPrefix(x.Header.Get("Content-Range"), fmt.Sprintf("bytes %d-", da)):
	case x.StatusCode == 200:
		da = 0
	case x.StatusCode >= 400 && x.StatusCode < 500 && x.StatusCode != 408 && x.StatusCode != 429:
		return da, errDefinitivo
	default:
		return da, fmt.Errorf("risposta %d", x.StatusCode)
	}
	if err := out.Truncate(da); err != nil {
		return da, errDefinitivo
	}
	if _, err := out.Seek(da, io.SeekStart); err != nil {
		return da, errDefinitivo
	}
	fermo := time.AfterFunc(60*time.Second, basta) // un minuto senza un byte: la linea e' caduta
	defer fermo.Stop()
	buf := make([]byte, 256<<10)
	for {
		n, err := x.Body.Read(buf)
		if n > 0 {
			fermo.Reset(60 * time.Second)
			if da+int64(n) > f.Byte {
				return da, errDefinitivo // piu' lungo di quanto dice GitHub
			}
			if _, err := out.Write(buf[:n]); err != nil {
				return da, errDefinitivo
			}
			da += int64(n)
			dico(da)
		}
		if err == io.EOF {
			return da, nil
		}
		if err != nil {
			return da, err
		}
	}
}

func hashDi(p string) (string, error) {
	f, err := os.Open(p)
	if err != nil {
		return "", err
	}
	defer f.Close()
	h := sha256.New()
	if _, err := io.Copy(h, f); err != nil {
		return "", err
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

func (l *lavoro) controllaHash(p, atteso string) error {
	if err := l.di(t("verifica"), -1); err != nil {
		return err
	}
	h, err := hashDi(p)
	if err != nil {
		return ferma(1, t("errore", err))
	}
	if h != atteso {
		return ferma(4, t("hash"))
	}
	return nil
}

// apribile: l'indirizzo passato con -api vale solo se e' su questo PC.
func apiLocale(s string) bool {
	u, err := url.Parse(s)
	return err == nil && u.Scheme == "http" && u.Hostname() == "127.0.0.1" && u.Path == ""
}
