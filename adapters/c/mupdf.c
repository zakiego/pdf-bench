/* MuPDF through its own C API, no wrapper. See bench/PROTOCOL.md.
 * Build: cc -O2 -I/opt/homebrew/opt/mupdf/include mupdf.c -L/opt/homebrew/opt/mupdf/lib -lmupdf -o bin/mupdf-c */
#include <mupdf/fitz.h>
#include <mupdf/pdf.h>

#include "harness.h"

static fz_context *ctx;

static fz_document *open_doc(const char *path) {
    fz_document *doc = fz_open_document(ctx, path);
    if (fz_needs_password(ctx, doc) && !fz_authenticate_password(ctx, doc, "")) {
        fz_drop_document(ctx, doc);
        fz_throw(ctx, FZ_ERROR_GENERIC, "password required");
    }
    return doc;
}

static void fail(outcome *out) { snprintf(out->error, sizeof out->error, "%s", fz_caught_message(ctx)); }

static void task_count(int n, char **in, const char *o, outcome *out) {
    fz_document *doc = NULL;
    fz_try(ctx) {
        doc = open_doc(in[0]);
        out->pages = fz_count_pages(ctx, doc);
    }
    fz_always(ctx) fz_drop_document(ctx, doc);
    fz_catch(ctx) fail(out);
}

static void task_extract(int n, char **in, const char *o, outcome *out) {
    fz_document *doc = NULL;
    fz_buffer *all = NULL;
    fz_var(doc);
    fz_var(all);
    fz_try(ctx) {
        doc = open_doc(in[0]);
        int pages = fz_count_pages(ctx, doc);
        all = fz_new_buffer(ctx, 1 << 16);
        for (int i = 0; i < pages; i++) {
            fz_stext_page *st = fz_new_stext_page_from_page_number(ctx, doc, i, NULL);
            fz_buffer *b = fz_new_buffer_from_stext_page(ctx, st);
            if (i) fz_append_byte(ctx, all, '\f');
            fz_append_buffer(ctx, all, b);
            fz_drop_buffer(ctx, b);
            fz_drop_stext_page(ctx, st);
        }
        unsigned char *data;
        size_t len = fz_buffer_storage(ctx, all, &data);
        out->text = malloc(len + 1);
        memcpy(out->text, data, len);
        out->text[len] = 0;
        out->text_len = len;
        out->pages = pages;
    }
    fz_always(ctx) {
        fz_drop_buffer(ctx, all);
        fz_drop_document(ctx, doc);
    }
    fz_catch(ctx) fail(out);
}

static void task_render(int n, char **in, const char *o, outcome *out) {
    fz_document *doc = NULL;
    fz_var(doc);
    fz_try(ctx) {
        doc = open_doc(in[0]);
        int pages = fz_count_pages(ctx, doc);
        if (pages > 10) pages = 10;
        fz_matrix m = fz_scale(150.0f / 72, 150.0f / 72);
        for (int i = 0; i < pages; i++) {
            fz_pixmap *pix = fz_new_pixmap_from_page_number(ctx, doc, i, m, fz_device_rgb(ctx), 0);
            fz_drop_pixmap(ctx, pix);
        }
        out->pages = pages;
    }
    fz_always(ctx) fz_drop_document(ctx, doc);
    fz_catch(ctx) fail(out);
}

static void task_merge(int n, char **in, const char *o, outcome *out) {
    pdf_document *dst = NULL;
    fz_var(dst);
    fz_try(ctx) {
        dst = pdf_create_document(ctx);
        for (int f = 0; f < n; f++) {
            pdf_document *src = pdf_open_document(ctx, in[f]);
            pdf_graft_map *map = pdf_new_graft_map(ctx, dst);
            int pages = pdf_count_pages(ctx, src);
            for (int i = 0; i < pages; i++) pdf_graft_mapped_page(ctx, map, -1, src, i);
            pdf_drop_graft_map(ctx, map);
            pdf_drop_document(ctx, src);
        }
        pdf_save_document(ctx, dst, o, NULL);
        out->pages = pdf_count_pages(ctx, dst);
    }
    fz_always(ctx) pdf_drop_document(ctx, dst);
    fz_catch(ctx) fail(out);
}

int main(int argc, char **argv) {
    ctx = fz_new_context(NULL, NULL, FZ_STORE_DEFAULT);
    fz_register_document_handlers(ctx);
    fz_set_warning_callback(ctx, NULL, NULL);
    fz_set_error_callback(ctx, NULL, NULL);
    const char *task = argv[1];
    task_fn fn = !strcmp(task, "count") ? task_count : !strcmp(task, "extract") ? task_extract
               : !strcmp(task, "render") ? task_render : !strcmp(task, "merge") ? task_merge : NULL;
    if (!fn) {
        printf("{\"error\":\"unsupported task %s\"}\n", task);
        return 3;
    }
    return harness_run(fn, FZ_VERSION, task, atof(argv[2]), argv[3], argc - 4, argv + 4);
}
