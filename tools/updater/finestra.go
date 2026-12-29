package main

// La finestra. Fondo, riquadri e pulsanti li disegna questo file (con i bordi lisci), i testi li scrive Windows.

import (
	"archive/zip"
	"bytes"
	_ "embed"
	"image"
	"image/color"
	"image/draw"
	"image/jpeg"
	"image/png"
	"math"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
	"syscall"
	"unsafe"
)

//go:embed testata.jpg
var testataJPG []byte

const sorgente = pagina + "/tree/main/tools/updater"

var (
	cFondo  = color.RGBA{27, 30, 25, 255}
	cCarta  = color.RGBA{40, 45, 36, 255}
	cBordo  = color.RGBA{66, 73, 58, 255}
	cTesto  = color.RGBA{236, 236, 227, 255}
	cTenue  = color.RGBA{164, 170, 152, 255}
	cAmbra  = color.RGBA{242, 163, 58, 255}
	cVerde  = color.RGBA{150, 196, 104, 255}
	cRosso  = color.RGBA{238, 122, 96, 255}
	cScuro  = color.RGBA{27, 30, 25, 255}
	cSpento = color.RGBA{54, 60, 49, 255}
	cBarra  = color.RGBA{20, 22, 18, 255}
)

const (
	lato        = 172      // la barra a sinistra
	largo, alto = 720, 680 // la pagina, a 96 punti per pollice
)

const (
	idVai = 100 + iota
	idChiudi
	idCambia
	idSorgente
	idNote
	idPagMod
	idPagLiv
	idPiu
	idSchede = 1000 // da qui in su i pulsanti delle schede
)

type pulsante struct {
	h      uintptr
	id     int
	x, y   int
	w, a   int
	testo  string
	come   int // 0 pieno, 1 contorno, 2 collegamento, 3 voce della barra a sinistra
	sopra  bool
	spento bool
	scelto bool // la pagina aperta
	scheda bool // sta su una scheda, non sul fondo
}

type app struct {
	o         *opzioni
	h         uintptr
	scala     float64
	font      map[string]uintptr
	pennello  uintptr
	note      uintptr
	puls      []*pulsante
	testata   *image.RGBA
	lav       *lavoro
	azione    string
	fatto     chan struct{}
	rel       *release
	cartelle  []string
	dcs       string
	scelta    string // con Cambia, a mano
	stato     string
	colore    color.RGBA
	perc      int
	onda      int
	chiudi    bool
	controlla bool // il pulsante grande ripete il controllo
	codice    int
	guasto    string // perche' l'ultimo controllo non e' riuscito
	icona     uintptr
	poi       string // un file lasciato mentre si faceva altro
	ultimo    string // com'e' finita l'ultima installazione della mod
	coloreU   color.RGBA
	dillo     bool // da dire anche nella pagina delle livree
	galleria
}

var a *app

// --- Windows -----------------------------------------------------------------------------------------------------------------------------------

type punto struct{ x, y int32 }
type rett struct{ l, t, r, b int32 }
type msg struct {
	h    uintptr
	m    uint32
	w, l uintptr
	time uint32
	pt   punto
	_    uint32
}
type wndclass struct {
	size, style            uint32
	proc                   uintptr
	clsExtra, wndExtra     int32
	inst, icon, cursor, bg uintptr
	menu, name             *uint16
	iconSm                 uintptr
}
type paint struct {
	dc      uintptr
	erase   int32
	r       rett
	restore int32
	upd     int32
	_       [32]byte
}
type drawitem struct {
	tipo, id, item, azione, stato uint32
	h, dc                         uintptr
	r                             rett
	dati                          uintptr
}
type bitmapinfo struct {
	size           uint32
	w, h           int32
	piani, bit     uint16
	comp, dim      uint32
	xp, yp         int32
	usati, import_ uint32
	_              uint32
}

// Le due righe go:uintptrescapes dicono a Go di non spostare in memoria quello che Windows sta leggendo o scrivendo.

//go:uintptrescapes
func u(n string, x ...uintptr) uintptr { r, _, _ := user32.NewProc(n).Call(x...); return r }

//go:uintptrescapes
func g(n string, x ...uintptr) uintptr { r, _, _ := gdi32.NewProc(n).Call(x...); return r }
func colorref(c color.RGBA) uintptr    { return uintptr(c.R) | uintptr(c.G)<<8 | uintptr(c.B)<<16 }
func (a *app) px(n int) int            { return int(math.Round(float64(n) * a.scala)) }

func finestra(o *opzioni) int {
	a = &app{o: o, font: map[string]uintptr{}, perc: -2, colore: cTesto}
	a.scala = float64(max(u("GetDpiForSystem"), 96)) / 96
	if o.foto != "" { // le prove vogliono sempre la stessa misura
		a.scala = 1.5
	}
	ole32.NewProc("CoInitializeEx").Call(0, 2)
	const stile = 0x00CA0000 | 0x02000000 // titolo, menu di sistema, riduci a icona; i controlli non si ridisegnano sotto
	var utile rett                        // lo schermo senza la barra delle applicazioni
	misura := func() (int, int) {
		r := rett{0, 0, int32(a.px(lato + largo)), int32(a.px(alto))}
		u("AdjustWindowRectEx", uintptr(unsafe.Pointer(&r)), stile, 0, 0)
		return int(r.r - r.l), int(r.b - r.t)
	}
	w, h := misura()
	if u("SystemParametersInfoW", 0x30, 0, uintptr(unsafe.Pointer(&utile)), 0) != 0 && o.foto == "" {
		w, h = a.staDentro(int(utile.r-utile.l), int(utile.b-utile.t), misura)
	}
	inst, _, _ := kernel32.NewProc("GetModuleHandleW").Call(0)
	icona := func(n int) uintptr { return u("LoadImageW", inst, 1, 1, uintptr(n), uintptr(n), 0) }
	a.pennello = g("CreateSolidBrush", colorref(cCarta))
	c := wndclass{proc: syscall.NewCallback(eventi), inst: inst, icon: icona(a.px(32)), iconSm: icona(a.px(16)), cursor: u("LoadCursorW", 0, 32512), name: utf16("OV10DBroncoUpdater")}
	c.size = uint32(unsafe.Sizeof(c))
	u("RegisterClassExW", uintptr(unsafe.Pointer(&c)))
	x, y := int(utile.l)+max((int(utile.r-utile.l)-w)/2, 0), int(utile.t)+max((int(utile.b-utile.t)-h)/2, 0)
	nascosta := o.foto != "" || o.guasto == "fuori schermo"
	if nascosta {
		x, y = -20000, -20000
	}
	a.h = u("CreateWindowExW", 0, uintptr(unsafe.Pointer(c.name)), uintptr(unsafe.Pointer(utf16(t("titolo")))), stile, uintptr(x), uintptr(y), uintptr(w), uintptr(h), 0, 0, inst, 0)
	if a.h == 0 {
		return 1
	}
	si := int32(1)
	syscall.NewLazyDLL("dwmapi.dll").NewProc("DwmSetWindowAttribute").Call(a.h, 20, uintptr(unsafe.Pointer(&si)), 4) // barra del titolo scura; Windows vecchi lo ignorano
	a.prepara(inst)
	go pulisci()
	if o.cartella != "" {
		a.cartelle = []string{o.cartella}
	} else {
		a.cartelle = o.trovaDCS()
	}
	if len(a.cartelle) > 0 {
		a.dcs = a.cartelle[0]
	}
	if nascosta {
		u("ShowWindow", a.h, 4) // senza prendere il fuoco
	} else {
		u("ShowWindow", a.h, 1)
	}
	a.poi, o.zip = o.zip, ""
	a.avvia("controlla")
	u("SetTimer", a.h, 1, 60, 0)
	var m msg
	for int32(u("GetMessageW", uintptr(unsafe.Pointer(&m)), 0, 0, 0)) > 0 {
		if m.m == 0x100 && m.w == 0x0D && m.l&(1<<30) != 0 { // Invio tenuto premuto: vale una volta, se no annulla quello che ha appena avviato
			continue
		}
		if m.m == 0x100 && m.w == 0x1B { // Esc: il riquadro delle novita' altrimenti chiuderebbe tutto
			a.comando(idChiudi)
			continue
		}
		if u("IsDialogMessageW", a.h, uintptr(unsafe.Pointer(&m))) == 0 {
			u("TranslateMessage", uintptr(unsafe.Pointer(&m)))
			u("DispatchMessageW", uintptr(unsafe.Pointer(&m)))
		}
	}
	return a.codice
}

// staDentro rimpicciolisce tutto finche' la finestra entra nello schermo: con il 200% su un portatile i pulsanti finirebbero sotto la barra.
func (a *app) staDentro(largh, alt int, misura func() (int, int)) (w, h int) {
	for w, h = misura(); (w > largh || h > alt) && a.scala > .6; w, h = misura() {
		a.scala -= .02
	}
	return w, h
}

func (a *app) prepara(inst uintptr) {
	f := func(k, nome string, punti float64, peso int) {
		a.font[k] = g("CreateFontW", uintptr(-int(math.Round(punti*a.scala*96/72))), 0, 0, 0, uintptr(peso), 0, 0, 0, 1, 0, 0, 5, 0, uintptr(unsafe.Pointer(utf16(nome))))
	}
	f("titolo", "Bahnschrift", 24, 700)
	f("grande", "Segoe UI Semibold", 15, 600)
	f("testo", "Segoe UI", 10, 400)
	f("piccolo", "Segoe UI", 9, 400)
	f("pulsante", "Segoe UI Semibold", 11, 600)
	if im, err := jpeg.Decode(bytes.NewReader(testataJPG)); err == nil {
		a.testata = riduci(im, a.px(largo), a.px(190))
	}
	p := func(id, x, y, w, h int, testo string, come int) {
		b := &pulsante{id: id, x: x, y: y, w: w, a: h, testo: testo, come: come}
		b.h = u("CreateWindowExW", 0, uintptr(unsafe.Pointer(utf16("BUTTON"))), uintptr(unsafe.Pointer(utf16(testo))), 0x5001000B, uintptr(a.px(x)), uintptr(a.px(y)), uintptr(a.px(w)), uintptr(a.px(h)), a.h, uintptr(id), inst, 0) // disegnato da noi, raggiungibile col tasto Tab
		a.puls = append(a.puls, b)
	}
	p(idVai, lato+24, 620, 190, 40, t("installa"), 0)
	p(idChiudi, lato+largo-24-120, 620, 120, 40, t("chiudi"), 1)
	p(idCambia, lato+largo-36-80, 285, 80, 26, t("cambia"), 2)
	p(idSorgente, lato+232, 626, 320, 28, t("sorgente"), 2)
	// dopo i pulsanti, cosi' il primo Tab va su quelli
	x, y, w, h := a.px(lato+36), a.px(352), a.px(largo-72), a.px(192)
	a.note = u("CreateWindowExW", 0, uintptr(unsafe.Pointer(utf16("EDIT"))), 0, 0x50200804|0x00010000, uintptr(x), uintptr(y), uintptr(w), uintptr(h), a.h, idNote, inst, 0) // figlio visibile, piu' righe, sola lettura, scorrimento
	u("SendMessageW", a.note, 0x30, a.font["testo"], 1)
	uxtheme := syscall.NewLazyDLL("uxtheme.dll").NewProc("SetWindowTheme")
	uxtheme.Call(a.note, uintptr(unsafe.Pointer(utf16("DarkMode_Explorer"))), 0)
	a.preparaGalleria(inst)
	uxtheme.Call(a.schermo, uintptr(unsafe.Pointer(utf16("DarkMode_Explorer"))), 0)
	p(idPiu, lato+largo-24-40, 30, 40, 36, "+", 1)
	p(idPagMod, 14, 196, lato-28, 42, t("pagmod"), 3)
	p(idPagLiv, 14, 244, lato-28, 42, t("pagliv"), 3)
	a.icona = u("LoadImageW", inst, 1, 1, uintptr(a.px(96)), uintptr(a.px(96)), 0)
	a.vai(0)
}

func (a *app) pulsante(id int) *pulsante {
	for _, p := range a.puls {
		if p.id == id {
			return p
		}
	}
	return nil
}

func (a *app) metti(id int, testo string, spento bool) {
	p := a.pulsante(id)
	if p.testo != testo {
		p.testo = testo
		u("SetWindowTextW", p.h, uintptr(unsafe.Pointer(utf16(testo))))
	}
	if p.spento != spento {
		p.spento = spento
		u("EnableWindow", p.h, b2u(!spento))
	}
	u("InvalidateRect", p.h, 0, 0)
}

func b2u(b bool) uintptr {
	if b {
		return 1
	}
	return 0
}

func (a *app) scriviNote(s string) {
	u("SetWindowTextW", a.note, uintptr(unsafe.Pointer(utf16(strings.ReplaceAll(strings.ReplaceAll(s, "\r", ""), "\n", "\r\n")))))
}

func apri(s string) {
	shell32.NewProc("ShellExecuteW").Call(0, uintptr(unsafe.Pointer(utf16("open"))), uintptr(unsafe.Pointer(utf16(s))), 0, 0, 1)
}

func domanda(s string) bool {
	return u("MessageBoxW", a.h, uintptr(unsafe.Pointer(utf16(s))), uintptr(unsafe.Pointer(utf16(t("titolo")))), 0x24) == 6
}

func eventi(h, m, w, l uintptr) uintptr {
	if a != nil && (a.h == h || a.h == 0) {
		switch m {
		case 0x0F: // WM_PAINT
			var p paint
			dc := u("BeginPaint", h, uintptr(unsafe.Pointer(&p)))
			a.disegna(dc)
			u("EndPaint", h, uintptr(unsafe.Pointer(&p)))
			return 0
		case 0x14: // WM_ERASEBKGND: il fondo e' nel disegno
			return 1
		case 0x2B: // WM_DRAWITEM
			a.disegnaPulsante((*drawitem)(unsafe.Pointer(l)))
			return 1
		case 0x133, 0x138: // WM_CTLCOLOREDIT, WM_CTLCOLORSTATIC: le novita'
			g("SetTextColor", w, colorref(cTesto))
			g("SetBkColor", w, colorref(cCarta))
			return a.pennello
		case 0x20: // WM_SETCURSOR
			if a.mano(w) {
				return 1
			}
		case 0x20A: // WM_MOUSEWHEEL: la rotella girata fuori dalla galleria
			if a.pagina == 1 {
				a.rotella(w)
				return 0
			}
		case 0x28: // WM_NEXTDLGCTL: Tab premuto dentro il riquadro delle novita'
			if l&0xffff != 0 {
				u("SetFocus", w)
			} else {
				u("SetFocus", u("GetNextDlgTabItem", h, u("GetFocus"), w))
			}
			return 0
		case 0x111: // WM_COMMAND
			if w>>16 == 0 {
				a.comando(int(w & 0xffff))
			}
			return 0
		case 0x8001: // e' arrivata qualche foto del catalogo
			a.prendiFoto()
			return 0
		case 0x113: // WM_TIMER
			a.orologio()
			return 0
		case 0x233: // WM_DROPFILES
			var b [2048]uint16
			shell32.NewProc("DragQueryFileW").Call(w, 0, uintptr(unsafe.Pointer(&b[0])), uintptr(len(b)))
			shell32.NewProc("DragFinish").Call(w)
			if f := syscall.UTF16ToString(b[:]); f != "" {
				a.lasciato(f)
			}
			return 0
		case 0x10: // WM_CLOSE: prima finisce o annulla, poi si chiude da sola
			if a.lav != nil {
				a.chiudi = true
				a.lav.annulla()
				return 0
			}
			u("DestroyWindow", h)
			return 0
		case 0x02: // WM_DESTROY
			u("PostQuitMessage", 0)
			return 0
		}
	}
	return u("DefWindowProcW", h, m, w, l)
}

// mano: il puntatore sui pulsanti, che intanto si schiariscono.
func (a *app) mano(w uintptr) bool {
	for _, p := range a.puls {
		if sopra := p.h == w; sopra != p.sopra {
			p.sopra = sopra
			u("InvalidateRect", p.h, 0, 0)
		}
	}
	for _, p := range a.puls {
		if p.h == w && !p.spento {
			u("SetCursor", u("LoadCursorW", 0, 32649))
			return true
		}
	}
	return false
}

func (a *app) comando(id int) {
	if id == 1 { // il tasto Invio vale per il pulsante scelto con Tab; se non ce n'e' uno, per quello grande
		id = idVai
		if a.pagina == 1 {
			id = 0
		}
		h := u("GetFocus")
		for _, p := range a.puls {
			if p.h == h && !p.spento && u("IsWindowVisible", h) != 0 {
				id = p.id
			}
		}
	}
	switch id {
	case idVai:
		if a.lav != nil || a.pagina != 0 {
			return
		}
		if a.controlla {
			a.avvia("controlla")
		} else if !a.pulsante(idVai).spento {
			a.o.zip = ""
			a.avvia("installa")
		}
	case idChiudi, 2: // 2: il tasto Esc
		if a.lav != nil {
			a.lav.annulla()
		} else {
			u("DestroyWindow", a.h)
		}
	case idCambia:
		if a.lav == nil {
			a.scegliCartella()
		}
	case idSorgente:
		apri(sorgente)
	case idPagMod:
		a.vai(0)
	case idPagLiv:
		a.vai(1)
	case idPiu:
		if a.lav == nil {
			if f := a.scegliFile(); f != "" {
				a.lasciato(f)
			}
		}
	default:
		if id >= idSchede {
			a.premuta(id - idSchede)
		}
	}
}

// scegliCartella: un menu con le cartelle trovate, e in fondo quella da cercare a mano.
func (a *app) scegliCartella() {
	m := u("CreatePopupMenu")
	for i, c := range a.cartelle {
		segno := uintptr(0)
		if c == a.dcs {
			segno = 8
		}
		u("AppendMenuW", m, segno, uintptr(i+1), uintptr(unsafe.Pointer(utf16(strings.ReplaceAll(c, "&", "&&")))))
	}
	if len(a.cartelle) > 0 {
		u("AppendMenuW", m, 0x800, 0, 0)
	}
	u("AppendMenuW", m, 0, 1000, uintptr(unsafe.Pointer(utf16(t("altra")))))
	var r rett
	u("GetWindowRect", a.pulsante(idCambia).h, uintptr(unsafe.Pointer(&r)))
	n := int(u("TrackPopupMenu", m, 0x108, uintptr(r.r), uintptr(r.b), 0, a.h, 0)) // allineato a destra, rende la scelta
	u("DestroyMenu", m)
	if n >= 1 && n <= len(a.cartelle) {
		a.dcs = a.cartelle[n-1]
	} else if n == 1000 {
		c := a.sfoglia()
		if c == "" {
			return
		}
		a.cartelle, a.dcs = append(a.cartelle, c), c
	} else {
		return
	}
	a.scelta, a.letta, a.ultimo = a.dcs, false, ""
	a.mostra()
}

func (a *app) sfoglia() string {
	var b struct {
		h, radice uintptr
		nome      *uint16
		titolo    *uint16
		flag      uint32
		fn, dati  uintptr
		img       int32
	}
	var buf [260]uint16
	b.h, b.nome, b.titolo, b.flag = a.h, &buf[0], utf16(t("scegli")), 0x1|0x40|0x200 // solo cartelle vere, finestra nuova, senza "crea cartella"
	id, _, _ := shell32.NewProc("SHBrowseForFolderW").Call(uintptr(unsafe.Pointer(&b)))
	if id == 0 {
		return ""
	}
	var p [2048]uint16
	shell32.NewProc("SHGetPathFromIDListEx").Call(id, uintptr(unsafe.Pointer(&p[0])), uintptr(len(p)), 0)
	ole32.NewProc("CoTaskMemFree").Call(id)
	return syscall.UTF16ToString(p[:])
}

// --- che cosa succede --------------------------------------------------------------------------------------------------------------------------

func (a *app) di(s string, c color.RGBA) { a.stato, a.colore = s, c; u("InvalidateRect", a.h, 0, 0) }

func (a *app) avvia(azione string) {
	l := nuovoLavoro(a.o, a.rel)
	a.lav, a.azione, a.fatto, a.perc, a.controlla = l, azione, make(chan struct{}), -1, false
	annulla, h := a.pulsante(idChiudi), u("GetFocus")
	for _, p := range a.puls { // un pulsante spento perderebbe la tastiera
		if p.h == h && (p.id == idVai || p.id == idCambia || p.id == idPiu || p.id >= idSchede) {
			u("SetFocus", annulla.h)
		}
	}
	if azione != "livree" {
		a.ultimo, a.dillo = "", false
	}
	shell32.NewProc("DragAcceptFiles").Call(a.h, b2u(azione == "controlla" || azione == "livree" && a.legge)) // mentre si installa Windows mostra il divieto
	a.metti(idVai, a.pulsante(idVai).testo, true)
	a.metti(idCambia, t("cambia"), true)
	a.metti(idChiudi, t("annulla"), false)
	a.spegniSchede(true)
	dcs, fatto, cosa := a.dcs, a.fatto, a.cosa
	go func() {
		defer close(fatto)
		l.esegui(func() (string, error) {
			if azione == "installa" {
				return l.faiInstalla(dcs)
			} else if azione == "livree" {
				return cosa(l, dcs)
			}
			if err := l.di(t("controllo"), -1); err != nil {
				return "", err
			}
			if dcs != "" {
				if err := l.recupera(dcs); err != nil {
					l.nota(err.Error())
				}
			}
			r, err := l.leggiRelease()
			if err != nil {
				return "", err
			}
			l.rel = r
			if l.aggiornaMe() {
				return "riavvia", nil
			}
			return "", nil
		})
	}()
}

func (a *app) orologio() {
	if a.lav == nil {
		return
	}
	select {
	case <-a.fatto:
		a.finito()
		return
	default:
	}
	a.lav.mu.Lock()
	s, p, blocco := a.lav.testo, a.lav.perc, a.lav.blocco
	a.lav.mu.Unlock()
	if blocco != a.pulsante(idChiudi).spento { // durante lo scambio Annulla non puo' fare niente: si vede
		a.metti(idChiudi, t("annulla"), blocco)
	}
	a.onda++
	if s != "" {
		a.stato, a.colore, a.perc = s, cTesto, p
	}
	u("InvalidateRect", a.h, 0, 0)
}

func (a *app) finito() {
	l := a.lav
	a.lav, a.perc, a.codice = nil, -2, l.codice
	if a.chiudi && (l.esito == t("annullato") || (l.codice == 0 && len(l.note) == 0) || a.azione == "controlla" || a.legge) {
		u("DestroyWindow", a.h)
		return
	}
	a.chiudi = false // e' andato storto qualcosa: prima si legge
	defer func() {
		id := []int{idVai, idPiu}[a.pagina] // mai un pulsante dell'altra pagina, che non si vede
		if h := u("GetFocus"); (h == 0 || h == a.pulsante(idChiudi).h) && a.lav == nil && !a.pulsante(id).spento && u("GetForegroundWindow") == a.h {
			u("SetFocus", a.pulsante(id).h)
		}
	}()
	if l.esito == t("annullato") { // Annulla vale anche per quello che aspettava
		a.poi = ""
	}
	shell32.NewProc("DragAcceptFiles").Call(a.h, 1)
	a.metti(idCambia, t("cambia"), false)
	a.metti(idChiudi, t("chiudi"), false)
	a.spegniSchede(false)
	if a.azione == "livree" {
		a.finitaLivrea(l)
		return
	}
	defer func() { // chi ha gia' aperto le livree, mentre si controllava o installava
		if a.lav == nil && a.pagina == 1 {
			a.leggiGalleria()
		}
	}()
	a.letta = false
	if a.azione == "controlla" {
		if l.codice == 0 && l.esito == "riavvia" {
			if riavvia(a.scelta, a.poi).Start() == nil {
				u("DestroyWindow", a.h)
				return
			}
			l.tornaMe()
		}
		a.rel, a.guasto = l.rel, l.esito
		a.mostra()
		if a.rel == nil {
			a.scriviNote(strings.Join(append([]string{l.esito}, l.note...), "\n\n"))
		} else {
			a.scriviNote(strings.Join(append(l.note, novita(a.rel.Note)), "\n\n"))
		}
		apri := a.o.livree
		a.o.livree = false // una volta sola
		if f := a.poi; f != "" {
			a.poi = ""
			a.lasciato(f)
		} else if apri {
			a.vai(1)
		} else if a.o.foto != "" {
			a.fotografa()
		}
		return
	}
	a.o.zip, a.o.forza = "", false
	a.mostra()
	c := cVerde
	if l.codice == 10 { // c'era gia'
	} else if l.codice != 0 {
		c = cRosso
	} else {
		a.perc = 100
	}
	a.di(l.esito, c)
	a.ultimo, a.coloreU, a.dillo = l.esito, c, a.pagina == 1
	a.scriviNote(strings.Join(append([]string{l.esito}, l.note...), "\n\n"))
}

// mostra rilegge la cartella scelta e decide testo e pulsante.
func (a *app) mostra() {
	ora, v := "", ""
	if a.dcs != "" {
		ora = versioneQui(a.dcs)
	}
	if a.rel != nil {
		v = a.rel.Versione
	}
	uguale := ora != "" && confronta(v, ora) <= 0
	k := "aggiorna"
	if ora == "" {
		k = "installa"
	} else if uguale {
		k = "reinstalla"
	}
	come := 0
	due := a.dcs != "" && dueCopie(a.dcs)
	finire := uguale && (esiste(percorsiDi(a.dcs, nome).segno) || (!due && daFinire(a.dcs)))
	manca := ""
	if uguale && !finire && confronta(v, ora) == 0 {
		manca = rotta(destinazione(a.dcs, nome))
	}
	if manca != "" {
		k = "ripara"
	} else if finire {
		k = "completa"
	} else if uguale && !due {
		come = 1 // niente da fare: il pulsante non chiama
	}
	a.pulsante(idVai).come = come
	a.controlla = a.rel == nil
	if a.controlla { // GitHub non ha risposto: il pulsante riprova, qualunque cartella si scelga
		a.pulsante(idVai).come = 0
		a.metti(idVai, t("riprova"), false)
		a.di(a.guasto, cRosso)
		return
	}
	a.metti(idVai, t(k), v == "" || a.dcs == "" || (confronta(v, ora) < 0 && !finire))
	a.o.forza = !finire // chi preme Reinstalla lo vuole davvero
	switch {
	case a.dcs == "":
		a.di(t("nocartella"), cRosso)
	case manca != "":
		a.di(t("manca", manca, t(k)), cAmbra)
	case finire:
		s := "dariportare"
		if esiste(percorsiDi(a.dcs, nome).segno) {
			s = "dafinire"
		}
		a.di(t(s, t(k)), cAmbra)
	case due && confronta(v, ora) < 0: // il pulsante e' spento
		a.di(t("doppia", destinazione(a.dcs, nomePrima)), cAmbra)
	case due:
		a.di(t("dueposti", t(k)), cAmbra)
	case v == "":
		a.di("", cTesto)
	case ora == "":
		a.di(t("primavolta", v), cTesto)
	case uguale:
		a.di(t("aggiornata", ora), cVerde)
	default:
		a.di(t("nuova", v), cAmbra)
	}
}

// lasciato: un file trascinato sulla finestra o sul programma. La mod, oppure una livrea.
func (a *app) lasciato(f string) {
	if a.lav != nil { // si guarda appena finito
		a.poi = f
		return
	}
	if sembraMod(f) {
		a.vai(0)
		a.daZip(f)
		return
	}
	a.vai(1)
	if a.lav != nil { // legge il catalogo: subito dopo tocca alla livrea
		a.poi = f
		return
	}
	a.metteLivrea(f)
}

// sembraMod: lo zip della mod si riconosce anche se e' rovinato, cosi' si dice la cosa giusta.
func sembraMod(f string) bool {
	if !strings.EqualFold(filepath.Ext(f), ".zip") {
		return false
	}
	z, err := zip.OpenReader(f)
	if err != nil {
		return reZipMod.MatchString(filepath.Base(f))
	}
	defer z.Close()
	return slices.ContainsFunc(z.File, func(x *zip.File) bool { return reZipMod2.MatchString(voce(x)) })
}

func (a *app) daZip(f string) {
	if a.dcs == "" {
		a.di(t("nocartella"), cRosso)
		return
	}
	i, err := esaminaZip(f)
	if err != nil {
		a.di(err.Error(), cRosso)
		return
	}
	ora := versioneQui(a.dcs)
	if c := confronta(i.versione, ora); ora != "" && c <= 0 && !(c == 0 && dueCopie(a.dcs)) && !domanda(t("chiedi", i.versione, ora)) {
		return
	}
	a.o.zip, a.o.forza = f, true
	a.avvia("installa")
}

var (
	reZipMod  = regexp.MustCompile(`(?i)^OV-10[AD]_Bronco`)
	reZipMod2 = regexp.MustCompile(`(?i)(^|/)OV-10[AD]-Open/entry\.lua$`)
	reTitoli  = regexp.MustCompile(`(?m)^#+\s*`)
	rePunti   = regexp.MustCompile(`(?m)^(\s*)- `)
	reLink    = regexp.MustCompile(`\[([^\]]+)\]\((https?://[^)]+)\)`)
)

// novita: il testo della release e' Markdown con prima l'italiano e poi "## English". Si tiene la lingua giusta e si tolgono i segni.
func novita(s string) string {
	s = strings.ReplaceAll(s, "\r", "")
	if it, en, ok := strings.Cut(s, "\n## English"); ok {
		if s = strings.TrimRight(strings.TrimSpace(it), "-"); lingua == 1 {
			s = en
		}
	}
	s = reLink.ReplaceAllString(reTitoli.ReplaceAllString(s, ""), "$1 ($2)")
	return strings.TrimSpace(strings.NewReplacer("**", "", "`", "").Replace(rePunti.ReplaceAllString(s, "$1• ")))
}

// --- disegno -----------------------------------------------------------------------------------------------------------------------------------

// riduci: media dei punti che cadono in ognuno di quelli nuovi.
func riduci(im image.Image, w, h int) *image.RGBA {
	b := im.Bounds()
	src := image.NewRGBA(image.Rect(0, 0, b.Dx(), b.Dy()))
	draw.Draw(src, src.Bounds(), im, b.Min, draw.Src)
	r := image.NewRGBA(image.Rect(0, 0, w, h))
	for y := range h {
		for x := range w {
			x0, y0 := x*b.Dx()/w, y*b.Dy()/h
			x1, y1 := max((x+1)*b.Dx()/w, x0+1), max((y+1)*b.Dy()/h, y0+1)
			var s [3]int
			for j := y0; j < y1; j++ {
				for i := x0; i < x1; i++ {
					p := src.Pix[src.PixOffset(i, j):]
					s[0], s[1], s[2] = s[0]+int(p[0]), s[1]+int(p[1]), s[2]+int(p[2])
				}
			}
			n := (x1 - x0) * (y1 - y0)
			r.SetRGBA(x, y, color.RGBA{uint8(s[0] / n), uint8(s[1] / n), uint8(s[2] / n), 255})
		}
	}
	return r
}

// tondo riempie un rettangolo con gli angoli arrotondati e i bordi lisci.
func tondo(im *image.RGBA, x, y, w, h, raggio float64, c color.RGBA) {
	raggio = min(raggio, w/2, h/2)
	q := image.Rect(int(x)-1, int(y)-1, int(x+w)+2, int(y+h)+2).Intersect(im.Bounds())
	for j := q.Min.Y; j < q.Max.Y; j++ {
		for i := q.Min.X; i < q.Max.X; i++ {
			dx := math.Abs(float64(i)+.5-x-w/2) - w/2 + raggio
			dy := math.Abs(float64(j)+.5-y-h/2) - h/2 + raggio
			d := math.Hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - raggio
			k := min(max(.5-d, 0), 1)
			if k == 0 {
				continue
			}
			p := im.Pix[im.PixOffset(i, j):]
			p[0] = uint8(float64(p[0])*(1-k) + float64(c.R)*k + .5)
			p[1] = uint8(float64(p[1])*(1-k) + float64(c.G)*k + .5)
			p[2] = uint8(float64(p[2])*(1-k) + float64(c.B)*k + .5)
		}
	}
}

func (a *app) carta(im *image.RGBA, x, y, w, h int) {
	s := a.scala
	x += lato
	tondo(im, float64(x)*s, float64(y)*s, float64(w)*s, float64(h)*s, 9*s, cBordo)
	tondo(im, float64(x)*s+1, float64(y)*s+1, float64(w)*s-2, float64(h)*s-2, 9*s-1, cCarta)
}

// dipingi copia l'immagine sullo schermo in un colpo solo, dopo averci scritto sopra i testi.
func dipingi(dc uintptr, im *image.RGBA, testi func(dc uintptr)) {
	w, h := im.Bounds().Dx(), im.Bounds().Dy()
	bi := bitmapinfo{size: 40, w: int32(w), h: int32(-h), piani: 1, bit: 32}
	var bit unsafe.Pointer
	b := g("CreateDIBSection", dc, uintptr(unsafe.Pointer(&bi)), 0, uintptr(unsafe.Pointer(&bit)), 0, 0)
	if b == 0 {
		return
	}
	d := unsafe.Slice((*byte)(bit), w*h*4)
	for i := 0; i < len(d); i += 4 {
		d[i], d[i+1], d[i+2], d[i+3] = im.Pix[i+2], im.Pix[i+1], im.Pix[i], 255
	}
	m := g("CreateCompatibleDC", dc)
	v := g("SelectObject", m, b)
	g("SetBkMode", m, 1)
	testi(m)
	g("BitBlt", dc, 0, 0, uintptr(w), uintptr(h), m, 0, 0, 0xCC0020)
	g("SelectObject", m, v)
	g("DeleteDC", m)
	g("DeleteObject", b)
}

const (
	unaRiga  = 0x20 | 0x800 // SINGLELINE, NOPREFIX
	centrato = 0x1 | 0x4 | 0x20 | 0x800
	aCapo    = 0x10 | 0x800 | 0x8000 | 0x2000 // WORDBREAK, NOPREFIX, END_ELLIPSIS, EDITCONTROL: senza l'ultimo i puntini non si vedono
	percorso = unaRiga | 0xC000               // PATH_ELLIPSIS, END_ELLIPSIS
)

func (a *app) scrivi(dc uintptr, s, font string, c color.RGBA, x, y, w, h int, come uintptr) {
	r := rett{int32(a.px(lato + x)), int32(a.px(y)), int32(a.px(lato + x + w)), int32(a.px(y + h))}
	a.testo(dc, s, font, c, r, come)
}

func (a *app) testo(dc uintptr, s, font string, c color.RGBA, r rett, come uintptr) {
	p, _ := syscall.UTF16FromString(strings.ReplaceAll(s, "\x00", ""))
	g("SelectObject", dc, a.font[font])
	g("SetTextColor", dc, colorref(c))
	u("DrawTextW", dc, uintptr(unsafe.Pointer(&p[0])), uintptr(len(p)-1), uintptr(unsafe.Pointer(&r)), come)
}

// barra: piena fin dove si e' arrivati, o un tratto che scorre.
func (a *app) barra(im *image.RGBA) {
	s := a.scala
	if a.perc > -2 {
		x, w := (lato+24)*s, float64(largo-48)*s
		tondo(im, x, 602*s, w, 6*s, 3*s, cSpento)
		if a.perc >= 0 {
			tondo(im, x, 602*s, max(w*float64(a.perc)/100, 6*s), 6*s, 3*s, cAmbra)
		} else {
			f := .5 - .5*math.Cos(float64(a.onda)/14)
			tondo(im, x+f*w*.78, 602*s, w*.22, 6*s, 3*s, cAmbra)
		}
	}
}

func (a *app) disegna(dc uintptr) {
	im := image.NewRGBA(image.Rect(0, 0, a.px(lato+largo), a.px(alto)))
	draw.Draw(im, im.Bounds(), image.NewUniform(cFondo), image.Point{}, draw.Src)
	draw.Draw(im, image.Rect(0, 0, a.px(lato), a.px(alto)), image.NewUniform(cBarra), image.Point{}, draw.Src)
	a.barra(im)
	if a.pagina == 1 {
		a.disegnaTestataLivree(im)
		dipingi(dc, im, func(dc uintptr) {
			a.disegnaLato(dc)
			a.scrivi(dc, t("pagliv"), "titolo", cTesto, 26, 26, 300, 40, unaRiga)
			a.scrivi(dc, t("livquante", a.quante), "testo", cTesto, 330, 38, largo-330-80, 20, unaRiga|0x2)
			s, c := a.statoL, a.coloreL
			if a.lav != nil {
				s, c = a.stato, a.colore
			}
			a.scrivi(dc, s, "testo", c, 26, 561, largo-52, 38, aCapo)
		})
		return
	}
	if a.testata != nil {
		draw.Draw(im, a.testata.Bounds().Add(image.Pt(a.px(lato), 0)), a.testata, image.Point{}, draw.Src)
	}
	meta := (largo - 48 - 16) / 2
	a.carta(im, 24, 204, meta, 64)
	a.carta(im, 24+meta+16, 204, meta, 64)
	a.carta(im, 24, 322, largo-48, 232)
	ora, v := "", ""
	if a.dcs != "" {
		ora = versioneQui(a.dcs)
	}
	if a.rel != nil {
		v = a.rel.Versione
	}
	cOra, cV := cTesto, cTesto
	if ora == "" {
		ora, cOra = t("nessuna"), cTenue
	} else if v != "" && confronta(v, ora) <= 0 {
		cOra = cVerde
	} else if v != "" {
		cV = cAmbra
	}
	if v == "" {
		v, cV = t("ignota"), cTenue
		if a.lav != nil {
			v = "..."
		}
	}
	dipingi(dc, im, func(dc uintptr) {
		a.disegnaLato(dc)
		a.scrivi(dc, "OV-10D BRONCO", "titolo", cTesto, 26, 48, 420, 40, unaRiga)
		a.scrivi(dc, t("sotto"), "testo", color.RGBA{232, 206, 170, 255}, 27, 92, 260, 60, aCapo)
		a.scrivi(dc, t("installata"), "piccolo", cTenue, 40, 213, meta-32, 18, unaRiga)
		a.scrivi(dc, ora, "grande", cOra, 40, 231, meta-32, 30, unaRiga)
		a.scrivi(dc, t("disponibile"), "piccolo", cTenue, 56+meta, 213, meta-32, 18, unaRiga)
		a.scrivi(dc, v, "grande", cV, 56+meta, 231, meta-32, 30, unaRiga)
		a.scrivi(dc, t("cartella"), "piccolo", cTenue, 26, 290, 110, 20, unaRiga)
		a.scrivi(dc, a.dcs, "piccolo", cTesto, 136, 290, largo-136-124, 20, percorso)
		a.scrivi(dc, t("novita"), "piccolo", cTenue, 40, 329, 300, 18, unaRiga)
		a.scrivi(dc, a.stato, "testo", a.colore, 26, 561, largo-52, 38, aCapo)
	})
}

func (a *app) disegnaPulsante(d *drawitem) {
	p := a.pulsante(int(d.id))
	if p == nil {
		return
	}
	w, h := int(d.r.r-d.r.l), int(d.r.b-d.r.t)
	im := image.NewRGBA(image.Rect(0, 0, w, h))
	sfondo := cFondo
	if p.scheda {
		sfondo = cCarta
	} else if p.come == 3 {
		sfondo = cBarra
	}
	draw.Draw(im, im.Bounds(), image.NewUniform(sfondo), image.Point{}, draw.Src)
	if p.id == idPiu { // sta sull'immagine in alto
		tutta := image.NewRGBA(image.Rect(0, 0, a.px(lato+largo), a.px(schermoY)))
		draw.Draw(tutta, tutta.Rect, image.NewUniform(cFondo), image.Point{}, draw.Src)
		a.disegnaTestataLivree(tutta)
		draw.Draw(im, im.Rect, tutta, image.Pt(a.px(p.x), a.px(p.y)), draw.Src)
	}
	giu, fuoco := d.stato&1 != 0, d.stato&0x10 != 0 && d.stato&0x200 == 0 // premuto; scelto con la tastiera
	fondo, testo, font := cAmbra, cScuro, "pulsante"
	schiarisci := func(c color.RGBA, n int) color.RGBA {
		f := func(x uint8) uint8 { return uint8(min(max(int(x)+n, 0), 255)) }
		return color.RGBA{f(c.R), f(c.G), f(c.B), 255}
	}
	if p.come == 1 {
		fondo, testo = cCarta, cTesto
		if p.scheda {
			fondo = cSpento
		}
	} else if p.come == 3 && !p.scelto {
		fondo, testo = cBarra, cTesto
	}
	if p.spento {
		fondo, testo = cSpento, color.RGBA{120, 126, 110, 255}
	} else if giu {
		fondo = schiarisci(fondo, -18)
	} else if p.sopra {
		fondo = schiarisci(fondo, 14)
	}
	W, H, s := float64(w), float64(h), a.scala
	switch p.come {
	case 2:
		font, testo = "piccolo", cAmbra
		if p.spento {
			testo = cTenue
		} else if p.sopra {
			testo = schiarisci(cAmbra, 24)
		}
	case 1:
		tondo(im, 0, 0, W, H, 8*s, cBordo)
		tondo(im, 1, 1, W-2, H-2, 8*s-1, fondo)
	default:
		tondo(im, 0, 0, W, H, 8*s, fondo)
	}
	if fuoco && !p.spento {
		c := cTesto
		if p.come == 0 || p.scelto {
			c = cScuro
		}
		tondo(im, 3*s, H-5*s, W-6*s, 2*s, s, c)
	}
	dipingi(d.dc, im, func(dc uintptr) {
		r := rett{0, 0, int32(w), int32(h)}
		q, _ := syscall.UTF16FromString(p.testo)
		g("SelectObject", dc, a.font[font])
		g("SetTextColor", dc, colorref(testo))
		come := uintptr(centrato)
		if p.id == idCambia {
			come = 0x2 | 0x4 | 0x20 | 0x800
		} else if p.come == 3 {
			come, r.l = 0x4|0x20|0x800, int32(a.px(16))
		}
		u("DrawTextW", dc, uintptr(unsafe.Pointer(&q[0])), uintptr(len(q)-1), uintptr(unsafe.Pointer(&r)), come)
	})
}

// fotografa la finestra in un PNG, per le prove e per il manuale, e chiude.
func (a *app) fotografa() {
	u("UpdateWindow", a.h)
	u("RedrawWindow", a.h, 0, 0, 0x181) // tutto, subito, anche i controlli
	w, h := a.px(lato+largo), a.px(alto)
	schermo := u("GetDC", 0)
	bi := bitmapinfo{size: 40, w: int32(w), h: int32(-h), piani: 1, bit: 32}
	var bit unsafe.Pointer
	b := g("CreateDIBSection", schermo, uintptr(unsafe.Pointer(&bi)), 0, uintptr(unsafe.Pointer(&bit)), 0, 0)
	m := g("CreateCompatibleDC", schermo)
	g("SelectObject", m, b)
	ok := u("PrintWindow", a.h, m, 3) // solo l'interno, anche se e' fuori dallo schermo
	im := image.NewRGBA(image.Rect(0, 0, w, h))
	d := unsafe.Slice((*byte)(bit), w*h*4)
	for i := 0; i < len(d); i += 4 {
		im.Pix[i], im.Pix[i+1], im.Pix[i+2], im.Pix[i+3] = d[i+2], d[i+1], d[i], 255
	}
	if f, err := os.Create(a.o.foto); err == nil && ok != 0 {
		png.Encode(f, im)
		f.Close()
	}
	if a.pagina == 1 {
		a.stato = a.statoL
	}
	os.Stdout.WriteString(a.stato + "\n")
	u("DestroyWindow", a.h)
}
