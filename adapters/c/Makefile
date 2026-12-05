# Build the in-process C/C++ adapters on macOS (Homebrew) or Linux (apt).
#   macOS: brew install mupdf poppler
#   Linux: apt-get install libmupdf-dev libpoppler-cpp-dev pkg-config
UNAME := $(shell uname)

ifeq ($(UNAME),Darwin)
MUPDF_CFLAGS := -I/opt/homebrew/opt/mupdf/include
MUPDF_LIBS := -L/opt/homebrew/opt/mupdf/lib -lmupdf -Wl,-rpath,/opt/homebrew/opt/mupdf/lib
POPPLER_CFLAGS := -I/opt/homebrew/opt/poppler/include/poppler/cpp
POPPLER_LIBS := -L/opt/homebrew/opt/poppler/lib -lpoppler-cpp -Wl,-rpath,/opt/homebrew/opt/poppler/lib
else
# Debian and Ubuntu ship MuPDF as static archives plus its third-party libraries.
MUPDF_CFLAGS :=
MUPDF_LIBS := -lmupdf -lmupdf-third -lharfbuzz -lfreetype -ljbig2dec -ljpeg -lopenjp2 -lgumbo -lmujs -lz -lm -lpthread
POPPLER_CFLAGS := $(shell pkg-config --cflags poppler-cpp)
POPPLER_LIBS := $(shell pkg-config --libs poppler-cpp)
endif

all: bin/mupdf-c bin/poppler-cpp

bin/mupdf-c: mupdf.c harness.h
	mkdir -p bin
	$(CC) -O2 -Wall -Wno-unused-parameter $(MUPDF_CFLAGS) mupdf.c $(MUPDF_LIBS) -o $@

bin/poppler-cpp: poppler.cpp harness.h
	mkdir -p bin
	$(CXX) -O2 -std=c++17 -Wall -Wno-unused-function $(POPPLER_CFLAGS) poppler.cpp $(POPPLER_LIBS) -o $@

clean:
	rm -rf bin

.PHONY: all clean
