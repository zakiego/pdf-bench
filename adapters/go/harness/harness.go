// Package harness is the shared glue for the Go adapters. See bench/PROTOCOL.md.
package harness

import (
	"encoding/json"
	"fmt"
	"os"
	"strconv"
	"time"
	"unicode/utf8"
)

type Outcome struct {
	Pages int
	Text  *string
}

type Task func(inputs []string, output string) (Outcome, error)

const maxIter = 20

func fail(version string, err any) {
	msg := fmt.Sprint(err)
	fmt.Fprintln(os.Stderr, msg)
	if len(msg) > 500 {
		msg = msg[:500]
	}
	b, _ := json.Marshal(map[string]any{"error": msg, "version": version})
	fmt.Println(string(b))
	os.Exit(1)
}

func Run(tasks map[string]Task, version string) {
	args := os.Args[1:]
	task, output, inputs := args[0], args[2], args[3:]
	budget, _ := strconv.ParseFloat(args[1], 64)
	f, ok := tasks[task]
	if !ok {
		fmt.Printf(`{"error":"unsupported task %s"}`+"\n", task)
		os.Exit(3)
	}
	call := func() (o Outcome) {
		defer func() {
			if r := recover(); r != nil {
				fail(version, fmt.Sprintf("panic: %v", r))
			}
		}()
		o, err := f(inputs, output)
		if err != nil {
			fail(version, err)
		}
		return o
	}
	t0 := time.Now()
	result := call()
	first := float64(time.Since(t0).Microseconds()) / 1000
	minIter := 3
	if first*3 > budget {
		minIter = 1
	}
	times := []float64{}
	sum := 0.0
	for len(times) < maxIter && (len(times) < minIter || sum < budget) {
		t0 := time.Now()
		result = call()
		ms := float64(time.Since(t0).Microseconds()) / 1000
		times = append(times, ms)
		sum += ms
	}
	var chars *int
	if result.Text != nil {
		n := utf8.RuneCountInString(*result.Text)
		chars = &n
		if task == "extract" {
			_ = os.WriteFile(output, []byte(*result.Text), 0o644)
		}
	}
	b, _ := json.Marshal(map[string]any{
		"first_ms": first, "times_ms": times, "pages": result.Pages, "chars": chars, "version": version,
	})
	fmt.Println(string(b))
}
