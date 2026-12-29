package main

import (
	"flag"
	"os"
	"slices"
	"testing"
)

func TestVersioni(t *testing.T) {
	for _, x := range []struct {
		a, b string
		c    int
	}{{"0.1.10", "0.1.9", 1}, {"0.2", "0.2.0", 0}, {"v0.3.0", "0.3.1", -1}, {"robe", "0.0", 0}} {
		if confronta(x.a, x.b) != x.c {
			t.Error(x)
		}
	}
}

func TestProxy(t *testing.T) {
	for s, v := range map[string]string{"": "", "srv:80": "srv:80", "http=a:1;https=b:2": "b:2", "http=a:1;ftp=c:3": "", "ftp=c:3 https=b:2": "b:2"} {
		if scegliProxy(s) != v {
			t.Error(s, scegliProxy(s))
		}
	}
}

// Schermi bassi e ingrandimenti alti: la finestra intera deve stare sopra la barra delle applicazioni.
func TestSchermi(t *testing.T) {
	for _, x := range [][3]float64{{1366, 768, 1}, {1366, 768, 1.25}, {1920, 1080, 1.75}, {1920, 1080, 2}, {1280, 720, 1.5}} {
		a := &app{scala: x[2]}
		w, h := a.staDentro(int(x[0]), int(x[1]-48*x[2]), func() (int, int) { return a.px(largo) + 6, a.px(alto) + 40 })
		if w > int(x[0]) || h > int(x[1]-48*x[2]) || a.scala < .7 {
			t.Error(x, w, h, a.scala)
		}
	}
}

// Un file lasciato sulla finestra mentre il programma si aggiorna deve arrivare a quello nuovo.
func TestRiavvia(t *testing.T) {
	prima := os.Args
	defer func() { os.Args = prima }()
	os.Args = append(os.Args[:1:1], os.Args[1:len(os.Args)-flag.NArg()]...)
	x := riavvia(`C:\DCS`, `C:\Bella.zip`).Args
	if i := slices.Index(x, "-zip"); i < 0 || x[i+1] != `C:\Bella.zip` || slices.Contains(riavvia("", "").Args, "-zip") {
		t.Error(x)
	}
}
