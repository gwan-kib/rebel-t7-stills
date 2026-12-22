// SPDX-License-Identifier: GPL-2.0-or-later
// The local viewer and the ML adapter share the exact pixel code.
#include "stills.h"
#include <stdio.h>
#include <stdlib.h>

static int read_all(void *p, size_t bytes) { return fread(p, 1, bytes, stdin) == bytes; }
int main(void) {
    uint32_t a[12];
    uint8_t cfa[4];
    if (!read_all(a, sizeof a) || !read_all(cfa, 4))
        return 2;
    unsigned raw = a[0], w = a[1], h = a[2], cw = a[3], ch = a[4];
    if (raw > 2 || w < 2 || h < 2 || w > 8192 || h > 8192 || cw < 2 || ch < 2 || cw > 1920 || ch > 1080)
        return 2;
    unsigned levels[8];
    _Static_assert(sizeof(unsigned) == 4, "32-bit levels required");
    if (raw == 2 && !read_all(levels, sizeof levels))
        return 2;
    size_t bytes = w * h * (raw ? 2u : 1u);
    void *pixels = malloc(bytes);
    uint8_t *buf = malloc(cw * ch);
    if (!pixels || !buf || !read_all(pixels, bytes)) {
        free(pixels);
        free(buf);
        return 3;
    }
    Settings s;
    defaults(&s);
    s.v[HIST] = s.v[CLIP] = raw != 0;
    s.v[PEAK] = a[7];
    s.v[HIGH] = a[8];
    s.v[LOW] = a[9];
    s.v[FALSE] = a[10];
    s.v[CROP] = a[11];
    struct stats st = {0};
    Frame f = {pixels, bytes, w, h, w * (raw ? 2u : 1u)};
    Canvas c = {buf, cw * ch, cw, ch};
    enum status result;
    if (raw == 2)
        result = review_sites(&s, REVIEW, f, levels, levels + 4, cfa, c, &st);
    else if (raw)
        result = review(&s, REVIEW, f, a[5], a[6], cfa, c, &st);
    else
        result = preview(&s, LIVE, f, c);
    if (!result) {
        Inputs in = {.mode = raw ? REVIEW : LIVE};
        draw_status(c, &s, &in);
        if (fwrite(buf, 1, cw * ch, stdout) != cw * ch)
            result = IO_ERROR;
        if (raw && fwrite(&st, sizeof st, 1, stdout) != 1)
            result = IO_ERROR;
    }
    free(pixels);
    free(buf);
    if (result)
        fprintf(stderr, "%s\n", reason(result));
    return result != OK;
}
