// SPDX-License-Identifier: GPL-2.0-or-later
// Tiny 5x7 glyphs, for labels on the separate indexed display plane only.
#include "stills.h"
static const unsigned char letters[][7] = {{14, 17, 19, 21, 25, 17, 14}, {4, 12, 4, 4, 4, 4, 14},
                                           {14, 17, 1, 2, 4, 8, 31},     {30, 1, 1, 14, 1, 1, 30},
                                           {2, 6, 10, 18, 31, 2, 2},     {31, 16, 16, 30, 1, 1, 30},
                                           {14, 16, 16, 30, 17, 17, 14}, {31, 1, 2, 4, 8, 8, 8},
                                           {14, 17, 17, 14, 17, 17, 14}, {14, 17, 17, 15, 1, 1, 14},
                                           {14, 17, 17, 31, 17, 17, 17}, {30, 17, 17, 30, 17, 17, 30},
                                           {14, 17, 16, 16, 16, 17, 14}, {30, 17, 17, 17, 17, 17, 30},
                                           {31, 16, 16, 30, 16, 16, 31}, {31, 16, 16, 30, 16, 16, 16},
                                           {14, 17, 16, 23, 17, 17, 15}, {17, 17, 17, 31, 17, 17, 17},
                                           {14, 4, 4, 4, 4, 4, 14},      {7, 2, 2, 2, 2, 18, 12},
                                           {17, 18, 20, 24, 20, 18, 17}, {16, 16, 16, 16, 16, 16, 31},
                                           {17, 27, 21, 21, 17, 17, 17}, {17, 25, 21, 19, 17, 17, 17},
                                           {14, 17, 17, 17, 17, 17, 14}, {30, 17, 17, 30, 16, 16, 16},
                                           {14, 17, 17, 17, 21, 18, 13}, {30, 17, 17, 30, 20, 18, 17},
                                           {15, 16, 16, 14, 1, 1, 30},   {31, 4, 4, 4, 4, 4, 4},
                                           {17, 17, 17, 17, 17, 17, 14}, {17, 17, 17, 17, 17, 10, 4},
                                           {17, 17, 17, 21, 21, 27, 17}, {17, 17, 10, 4, 10, 17, 17},
                                           {17, 17, 10, 4, 4, 4, 4},     {31, 1, 2, 4, 8, 16, 31},
                                           {1, 1, 2, 4, 8, 16, 16},      {0, 0, 0, 0, 0, 12, 12},
                                           {14, 17, 1, 2, 4, 0, 4},      {0}};
static void label(Canvas c, unsigned x, unsigned y, const char *str) {
    if (y + 7 > c.h)
        return;
    while (*str && x + 6 <= c.w) {
        char ch = *str++;
        int n = ch >= '0' && ch <= '9'   ? ch - '0'
                : ch >= 'A' && ch <= 'Z' ? ch - 'A' + 10
                : ch == '/'              ? 36
                : ch == '.'              ? 37
                : ch == '?'              ? 38
                                         : 39;
        for (unsigned j = 0; j < 7; j++)
            for (unsigned i = 0; i < 6; i++)
                c.data[(y + j) * c.w + x + i] = (i < 5 && (letters[n][j] & (16 >> i))) ? WHITE : BLACK;
        x += 6;
    }
}
static char *num(char *s, unsigned v) {
    if (v >= 10)
        s = num(s, v / 10);
    *s++ = (char)('0' + v % 10);
    return s;
}

void draw_status(Canvas c, const Settings *s, const Inputs *in) {
    if (!canvas_ok(c) || c.h < 32 || c.w < 96)
        return;
    const int *v = s->v;
    bool raw = in->mode == REVIEW;
    if (!v[EXPO] &&
        !(raw ? (v[HIST] || v[CLIP]) : (v[HIGH] || v[LOW] || v[FALSE] || v[CROP] || v[PEAK])))
        return;
    label(c, 2, 2, raw ? "RAW REVIEW" : "LV PREVIEW");
    if (!raw && v[FALSE] && c.w >= 160) {
        const char *starts[] = {"0", "16", "64", "192", "240"};
        for (unsigned i = 0; i < 5; i++)
            label(c, i * c.w / 5 + 1, c.h - 10 - c.h / 32, starts[i]);
    }
    if (v[EXPO]) {
        Exposure e = in->exposure;
        char text[36] = "ISO ";
        char *p = text + 4;
        if (e.automatic)
            *p++ = 'A';
        if (e.iso && e.iso <= 12800)
            p = num(p, e.iso);
        else
            *p++ = '?';
        *p++ = ' ';
        unsigned value = shutter_value(e.tv);
        if (e.tv == 12) {
            *p++ = 'B';
            *p++ = 'U';
            *p++ = 'L';
            *p++ = 'B';
        } else if (!value)
            *p++ = '?';
        else if (e.tv < 70) {
            p = num(p, value / 10);
            *p++ = '.';
            p = num(p, value % 10);
            *p++ = 'S';
        } else {
            *p++ = '1';
            *p++ = '/';
            p = num(p, value);
        }
        *p = 0;
        label(c, 2, 11, text);
    }
}
