#!/usr/bin/env bash
# Download the Java libraries and their dependencies into lib/ with Coursier.
set -euo pipefail
cd "$(dirname "$0")"
CS=../../vendor/coursier/cs
if [ ! -x "$CS" ]; then
  mkdir -p ../../vendor/coursier
  curl -sSLo "$CS" https://github.com/coursier/launchers/raw/master/coursier
  chmod +x "$CS"
fi
mkdir -p lib
for jar in $("$CS" fetch \
  org.apache.pdfbox:pdfbox:3.0.8 \
  com.itextpdf:kernel:9.8.1 \
  com.itextpdf:bouncy-castle-adapter:9.8.1 \
  com.github.librepdf:openpdf:3.0.7 \
  org.slf4j:slf4j-nop:2.0.17); do
  cp "$jar" lib/
done
