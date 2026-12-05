package main

import (
	"strings"

	"github.com/dslipak/pdf"
	"pdfbench/harness"
)

func count(in []string, _ string) (harness.Outcome, error) {
	r, err := pdf.Open(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	return harness.Outcome{Pages: r.NumPage()}, nil
}

func extract(in []string, _ string) (harness.Outcome, error) {
	r, err := pdf.Open(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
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
	harness.Run(map[string]harness.Task{"count": count, "extract": extract}, "v0.0.2")
}
