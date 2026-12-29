package main

// Da PNG o JPEG a DDS come li vuole DCS: BC1 per il colore, BC5 per le normali, con tutte le mipmap. Stesso metodo di tools/make_dds.py.

import (
	"bufio"
	"encoding/binary"
	"image"
	"image/draw"
	_ "image/jpeg"
	_ "image/png"
	"math"
	"os"
	"runtime"
	"sync"
)

type tavola struct { // rosso, verde, blu da 0 a 1; il colore e' in luce lineare, cosi' le mipmap non scuriscono
	w, h int
	p    [][3]float32
}

var lineare = func() (t [256]float32) {
	for i := range t {
		c := float64(i) / 255
		if c <= .04045 {
			t[i] = float32(c / 12.92)
		} else {
			t[i] = float32(math.Pow((c+.055)/1.055, 2.4))
		}
	}
	return t
}()

func aSRGB(c float32) float32 {
	if c <= .0031308 {
		return c * 12.92 * 255
	}
	return float32(1.055*math.Pow(float64(c), 1/2.4)-.055) * 255
}

// insieme divide il lavoro in righe fra i processori.
func insieme(n int, f func(da, a int)) {
	var g sync.WaitGroup
	k := max(min(runtime.NumCPU()-1, 12), 1)
	for i := range k {
		g.Go(func() { f(n*i/k, n*(i+1)/k) })
	}
	g.Wait()
}

// aNRGBA porta un'immagine qualunque a 8 bit con la trasparenza separata.
func aNRGBA(im image.Image) *image.NRGBA {
	if n, ok := im.(*image.NRGBA); ok && n.Rect.Min == (image.Point{}) {
		return n
	}
	b := im.Bounds()
	n := image.NewNRGBA(image.Rect(0, 0, b.Dx(), b.Dy()))
	draw.Draw(n, n.Rect, im, b.Min, draw.Src)
	return n
}

// daImmagine: dove l'immagine e' trasparente si vede quella sotto (la vernice normale), se c'e'.
func daImmagine(n *image.NRGBA, sotto *tavola, colore bool) *tavola {
	w, h := n.Rect.Dx(), n.Rect.Dy()
	t := &tavola{w, h, make([][3]float32, w*h)}
	insieme(h, func(da, a int) {
		for y := da; y < a; y++ {
			for x := range w {
				p := n.Pix[n.PixOffset(x, y):]
				var c [3]float32
				for i := range c {
					if colore {
						c[i] = lineare[p[i]]
					} else {
						c[i] = float32(p[i]) / 255
					}
				}
				if p[3] < 255 && sotto != nil {
					k, s := float32(p[3])/255, sotto.p[y*sotto.h/h*sotto.w+x*sotto.w/w]
					for i := range c {
						c[i] = c[i]*k + s[i]*(1-k)
					}
				}
				t.p[y*w+x] = c
			}
		}
	})
	return t
}

func (t *tavola) meta() *tavola {
	r := &tavola{max(t.w/2, 1), max(t.h/2, 1), nil}
	r.p = make([][3]float32, r.w*r.h)
	insieme(r.h, func(da, a int) {
		for y := da; y < a; y++ {
			for x := range r.w {
				y0, x0 := y*2, x*2
				y1, x1 := min(y0+1, t.h-1), min(x0+1, t.w-1)
				a, b, c, d := &t.p[y0*t.w+x0], &t.p[y0*t.w+x1], &t.p[y1*t.w+x0], &t.p[y1*t.w+x1]
				for i := range 3 {
					r.p[y*r.w+x][i] = (a[i] + b[i] + c[i] + d[i]) / 4
				}
			}
		}
	})
	return r
}

func a565(c [3]float32) uint16 {
	q := func(v float32, n float32) uint16 { return uint16(min(max(v, 0), 255)*n/255 + .5) }
	return q(c[0], 31)<<11 | q(c[1], 63)<<5 | q(c[2], 31)
}

func da565(v uint16) [3]float32 {
	r, g, b := v>>11&31, v>>5&63, v&31
	return [3]float32{float32(r<<3 | r>>2), float32(g<<2 | g>>4), float32(b<<3 | b>>2)}
}

// bloccoBC1 cerca i due colori estremi di 16 punti: asse principale, poi due passate ai minimi quadrati.
func bloccoBC1(p *[16][3]float32, out []byte) {
	var m [3]float32
	for _, c := range p {
		for i := range m {
			m[i] += c[i] / 16
		}
	}
	var v [6]float32
	for _, c := range p {
		r, g, b := c[0]-m[0], c[1]-m[1], c[2]-m[2]
		v[0], v[1], v[2], v[3], v[4], v[5] = v[0]+r*r, v[1]+r*g, v[2]+r*b, v[3]+g*g, v[4]+g*b, v[5]+b*b
	}
	ax := [3]float32{1, 1, 1}
	if v[0] > v[3] && v[0] > v[5] {
		ax = [3]float32{v[0], v[1], v[2]}
	} else if v[3] > v[5] {
		ax = [3]float32{v[1], v[3], v[4]}
	} else if v[5] > 0 {
		ax = [3]float32{v[2], v[4], v[5]}
	}
	for range 6 {
		x, y, z := v[0]*ax[0]+v[1]*ax[1]+v[2]*ax[2], v[1]*ax[0]+v[3]*ax[1]+v[4]*ax[2], v[2]*ax[0]+v[4]*ax[1]+v[5]*ax[2]
		l := float32(math.Sqrt(float64(x*x + y*y + z*z)))
		if l < 1e-9 {
			break
		}
		ax = [3]float32{x / l, y / l, z / l}
	}
	lo, hi := float32(0), float32(0)
	for _, c := range p {
		t := (c[0]-m[0])*ax[0] + (c[1]-m[1])*ax[1] + (c[2]-m[2])*ax[2]
		lo, hi = min(lo, t), max(hi, t)
	}
	c0, c1 := m, m
	if l := ax[0]*ax[0] + ax[1]*ax[1] + ax[2]*ax[2]; l > 1.5 { // tutti uguali: l'asse non e' stato normalizzato
		lo, hi = 0, 0
	}
	for i := range m {
		c0[i], c1[i] = m[i]+ax[i]*hi, m[i]+ax[i]*lo
	}
	meglio := float32(math.Inf(1))
	for range 3 {
		a, b := a565(c0), a565(c1)
		if a < b {
			a, b = b, a
		}
		e0, e1 := da565(a), da565(b)
		var pal [4][3]float32
		for i := range 3 {
			pal[0][i], pal[1][i], pal[2][i], pal[3][i] = e0[i], e1[i], (2*e0[i]+e1[i])/3, (e0[i]+2*e1[i])/3
		}
		var bit uint32
		var tot, aa, bb, ab float32
		var x, y [3]float32
		for j, c := range p {
			k, err := 0, float32(math.Inf(1))
			for q := range pal {
				r, g, b := c[0]-pal[q][0], c[1]-pal[q][1], c[2]-pal[q][2]
				if d := r*r + g*g + b*b; d < err {
					k, err = q, d
				}
			}
			if a == b {
				k = 0
			}
			tot += err
			bit |= uint32(k) << (2 * j)
			w := [4]float32{1, 0, 2. / 3, 1. / 3}[k]
			u := 1 - w
			aa, bb, ab = aa+w*w, bb+u*u, ab+w*u
			for i := range 3 {
				x[i], y[i] = x[i]+w*c[i], y[i]+u*c[i]
			}
		}
		if tot < meglio {
			meglio = tot
			binary.LittleEndian.PutUint16(out, a)
			binary.LittleEndian.PutUint16(out[2:], b)
			binary.LittleEndian.PutUint32(out[4:], bit)
		}
		det := aa*bb - ab*ab
		if det < 1e-4 {
			break
		}
		for i := range 3 {
			c0[i], c1[i] = (x[i]*bb-y[i]*ab)/det, (y[i]*aa-x[i]*ab)/det
		}
	}
}

// bloccoBC4: un canale solo, otto livelli fra il minimo e il massimo.
func bloccoBC4(p *[16]float32, out []byte) {
	lo, hi := p[0], p[0]
	for _, v := range p {
		lo, hi = min(lo, v), max(hi, v)
	}
	a, b := byte(hi+.5), byte(lo+.5)
	out[0], out[1] = a, b
	var bit uint64
	if a > b {
		for j, v := range p {
			k := int((float32(a)-v)*7/(float32(a)-float32(b)) + .5) // 0 il massimo, 7 il minimo
			k = min(max(k, 0), 7)
			switch k {
			case 0:
			case 7:
				k = 1
			default:
				k++
			}
			bit |= uint64(k) << (3 * j)
		}
	}
	for i := range 6 {
		out[2+i] = byte(bit >> (8 * i))
	}
}

func (t *tavola) comprimi(colore, normale bool) []byte {
	bw, bh, passo := (t.w+3)/4, (t.h+3)/4, 8
	if normale {
		passo = 16
	}
	out := make([]byte, bw*bh*passo)
	insieme(bh, func(da, a int) {
		for by := da; by < a; by++ {
			for bx := range bw {
				var q [16][3]float32
				for j := range q {
					c := t.p[min(by*4+j/4, t.h-1)*t.w+min(bx*4+j%4, t.w-1)]
					for i := range c {
						if colore {
							q[j][i] = aSRGB(c[i])
						} else {
							q[j][i] = c[i] * 255
						}
					}
				}
				o := out[(by*bw+bx)*passo:]
				if !normale {
					bloccoBC1(&q, o[:8])
					continue
				}
				for c := range 2 {
					var u [16]float32
					for j := range u {
						u[j] = q[j][c]
					}
					bloccoBC4(&u, o[c*8:c*8+8])
				}
			}
		}
	})
	return out
}

// normalizza dopo una riduzione: una normale media e' piu' corta di uno.
func (t *tavola) normalizza() {
	for i := range t.p {
		v := &t.p[i]
		x, y, z := float64(v[0]*2-1), float64(v[1]*2-1), float64(v[2]*2-1)
		l := math.Max(math.Sqrt(x*x+y*y+z*z), 1e-6)
		v[0], v[1], v[2] = float32(x/l/2+.5), float32(y/l/2+.5), float32(z/l/2+.5)
	}
}

func scriviDDS(p string, t *tavola, colore, normale bool, fatto func() error) error {
	f, err := os.OpenFile(p, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0o666)
	if err != nil {
		return err
	}
	defer f.Close()
	quante, peso, sigla := 1, uint32((t.w+3)/4*((t.h+3)/4)*8), "DXT1"
	for n := max(t.w, t.h); n > 1; n /= 2 {
		quante++
	}
	if normale {
		peso, sigla = peso*2, "BC5U"
	}
	h := make([]uint32, 32)
	h[0], h[1], h[2], h[3], h[4], h[5], h[7] = 0x20534444, 124, 0xA1007, uint32(t.h), uint32(t.w), peso, uint32(quante)
	h[19], h[20], h[21], h[27] = 32, 4, binary.LittleEndian.Uint32([]byte(sigla)), 0x401008
	w := bufio.NewWriterSize(f, 1<<20)
	binary.Write(w, binary.LittleEndian, h)
	for {
		if _, err := w.Write(t.comprimi(colore, normale)); err != nil {
			return err
		}
		if err := fatto(); err != nil {
			return err
		}
		if t.w == 1 && t.h == 1 {
			break
		}
		if t = t.meta(); normale {
			t.normalizza()
		}
	}
	if err := w.Flush(); err != nil {
		return err
	}
	return f.Close()
}

// leggiBC1 rilegge la vernice normale della mod (solo la misura piu' grande), per metterla sotto le parti trasparenti.
func leggiBC1(p string) *tavola {
	b, err := os.ReadFile(p)
	if err != nil || len(b) < 128 || string(b[:4]) != "DDS " || string(b[84:88]) != "DXT1" {
		return nil
	}
	h, w := int(binary.LittleEndian.Uint32(b[12:])), int(binary.LittleEndian.Uint32(b[16:]))
	if w < 4 || h < 4 || w > 16384 || h > 16384 || w%4 != 0 || h%4 != 0 || len(b) < 128+w*h/2 {
		return nil
	}
	b = b[128:]
	t := &tavola{w, h, make([][3]float32, w*h)}
	insieme(h/4, func(da, a int) {
		for by := da; by < a; by++ {
			for bx := range w / 4 {
				o := b[(by*w/4+bx)*8:]
				c0, c1, bit := binary.LittleEndian.Uint16(o), binary.LittleEndian.Uint16(o[2:]), binary.LittleEndian.Uint32(o[4:])
				e0, e1 := da565(c0), da565(c1)
				var pal [4][3]float32
				for i := range 3 {
					q := [4]float32{e0[i], e1[i], (2*e0[i] + e1[i]) / 3, (e0[i] + 2*e1[i]) / 3}
					if c0 <= c1 {
						q[2], q[3] = (e0[i]+e1[i])/2, 0
					}
					for k := range q {
						pal[k][i] = lineare[uint8(q[k]+.5)]
					}
				}
				for j := range 16 {
					t.p[(by*4+j/4)*w+bx*4+j%4] = pal[bit>>(2*j)&3]
				}
			}
		}
	})
	return t
}
