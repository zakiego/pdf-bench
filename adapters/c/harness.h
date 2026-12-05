/* Shared timing loop for the C and C++ adapters. See bench/PROTOCOL.md. */
#ifndef PDFBENCH_HARNESS_H
#define PDFBENCH_HARNESS_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#define MAX_ITER 20

typedef struct {
    int pages;
    char *text; /* malloc'd UTF-8, or NULL */
    size_t text_len;
    char error[512];
} outcome;

typedef void (*task_fn)(int ninputs, char **inputs, const char *output, outcome *out);

static double now_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec * 1000.0 + ts.tv_nsec / 1e6;
}

static void json_str(const char *s) {
    putchar('"');
    for (; *s; s++) {
        unsigned char c = (unsigned char)*s;
        if (c == '"' || c == '\\') printf("\\%c", c);
        else if (c == '\n') printf("\\n");
        else if (c < 0x20) printf("\\u%04x", c);
        else putchar(c);
    }
    putchar('"');
}

static long utf8_chars(const char *s, size_t n) {
    long count = 0;
    for (size_t i = 0; i < n; i++)
        if (((unsigned char)s[i] & 0xC0) != 0x80) count++;
    return count;
}

static int harness_run(task_fn fn, const char *version, const char *task, double budget,
                       const char *output, int ninputs, char **inputs) {
    outcome res = {0};
    double t0 = now_ms();
    fn(ninputs, inputs, output, &res);
    double first = now_ms() - t0;
    double times[MAX_ITER];
    int n = 0;
    double sum = 0;
    int min_iter = first * 3 > budget ? 1 : 3;
    while (!res.error[0] && n < MAX_ITER && (n < min_iter || sum < budget)) {
        free(res.text);
        memset(&res, 0, sizeof res);
        t0 = now_ms();
        fn(ninputs, inputs, output, &res);
        times[n] = now_ms() - t0;
        sum += times[n++];
    }
    if (res.error[0]) {
        fprintf(stderr, "%s\n", res.error);
        printf("{\"error\":");
        json_str(res.error);
        printf(",\"version\":");
        json_str(version);
        printf("}\n");
        return 1;
    }
    if (res.text && strcmp(task, "extract") == 0) {
        FILE *f = fopen(output, "wb");
        if (f) {
            fwrite(res.text, 1, res.text_len, f);
            fclose(f);
        }
    }
    printf("{\"first_ms\":%.4f,\"times_ms\":[", first);
    for (int i = 0; i < n; i++) printf("%s%.4f", i ? "," : "", times[i]);
    printf("],\"pages\":%d,\"chars\":", res.pages);
    if (res.text) printf("%ld", utf8_chars(res.text, res.text_len));
    else printf("null");
    printf(",\"version\":");
    json_str(version);
    printf("}\n");
    free(res.text);
    return 0;
}

#endif
