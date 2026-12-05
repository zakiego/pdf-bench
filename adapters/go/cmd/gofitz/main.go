package main

import (
	"strings"

	"github.com/gen2brain/go-fitz"
	"pdfbench/harness"
)

func count(in []string, _ string) (harness.Outcome, error) {
	d, err := fitz.New(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	defer d.Close()
	return harness.Outcome{Pages: d.NumPage()}, nil
}

func extract(in []string, _ string) (harness.Outcome, error) {
	d, err := fitz.New(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	defer d.Close()
	n := d.NumPage()
	parts := make([]string, 0, n)
	for i := 0; i < n; i++ {
		t, err := d.Text(i)
		if err != nil {
			return harness.Outcome{}, err
		}
		parts = append(parts, t)
	}
	text := strings.Join(parts, "\f")
	return harness.Outcome{Pages: n, Text: &text}, nil
}

func render(in []string, _ string) (harness.Outcome, error) {
	d, err := fitz.New(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	defer d.Close()
	n := min(10, d.NumPage())
	for i := 0; i < n; i++ {
		img, err := d.ImageDPI(i, 150)
		if err != nil {
			return harness.Outcome{}, err
		}
		_ = img.Bounds()
	}
	return harness.Outcome{Pages: n}, nil
}

func main() {
	harness.Run(map[string]harness.Task{"count": count, "extract": extract, "render": render}, "v1.28.3")
}
