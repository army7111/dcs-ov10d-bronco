package main

// description.lua: DCS lo esegue come un programma. Qui si legge come semplice elenco di dati (testi, numeri, tabelle) e si riscrive da capo:
// il file originale non arriva mai in DCS. Tutto quello che non e' "nome = valore" fa rifiutare la livrea.

import (
	"errors"
	"fmt"
	"regexp"
	"strings"
	"unicode/utf8"
)

type luaTipo int

const (
	luaTesto   luaTipo = iota
	luaNumero          // anche true, false, nil: si riscrivono come sono
	luaNome            // DIFFUSE, NORMAL_MAP...
	luaTabella         // { ... }
)

type luaValore struct {
	tipo  luaTipo
	s     string
	campi []luaCampo
}

type luaCampo struct {
	chiave *luaValore // nil: in fila
	nome   string     // nome = valore
	v      *luaValore
}

type luaRiga struct {
	nome string
	v    *luaValore
}

type descrizione struct{ righe []luaRiga }

type voceLivrea struct {
	materiale, tipo string
	comune          bool // la texture e' una di quelle della mod o di DCS
	v               *luaValore
}

func (v voceLivrea) texture() string { return v.v.s }

var (
	errComandi, errAltroAereo = errors.New("comandi"), errors.New("altro aereo")
	reLuaNome                 = regexp.MustCompile(`^[A-Za-z_][A-Za-z0-9_]*`)
	reLuaNumero               = regexp.MustCompile(`^(?:0[xX][0-9A-Fa-f]{1,8}|(?:[0-9]{1,30}(?:\.[0-9]{0,30})?|\.[0-9]{1,30})(?:[eE][+-]?[0-9]{1,3})?)`)
	reLuaLungo                = regexp.MustCompile(`^\[(=*)\[`)
)

var luaRiservate = map[string]bool{"and": true, "break": true, "do": true, "else": true, "elseif": true, "end": true, "for": true, "function": true, "goto": true, "if": true, "in": true, "local": true, "not": true, "or": true, "repeat": true, "return": true, "then": true, "until": true, "while": true}

type luaLettore struct {
	s     string
	i     int
	fondo int
	conta int
	vars  map[string]*luaValore // testi e numeri gia' visti: local x = "a", poi x
}

func (r *luaLettore) resto() string { return r.s[r.i:] }

// spazi salta spazi e commenti.
func (r *luaLettore) spazi() error {
	for r.i < len(r.s) {
		switch c := r.s[r.i]; {
		case c == ' ' || c == '\t' || c == '\r' || c == '\n':
			r.i++
		case strings.HasPrefix(r.resto(), "--"):
			r.i += 2
			if reLuaLungo.MatchString(r.resto()) {
				if _, err := r.lungo(); err != nil {
					return err
				}
			} else if n := strings.IndexAny(r.resto(), "\r\n"); n >= 0 {
				r.i += n
			} else {
				r.i = len(r.s)
			}
		default:
			return nil
		}
	}
	return nil
}

// lungo legge [[testo]] o [==[testo]==].
func (r *luaLettore) lungo() (string, error) {
	m := reLuaLungo.FindStringSubmatch(r.resto())
	r.i += len(m[0])
	n := strings.Index(r.resto(), "]"+m[1]+"]")
	if n < 0 {
		return "", errComandi
	}
	t := r.resto()[:n]
	r.i += n + len(m[1]) + 2
	t = strings.ReplaceAll(strings.ReplaceAll(t, "\r\n", "\n"), "\r", "\n")
	return strings.TrimPrefix(t, "\n"), nil
}

func (r *luaLettore) prendi(c byte) bool {
	if r.i < len(r.s) && r.s[r.i] == c {
		r.i++
		return true
	}
	return false
}

func (r *luaLettore) testo() (string, error) {
	fine := r.s[r.i]
	r.i++
	var b strings.Builder
	for r.i < len(r.s) {
		c := r.s[r.i]
		r.i++
		switch {
		case c == fine:
			return b.String(), nil
		case c == '\n' || c == '\r':
			return "", errComandi
		case c != '\\':
			b.WriteByte(c)
			continue
		}
		if r.i >= len(r.s) {
			break
		}
		c = r.s[r.i]
		r.i++
		if k := strings.IndexByte("abfnrtv", c); k >= 0 {
			b.WriteByte("\a\b\f\n\r\t\v"[k])
		} else if c == '\r' || c == '\n' {
			b.WriteByte('\n')
			if r.i < len(r.s) && c == '\r' && r.s[r.i] == '\n' {
				r.i++
			}
		} else if c >= '0' && c <= '9' {
			n := int(c - '0')
			for k := 0; k < 2 && r.i < len(r.s) && r.s[r.i] >= '0' && r.s[r.i] <= '9'; k++ {
				n = n*10 + int(r.s[r.i]-'0')
				r.i++
			}
			if n > 255 {
				return "", errComandi
			}
			b.WriteByte(byte(n))
		} else {
			b.WriteByte(c)
		}
	}
	return "", errComandi
}

func (r *luaLettore) valore() (*luaValore, error) {
	if err := r.spazi(); err != nil {
		return nil, err
	}
	if r.conta++; r.conta > 100000 || r.i >= len(r.s) {
		return nil, errComandi
	}
	switch c := r.s[r.i]; {
	case c == '"' || c == '\'':
		s, err := r.testo()
		return &luaValore{tipo: luaTesto, s: s}, err
	case reLuaLungo.MatchString(r.resto()):
		s, err := r.lungo()
		return &luaValore{tipo: luaTesto, s: s}, err
	case c == '{':
		return r.tabella()
	case c == '-':
		r.i++
		if err := r.spazi(); err != nil {
			return nil, err
		}
		n := reLuaNumero.FindString(r.resto())
		if n == "" {
			return nil, errComandi
		}
		r.i += len(n)
		return &luaValore{tipo: luaNumero, s: "-" + n}, nil
	}
	if n := reLuaNumero.FindString(r.resto()); n != "" {
		r.i += len(n)
		return &luaValore{tipo: luaNumero, s: n}, nil
	}
	n := reLuaNome.FindString(r.resto())
	if n == "" || luaRiservate[n] {
		return nil, errComandi
	}
	r.i += len(n)
	if n == "true" || n == "false" || n == "nil" {
		return &luaValore{tipo: luaNumero, s: n}, nil
	}
	if n == "_" { // _("testo"): la traduzione di DCS. Vale il testo
		if err := r.spazi(); err != nil {
			return nil, err
		}
		tonda := r.prendi('(')
		v, err := r.valore()
		if err != nil || v.tipo != luaTesto {
			return nil, errComandi
		}
		if err := r.spazi(); err != nil || tonda && !r.prendi(')') {
			return nil, errComandi
		}
		return v, nil
	}
	if v := r.vars[n]; v != nil {
		c := *v
		return &c, nil
	}
	return &luaValore{tipo: luaNome, s: n}, nil
}

func (r *luaLettore) tabella() (*luaValore, error) {
	if r.fondo++; r.fondo > 20 {
		return nil, errComandi
	}
	defer func() { r.fondo-- }()
	r.i++
	v := &luaValore{tipo: luaTabella}
	for {
		if err := r.spazi(); err != nil {
			return nil, err
		}
		if r.prendi('}') {
			return v, nil
		}
		var c luaCampo
		if r.i < len(r.s) && r.s[r.i] == '[' && !reLuaLungo.MatchString(r.resto()) {
			r.i++
			k, err := r.valore()
			if err != nil || k.tipo == luaTabella || k.s == "nil" && k.tipo == luaNumero {
				return nil, errComandi
			}
			if r.spazi() != nil || !r.prendi(']') || r.spazi() != nil || !r.prendi('=') {
				return nil, errComandi
			}
			c.chiave = k
		} else if n := reLuaNome.FindString(r.resto()); n != "" {
			da := r.i
			r.i += len(n)
			if r.spazi() == nil && r.prendi('=') && !luaRiservate[n] && n != "true" && n != "false" && n != "nil" {
				c.nome = n
			} else {
				r.i = da
			}
		}
		var err error
		if c.v, err = r.valore(); err != nil {
			return nil, err
		}
		v.campi = append(v.campi, c)
		if err := r.spazi(); err != nil {
			return nil, err
		}
		if !r.prendi(',') && !r.prendi(';') {
			if r.prendi('}') {
				return v, nil
			}
			return nil, errComandi
		}
	}
}

// leggiLua accetta solo righe "nome = valore".
func leggiLua(b []byte) (*descrizione, error) {
	r := &luaLettore{s: strings.TrimPrefix(string(b), "\ufeff"), vars: map[string]*luaValore{}}
	for _, c := range []byte(r.s) { // niente programmi gia' compilati ne' byte di controllo
		if c < ' ' && c != '\t' && c != '\r' && c != '\n' || c == 0x7f {
			return nil, errComandi
		}
	}
	d := &descrizione{}
	for {
		if err := r.spazi(); err != nil {
			return nil, err
		}
		if r.i >= len(r.s) {
			return d, nil
		}
		if r.prendi(';') {
			continue
		}
		n := reLuaNome.FindString(r.resto())
		if n == "local" {
			r.i += len(n)
			if err := r.spazi(); err != nil {
				return nil, err
			}
			n = reLuaNome.FindString(r.resto())
		}
		if n == "" || n[0] == '_' || luaRiservate[n] || n == "true" || n == "false" || n == "nil" {
			return nil, errComandi
		}
		r.i += len(n)
		if r.spazi() != nil || !r.prendi('=') {
			return nil, errComandi
		}
		v, err := r.valore()
		if err != nil {
			return nil, err
		}
		if delete(r.vars, n); v.tipo != luaTabella {
			c := *v
			r.vars[n] = &c
		}
		d.righe = append(d.righe, luaRiga{n, v})
	}
}

// voci: le righe della tabella livery scritte { "materiale", TIPO, "texture", comune }.
func (d *descrizione) voci() (r []voceLivrea) {
	for _, x := range d.righe {
		if x.nome != "livery" {
			continue
		}
		r = nil // vale l'ultima
		for _, c := range x.v.campi {
			var f []*luaValore
			for _, y := range c.v.campi {
				if y.chiave == nil && y.nome == "" {
					f = append(f, y.v)
				}
			}
			if len(f) < 3 || f[0].tipo != luaTesto || f[1].tipo != luaNome && f[1].tipo != luaNumero || f[2].tipo != luaTesto {
				continue
			}
			r = append(r, voceLivrea{f[0].s, f[1].s, len(f) > 3 && (f[3].tipo != luaNumero || f[3].s != "false" && f[3].s != "nil"), f[2]})
		}
	}
	return r
}

func (d *descrizione) nome() (s string) {
	for _, x := range d.righe {
		if x.nome == "name" && x.v.tipo == luaTesto {
			s = strings.TrimSpace(strings.Map(func(r rune) rune {
				if r < ' ' {
					return ' '
				}
				return r
			}, leggibile(x.v.s)))
		}
	}
	return s
}

func scriviTesto(b *strings.Builder, s string) {
	b.WriteByte('"')
	for i := range len(s) {
		switch c := s[i]; {
		case c == '"' || c == '\\':
			b.WriteByte('\\')
			b.WriteByte(c)
		case c < ' ' || c == 0x7f:
			fmt.Fprintf(b, `\%03d`, c)
		default:
			b.WriteByte(c)
		}
	}
	b.WriteByte('"')
}

func (v *luaValore) scrivi(b *strings.Builder, rientro string) {
	switch v.tipo {
	case luaTesto:
		scriviTesto(b, v.s)
		return
	case luaNumero, luaNome:
		b.WriteString(v.s)
		return
	}
	dentro := false // una tabella di tabelle va una riga per volta
	for _, c := range v.campi {
		dentro = dentro || c.v.tipo == luaTabella
	}
	b.WriteString("{")
	for _, c := range v.campi {
		if dentro {
			b.WriteString("\n" + rientro + "\t")
		} else {
			b.WriteString(" ")
		}
		if c.chiave != nil {
			b.WriteString("[")
			if c.chiave.tipo == luaTesto {
				b.WriteString(" ") // mai "[[" per sbaglio
			}
			c.chiave.scrivi(b, "")
			b.WriteString("] = ")
		} else if c.nome != "" {
			b.WriteString(c.nome + " = ")
		}
		c.v.scrivi(b, rientro+"\t")
		b.WriteString(",")
	}
	if dentro {
		b.WriteString("\n" + rientro)
	} else if len(v.campi) > 0 {
		b.WriteString(" ")
	}
	b.WriteString("}")
}

func (d *descrizione) testo() []byte {
	var b strings.Builder
	for _, x := range d.righe {
		b.WriteString(x.nome + " = ")
		x.v.scrivi(&b, "")
		b.WriteString("\n")
	}
	return []byte(b.String())
}

// leggiDescrizione rende la descrizione se e' fatta di soli dati e riguarda questo aereo.
func leggiDescrizione(b []byte) (*descrizione, error) {
	d, err := leggiLua(b)
	if err != nil {
		return nil, err
	}
	for _, v := range d.voci() {
		if strings.HasPrefix(v.materiale, "OV10_") {
			return d, nil
		}
	}
	return nil, errAltroAereo
}

// leggibile: un testo che non e' UTF-8 viene da un editor vecchio, coi caratteri di Windows.
func leggibile(s string) string {
	if utf8.ValidString(s) {
		return s
	}
	return daPagina(s, 0)
}
