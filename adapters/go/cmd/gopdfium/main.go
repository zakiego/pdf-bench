// go-pdfium in WebAssembly mode: PDFium compiled to WASM and run by wazero,
// so this binary is pure Go with no cgo and no shared library.
package main

import (
	"log"
	"strings"
	"time"

	"github.com/klippa-app/go-pdfium"
	"github.com/klippa-app/go-pdfium/requests"
	"github.com/klippa-app/go-pdfium/webassembly"
	"pdfbench/harness"
)

var instance pdfium.Pdfium

func open(path string) (*requests.FPDF_CloseDocument, int, error) {
	p := path
	doc, err := instance.OpenDocument(&requests.OpenDocument{FilePath: &p})
	if err != nil {
		return nil, 0, err
	}
	pc, err := instance.FPDF_GetPageCount(&requests.FPDF_GetPageCount{Document: doc.Document})
	if err != nil {
		return nil, 0, err
	}
	return &requests.FPDF_CloseDocument{Document: doc.Document}, pc.PageCount, nil
}

func count(in []string, _ string) (harness.Outcome, error) {
	c, n, err := open(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	instance.FPDF_CloseDocument(c)
	return harness.Outcome{Pages: n}, nil
}

func extract(in []string, _ string) (harness.Outcome, error) {
	c, n, err := open(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	defer instance.FPDF_CloseDocument(c)
	parts := make([]string, 0, n)
	for i := 0; i < n; i++ {
		t, err := instance.GetPageText(&requests.GetPageText{Page: requests.Page{ByIndex: &requests.PageByIndex{Document: c.Document, Index: i}}})
		if err != nil {
			return harness.Outcome{}, err
		}
		parts = append(parts, t.Text)
	}
	text := strings.Join(parts, "\f")
	return harness.Outcome{Pages: n, Text: &text}, nil
}

func render(in []string, _ string) (harness.Outcome, error) {
	c, n, err := open(in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	defer instance.FPDF_CloseDocument(c)
	n = min(10, n)
	for i := 0; i < n; i++ {
		r, err := instance.RenderPageInDPI(&requests.RenderPageInDPI{DPI: 150, Page: requests.Page{ByIndex: &requests.PageByIndex{Document: c.Document, Index: i}}})
		if err != nil {
			return harness.Outcome{}, err
		}
		r.Cleanup()
	}
	return harness.Outcome{Pages: n}, nil
}

func merge(in []string, out string) (harness.Outcome, error) {
	dst, err := instance.FPDF_CreateNewDocument(&requests.FPDF_CreateNewDocument{})
	if err != nil {
		return harness.Outcome{}, err
	}
	defer instance.FPDF_CloseDocument(&requests.FPDF_CloseDocument{Document: dst.Document})
	total := 0
	for _, path := range in {
		c, n, err := open(path)
		if err != nil {
			return harness.Outcome{}, err
		}
		if _, err := instance.FPDF_ImportPages(&requests.FPDF_ImportPages{Source: c.Document, Destination: dst.Document, Index: total}); err != nil {
			return harness.Outcome{}, err
		}
		total += n
		instance.FPDF_CloseDocument(c)
	}
	o := out
	if _, err := instance.FPDF_SaveAsCopy(&requests.FPDF_SaveAsCopy{Document: dst.Document, FilePath: &o}); err != nil {
		return harness.Outcome{}, err
	}
	return harness.Outcome{Pages: total}, nil
}

func main() {
	pool, err := webassembly.Init(webassembly.Config{MinIdle: 1, MaxIdle: 1, MaxTotal: 1})
	if err != nil {
		log.Fatal(err)
	}
	instance, err = pool.GetInstance(30 * time.Second)
	if err != nil {
		log.Fatal(err)
	}
	harness.Run(map[string]harness.Task{"count": count, "extract": extract, "render": render, "merge": merge}, "v1.21.6")
}
