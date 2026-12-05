package main

import (
	"context"

	"github.com/pdfcpu/pdfcpu/pkg/api"
	"github.com/pdfcpu/pdfcpu/pkg/pdfcpu/model"
	"pdfbench/harness"
)

func conf() *model.Configuration {
	c := model.NewDefaultConfiguration()
	c.ValidationMode = model.ValidationRelaxed
	return c
}

func count(in []string, _ string) (harness.Outcome, error) {
	ctx, err := api.ReadContextFile(context.Background(), in[0])
	if err != nil {
		return harness.Outcome{}, err
	}
	return harness.Outcome{Pages: ctx.PageCount}, nil
}

func merge(in []string, out string) (harness.Outcome, error) {
	if err := api.MergeCreateFile(context.Background(), in, out, false, conf()); err != nil {
		return harness.Outcome{}, err
	}
	n, err := api.PageCountFile(context.Background(), out)
	return harness.Outcome{Pages: n}, err
}

func main() {
	harness.Run(map[string]harness.Task{"count": count, "merge": merge}, "v0.16.4")
}
