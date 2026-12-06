#!/usr/bin/env bash
# Install every library and build every adapter. macOS on Apple silicon.
# Needs: Homebrew, uv, Go, Node + pnpm, Bun, Deno, a JDK (21+), Xcode command line tools.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== CLI tools and toolchains (Homebrew)"
brew install poppler mupdf qpdf ghostscript ruby rustup php composer cpanminus
export PATH="/opt/homebrew/opt/rustup/bin:$PATH"
rustup default stable

echo "== Corpus"
uv sync --all-packages
uv run corpus/fetch.py
uv run corpus/generate.py

echo "== PDFium binary (for pdfium-render)"
if [ ! -f vendor/pdfium/lib/libpdfium.dylib ]; then
  mkdir -p vendor/pdfium
  gh release download --repo bblanchon/pdfium-binaries -p 'pdfium-mac-arm64.tgz' -O /tmp/pdfium.tgz --clobber
  tar xzf /tmp/pdfium.tgz -C vendor/pdfium
fi

echo "== Rust"
(cd adapters/rust && cargo build --release && mkdir -p bin &&
  for b in lopdf pdf_extract pdf_rs pdf_oxide oxidize_pdf hayro pdfium_render mupdf_rs prasasti; do cp "target/release/$b" bin/; done)

echo "== Go"
(cd adapters/go && mkdir -p bin && for c in ledongthuc dslipak pdfcpu gofitz gopdfium; do go build -o "bin/$c" "./cmd/$c"; done)

echo "== JavaScript"
(cd adapters/js && pnpm install --frozen-lockfile)

echo "== Java"
(cd adapters/java && ./fetch-jars.sh && rm -rf classes && javac -nowarn -d classes -cp "lib/*" src/*.java)

echo "== Swift"
(cd adapters/swift && mkdir -p bin && swiftc -O -o bin/pdfkit pdfkit.swift)

echo "== Ruby"
(cd adapters/ruby && /opt/homebrew/opt/ruby/bin/bundle config set --local path vendor/bundle &&
  /opt/homebrew/opt/ruby/bin/bundle install)

echo "== .NET (SDK installed into vendor/, no sudo)"
if [ ! -x vendor/dotnet/dotnet ]; then
  curl -sSL https://dot.net/v1/dotnet-install.sh -o /tmp/dotnet-install.sh
  bash /tmp/dotnet-install.sh --channel 11.0 --install-dir vendor/dotnet --no-path
fi
(cd adapters/dotnet && ../../vendor/dotnet/dotnet publish -c Release -o out)

echo "== PHP"
(cd adapters/php && composer install -q)

echo "== Perl"
(cd adapters/perl && cpanm -q -n -l local CAM::PDF PDF::API2)

echo "== C and C++"
make -C adapters/c

echo "Done. Run: uv run bench/run.py"
