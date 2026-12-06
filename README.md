# pdf-bench

57 PDF libraries in 11 languages (Python, Rust, Go, JavaScript, Java, C#, C/C++, Ruby, PHP, Perl and Swift), run on the same files: how fast they extract text, render pages and merge documents, how accurate the text is, whether they survive encrypted and broken files, and how they cope with 100 MB and 200 MB documents.

Results: **https://pdf-bench.zakiego.com** · raw data: [`results/results.json`](results/results.json)

## What stood out

Measured on the Apple M4.

- **prasasti reads 100 MB in 1.1 seconds.** That's 60,000 pages, with lopdf next at 1.6 seconds. 15 of 47 extractors didn't finish within 10 minutes or ran out of memory.
- **Most extractors follow file order.** Only 15 of 47 read shuffled lines top to bottom. Only Poppler (`pdftotext`), PyMuPDF4LLM and prasasti got every accuracy test right.
- **Missing spaces trip up 8 libraries.** When words are placed without space characters (how pdfTeX writes text), lopdf, pdf_oxide, pdfplumber, PyPDF2, smalot/pdfparser, @libpdf/core and both Go readers glue the words together.
- **MuPDF and PDFium never broke.** Every library built on either engine opened all three hard files. No pure Python reader recovered the truncated file.
- **Wrappers cost more than engines.** PyMuPDF needs 2.6 seconds for 2,000 pages that MuPDF's own C API reads in 0.4.
- **PHP keeps up with Poppler.** smalot/pdfparser reads 2,000 pages in 0.42 seconds with PHP's JIT, the same as `pdftotext`.
- **PDFium renders scans fastest.** pdfium-render draws the first 10 pages of the 200 MB scan in 0.37 seconds.
- **PDFKit merges slowly.** 60 seconds for 2,157 pages, where pdfium-render takes 0.13.
- **Bun speeds up pdf.js.** The same 2,000-page extraction ran 1.7 times faster than on Node.

## Results

Apple M4, 16 GB, macOS 27.0.1, run on 2026-12-06. Sorted by text extraction speed. Linux results from GitHub Actions are on the site.

- **Pages/s**: all text from 2,000 generated pages, median of the timed runs.
- **100 MB file**: all text from 60,000 pages, capped at 10 minutes.
- **Accuracy**: words in the right order (token edit similarity) against the known text, averaged over 6 generated files.
- **Hard files**: RC4-encrypted spec, AES-256 encrypted file, truncated file. Half a point for a partial result.
- **Memory**: peak resident memory of the whole process during the 2,000-page extraction, runtime included.

| Library | Language | Engine | Pages/s | 100 MB file | Accuracy | Hard files | Memory |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| [prasasti](https://github.com/zakiego/prasasti) 0.1.0 | Rust | pure Rust | 55,537 | 1.1 s | 100% | 3/3 | 33 MB |
| [prasasti (Python)](https://github.com/zakiego/prasasti) 0.1.0 | Python | prasasti (Rust) | 55,261 | 1.1 s | 100% | 3/3 | 58 MB |
| [prasasti (Node.js)](https://github.com/zakiego/prasasti) 0.1.0 | JavaScript | prasasti (Rust, napi) | 55,226 | 1.2 s | 100% | 3/3 | 484 MB |
| [lopdf](https://github.com/J-F-Liu/lopdf) 0.48.0 | Rust | pure Rust | 38,972 | 1.6 s | 69% | 3/3 | 38 MB |
| [oxidize-pdf](https://github.com/bzsanti/oxidizePdf) 5.7.0 | Rust | pure Rust | 14,734 | 24.4 s | 85% | 2/3 | 42 MB |
| [OpenPDF](https://github.com/LibrePDF/OpenPDF) 3.0.7 | Java | pure Java | 7,071 | 7.2 s | 85% | 2/3 | 562 MB |
| [iText Core](https://github.com/itext/itext-java) 9.8.1 | Java | pure Java | 6,790 | 8.2 s | 85% | 2/3 | 556 MB |
| [mupdf-rs](https://github.com/messense/mupdf-rs) 0.8.0 | Rust | MuPDF (C) | 5,494 | 14.6 s | 85% | 3/3 | 39 MB |
| [MuPDF (C API)](https://mupdf.com/docs/) 1.28.7 | C/C++ | MuPDF (C) | 5,062 | 11.9 s | 85% | 3/3 | 24 MB |
| [smalot/pdfparser](https://github.com/smalot/pdfparser) v2.14.0 | PHP | pure PHP | 4,792 | 13.2 s | 69% | 0.5/3 | 72 MB |
| [Poppler (pdftotext)](https://poppler.freedesktop.org) 26.12.0 | C/C++ | Poppler (C++) | 4,687 | 11.6 s | 100% | 3/3 | 18 MB |
| [iText Core for .NET](https://github.com/itext/itext-dotnet) 9.8.1.1 | C# | pure C# | 4,589 | 13.0 s | 85% | 2/3 | 135 MB |
| [Poppler (C++ API)](https://poppler.freedesktop.org/api/cpp/) 26.12.0 | C/C++ | Poppler (C++) | 4,246 | 13.6 s | 85% | 3/3 | 30 MB |
| [go-fitz](https://github.com/gen2brain/go-fitz) v1.28.3 | Go | MuPDF (C, cgo) | 4,237 | 42.7 s | 85% | 3/3 | 34 MB |
| [mutool](https://mupdf.com) 1.28.7 | C/C++ | MuPDF (C) | 3,921 | 14.5 s | 85% | 3/3 | 15 MB |
| [PdfPig](https://github.com/UglyToad/PdfPig) 0.1.16 | C# | pure C# | 3,441 | 17.7 s | 85% | 2.5/3 | 132 MB |
| [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) 5.10.1 | Python | PDFium (C++) | 3,395 | 24.1 s | 85% | 3/3 | 66 MB |
| [pdf_oxide](https://github.com/yfedoseev/pdf_oxide) 0.3.78 | Rust | pure Rust | 3,139 | 28.7 s | 83% | 3/3 | 56 MB |
| [Docnet.Core](https://github.com/GowenGit/docnet) 2.6.0 | C# | PDFium (C++) | 2,440 | 23.6 s | 85% | 3/3 | 122 MB |
| [@hyzyla/pdfium](https://github.com/hyzyla/pdfium) 3.0.1 | JavaScript | PDFium (WASM) | 2,228 | 25.4 s | 85% | 3/3 | 187 MB |
| [mupdf.js](https://github.com/ArtifexSoftware/mupdf.js) 1.28.6 | JavaScript | MuPDF (WASM) | 1,929 | 28.4 s | 85% | 3/3 | 179 MB |
| [Apache PDFBox](https://pdfbox.apache.org) 3.0.8 | Java | pure Java | 1,922 | 27.7 s | 85% | 3/3 | 484 MB |
| [pdf-extract](https://github.com/jrmuizel/pdf-extract) 0.12.1 | Rust | lopdf | 1,919 | over 10 min | 85% | 2/3 | 34 MB |
| [pdfium-render](https://github.com/ajrcarey/pdfium-render) 0.9.6 | Rust | PDFium (C++) | 1,803 | 24.4 s | 85% | 3/3 | 36 MB |
| [go-pdfium (WASM)](https://github.com/klippa-app/go-pdfium) v1.21.6 | Go | PDFium (WASM on wazero) | 1,489 | 53.1 s | 85% | 3/3 | 399 MB |
| [unpdf](https://github.com/unjs/unpdf) 2.2.3 | JavaScript | pdf.js | 1,335 | over 10 min | 85% | 3/3 | 425 MB |
| [pdf.js (pdfjs-dist)](https://github.com/mozilla/pdf.js) 6.5.438 | JavaScript | pure JS | 1,294 | over 10 min | 85% | 3/3 | 480 MB |
| [pdf-parse](https://gitlab.com/autokent/pdf-parse) 2.4.5 | JavaScript | pdf.js | 1,276 | over 10 min | 85% | 2/3 | 563 MB |
| [@libpdf/core](https://www.npmjs.com/package/@libpdf/core) 0.5.3 | JavaScript | pure TS | 1,253 | 42.1 s | 69% | 3/3 | 299 MB |
| [Kreuzberg](https://github.com/kreuzberg-dev/kreuzberg) 4.10.4 | Python | Rust core (pdfium) | 1,173 | 54.2 s | 77% | 3/3 | 107 MB |
| [pypdf](https://github.com/py-pdf/pypdf) 7.2.0 | Python | pure Python | 1,012 | 69.9 s | 85% | 2/3 | 101 MB |
| [PDFKit](https://developer.apple.com/documentation/pdfkit) macOS 27.0.1 | Swift | Apple PDFKit | 970 | over 10 min | 84% | 2/3 | 634 MB |
| [PyPDF2](https://pypi.org/project/PyPDF2/) 3.0.1 | Python | pure Python | 896 | 71.9 s | 69% | 2/3 | 93 MB |
| [Extractous](https://github.com/yobix-ai/extractous) 0.3.0 | Python | Apache Tika (GraalVM native) | 892 | 76.8 s | 85% | 3/3 | 297 MB |
| [PyMuPDF](https://github.com/pymupdf/PyMuPDF) 2.2 | Python | MuPDF (C) | 767 | 80.1 s | 85% | 3/3 | 72 MB |
| [pdfreader](https://github.com/adrienjoly/npm-pdfreader) 3.0.8 | JavaScript | pdf2json | 556 | out of memory | 85% | 1/3 | 1,085 MB |
| [pdf2json](https://github.com/modesty/pdf2json) 4.1.1 | JavaScript | pure JS (old pdf.js fork) | 537 | out of memory | 8% | 1/3 | 1,206 MB |
| [PLAYA-PDF](https://github.com/dhdaines/playa) 1.1.0 | Python | pure Python | 514 | 117.9 s | 85% | 2/3 | 66 MB |
| [ledongthuc/pdf](https://github.com/ledongthuc/pdf) v0.0.0-20261125152515 | Go | pure Go | 355 | over 10 min | 67% | 1/3 | 85 MB |
| [Ghostscript](https://ghostscript.com) 10.08.0 | C/C++ | Ghostscript (C) | 208 | over 10 min | 85% | 2.5/3 | 64 MB |
| [pdfminer.six](https://github.com/pdfminer/pdfminer.six) 20260107 | Python | pure Python | 178 | 386.7 s | 98% | 2/3 | 62 MB |
| [pdftext](https://github.com/datalab-to/pdftext) 0.7.1 | Python | PDFium (C++) | 158 | over 10 min | 85% | 3/3 | 184 MB |
| [pdf-reader](https://github.com/yob/pdf-reader) 2.16.0 | Ruby | pure Ruby | 91 | over 10 min | 85% | 2/3 | 84 MB |
| [pdfplumber](https://github.com/jsvine/pdfplumber) 0.11.10 | Python | pdfminer.six | 64 | over 10 min | 69% | 2/3 | 68 MB |
| [PyMuPDF4LLM](https://github.com/pymupdf/pymupdf4llm) 2.2 | Python | MuPDF (C) + layout model | 19 | over 10 min | 100% | 3/3 | 504 MB |
| [CAM::PDF](https://metacpan.org/dist/CAM-PDF) 1.60 | Perl | pure Perl | - | fails | 0% | 0/3 | - |
| [FPDI](https://github.com/Setasign/FPDI) v2.6.10 | PHP | pure PHP | - | - | - | 0/3 | - |
| [HexaPDF](https://github.com/gettalong/hexapdf) 1.11.2 | Ruby | pure Ruby | - | - | - | 2/3 | - |
| [PDF::API2](https://metacpan.org/dist/PDF-API2) 2.049 | Perl | pure Perl | - | - | - | 1/3 | - |
| [PDFsharp](https://github.com/empira/PDFsharp) 6.2.4 | C# | pure C# | - | - | - | 2/3 | - |
| [dslipak/pdf](https://github.com/dslipak/pdf) v0.0.2 | Go | pure Go | - | over 10 min | 67% | 0.5/3 | - |
| [hayro](https://github.com/LaurenzV/hayro) 0.9.0 | Rust | pure Rust | - | - | - | 3/3 | - |
| [pdf (pdf-rs)](https://github.com/pdf-rs/pdf) 0.10.0 | Rust | pure Rust | - | - | - | 1/3 | - |
| [pdf-lib](https://github.com/Hopding/pdf-lib) 1.17.1 | JavaScript | pure JS | - | - | - | 1/3 | - |
| [pdfcpu](https://github.com/pdfcpu/pdfcpu) v0.16.4 | Go | pure Go | - | - | - | 2/3 | - |
| [pikepdf](https://github.com/pikepdf/pikepdf) 10.18.4 | Python | qpdf (C++) | - | - | - | 3/3 | - |
| [qpdf](https://github.com/qpdf/qpdf) 12.4.3 | C/C++ | qpdf (C++) | - | - | - | 3/3 | - |

Libraries with a `-` don't extract text (pikepdf, pdf-lib, pdfcpu, qpdf, HexaPDF, pdf-rs, hayro, PDFsharp, FPDI, PDF::API2), timed out (dslipak/pdf) or couldn't parse the file (CAM::PDF). Rendering, merging, page counts and the Node, Bun and Deno comparison are on the site.

## Tasks and files

| Task | What's timed |
| --- | --- |
| Extract | Open the file, get the text of every page |
| Render | Open the file, rasterize pages 1 to 10 at 150 DPI into memory |
| Merge | Open 3 files, append all 2,157 pages to a new document, save it |
| Count | Open the file, read the page count |

| File | Pages | Why it's here |
| --- | ---: | --- |
| Prose | 30 | Baseline, standard 14 font |
| 11 scripts | 5 | Indonesian, German, French, Polish, Vietnamese, Greek, Russian, Chinese, Japanese, Korean, symbols in an embedded TrueType font |
| Two columns | 8 | Reading order across columns |
| Tables | 6 | Ruled tables, read row by row |
| No spaces | 10 | Each word placed on its own with no space characters, like pdfTeX output |
| Shuffled lines | 10 | One column, but the lines sit in the content stream in random order |
| arXiv paper | 15 | Real pdfTeX output with math ([1706.03762v7](https://arxiv.org/abs/1706.03762)) |
| IRS Publication 17 | 142 | Real tagged government PDF with tables |
| ISO 32000-1 | 756 | Adobe's free copy of the PDF spec, RC4 encrypted with an empty user password |
| 2,000 pages | 2,000 | Stress test for throughput |
| 100 MB text | 60,000 | Big file: every page unique generated prose |
| 200 MB scan | 72 | Big file: one 300 DPI JPEG per page plus an invisible OCR text layer |
| Truncated | 15 | The arXiv paper cut at 90%, no xref table or trailer |
| AES-256 | 142 | IRS Pub 17 re-encrypted with AES-256 (R6) |

The generated files come from `corpus/generate.py` with fixed seeds, and each has a ground-truth `.txt`. The real ones are downloaded by `corpus/fetch.py` and checked against pinned SHA-256 hashes.

## How it's measured

Every library gets a small adapter in its own language that follows [`bench/PROTOCOL.md`](bench/PROTOCOL.md). The harness runs one adapter process per job, one job at a time:

1. Run the task once to warm up (JIT, caches, lazy init).
2. Repeat it for 2 seconds, between 3 and 20 runs.
3. Report the median. Peak memory comes from `/usr/bin/time -l`.
4. Time a fixed control job once a minute between jobs (`bench/control.py`). A job that ran while the machine was over 15% slower than its best is rerun, up to two times. The site marks anything still slow after that with `~`.

Things to know before comparing numbers:

- Command-line tools (Poppler, mutool, qpdf, Ghostscript) start a new process every run, so they pay a few milliseconds of startup each time.
- Timing starts after the runtime is up, so JVM, WASM and interpreter startup aren't counted.
- Memory includes the runtime. A JVM or Node process starts around 40 to 60 MB before any PDF work.
- Everything is single-threaded. The JVM's JIT and GC threads still run in the background.
- On GitHub Actions each shard runs on its own runner, and the runners differ in CPU. The site lists the CPU of every runner, so compare across languages there with care. The M4 numbers all come from one machine.
- Each library uses its default text mode. A tuned setup (pdfplumber's `x_tolerance`, PDFium's position sorting) can score higher.
- iText opens the owner-locked ISO spec only with `unethicalReading`. The adapter sets it, since every other library ignores owner restrictions.

## On GitHub Actions

The [Benchmark workflow](.github/workflows/bench.yml) runs on Linux runners. Every push that touches an adapter runs a smoke test: every adapter on one small file. "Run workflow" with `scope=full` runs everything, split into 7 language shards, then merges (`bench/merge.py`) and scores them into a `results-gha-linux` artifact. PDFKit is skipped there, since it only exists on macOS.

## Run it

macOS on Apple silicon (the workflow file shows the Linux setup). You need Homebrew, uv, Go, Node with pnpm, Bun, Deno, a JDK (21+), the Xcode command line tools and about 6 GB of free disk. The setup script installs .NET into `vendor/`, so it needs no sudo.

```bash
./scripts/setup.sh                # installs every library and builds the adapters
uv run bench/run.py               # several hours; reruns skip finished jobs
uv run bench/score.py             # writes results/m4/results.json and site/data/m4.json
```

Run part of it with `--libs`, `--tasks` and `--docs`, for example `uv run bench/run.py --libs pypdf lopdf --tasks extract`. Open `site/index.html` through any static server to see the page.

To add a library, write an adapter that follows the protocol and add one entry to `bench/libraries.py`.

## Layout

```
corpus/      fetch.py, generate.py
adapters/    one folder per language, one adapter per library
bench/       libraries.py (registry), run.py (harness), control.py (control job), merge.py (CI shards), score.py, PROTOCOL.md
results/     one folder per machine: raw.jsonl (every job), control.jsonl (control job readings), results.json (scored)
site/        the static results page, no build step
```

## License

MIT for the code in this repo. Each library keeps its own license, listed on the site. The downloaded PDFs aren't stored here.
