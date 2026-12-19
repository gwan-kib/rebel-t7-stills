// SPDX-License-Identifier: GPL-2.0-or-later
// Informational host timings, never a gate on camera performance.
#include "adapter.h"
#include <time.h>
#include <stdio.h>
static uint8_t y[320 * 200], graphics[320 * 200];
static uint16_t sites[960 * 640];
int main(void) {
    Settings s;
    defaults(&s);
    s.v[PEAK] = 24;
    s.v[HIGH] = 245;
    s.v[LOW] = 12;
    s.v[FALSE] = 1;
    s.v[CROP] = 1;
    s.v[HIST] = 1;
    s.v[CLIP] = 1;
    for (unsigned i = 0; i < sizeof y; i++)
        y[i] = (uint8_t)(i * 31u);
    for (unsigned i = 0; i < sizeof sites / 2; i++)
        sites[i] = (i * 317u) & 16383;
    Frame lv = {y, sizeof y, 320, 200, 320}, raw = {sites, sizeof sites, 960, 640, 1920};
    Canvas c = {graphics, sizeof graphics, 320, 200};
    struct stats stats;
    uint8_t cfa[] = {0, 1, 1, 2};
    clock_t before = clock();
    for (int j = 0; j < 200; j++)
        if (preview(&s, LIVE, lv, c))
            return 1;
    clock_t middle = clock();
    for (int j = 0; j < 50; j++)
        if (review(&s, REVIEW, raw, 2048, 15000, cfa, c, &stats))
            return 1;
    clock_t end = clock();
    printf("Host CPU mean: LV %.3f ms, review %.3f ms. %u sites. Host state %zu bytes.\n",
           1000. * (middle - before) / CLOCKS_PER_SEC / 200,
           1000. * (end - middle) / CLOCKS_PER_SEC / 50, stats.total, sizeof(App));
    return stats.total != 960 * 640;
}
