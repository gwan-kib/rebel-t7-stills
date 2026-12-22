// SPDX-License-Identifier: GPL-2.0-or-later
#include "stills.h"

static bool frame_ok(Frame f, unsigned bytes) {
    return f.data && f.w >= 2 && f.h >= 2 && f.w <= 8192 && f.h <= 8192 && f.stride >= f.w * bytes &&
           f.stride <= 65536 && f.bytes >= f.stride * f.h;
}
bool preview_ok(Frame f) { return frame_ok(f, 1); }
bool canvas_ok(Canvas c) {
    return c.data && c.w >= 2 && c.h >= 2 && c.w <= 1920 && c.h <= 1080 && c.bytes >= c.w * c.h;
}
static bool disjoint(Frame f, Canvas c) {
    uintptr_t a = (uintptr_t)f.data, b = (uintptr_t)c.data;
    return a > b ? a - b >= c.w * c.h : b - a >= f.h * f.stride;
}
static int ab(int x) { return x < 0 ? -x : x; }

static bool guide(int type, unsigned x, unsigned y, unsigned w, unsigned h) {
    if (type == 1)
        return x == w / 3 || x == w * 2 / 3 || y == h / 3 || y == h * 2 / 3;
    if (type < 2)
        return false;
    unsigned a = type == 2 ? 1 : 16, b = type == 2 ? 1 : 9;
    if (w * b > h * a) {
        unsigned margin = (w - h * a / b) / 2;
        return x == margin || x == w - 1 - margin;
    }
    unsigned margin = (h - w * b / a) / 2;
    return y == margin || y == h - 1 - margin;
}

enum status preview(const Settings *s, enum mode mode, Frame f, Canvas c) {
    if (!valid(s))
        return BAD_CONFIG;
    if (mode != LIVE)
        return WRONG_MODE;
    if (!preview_ok(f) || !canvas_ok(c) || !disjoint(f, c))
        return BAD_FRAME;
    const int *v = s->v;
    for (unsigned y = 0; y < c.h; y++) {
        unsigned sy = y * f.h / c.h;
        const uint8_t *row = (const uint8_t *)f.data + sy * f.stride;
        for (unsigned x = 0; x < c.w; x++) {
            unsigned sx = x * f.w / c.w;
            const uint8_t *p = row + sx;
            int l = *p;
            unsigned col = CLEAR;
            if (v[FALSE])
                col = l < 16 ? BLUE : l < 64 ? CYAN : l < 192 ? GREY : l < 240 ? YELLOW : RED;
            if (((x + y) & 7) < 4 && v[LOW] && l <= v[LOW])
                col = BLUE;
            if (((x + y) & 7) < 4 && v[HIGH] && l >= v[HIGH])
                col = RED;
            if (v[PEAK] && sx && sy && sx + 1 < f.w && sy + 1 < f.h) {
                int d = ab(4 * l - p[-1] - p[1] - p[-(int)f.stride] - p[f.stride]);
                if (d >= v[PEAK])
                    col = GREEN;
            }
            if (guide(v[CROP], x, y, c.w, c.h))
                col = WHITE;
            if (v[FALSE] && y >= c.h - 1 - c.h / 32)
                col = BLUE + x * 5 / c.w;
            c.data[y * c.w + x] = (uint8_t)col;
        }
    }
    return OK;
}

static void draw_graph(Canvas c, const struct stats *st) {
    if (c.w < 64 || c.h < 32)
        return;
    uint32_t peak = 1;
    for (int i = 0; i < BINS; i++)
        for (int k = 0; k < 3; k++)
            if (st->bins[k][i] > peak)
                peak = st->bins[k][i];
    const int colours[3] = {RED, GREEN, BLUE};
    // Three vertically stacked strips. Use scaled counts to avoid 32-bit overflow.
    unsigned rows = c.h / 9;
    unsigned div = 1 + (peak - 1) / rows;
    for (unsigned k = 0; k < 3; k++)
        for (unsigned i = 0; i < BINS; i++) {
            unsigned n = st->bins[k][i];
            unsigned height = n ? 1 + (n - 1) / div : 0;
            for (unsigned j = 0; j < height; j++)
                c.data[(c.h - 1 - k * rows - j) * c.w + i] = (uint8_t)colours[k];
        }
}

enum status review(const Settings *s, enum mode mode, Frame f, unsigned black, unsigned white,
                   const uint8_t cfa[4], Canvas c, struct stats *st) {
    const unsigned low[4] = {black, black, black, black};
    const unsigned high[4] = {white, white, white, white};
    return review_sites(s, mode, f, low, high, cfa, c, st);
}

enum status review_sites(const Settings *s, enum mode mode, Frame f, const unsigned black[4],
                         const unsigned white[4], const uint8_t cfa[4], Canvas c, struct stats *st) {
    if (!valid(s))
        return BAD_CONFIG;
    if (mode != REVIEW)
        return WRONG_MODE;
    if (!frame_ok(f, 2) || !canvas_ok(c) || !disjoint(f, c) || !st || !cfa || !black || !white ||
        (f.stride & 1) || ((uintptr_t)f.data & 1))
        return BAD_FRAME;
    int counts[3] = {0};
    unsigned span[4];
    for (int i = 0; i < 4; i++) {
        if (cfa[i] > 2 || black[i] >= white[i] || white[i] > 65535)
            return BAD_FRAME;
        span[i] = white[i] - black[i];
        counts[cfa[i]]++;
    }
    if (counts[0] != 1 || counts[1] != 2 || counts[2] != 1 || (cfa[0] == 1) == (cfa[1] == 1) ||
        (cfa[0] == 1) == (cfa[2] == 1))
        return BAD_FRAME;
    *st = (struct stats){0};
    for (unsigned i = 0; i < c.w * c.h; i++)
        c.data[i] = CLEAR;
    if (!s->v[HIST] && !s->v[CLIP])
        return OK;
    for (unsigned y = 0; y < f.h; y++) {
        const uint16_t *row = (const uint16_t *)f.data + y * (f.stride / 2);
        unsigned dy = y * c.h / f.h;
        for (unsigned x = 0; x < f.w; x++) {
            unsigned site = 2 * (y & 1) + (x & 1), k = cfa[site], n = row[x];
            bool lo = n <= black[site], hi = n >= white[site];
            unsigned bin = lo ? 0 : hi ? 63 : (n - black[site]) * 64 / span[site];
            st->bins[k][bin]++;
            st->under[k] += lo;
            st->over[k] += hi;
            st->total++;
            if (s->v[CLIP] && (lo || hi)) {
                uint8_t *p = c.data + dy * c.w + x * c.w / f.w;
                if (hi || *p != RED)
                    *p = hi ? RED : BLUE;
            }
        }
    }
    if (s->v[HIST])
        draw_graph(c, st);
    return OK;
}
