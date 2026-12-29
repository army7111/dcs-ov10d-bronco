package main

import "testing"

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
