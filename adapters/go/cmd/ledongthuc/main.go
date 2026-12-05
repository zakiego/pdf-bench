package main

import (
	"strings"

	"github.com/ledongthuc/pdf"
	"pdfbench/harness"
)

func count(in []string, _ string) (harness.Outcome, error) {
	f, r, err := pdf.Open(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	defer f.Close()
	return harness.Outcome{Pages: r.NumPage()}, nil
}

func extract(in []string, _ string) (harness.Outcome, error) {
	f, r, err := pdf.Open(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	defer f.Close()
	n := r.NumPage()
	parts := make([]string, 0, n)
	for i := 1; i <= n; i++ {
		p := r.Page(i)
		if p.V.IsNull() {
			parts = append(parts, "")
			continue
		}
		t, err := p.GetPlainText(nil)
		if err != nil {
			return harness.Outcome{}, err
		}
		parts = append(parts, t)
	}
	text := strings.Join(parts, "\f")
	return harness.Outcome{Pages: n, Text: &text}, nil
}

func main() {
	harness.Run(map[string]harness.Task{"count": count, "extract": extract}, "v0.0.0-20261125152515")
}
