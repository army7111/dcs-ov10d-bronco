package main

// Le poche funzioni di Windows che servono, chiamate dalla libreria standard: nessuna dipendenza esterna.

import (
	"errors"
	"os"
	"path/filepath"
	"strings"
	"syscall"
	"unsafe"
)

var (
	user32   = syscall.NewLazyDLL("user32.dll")
	gdi32    = syscall.NewLazyDLL("gdi32.dll")
	kernel32 = syscall.NewLazyDLL("kernel32.dll")
	shell32  = syscall.NewLazyDLL("shell32.dll")
	ole32    = syscall.NewLazyDLL("ole32.dll")
	comctl32 = syscall.NewLazyDLL("comctl32.dll")
)

// Il programma parte dalla cartella Download: le DLL si prendono solo da System32, mai da quelle che stanno accanto.
func init() { kernel32.NewProc("SetDefaultDllDirectories").Call(0x800) }

func utf16(s string) *uint16 {
	p, _ := syscall.UTF16PtrFromString(strings.ReplaceAll(s, "\x00", ""))
	return p
}

func utf16s(s string) []uint16 {
	p, _ := syscall.UTF16FromString(strings.ReplaceAll(s, "\x00", ""))
	return p
}

// daPagina legge un testo scritto con i caratteri di Windows (0) o con quelli vecchi di MS-DOS (1).
func daPagina(s string, pagina uintptr) string {
	if s == "" {
		return s
	}
	b, q := []byte(s), make([]uint16, len(s)+1)
	n, _, _ := kernel32.NewProc("MultiByteToWideChar").Call(pagina, 0, uintptr(unsafe.Pointer(&b[0])), uintptr(len(b)), uintptr(unsafe.Pointer(&q[0])), uintptr(len(q)))
	return syscall.UTF16ToString(q[:n])
}

type guid struct {
	a    uint32
	b, c uint16
	d    [8]byte
}

var (
	idSavedGames = guid{0x4C5C32FF, 0xBB9D, 0x43b0, [8]byte{0xB5, 0xB4, 0x2D, 0x72, 0xE5, 0x4E, 0xAA, 0xA4}}
	idDownloads  = guid{0x374DE290, 0x123F, 0x4565, [8]byte{0x91, 0x64, 0x39, 0xC4, 0x92, 0x5E, 0x46, 0x7B}}
)

// cartellaNota chiede a Windows dove sta una cartella dell'utente: puo' essere stata spostata su un altro disco.
func cartellaNota(id guid, riserva string) string {
	var p *uint16
	r, _, _ := shell32.NewProc("SHGetKnownFolderPath").Call(uintptr(unsafe.Pointer(&id)), 0, 0, uintptr(unsafe.Pointer(&p)))
	if r == 0 && p != nil {
		s := daUTF16(p)
		ole32.NewProc("CoTaskMemFree").Call(uintptr(unsafe.Pointer(p)))
		return s
	}
	return filepath.Join(os.Getenv("USERPROFILE"), riserva)
}

func daUTF16(p *uint16) string {
	n := 0
	for q := unsafe.Pointer(p); *(*uint16)(q) != 0; q = unsafe.Add(q, 2) {
		n++
	}
	return syscall.UTF16ToString(unsafe.Slice(p, n))
}

func italiano() bool {
	r, _, _ := kernel32.NewProc("GetUserDefaultUILanguage").Call()
	return r&0x3ff == 0x10
}

// attributi di un file o di una cartella; false se non c'e'.
func attributi(p string) (uint32, bool) {
	a, err := syscall.GetFileAttributes(utf16(lungo(p)))
	return a, err == nil
}

func esiste(p string) bool { _, ok := attributi(p); return ok }
func cartellaEsiste(p string) bool {
	a, ok := attributi(p)
	return ok && a&syscall.FILE_ATTRIBUTE_DIRECTORY != 0
}
func fileEsiste(p string) bool {
	a, ok := attributi(p)
	return ok && a&syscall.FILE_ATTRIBUTE_DIRECTORY == 0
}
func collegamento(p string) bool {
	a, ok := attributi(p)
	return ok && a&syscall.FILE_ATTRIBUTE_REPARSE_POINT != 0
}

// lungo: le chiamate dirette a Windows non superano i 260 caratteri senza questo prefisso (il pacchetto os lo mette da solo).
func lungo(p string) string {
	if len(p) < 240 || strings.HasPrefix(p, `\\`) || !filepath.IsAbs(p) {
		return p
	}
	return `\\?\` + filepath.Clean(p)
}

// spazioLibero in byte sul disco di una cartella esistente; false se non si sa (dischi di rete).
func spazioLibero(dir string) (uint64, bool) {
	var n uint64
	r, _, _ := kernel32.NewProc("GetDiskFreeSpaceExW").Call(uintptr(unsafe.Pointer(utf16(dir))), uintptr(unsafe.Pointer(&n)), 0, 0)
	return n, r != 0
}

// proxyWindows rende il proxy scritto nelle impostazioni di Windows, "" se non c'e'. Go da solo guarda soltanto le variabili d'ambiente.
func proxyWindows() string {
	var c struct {
		auto                 int32
		script, proxy, salta *uint16
	}
	if r, _, _ := syscall.NewLazyDLL("winhttp.dll").NewProc("WinHttpGetIEProxyConfigForCurrentUser").Call(uintptr(unsafe.Pointer(&c))); r == 0 {
		return ""
	}
	s := ""
	if c.proxy != nil {
		s = daUTF16(c.proxy)
	}
	for _, p := range []*uint16{c.script, c.proxy, c.salta} {
		if p != nil {
			kernel32.NewProc("GlobalFree").Call(uintptr(unsafe.Pointer(p)))
		}
	}
	return scegliProxy(s)
}

// scegliProxy: "server:porta", oppure "http=server:porta;https=server:porta".
func scegliProxy(s string) string {
	uno := ""
	for _, x := range strings.FieldsFunc(s, func(r rune) bool { return r == ';' || r == ' ' }) {
		if k, v, ok := strings.Cut(x, "="); !ok {
			uno = x
		} else if strings.EqualFold(k, "https") {
			return v
		}
	}
	return uno
}

// inEsecuzione dice se gira un programma con uno di questi nomi (senza .exe).
func inEsecuzione(nomi []string) (bool, error) {
	h, err := syscall.CreateToolhelp32Snapshot(syscall.TH32CS_SNAPPROCESS, 0)
	if err != nil {
		return false, err
	}
	defer syscall.CloseHandle(h)
	var e syscall.ProcessEntry32
	e.Size = uint32(unsafe.Sizeof(e))
	for err = syscall.Process32First(h, &e); err == nil; err = syscall.Process32Next(h, &e) {
		n := syscall.UTF16ToString(e.ExeFile[:])
		for _, x := range nomi {
			if strings.EqualFold(n, x+".exe") {
				return true, nil
			}
		}
	}
	if !errors.Is(err, syscall.ERROR_NO_MORE_FILES) {
		return false, err
	}
	return false, nil
}

// unico prende il blocco che impedisce due installazioni insieme; Windows lo lascia da solo se il programma muore.
func unico(nome string) (func(), bool) {
	h, _, err := kernel32.NewProc("CreateMutexW").Call(0, 0, uintptr(unsafe.Pointer(utf16(nome))))
	if h == 0 {
		return nil, false
	}
	if err == syscall.ERROR_ALREADY_EXISTS {
		syscall.CloseHandle(syscall.Handle(h))
		return nil, false
	}
	return func() { syscall.CloseHandle(syscall.Handle(h)) }, true
}

// console: il programma non ha una finestra nera sua. Lanciato con -silenzioso da un terminale, scrive li'.
func console() {
	if h, err := syscall.GetStdHandle(syscall.STD_OUTPUT_HANDLE); err == nil && h != 0 && h != syscall.InvalidHandle {
		if _, err := syscall.GetFileType(h); err == nil {
			return // uscita rediretta
		}
	}
	const padre = ^uintptr(0)
	if r, _, _ := kernel32.NewProc("AttachConsole").Call(padre); r != 0 {
		if f, err := os.OpenFile("CONOUT$", os.O_RDWR, 0); err == nil {
			os.Stdout = f
		}
	}
}
