// Poppler through its C++ frontend (poppler-cpp), no CLI. See bench/PROTOCOL.md.
// Build: c++ -O2 -std=c++17 -I/opt/homebrew/opt/poppler/include/poppler/cpp poppler.cpp
//        -L/opt/homebrew/opt/poppler/lib -lpoppler-cpp -o bin/poppler-cpp
#include <memory>
#include <string>

#include <poppler-document.h>
#include <poppler-page-renderer.h>
#include <poppler-page.h>
#include <poppler-version.h>

extern "C" {
#include "harness.h"
}

static std::unique_ptr<poppler::document> open_doc(const char *path, outcome *out) {
    std::unique_ptr<poppler::document> doc(poppler::document::load_from_file(path));
    if (!doc) {
        snprintf(out->error, sizeof out->error, "could not open %s", path);
        return nullptr;
    }
    if (doc->is_locked() && doc->unlock("", "")) {
        snprintf(out->error, sizeof out->error, "password required");
        return nullptr;
    }
    return doc;
}

static void task_count(int, char **in, const char *, outcome *out) {
    auto doc = open_doc(in[0], out);
    if (doc) out->pages = doc->pages();
}

// The default text() mode, same as pdftotext without -layout.
static void task_extract(int, char **in, const char *, outcome *out) {
    auto doc = open_doc(in[0], out);
    if (!doc) return;
    std::string all;
    int n = doc->pages();
    for (int i = 0; i < n; i++) {
        std::unique_ptr<poppler::page> p(doc->create_page(i));
        if (i) all += '\f';
        if (p) {
            auto bytes = p->text().to_utf8();
            all.append(bytes.begin(), bytes.end());
        }
    }
    out->text = (char *)malloc(all.size() + 1);
    memcpy(out->text, all.data(), all.size());
    out->text[all.size()] = 0;
    out->text_len = all.size();
    out->pages = n;
}

static void task_render(int, char **in, const char *, outcome *out) {
    auto doc = open_doc(in[0], out);
    if (!doc) return;
    poppler::page_renderer r;
    r.set_render_hint(poppler::page_renderer::antialiasing, true);
    r.set_render_hint(poppler::page_renderer::text_antialiasing, true);
    int n = doc->pages() < 10 ? doc->pages() : 10;
    for (int i = 0; i < n; i++) {
        std::unique_ptr<poppler::page> p(doc->create_page(i));
        auto img = r.render_page(p.get(), 150, 150);
        if (!img.is_valid()) {
            snprintf(out->error, sizeof out->error, "render failed on page %d", i + 1);
            return;
        }
    }
    out->pages = n;
}

static void quiet(const std::string &, void *) {}

int main(int argc, char **argv) {
    poppler::set_debug_error_function(quiet, nullptr);
    std::string task = argv[1];
    task_fn fn = task == "count" ? task_count : task == "extract" ? task_extract : task == "render" ? task_render : nullptr;
    if (!fn) {
        printf("{\"error\":\"unsupported task %s\"}\n", argv[1]);
        return 3;
    }
    std::string version = poppler::version_string();
    return harness_run(fn, version.c_str(), argv[1], atof(argv[2]), argv[3], argc - 4, argv + 4);
}
