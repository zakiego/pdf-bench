"""Every library in the benchmark: how to run its adapter and what it is.

`engine` names the code that actually parses the PDF. `native` is True when the
library is written in the language it's listed under (no C/C++/WASM engine).
"""

from __future__ import annotations

import os
import shutil
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLATFORM = "darwin" if sys.platform == "darwin" else "linux"
PY = str(ROOT / ".venv/bin/python")
# Homebrew's Ruby on macOS (the system one is 2.6); whatever is on PATH elsewhere.
RUBY = "/opt/homebrew/opt/ruby/bin/ruby" if Path("/opt/homebrew/opt/ruby/bin/ruby").exists() else "ruby"
# The SDK installed into vendor/ by scripts/setup.sh, or a system one.
DOTNET = str(ROOT / "vendor/dotnet/dotnet") if (ROOT / "vendor/dotnet/dotnet").exists() else (shutil.which("dotnet") or "dotnet")
PHP = ["php", "-d", "memory_limit=-1", "-d", "display_errors=stderr", "-d", "error_reporting=24575",
       "-d", "opcache.enable_cli=1", "-d", "opcache.jit=tracing", "-d", "opcache.jit_buffer_size=128M"]
JAVA_CP = f"{ROOT}/adapters/java/classes:{ROOT}/adapters/java/lib/*"
RUBY_ENV = {"BUNDLE_GEMFILE": str(ROOT / "adapters/ruby/Gemfile")}
# Lets go-fitz/pdfium-render find nothing surprising; keeps runs reproducible.
BASE_ENV = {"PYTHONHASHSEED": "0"}

ALL = ("count", "extract", "render", "merge")


@dataclass
class Lib:
    id: str
    name: str
    lang: str
    engine: str
    native: bool
    license: str
    url: str
    cmd: list[str]
    tasks: tuple[str, ...]
    env: dict[str, str] = field(default_factory=dict)
    runtime: str = ""
    note: str = ""
    variant_of: str | None = None  # same library on another JS runtime
    platforms: tuple[str, ...] = ("darwin", "linux")

    def full_env(self) -> dict[str, str]:
        return {**os.environ, **BASE_ENV, **self.env}


def py(script: str) -> list[str]:
    return [PY, str(ROOT / "adapters/python" / script)]


def rs(binary: str) -> list[str]:
    return [str(ROOT / "adapters/rust/bin" / binary)]


def go(binary: str) -> list[str]:
    return [str(ROOT / "adapters/go/bin" / binary)]


def js(script: str, runtime: str = "node") -> list[str]:
    path = str(ROOT / "adapters/js" / script)
    return {"node": ["node", path], "bun": ["bun", path], "deno": ["deno", "run", "-A", path]}[runtime]


def java(cls: str) -> list[str]:
    return ["java", "-cp", JAVA_CP, cls]


def rb(script: str) -> list[str]:
    return [RUBY, "--yjit", "-rbundler/setup", str(ROOT / "adapters/ruby" / script)]


def cli(tool: str) -> list[str]:
    return [PY, str(ROOT / "adapters/cli/cli.py"), tool]


def dotnet(lib: str) -> list[str]:
    return [DOTNET, str(ROOT / "adapters/dotnet/out/PdfBench.dll"), lib]


def php(lib: str) -> list[str]:
    return [*PHP, str(ROOT / "adapters/php/adapter.php"), lib]


def perl(lib: str) -> list[str]:
    return ["perl", str(ROOT / "adapters/perl/adapter.pl"), lib]


def c(binary: str) -> list[str]:
    return [str(ROOT / "adapters/c/bin" / binary)]


LIBS: list[Lib] = [
    # Python
    Lib("pypdf", "pypdf", "Python", "pure Python", True, "BSD-3-Clause", "https://github.com/py-pdf/pypdf",
        py("pypdf_adapter.py"), ("count", "extract", "merge")),
    Lib("pdfminer", "pdfminer.six", "Python", "pure Python", True, "MIT", "https://github.com/pdfminer/pdfminer.six",
        py("pdfminer_adapter.py"), ("count", "extract")),
    Lib("pdfplumber", "pdfplumber", "Python", "pdfminer.six", True, "MIT", "https://github.com/jsvine/pdfplumber",
        py("pdfplumber_adapter.py"), ("count", "extract")),
    Lib("playa", "PLAYA-PDF", "Python", "pure Python", True, "MIT", "https://github.com/dhdaines/playa",
        py("playa_adapter.py"), ("count", "extract")),
    Lib("pymupdf", "PyMuPDF", "Python", "MuPDF (C)", False, "AGPL-3.0 or commercial", "https://github.com/pymupdf/PyMuPDF",
        py("pymupdf_adapter.py"), ALL),
    Lib("pymupdf4llm", "PyMuPDF4LLM", "Python", "MuPDF (C) + layout model", False, "AGPL-3.0 or commercial",
        "https://github.com/pymupdf/pymupdf4llm", py("pymupdf4llm_adapter.py"), ("extract",),
        note="Outputs Markdown with layout analysis, OCR off"),
    Lib("pypdfium2", "pypdfium2", "Python", "PDFium (C++)", False, "Apache-2.0 / BSD-3-Clause",
        "https://github.com/pypdfium2-team/pypdfium2", py("pypdfium2_adapter.py"), ALL),
    Lib("pdftext", "pdftext", "Python", "PDFium (C++)", False, "Apache-2.0", "https://github.com/datalab-to/pdftext",
        py("pdftext_adapter.py"), ("extract",)),
    Lib("pikepdf", "pikepdf", "Python", "qpdf (C++)", False, "MPL-2.0", "https://github.com/pikepdf/pikepdf",
        py("pikepdf_adapter.py"), ("count", "merge"), note="No text extraction or rendering"),
    Lib("pypdf2", "PyPDF2", "Python", "pure Python", True, "BSD-3-Clause", "https://pypi.org/project/PyPDF2/",
        py("pypdf2_adapter.py"), ("count", "extract", "merge"), note="Deprecated name of pypdf, frozen at 3.0.1 (2022)"),
    Lib("kreuzberg", "Kreuzberg", "Python", "Rust core (pdfium)", False, "MIT", "https://github.com/kreuzberg-dev/kreuzberg",
        py("kreuzberg_adapter.py"), ("extract",), note="Document extraction for RAG; OCR and cache off"),
    Lib("extractous", "Extractous", "Python", "Apache Tika (GraalVM native)", False, "Apache-2.0",
        "https://github.com/yobix-ai/extractous", py("extractous_adapter.py"), ("extract",), note="OCR off"),
    Lib("prasasti-py", "prasasti (Python)", "Python", "prasasti (Rust)", False, "MIT / Apache-2.0",
        "https://github.com/zakiego/prasasti", py("prasasti_adapter.py"), ("count", "extract")),
    # Rust
    Lib("lopdf", "lopdf", "Rust", "pure Rust", True, "MIT", "https://github.com/J-F-Liu/lopdf",
        rs("lopdf"), ("count", "extract", "merge")),
    Lib("pdf-extract", "pdf-extract", "Rust", "lopdf", True, "MIT", "https://github.com/jrmuizel/pdf-extract",
        rs("pdf_extract"), ("extract",)),
    Lib("pdf-rs", "pdf (pdf-rs)", "Rust", "pure Rust", True, "MIT", "https://github.com/pdf-rs/pdf",
        rs("pdf_rs"), ("count",), note="Low-level object access, no built-in text extraction"),
    Lib("pdf_oxide", "pdf_oxide", "Rust", "pure Rust", True, "MIT / Apache-2.0", "https://github.com/yfedoseev/pdf_oxide",
        rs("pdf_oxide"), ("count", "extract")),
    Lib("oxidize-pdf", "oxidize-pdf", "Rust", "pure Rust", True, "MIT", "https://github.com/bzsanti/oxidizePdf",
        rs("oxidize_pdf"), ("count", "extract", "merge")),
    Lib("hayro", "hayro", "Rust", "pure Rust", True, "MIT / Apache-2.0", "https://github.com/LaurenzV/hayro",
        rs("hayro"), ("count", "render"), note="Renderer only"),
    Lib("pdfium-render", "pdfium-render", "Rust", "PDFium (C++)", False, "MIT / Apache-2.0",
        "https://github.com/ajrcarey/pdfium-render", rs("pdfium_render"), ALL),
    Lib("mupdf-rs", "mupdf-rs", "Rust", "MuPDF (C)", False, "AGPL-3.0", "https://github.com/messense/mupdf-rs",
        rs("mupdf_rs"), ALL),
    Lib("prasasti", "prasasti", "Rust", "pure Rust", True, "MIT / Apache-2.0", "https://github.com/zakiego/prasasti",
        rs("prasasti"), ("count", "extract")),
    # Go
    Lib("ledongthuc-pdf", "ledongthuc/pdf", "Go", "pure Go", True, "BSD-3-Clause", "https://github.com/ledongthuc/pdf",
        go("ledongthuc"), ("count", "extract")),
    Lib("dslipak-pdf", "dslipak/pdf", "Go", "pure Go", True, "BSD-3-Clause", "https://github.com/dslipak/pdf",
        go("dslipak"), ("count", "extract")),
    Lib("pdfcpu", "pdfcpu", "Go", "pure Go", True, "Apache-2.0", "https://github.com/pdfcpu/pdfcpu",
        go("pdfcpu"), ("count", "merge"), note="Validates the whole file on read; no text extraction"),
    Lib("go-fitz", "go-fitz", "Go", "MuPDF (C, cgo)", False, "AGPL-3.0", "https://github.com/gen2brain/go-fitz",
        go("gofitz"), ("count", "extract", "render")),
    Lib("go-pdfium", "go-pdfium (WASM)", "Go", "PDFium (WASM on wazero)", False, "MIT",
        "https://github.com/klippa-app/go-pdfium", go("gopdfium"), ALL, note="Pure Go binary, no cgo"),
    # JavaScript (Node)
    Lib("pdfjs", "pdf.js (pdfjs-dist)", "JavaScript", "pure JS", True, "Apache-2.0", "https://github.com/mozilla/pdf.js",
        js("pdfjs.mjs"), ("count", "extract", "render"), runtime="node", note="Render uses @napi-rs/canvas"),
    Lib("unpdf", "unpdf", "JavaScript", "pdf.js", True, "MIT", "https://github.com/unjs/unpdf",
        js("unpdf.mjs"), ("count", "extract"), runtime="node"),
    Lib("pdf-parse", "pdf-parse", "JavaScript", "pdf.js", True, "Apache-2.0", "https://gitlab.com/autokent/pdf-parse",
        js("pdf-parse.mjs"), ("count", "extract"), runtime="node"),
    Lib("pdf2json", "pdf2json", "JavaScript", "pure JS (old pdf.js fork)", True, "Apache-2.0",
        "https://github.com/modesty/pdf2json", js("pdf2json.mjs"), ("count", "extract"), runtime="node"),
    Lib("pdfreader", "pdfreader", "JavaScript", "pdf2json", True, "MIT", "https://github.com/adrienjoly/npm-pdfreader",
        js("pdfreader.mjs"), ("extract",), runtime="node"),
    Lib("pdf-lib", "pdf-lib", "JavaScript", "pure JS", True, "MIT", "https://github.com/Hopding/pdf-lib",
        js("pdf-lib.mjs"), ("count", "merge"), runtime="node", note="No text extraction or rendering"),
    Lib("libpdf", "@libpdf/core", "JavaScript", "pure TS", True, "MIT", "https://www.npmjs.com/package/@libpdf/core",
        js("libpdf.mjs"), ("count", "extract", "merge"), runtime="node"),
    Lib("mupdf-js", "mupdf.js", "JavaScript", "MuPDF (WASM)", False, "AGPL-3.0", "https://github.com/ArtifexSoftware/mupdf.js",
        js("mupdf.mjs"), ALL, runtime="node"),
    Lib("pdfium-js", "@hyzyla/pdfium", "JavaScript", "PDFium (WASM)", False, "MIT", "https://github.com/hyzyla/pdfium",
        js("pdfium.mjs"), ("count", "extract", "render"), runtime="node"),
    Lib("prasasti-js", "prasasti (Node.js)", "JavaScript", "prasasti (Rust, napi)", False, "MIT / Apache-2.0",
        "https://github.com/zakiego/prasasti", js("prasasti.mjs"), ("count", "extract"), runtime="node"),
    # Java
    Lib("pdfbox", "Apache PDFBox", "Java", "pure Java", True, "Apache-2.0", "https://pdfbox.apache.org",
        java("PdfBoxAdapter"), ALL, runtime="OpenJDK 21"),
    Lib("itext", "iText Core", "Java", "pure Java", True, "AGPL-3.0 or commercial", "https://github.com/itext/itext-java",
        java("ITextAdapter"), ("count", "extract", "merge"), runtime="OpenJDK 21",
        note="Rendering is a paid add-on; opened with unethicalReading for owner-locked files"),
    Lib("openpdf", "OpenPDF", "Java", "pure Java", True, "LGPL-2.1 / MPL-2.0", "https://github.com/LibrePDF/OpenPDF",
        java("OpenPdfAdapter"), ("count", "extract", "merge"), runtime="OpenJDK 21",
        note="3.0.7; 4.x needs Java 25"),
    # Swift
    Lib("pdfkit", "PDFKit", "Swift", "Apple PDFKit", False, "Apple system framework",
        "https://developer.apple.com/documentation/pdfkit", [str(ROOT / "adapters/swift/bin/pdfkit")], ALL,
        note="macOS only; version is the OS build", platforms=("darwin",)),
    # Ruby
    Lib("pdf-reader", "pdf-reader", "Ruby", "pure Ruby", True, "MIT", "https://github.com/yob/pdf-reader",
        rb("pdf_reader.rb"), ("count", "extract"), env=RUBY_ENV, runtime="Ruby 4.0 + YJIT"),
    Lib("hexapdf", "HexaPDF", "Ruby", "pure Ruby", True, "AGPL-3.0 or commercial", "https://github.com/gettalong/hexapdf",
        rb("hexapdf.rb"), ("count", "merge"), env=RUBY_ENV, runtime="Ruby 4.0 + YJIT",
        note="No plain-text extraction API"),
    # .NET
    Lib("pdfpig", "PdfPig", "C#", "pure C#", True, "Apache-2.0", "https://github.com/UglyToad/PdfPig",
        dotnet("pdfpig"), ("count", "extract", "merge"), runtime=".NET 11", note="Text via ContentOrderTextExtractor"),
    Lib("pdfsharp", "PDFsharp", "C#", "pure C#", True, "MIT", "https://github.com/empira/PDFsharp",
        dotnet("pdfsharp"), ("count", "merge"), runtime=".NET 11", note="6.2.4, the last MIT release; no text extraction"),
    Lib("docnet", "Docnet.Core", "C#", "PDFium (C++)", False, "MIT", "https://github.com/GowenGit/docnet",
        dotnet("docnet"), ("count", "extract", "render"), runtime=".NET 11"),
    Lib("itext-dotnet", "iText Core for .NET", "C#", "pure C#", True, "AGPL-3.0 or commercial",
        "https://github.com/itext/itext-dotnet", dotnet("itext"), ("count", "extract", "merge"), runtime=".NET 11",
        note="Same library as the Java iText, ported"),
    # PHP
    Lib("smalot", "smalot/pdfparser", "PHP", "pure PHP", True, "LGPL-3.0", "https://github.com/smalot/pdfparser",
        php("smalot"), ("count", "extract"), runtime="PHP 8.6 + JIT"),
    Lib("fpdi", "FPDI", "PHP", "pure PHP", True, "MIT", "https://github.com/Setasign/FPDI",
        php("fpdi"), ("count", "merge"), runtime="PHP 8.6 + JIT", note="The free parser can't read compressed xref streams"),
    # Perl
    Lib("cam-pdf", "CAM::PDF", "Perl", "pure Perl", True, "Artistic / GPL", "https://metacpan.org/dist/CAM-PDF",
        perl("cam-pdf"), ("count", "extract"), runtime="Perl 5", note="Last released 2014"),
    Lib("pdf-api2", "PDF::API2", "Perl", "pure Perl", True, "LGPL-2.1", "https://metacpan.org/dist/PDF-API2",
        perl("pdf-api2"), ("count", "merge"), runtime="Perl 5", note="No text extraction"),
    # C and C++ libraries called in-process
    Lib("mupdf-c", "MuPDF (C API)", "C/C++", "MuPDF (C)", True, "AGPL-3.0 or commercial", "https://mupdf.com/docs/",
        c("mupdf-c"), ALL, note="The engine with no wrapper, for comparing binding overhead"),
    Lib("poppler-cpp", "Poppler (C++ API)", "C/C++", "Poppler (C++)", True, "GPL-2.0 / GPL-3.0",
        "https://poppler.freedesktop.org/api/cpp/", c("poppler-cpp"), ("count", "extract", "render")),
    # Command-line tools (C / C++)
    Lib("poppler", "Poppler (pdftotext)", "C/C++", "Poppler (C++)", True, "GPL-2.0 / GPL-3.0",
        "https://poppler.freedesktop.org", cli("poppler"), ALL,
        note="pdfinfo, pdftotext, pdftoppm, pdfunite; a new process per run"),
    Lib("mutool", "mutool", "C/C++", "MuPDF (C)", True, "AGPL-3.0 or commercial", "https://mupdf.com",
        cli("mutool"), ALL, note="A new process per run"),
    Lib("qpdf", "qpdf", "C/C++", "qpdf (C++)", True, "Apache-2.0", "https://github.com/qpdf/qpdf",
        cli("qpdf"), ("count", "merge"), note="A new process per run"),
    Lib("ghostscript", "Ghostscript", "C/C++", "Ghostscript (C)", True, "AGPL-3.0 or commercial",
        "https://ghostscript.com", cli("ghostscript"), ALL,
        note="txtwrite, ppmraw, pdfwrite; merge rewrites every page; a new process per run"),
]

# Same JS code on other runtimes, for the runtime comparison.
for base_id in ("pdfjs", "mupdf-js", "pdf-lib", "libpdf", "unpdf"):
    base = next(l for l in LIBS if l.id == base_id)
    script = Path(base.cmd[-1]).name
    for rt in ("bun", "deno"):
        LIBS.append(Lib(f"{base_id}@{rt}", f"{base.name} on {rt.capitalize()}", "JavaScript", base.engine, base.native,
                        base.license, base.url, js(script, rt), base.tasks, runtime=rt, variant_of=base_id))

BY_ID = {l.id: l for l in LIBS}
