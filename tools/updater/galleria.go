package main

// La pagina delle livree: una scheda per ognuna, con foto, nome e un pulsante. Le schede scorrono dentro una finestra figlia.

import (
	"image"
	"image/color"
	"image/draw"
	"maps"
	"math"
	"path/filepath"
	"slices"
	"strings"
	"sync"
	"syscall"
	"unsafe"
)

const (
	perRiga            = 3
	schedaA, fotoA     = 262, 120 // altezze
	schermoY, schermoA = 92, 460
	spazioS            = 14
)

type scheda struct {
	nome, sotto, nota, foto string
	foto2                   string // se manca l'altra: quella che sta dentro la livrea
	voce                    *voceCatalogo
	qui                     *livrea
}

// azione del pulsante: "" se la livrea e' della mod.
func (s *scheda) azione() string {
	switch {
	case s.qui == nil:
		return "livmetti"
	case s.qui.mod:
		return ""
	case s.voce != nil && s.qui.hash != s.voce.Hash:
		return "livaggiorna"
	}
	return "livtogli"
}

type galleria struct {
	pagina  int
	schermo uintptr // la finestra che scorre
	schede  []scheda
	cat     []voceCatalogo
	foto    map[string]image.Image
	pronte  map[string]*image.RGBA // le foto alla misura giusta
	letta   bool
	quante  int
	giu     int // di quanto si e' scesi, in punti dello schermo
	statoL  string
	coloreL color.RGBA
	cosa    func(l *lavoro, dcs string) (string, error)
	legge   bool // il lavoro in corso e' la lettura del catalogo
	mu      sync.Mutex
	nuove   map[string]image.Image // foto arrivate e non ancora prese dalla finestra
	giri    [2]int                 // quale lettura, per le foto locali e per quelle del catalogo: quelle vecchie non servono
	manca   [2]bool                // ne devono ancora arrivare
	basta   [2]func()
	fuocoS  int // la scheda appena usata, per ridarle la tastiera
}

type scorrimento struct {
	size, come   uint32
	min, max     int32
	pagina       uint32
	pos, traccia int32
}

func (a *app) preparaGalleria(inst uintptr) {
	c := wndclass{proc: syscall.NewCallback(eventiGalleria), inst: inst, cursor: u("LoadCursorW", 0, 32512), name: utf16("OV10DGalleria")}
	c.size = uint32(unsafe.Sizeof(c))
	u("RegisterClassExW", uintptr(unsafe.Pointer(&c)))
	a.fuocoS = -1
	a.schermo = u("CreateWindowExW", 0x10000, uintptr(unsafe.Pointer(c.name)), 0, 0x42200000, uintptr(a.px(lato+24)), uintptr(a.px(schermoY)), uintptr(a.px(largo-24-8)), uintptr(a.px(schermoA)), a.h, 0, inst, 0) // figlia, scorrimento verticale, il tasto Tab ci entra
	a.scorri(0)
}

func eventiGalleria(h, m, w, l uintptr) uintptr {
	if a != nil && a.schermo == h {
		switch m {
		case 0x0F:
			var p paint
			dc := u("BeginPaint", h, uintptr(unsafe.Pointer(&p)))
			a.disegnaSchede(dc)
			u("EndPaint", h, uintptr(unsafe.Pointer(&p)))
			return 0
		case 0x14:
			return 1
		case 0x2B:
			a.disegnaPulsante((*drawitem)(unsafe.Pointer(l)))
			return 1
		case 0x20:
			if a.mano(w) {
				return 1
			}
		case 0x20A:
			a.rotella(w)
			return 0
		case 0x111:
			if id := int(w & 0xffff); w>>16 == 0 {
				a.comando(id)
			} else if premuto := u("GetKeyState", 1)&0x8000 != 0; w>>16 == 6 && !premuto { // BN_SETFOCUS: arrivati col tasto Tab la scheda si porta in vista. Col mouse no: il pulsante scapperebbe dal puntatore
				a.inVista(id - idSchede)
			}
			return 0
		case 0x115: // WM_VSCROLL
			s := scorrimento{come: 0x17}
			s.size = uint32(unsafe.Sizeof(s))
			u("GetScrollInfo", h, 1, uintptr(unsafe.Pointer(&s)))
			switch riga := a.px(60); w & 0xffff {
			case 0:
				a.scorri(a.giu - riga)
			case 1:
				a.scorri(a.giu + riga)
			case 2:
				a.scorri(a.giu - int(s.pagina))
			case 3:
				a.scorri(a.giu + int(s.pagina))
			case 4, 5:
				a.scorri(int(s.traccia))
			}
			return 0
		}
	}
	return u("DefWindowProcW", h, m, w, l)
}

func (a *app) rotella(w uintptr) { a.scorri(a.giu - int(int16(w>>16))*a.px(90)/120) }

// posto della scheda i dentro la finestra che scorre, senza contare lo scorrimento.
func (a *app) posto(i int) (x, y, w, h int) {
	utile := min(a.px(largo-48), a.px(largo-32)-int(u("GetSystemMetrics", 2))) // la barra di scorrimento segue la misura di Windows, non la nostra
	w = (utile - (perRiga-1)*a.px(spazioS)) / perRiga
	return i % perRiga * (w + a.px(spazioS)), i / perRiga * a.px(schedaA+spazioS), w, a.px(schedaA)
}

func (a *app) scorri(y int) {
	righe := (len(a.schede) + perRiga - 1) / perRiga
	tutto := max(righe*a.px(schedaA+spazioS)-a.px(spazioS), 0)
	y = max(min(y, tutto-a.px(schermoA)), 0)
	s := scorrimento{come: 0x7, max: int32(max(tutto-1, 0)), pagina: uint32(a.px(schermoA)), pos: int32(y)}
	s.size = uint32(unsafe.Sizeof(s))
	u("SetScrollInfo", a.schermo, 1, uintptr(unsafe.Pointer(&s)), 1)
	a.giu = y
	for i := range a.schede {
		if p := a.pulsante(idSchede + i); p != nil {
			x, y, w, h := a.posto(i)
			u("SetWindowPos", p.h, 0, uintptr(x+a.px(12)), uintptr(y-a.giu+h-a.px(42)), uintptr(w-a.px(24)), uintptr(a.px(30)), 0x14)
		}
	}
	u("InvalidateRect", a.schermo, 0, 0)
}

func (a *app) inVista(i int) {
	if i < 0 || i >= len(a.schede) {
		return
	}
	if _, y, _, h := a.posto(i); y < a.giu {
		a.scorri(y)
	} else if y+h > a.giu+a.px(schermoA) {
		a.scorri(y + h - a.px(schermoA))
	}
}

// vai apre una pagina. Quella delle livree legge il catalogo, se non c'e' ancora.
func (a *app) vai(n int) {
	a.mostraPagina(n)
	if n == 1 && a.lav == nil && !a.letta {
		a.leggiGalleria()
	}
}

func (a *app) mostraPagina(n int) {
	a.pagina = n
	for _, p := range a.puls {
		switch p.id {
		case idVai, idCambia, idSorgente:
			u("ShowWindow", p.h, 5*b2u(n == 0))
		case idPiu:
			u("ShowWindow", p.h, 5*b2u(n == 1))
		case idPagMod, idPagLiv:
			p.scelto = p.id-idPagMod == n
			p.come = 3
			u("InvalidateRect", p.h, 0, 0)
		}
	}
	u("ShowWindow", a.note, 5*b2u(n == 0))
	u("ShowWindow", a.schermo, 5*b2u(n == 1))
	u("InvalidateRect", a.h, 0, 0)
}

func (a *app) diL(s string, c color.RGBA) { a.statoL, a.coloreL = s, c; u("InvalidateRect", a.h, 0, 0) }

// leggiGalleria: il catalogo e le foto. Senza rete restano le livree che ci sono gia'.
func (a *app) leggiGalleria() {
	a.statoL = ""
	a.cosa = func(l *lavoro, dcs string) (string, error) {
		if err := l.di(t("livcatalogo"), -1); err != nil {
			return "", err
		}
		c, err := l.leggiCatalogo()
		if err != nil {
			return "", err
		}
		l.dopo = func() { a.cat = c }
		return "", nil
	}
	a.legge = true
	a.avvia("livree")
}

// chiediFoto: arrivano una per volta, intanto le schede si usano gia'. quali: 0 quelle delle livree che ci sono, 1 quelle del catalogo.
func (a *app) chiediFoto(quali int, leggi func(l *lavoro, arrivata func(k string, im image.Image))) {
	if a.basta[quali] != nil {
		a.basta[quali]()
	}
	l, h := nuovoLavoro(a.o, nil), a.h
	a.basta[quali] = l.basta
	a.mu.Lock()
	a.giri[quali]++
	a.manca[quali] = true
	giro := a.giri[quali]
	a.mu.Unlock()
	consegna := func(f func()) {
		a.mu.Lock()
		if a.giri[quali] == giro {
			f()
		}
		a.mu.Unlock()
		u("PostMessageW", h, 0x8001, 0, 0)
	}
	go func() {
		leggi(l, func(k string, im image.Image) {
			consegna(func() {
				if a.nuove == nil {
					a.nuove = map[string]image.Image{}
				}
				a.nuove[k] = im
			})
		})
		consegna(func() { a.manca[quali] = false })
	}()
}

func (a *app) prendiFoto() {
	a.mu.Lock()
	n, finite := a.nuove, !a.manca[0] && !a.manca[1]
	a.nuove = nil
	a.mu.Unlock()
	for k, im := range n {
		if a.foto[k] = im; im == nil {
			delete(a.foto, k)
		}
		delete(a.pronte, k)
	}
	u("InvalidateRect", a.schermo, 0, 0)
	if finite && a.o.foto != "" && a.lav == nil && a.pagina == 1 {
		a.fotografa()
	}
}

func (a *app) metteLivrea(f string) {
	a.cosa = func(l *lavoro, dcs string) (string, error) { return l.faiLivrea(dcs, f, nil) }
	a.avvia("livree")
}

// premuta: il pulsante di una scheda.
func (a *app) premuta(i int) {
	if a.lav != nil || a.pagina != 1 || i >= len(a.schede) {
		return
	}
	s := a.schede[i]
	a.fuocoS = i
	switch s.azione() {
	case "livmetti", "livaggiorna":
		a.cosa = func(l *lavoro, dcs string) (string, error) { return l.daCatalogo(dcs, s.voce) }
	case "livtogli":
		if s.voce == nil && !domanda(t("livchiedi", s.nome)) { // quelle del catalogo si rimettono quando si vuole
			return
		}
		qui := *s.qui
		a.cosa = func(l *lavoro, dcs string) (string, error) { return l.togliLivrea(qui) }
	default:
		return
	}
	a.avvia("livree")
}

func (a *app) finitaLivrea(l *lavoro) {
	catalogo := a.legge
	a.legge = false
	a.mostra() // la pagina della mod torna come prima, con l'esito dell'ultima installazione
	if a.ultimo != "" {
		a.di(a.ultimo, a.coloreU)
	}
	if a.foto == nil {
		a.foto = map[string]image.Image{}
	}
	a.pronte = map[string]*image.RGBA{}
	if a.dcs != "" {
		qui := livreeDi(a.dcs)
		maps.DeleteFunc(a.foto, func(k string, _ image.Image) bool {
			return k[0] == '/' && !slices.ContainsFunc(qui, func(v livrea) bool { return !v.mod && v.cartella == k[1:] })
		})
		a.chiediFoto(0, func(l *lavoro, arrivata func(string, image.Image)) { l.fotoLocali(qui, arrivata) })
	}
	if catalogo {
		a.codice = 0 // senza catalogo la pagina serve lo stesso
		if a.letta = l.codice == 0; a.letta {
			l.dopo()
			cat := a.cat
			a.chiediFoto(1, func(l *lavoro, arrivata func(string, image.Image)) { l.leggiFoto(cat, arrivata) })
		}
	}
	a.componi()
	s, c := l.esito, cVerde
	switch {
	case catalogo && a.letta:
		if a.quante > 0 {
			s, c = t("livpronte"), cTenue
		}
	case catalogo && l.esito != t("annullato"):
		if s, c = t("livnocat"), cAmbra; len(a.cat) > 0 {
			s = t("livcatvecchio")
		} else if l.esito == t("livcatrotto") {
			s = l.esito
		}
	case l.codice != 0:
		c = cRosso
	case len(l.note) > 0:
		c = cAmbra
	}
	if catalogo && a.dillo { // la mod ha finito mentre si guardavano le livree
		s, c, a.dillo = a.ultimo, a.coloreU, false
	}
	tutto := append([]string{s}, l.note...)
	s = strings.TrimSpace(strings.Join(tutto, " "))
	a.diL(s, c)
	if f := a.poi; f != "" {
		if a.poi = ""; catalogo && !sembraMod(f) { // catalogo letto o no, adesso tocca alla livrea
			a.mostraPagina(1)
			a.metteLivrea(f)
		} else {
			a.lasciato(f)
		}
		return
	}
	if a.o.foto != "" {
		a.prendiFoto() // se le foto sono gia' arrivate tutte, la fa lei
	}
	if a.o.foto == "" && a.o.guasto == "" && a.nonCiSta(s) {
		u("MessageBoxW", a.h, uintptr(unsafe.Pointer(utf16(strings.TrimSpace(strings.Join(tutto, "\n\n"))))), uintptr(unsafe.Pointer(utf16(t("titolo")))), 0x40)
	}
}

// nonCiSta: il testo e' piu' lungo delle due righe in fondo alla pagina.
func (a *app) nonCiSta(s string) bool {
	dc := u("GetDC", a.h)
	defer u("ReleaseDC", a.h, dc)
	r := rett{0, 0, int32(a.px(largo - 52)), 0}
	p := utf16s(s)
	v := g("SelectObject", dc, a.font["testo"])
	u("DrawTextW", dc, uintptr(unsafe.Pointer(&p[0])), uintptr(len(p)-1), uintptr(unsafe.Pointer(&r)), 0x10|0x800|0x400) // solo la misura
	g("SelectObject", dc, v)
	return int(r.b) > a.px(38)
}

// componi mette insieme catalogo e livree che ci sono: prima quelle della mod, poi il catalogo, in fondo quelle aggiunte a mano.
func (a *app) componi() {
	qui := []livrea(nil)
	if a.dcs != "" {
		qui = livreeDi(a.dcs)
	}
	prese := map[int]bool{}
	cerca := func(f func(v *livrea) bool) *livrea {
		for i := range qui {
			if !prese[i] && f(&qui[i]) {
				prese[i] = true
				return &qui[i]
			}
		}
		return nil
	}
	var mod, cat, mie []scheda
	for i := range a.cat {
		c := &a.cat[i]
		s := scheda{nome: inLingua(c.Nome), nota: inLingua(c.Nota), foto: c.ID, voce: c}
		s.sotto = c.Autore
		if c.Anno != "" {
			s.sotto = strings.TrimPrefix(s.sotto+" · "+c.Anno, " · ")
		}
		if c.Mod != "" {
			if s.qui = cerca(func(v *livrea) bool { return v.mod && v.cartella == c.Mod }); s.qui != nil {
				mod = append(mod, s)
			}
			continue
		}
		s.qui = cerca(func(v *livrea) bool { return !v.mod && v.id == c.ID })
		if s.qui != nil {
			s.foto2 = "/" + s.qui.cartella
		}
		cat = append(cat, s)
	}
	a.quante = 0
	for i := range qui {
		v := &qui[i]
		if !v.mod {
			a.quante++
		}
		if prese[i] {
			continue
		}
		s := scheda{nome: v.nome, sotto: t("livtua"), foto: "/" + v.cartella, qui: v}
		if v.id != "" {
			s.sotto = t("livdalcat")
		}
		if v.mod {
			s.sotto = ""
			mod = append(mod, s)
		} else {
			mie = append(mie, s)
		}
	}
	a.schede = append(append(mod, cat...), mie...)

	var resto []*pulsante
	for _, p := range a.puls {
		if p.id >= idSchede {
			u("DestroyWindow", p.h)
		} else {
			resto = append(resto, p)
		}
	}
	a.puls = resto
	inst, _, _ := kernel32.NewProc("GetModuleHandleW").Call(0)
	for i := range a.schede {
		k := a.schede[i].azione()
		if k == "" {
			continue
		}
		b := &pulsante{id: idSchede + i, testo: t(k), scheda: true, come: int(b2u(k == "livtogli"))}
		b.h = u("CreateWindowExW", 0, uintptr(unsafe.Pointer(utf16("BUTTON"))), uintptr(unsafe.Pointer(utf16(b.testo+" "+a.schede[i].nome))), 0x5001400B, 0, 0, 10, 10, a.schermo, uintptr(b.id), inst, 0) // il nome intero lo legge chi usa la sintesi vocale
		a.puls = append(a.puls, b)
	}
	a.scorri(a.giu)
	if p := a.pulsante(idSchede + a.fuocoS); a.fuocoS >= 0 && p != nil && a.pagina == 1 && u("GetForegroundWindow") == a.h {
		u("SetFocus", p.h)
	}
	a.fuocoS = -1
}

func (a *app) spegniSchede(si bool) {
	for _, p := range a.puls {
		if p.id >= idSchede || p.id == idPiu {
			p.spento = si
			u("EnableWindow", p.h, b2u(!si))
			u("InvalidateRect", p.h, 0, 0)
		}
	}
}

func (a *app) scegliFile() string {
	filtro := utf16s("*.zip; *.png; *.jpg; *.lua")
	filtro = append(filtro, filtro...)
	filtro = append(filtro, 0)
	var buf [2048]uint16
	o := struct {
		size                uint32
		h, inst             uintptr
		filtro, suo         *uint16
		nsuo, indice        uint32
		file                *uint16
		nfile               uint32
		titolo              *uint16
		ntitolo             uint32
		cartella, scritta   *uint16
		flag                uint32
		o1, o2              uint16
		est                 *uint16
		dati, gancio, model uintptr
		riserva             uintptr
		r1, flagEx          uint32
	}{h: a.h, filtro: &filtro[0], file: &buf[0], nfile: uint32(len(buf)), scritta: utf16(t("livscegli")), flag: 0x80000 | 0x1000 | 0x800 | 0x4 | 0x8} // finestra nuova, il file esiste, senza cambiare la cartella corrente
	o.size = uint32(unsafe.Sizeof(o))
	r, _, _ := syscall.NewLazyDLL("comdlg32.dll").NewProc("GetOpenFileNameW").Call(uintptr(unsafe.Pointer(&o)))
	if r == 0 {
		return ""
	}
	return filepath.Clean(syscall.UTF16ToString(buf[:]))
}

// --- disegno -----------------------------------------------------------------------------------------------------------------------------------

// disegnaLato: l'icona e il nome in cima alla barra a sinistra.
func (a *app) disegnaLato(dc uintptr) {
	n := a.px(96)
	u("DrawIconEx", dc, uintptr((a.px(lato)-n)/2), uintptr(a.px(28)), a.icona, uintptr(n), uintptr(n), 0, 0, 3)
	a.testo(dc, "OV-10D", "grande", cTesto, rett{0, int32(a.px(130)), int32(a.px(lato)), int32(a.px(158))}, centrato)
}

func (a *app) disegnaTestataLivree(im *image.RGBA) {
	if a.testata == nil {
		return
	}
	h, x0, da := a.px(82), a.px(lato), a.px(70)
	for y := range h {
		k := .62 * (1 - float64(y)/float64(h)) // sfuma nel fondo
		for x := range a.testata.Rect.Dx() {
			if y+da >= a.testata.Rect.Dy() {
				break
			}
			s, d := a.testata.Pix[a.testata.PixOffset(x, y+da):], im.Pix[im.PixOffset(x0+x, y):]
			for i, f := range [3]uint8{cFondo.R, cFondo.G, cFondo.B} {
				d[i] = uint8(float64(s[i])*k + float64(f)*(1-k))
			}
		}
	}
}

// riempi: la foto tagliata alla misura voluta, senza deformarla.
func riempi(im image.Image, w, h int) *image.RGBA {
	b := im.Bounds()
	if q := b.Dy() * w / h; q < b.Dx() {
		b.Min.X += (b.Dx() - q) / 2
		b.Max.X = b.Min.X + max(q, 1)
	} else {
		q = b.Dx() * h / w
		b.Min.Y += (b.Dy() - q) / 2
		b.Max.Y = b.Min.Y + max(q, 1)
	}
	p := image.NewRGBA(image.Rect(0, 0, b.Dx(), b.Dy()))
	draw.Draw(p, p.Rect, im, b.Min, draw.Src)
	return riduci(p, w, h)
}

func (a *app) disegnaSchede(dc uintptr) {
	var r rett
	u("GetClientRect", a.schermo, uintptr(unsafe.Pointer(&r)))
	im := image.NewRGBA(image.Rect(0, 0, int(r.r), int(r.b)))
	draw.Draw(im, im.Rect, image.NewUniform(cFondo), image.Point{}, draw.Src)
	s := a.scala
	var scritte []func(dc uintptr)
	for i := range a.schede {
		c := &a.schede[i]
		x, y, w, h := a.posto(i)
		if y -= a.giu; y > int(r.b) || y+h < 0 {
			continue
		}
		bordo := cBordo
		if c.qui != nil && !c.qui.mod {
			bordo = cVerde
		}
		tondo(im, float64(x), float64(y), float64(w), float64(h), 9*s, bordo)
		tondo(im, float64(x)+1, float64(y)+1, float64(w)-2, float64(h)-2, 9*s-1, cCarta)
		fh := a.px(fotoA)
		var f *image.RGBA
		for _, k := range []string{c.foto, c.foto2} {
			if f = a.pronte[k]; f == nil && a.foto[k] != nil {
				f = riempi(a.foto[k], w-2, fh)
				a.pronte[k] = f
			}
			if f != nil {
				break
			}
		}
		if f != nil {
			incolla(im, f, x+1, y+1, 9*s-1)
		} else {
			n := a.px(64)
			scritte = append(scritte, func(dc uintptr) {
				u("DrawIconEx", dc, uintptr(x+(w-n)/2), uintptr(y+(fh-n)/2), a.icona, uintptr(n), uintptr(n), 0, 0, 3)
			})
		}
		scritte = append(scritte, func(dc uintptr) {
			riga := func(s, font string, c color.RGBA, da, alta int, come uintptr) {
				a.testo(dc, s, font, c, rett{int32(x + a.px(12)), int32(y + a.px(da)), int32(x + w - a.px(12)), int32(y + a.px(da+alta))}, come)
			}
			riga(c.nome, "pulsante", cTesto, fotoA+8, 22, unaRiga|0x8000)
			riga(c.sotto, "piccolo", cTenue, fotoA+30, 18, unaRiga|0x8000)
			riga(c.nota, "piccolo", cTesto, fotoA+50, 34, aCapo)
			if c.azione() == "" {
				riga(t("livnellamod"), "piccolo", cVerde, schedaA-36, 20, unaRiga)
			}
		})
	}
	if len(a.schede) == 0 && a.lav == nil {
		scritte = append(scritte, func(dc uintptr) {
			a.testo(dc, t("livvuota"), "testo", cTenue, rett{int32(a.px(110)), int32(a.px(180)), r.r - int32(a.px(110)), int32(a.px(240))}, 0x1|0x10|0x800)
		})
	}
	dipingi(dc, im, func(dc uintptr) {
		for _, f := range scritte {
			f(dc)
		}
	})
}

// incolla la foto con i due angoli in alto arrotondati.
func incolla(im, f *image.RGBA, x, y int, raggio float64) {
	w := float64(f.Rect.Dx())
	for j := range f.Rect.Dy() {
		if y+j < 0 || y+j >= im.Rect.Dy() {
			continue
		}
		for i := range f.Rect.Dx() {
			if x+i >= im.Rect.Dx() {
				break
			}
			k := 1.0
			if dx, dy := math.Abs(float64(i)+.5-w/2)-w/2+raggio, raggio-float64(j)-.5; dx > 0 && dy > 0 {
				k = min(max(raggio+.5-math.Hypot(dx, dy), 0), 1)
			}
			s, d := f.Pix[f.PixOffset(i, j):], im.Pix[im.PixOffset(x+i, y+j):]
			for c := range 3 {
				d[c] = uint8(float64(s[c])*k + float64(d[c])*(1-k) + .5)
			}
		}
	}
}
