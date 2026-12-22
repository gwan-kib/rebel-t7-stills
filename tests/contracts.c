// SPDX-License-Identifier: GPL-2.0-or-later
#include "rig.h"
#ifndef ARM_LAB
#include <stdio.h>
#include <string.h>
#endif
static int matched = 1, added, removed;
static struct menu_entry *rows;
int is_camera(const char *m, const char *v) {
    return matched && m[0] == '2' && m[3] == '0' && m[4] == 'D' && v[2] == '1' && v[4] == '0';
}
void menu_add(const char *name, struct menu_entry *p, int n) {
    if (name[0] == 'S' && n == ROWS) {
        rows = p;
        added++;
    }
}
void menu_remove(const char *name, struct menu_entry *p, int n) {
    if (name[0] == 'S' && n == ROWS && rows == p)
        removed++;
}
static int checks;
#define ASSERT(x)                                                                                       \
    do {                                                                                                \
        checks++;                                                                                       \
        if (!(x))                                                                                       \
            return __LINE__;                                                                            \
    } while (0)
#define CHECK_FN(fn)                                                                                    \
    do {                                                                                                \
        int rc = fn();                                                                                  \
        if (rc)                                                                                         \
            return rc;                                                                                  \
    } while (0)
static int config_tests(void) {
    Settings s;
    defaults(&s);
    ASSERT(valid(&s));
    for (int k = 0; k < OPTIONS; k++) {
        int old = s.v[k];
        s.v[k] = specs[k].max + 1;
        ASSERT(!valid(&s));
        s.v[k] = specs[k].min - 1;
        ASSERT(!valid(&s));
        s.v[k] = old;
    }
    s.v[HIGH] = 20;
    s.v[LOW] = 20;
    ASSERT(!valid(&s));
    Exposure e = {0};
    ASSERT(exposure_event(&e, 0, 72) && e.iso == 100);
    ASSERT(exposure_event(&e, 0, 96) && e.iso == 800);
    ASSERT(exposure_event(&e, 0, 104) && e.iso == 1600);
    ASSERT(exposure_event(&e, 0, 0) && e.automatic && !e.iso);
    ASSERT(exposure_event(&e, 1, 88) && e.iso == 400);
    ASSERT(!exposure_event(&e, 0, 800) && !e.iso);
    ASSERT(exposure_event(&e, 2, 112) && shutter_value(e.tv) == 125);
    ASSERT(exposure_event(&e, 2, 56) && shutter_value(e.tv) == 10);
    ASSERT(exposure_event(&e, 2, 152) && shutter_value(e.tv) == 4000);
    ASSERT(!exposure_event(&e, 2, 153) && !e.tv);
    ASSERT(exposure_event(&e, 2, 12) && e.tv == 12);
    return 0;
}

static int packing(void) {
    uint8_t packed[] = {0,   0,   16,  0,   128, 0, 31, 3,   0, 254, 255, 15, 255, 191, 0, 0,
                        255, 255, 232, 255, 7,   0, 0,  255, 0, 12,  0,   32, 0,   64,  0, 0,
                        0,   0,   16,  0,   128, 0, 31, 3,   0, 254, 255, 15, 255, 191, 0, 0,
                        255, 255, 232, 255, 7,   0, 0,  255, 0, 12,  0,   32, 0,   64,  0, 0};
    Frame src = {packed, sizeof packed, 8, 4, 16}, out;
    uint16_t pixels[32], expected[] = {0, 1, 2, 3, 2047, 8192, 16382, 16383};
    ASSERT(t7_raw14(src, pixels, sizeof pixels, 1, &out));
    for (int i = 0; i < 8; i++)
        ASSERT(pixels[i] == expected[i] && pixels[15 - i] == expected[i]);
    ASSERT(t7_raw14(src, pixels, sizeof pixels, 2, &out) && out.w == 4 && out.h == 2);
    ASSERT(pixels[0] == 0 && pixels[1] == 1 && pixels[2] == 2047 && pixels[3] == 8192 &&
           pixels[4] == 16383);
    ASSERT(!t7_raw14(src, pixels, 1, 2, &out));
    ASSERT(!t7_raw14(src, pixels, sizeof pixels, 0, &out));
    uint8_t uy[] = {1, 3, 2, 9, 0, 1, 7, 2, 5, 0}, y[4];
    src = (Frame){uy, sizeof uy, 2, 2, 5};
    ASSERT(t7_uyvy(src, y, sizeof y) && y[0] == 3 && y[1] == 9 && y[2] == 7 && y[3] == 5);
    ASSERT(!t7_uyvy(src, uy, sizeof uy));
    return 0;
}
static int images(void) {
    Settings s;
    defaults(&s);
    uint8_t cfa[] = {0, 1, 1, 2};
    uint16_t pixels[] = {0, 100, 132, 163, 0, 164, 163, 100, 132, 0};
    uint8_t out[64 * 32];
    Frame f = {pixels, sizeof pixels, 4, 2, 10};
    Canvas c = {out, sizeof out, 4, 2};
    struct stats st;
    s.v[CLIP] = s.v[HIST] = 1;
    ASSERT(review(&s, LIVE, f, 100, 164, cfa, c, &st) == WRONG_MODE);
    ASSERT(review(&s, REVIEW, f, 100, 164, cfa, c, &st) == OK);
    ASSERT(st.total == 8 && st.bins[0][0] == 1 && st.bins[0][32] == 1);
    ASSERT(st.bins[1][63] == 2 && st.bins[1][0] == 2 && st.bins[2][32] == 1);
    ASSERT(st.over[1] == 1 && st.under[1] == 2 && out[4] == RED && out[0] == BLUE);
    ASSERT(pixels[0] == 0 && pixels[5] == 164);
    /* Two green sites with distinct levels. Ignore the two padding words. */
    unsigned black[4] = {0, 99, 101, 120}, white[4] = {132, 163, 165, 164};
    ASSERT(review_sites(&s, REVIEW, f, black, white, cfa, c, &st) == OK);
    ASSERT(st.total == 8 && st.under[0] == 1 && st.over[0] == 1);
    ASSERT(st.under[1] == 1 && st.over[1] == 1 && st.bins[1][1] == 1 && st.bins[1][63] == 2);
    ASSERT(st.bins[2][17] == 1 && st.bins[2][62] == 1 && !st.under[2] && !st.over[2]);
    ASSERT(out[1] == CLEAR && out[2] == RED && out[4] == CLEAR && out[6] == BLUE);
    ASSERT(review_sites(&s, REVIEW, f, 0, white, cfa, c, &st) == BAD_FRAME);
    white[2] = black[2];
    ASSERT(review_sites(&s, REVIEW, f, black, white, cfa, c, &st) == BAD_FRAME);
    white[2] = 65536;
    ASSERT(review_sites(&s, REVIEW, f, black, white, cfa, c, &st) == BAD_FRAME);
    c.w = 64;
    c.h = 32;
    ASSERT(review(&s, REVIEW, f, 100, 164, cfa, c, &st) == OK && out[31 * 64] == RED);
    ASSERT(review(&s, REVIEW, f, 164, 164, cfa, c, &st) == BAD_FRAME);
    f.bytes--;
    ASSERT(review(&s, REVIEW, f, 100, 164, cfa, c, &st) == BAD_FRAME);
    f.bytes++;
    const uint8_t not_bayer[] = {0, 1, 2, 1};
    ASSERT(review(&s, REVIEW, f, 100, 164, not_bayer, c, &st) == BAD_FRAME);
    cfa[3] = 3;
    ASSERT(review(&s, REVIEW, f, 100, 164, cfa, c, &st) == BAD_FRAME);
    uint8_t luma[64 * 32];
    for (int i = 0; i < 2048; i++)
        luma[i] = (i % 64 < 32) ? 0 : 255;
    f = (Frame){luma, sizeof luma, 64, 32, 64};
    s.v[PEAK] = 48;
    ASSERT(preview(&s, LIVE, f, c) == OK && out[64 + 31] == GREEN && out[64 + 32] == GREEN);
    ASSERT(luma[95] == 0 && luma[96] == 255);
    for (int i = 0; i < 2048; i++)
        luma[i] = (uint8_t)(i % 64 * 4);
    ASSERT(preview(&s, LIVE, f, c) == OK && out[95] == CLEAR && out[96] == CLEAR);
    s.v[LOW] = 12;
    s.v[HIGH] = 245;
    ASSERT(preview(&s, LIVE, f, c) == OK && out[64] == BLUE && out[127] == RED);
    s.v[FALSE] = 1;
    ASSERT(preview(&s, LIVE, f, c) == OK && out[32] == GREY && out[2047] == RED && out[1984] == BLUE);
    s.v[CROP] = 1;
    ASSERT(preview(&s, LIVE, f, c) == OK && out[21] == WHITE);
    s.v[CROP] = 2;
    ASSERT(preview(&s, LIVE, f, c) == OK && out[16] == WHITE);
    s.v[CROP] = 3;
    ASSERT(preview(&s, LIVE, f, c) == OK && out[4] == WHITE);
    c.data = luma;
    ASSERT(preview(&s, LIVE, f, c) == BAD_FRAME && luma[21] == 84);
    c.bytes = 3;
    ASSERT(preview(&s, LIVE, f, c) == BAD_FRAME);
    return 0;
}
static int sequences(void) {
    Inputs in = ready();
    Sequence q = {0};
    Rig r = {.tv = 112, .focus = 20};
    Driver io = rig_driver(&r);
    Settings s;
    defaults(&s);
    ASSERT(possible(&s, &in) == CHOOSE_PROGRAM);
    s.v[PROGRAM] = INTERVAL;
    ASSERT(start(&q, &s, &in, io, 0, 0) == BAD_GROUP);
    r.fail_begin = true;
    ASSERT(start(&q, &s, &in, io, 13, 0) == IO_ERROR && !q.running && !r.restores);
    r.fail_begin = false;
    s.v[COUNT] = 2;
    s.v[DELAY] = 1;
    ASSERT(!start(&q, &s, &in, io, 17, UINT32_MAX - 499));
    ASSERT(start(&q, &s, &in, io, 42, 12) == BUSY);
    ASSERT(!tick(&q, &in, NULL, 499) && !r.count);
    ASSERT(!tick(&q, &in, NULL, 500) && r.count == 1);
    ASSERT(!tick(&q, &in, NULL, 5499) && r.count == 1);
    ASSERT(!tick(&q, &in, NULL, 5500) && !q.running && r.count == 2 && r.restores == 1);
    s.v[PROGRAM] = MOTION;
    uint8_t data[32 * 24] = {0};
    Frame f = {data, sizeof data, 32, 24, 32};
    ASSERT(!start(&q, &s, &in, io, 1, 0) && !tick(&q, &in, &f, 0) && !r.count);
    for (int i = 0; i < 768; i++)
        data[i] = 20;
    ASSERT(!tick(&q, &in, &f, 10) && !r.count);
    for (int i = 0; i < 768; i++)
        data[i] = 110;
    ASSERT(!tick(&q, &in, &f, 20) && r.count == 1);
    for (int i = 0; i < 768; i++)
        data[i] = 0;
    ASSERT(!tick(&q, &in, &f, 999) && r.count == 1);
    ASSERT(!tick(&q, &in, &f, 1050) && r.count == 1);
    for (int i = 0; i < 768; i++)
        data[i] = 110;
    ASSERT(!tick(&q, &in, &f, 2000) && r.count == 2 && !q.running);
    s.v[PROGRAM] = TRAP;
    in.can_confirm = false;
    ASSERT(possible(&s, &in) == NO_LENS);
    in.can_confirm = true;
    ASSERT(!start(&q, &s, &in, io, 2, 0));
    in.focused = true;
    ASSERT(!tick(&q, &in, NULL, 0) && !tick(&q, &in, NULL, 1500) && r.count == 1);
    in.focused = false;
    tick(&q, &in, NULL, 1510);
    in.focused = true;
    ASSERT(!tick(&q, &in, NULL, 1520) && !q.running && r.count == 2);
    s.v[PROGRAM] = STACK;
    s.v[NEAR] = 1;
    s.v[STEPS] = 3;
    in.can_step = false;
    ASSERT(possible(&s, &in) == NO_LENS);
    in.can_step = true;
    ASSERT(!start(&q, &s, &in, io, 3, 0));
    tick(&q, &in, NULL, 0);
    tick(&q, &in, NULL, 20);
    ASSERT(r.focus == 17 && r.moves == 1 && r.count == 1);
    ASSERT(!tick(&q, &in, NULL, 319) && r.count == 1);
    ASSERT(!tick(&q, &in, NULL, 320) && r.count == 2);
    ASSERT(stop(&q, CANCELLED) == CANCELLED && r.focus == 20 && r.count == 2);
    ASSERT(tick(&q, &in, NULL, 630) == CANCELLED && r.count == 2);
    ASSERT(!start(&q, &s, &in, io, 4, 0));
    tick(&q, &in, NULL, 0);
    r.fail_step = true;
    ASSERT(tick(&q, &in, NULL, 2) == IO_ERROR && r.focus == 20);
    r.fail_step = false;
    s.v[PROGRAM] = HDR;
    ASSERT(!start(&q, &s, &in, io, 5, 0));
    for (int i = 0; i < 3; i++)
        ASSERT(!tick(&q, &in, NULL, i) && r.shots[i].ev == i - 1 && r.shots[i].group == 5);
    ASSERT(!q.running && r.tv == 112);
    in.exposure.tv = 152;
    ASSERT(possible(&s, &in) == BAD_RANGE);
    in.exposure.tv = 112;
    ASSERT(!start(&q, &s, &in, io, 6, 0));
    tick(&q, &in, NULL, 0);
    ASSERT(r.tv == 120);
    in.storage_frames = 0;
    ASSERT(tick(&q, &in, NULL, 1) == NO_SPACE && r.tv == 112 && r.count == 1);
    in = ready();
    in.memory_kib = 20;
    ASSERT(possible(&s, &in) == NO_MEMORY);
    in = ready();
    in.manual = false;
    ASSERT(possible(&s, &in) == NEED_MANUAL);
    in = ready();
    s.v[PROGRAM] = NIGHT;
    ASSERT(!start(&q, &s, &in, io, 7, 0));
    for (int i = 0; i < 6; i++)
        ASSERT(!tick(&q, &in, NULL, i));
    ASSERT(!q.running && r.count == 6 && r.shots[5].index == 5);
    ASSERT(!start(&q, &s, &in, io, 8, 0));
    in.ready = false;
    ASSERT(!tick(&q, &in, NULL, 0) && tick(&q, &in, NULL, 60000) == TIMEOUT);
    in = ready();
    s.v[PROGRAM] = DUAL;
    ASSERT(recovery_iso(100, 0) == 800 && recovery_iso(200, 0) == 1600 && recovery_iso(400, 4) == 1600);
    ASSERT(!recovery_iso(800, 0) && !recovery_iso(200, 1) && !recovery_iso(125, 3));
    in.htp = true;
    ASSERT(possible(&s, &in) == HTP);
    in.htp = false;
    in.clipped = true;
    ASSERT(possible(&s, &in) == HIGHLIGHTS);
    in.clipped = false;
    in.raw = false;
    ASSERT(possible(&s, &in) == NEED_RAW);
    in.raw = true;
    ASSERT(!start(&q, &s, &in, io, 9, 0) && !tick(&q, &in, NULL, 0));
    ASSERT(r.count == 1 && r.shots[0].recovery_iso == 800 && r.alt == 0 && !q.running);
    r.fail_shot = true;
    ASSERT(!start(&q, &s, &in, io, 10, 0));
    ASSERT(tick(&q, &in, NULL, 0) == IO_ERROR && !r.alt);
    r.fail_shot = false;
    ASSERT(!start(&q, &s, &in, io, 11, 0));
    in.thermal_stop = true;
    ASSERT(tick(&q, &in, NULL, 1) == HOT && !r.count);
    in = ready();
    r.fail_restore = true;
    ASSERT(!start(&q, &s, &in, io, 12, 0));
    ASSERT(stop(&q, CANCELLED) == RESTORE_ERROR && q.cause == CANCELLED);
    ASSERT(start(&q, &s, &in, io, 13, 0) == RESTORE_ERROR);
    return 0;
}
static int readiness_tests(void) {
    Inputs in = ready();
    Sequence q = {0};
    Rig r = {.tv = 112};
    Driver io = rig_driver(&r);
    Settings s;
    defaults(&s);
    s.v[PROGRAM] = TRAP;
    s.v[COUNT] = 1;
    // A confirmation acquired while the shutter is unavailable must not
    // turn into a late release. Re-arm from the first *ready* observation.
    for (int review = 0; review < 2; review++) {
        in = ready();
        ASSERT(!start(&q, &s, &in, io, 20 + review, 0));
        in.ready = review;
        in.mode = review ? REVIEW : LIVE;
        in.focused = true;
        ASSERT(!tick(&q, &in, NULL, 10) && q.waiting && !r.count);
        in.ready = true;
        in.mode = LIVE;
        ASSERT(!tick(&q, &in, NULL, 2000) && !r.count && q.running);
        in.focused = false;
        ASSERT(!tick(&q, &in, NULL, 2010) && !r.count);
        in.focused = true;
        ASSERT(!tick(&q, &in, NULL, 2020) && r.count == 1 && !q.running);
    }
    in = ready();
    in.mode = (enum mode)99;
    s.v[PROGRAM] = INTERVAL;
    ASSERT(possible(&s, &in) == WRONG_MODE);
    in = ready();
    ASSERT(!start(&q, &s, &in, io, 22, 0));
    in.mode = (enum mode)99;
    ASSERT(tick(&q, &in, NULL, 10) == WRONG_MODE && !r.count && !q.running);
    s.v[PROGRAM] = HDR;
    in = ready();
    ASSERT(!start(&q, &s, &in, io, 23, 0));
    in.exposure.tv = 120;
    ASSERT(tick(&q, &in, NULL, 10) == NO_SIGNAL && !r.count && r.tv == 112);
    in = ready();
    s.v[HDR_N] = 5;
    s.v[EV] = 2;
    ASSERT(!start(&q, &s, &in, io, 24, 0));
    for (int n = 0; n < 5; n++) {
        ASSERT(!tick(&q, &in, NULL, n * 10) && r.count == n + 1 && r.shots[n].ev == (n - 2) * 2);
        in.exposure.tv = r.tv;
    }
    ASSERT(!q.running && r.tv == 112);
    ASSERT(!start(&q, &s, &in, io, 25, 0));
    ASSERT(!tick(&q, &in, NULL, 0) && r.tv == 144);
    in.exposure.tv = 120;
    ASSERT(tick(&q, &in, NULL, 10) == NO_SIGNAL && r.count == 1 && r.tv == 112);
    s.v[PROGRAM] = DUAL;
    in.exposure.tv = 12;
    ASSERT(possible(&s, &in) == NO_SIGNAL);
    return 0;
}
static int menu_tests(void) {
    matched = 0;
    ASSERT(__module_info_t7still.init() != 0 && !added);
    matched = 1;
    ASSERT(!__module_info_t7still.init() && added == 1);
    App *a = t7_state();
    ASSERT(a->in.mode == BLOCKED && a->settings.v[PROGRAM] == OFF);
    select_row(rows, PROGRAM, 1);
    select_row(rows, RUN, 1);
    ASSERT(a->seq.status == NO_BACKEND && !a->seq.running);
    Rig rig = {.tv = 112};
    Inputs input = ready();
    ASSERT(!t7_connect(0x432, 130, input, rig_driver(&rig)));
    ASSERT(!t7_connect(0x421, 110, input, rig_driver(&rig)));
    ASSERT(t7_connect(0x432, 110, input, rig_driver(&rig)));
    for (int i = 0; i < OPTIONS; i++)
        ASSERT(__module_config_t7still[i].ref->value == a->settings.v + i);
    module_prophandler_t *p = __module_prophandlers_t7still[0];
    uint32_t raw = 96;
    p->handler(p->property, NULL, &raw, 2);
    ASSERT(a->in.exposure.iso == 100);
    p->handler(p->property, NULL, &raw, 4);
    ASSERT(a->in.exposure.iso == 800);
    select_row(rows, RUN, 1);
    ASSERT(a->seq.running);
    ASSERT(!t7_frame(0, NULL, NULL, (Canvas){0}) && rig.count == 1);
    ASSERT(__module_cbr_t7still[0].handler(MODULE_KEY_TRASH) == 1);
    ASSERT(!t7_frame(30, NULL, NULL, (Canvas){0}) && a->seq.running);
    ASSERT(__module_cbr_t7still[0].handler(MODULE_KEY_MENU) == 1);
    __module_cbr_t7still[1].handler(0);
    ASSERT(!a->seq.running && rig.restores == 1 && rig.ended == CANCELLED);
    select_row(rows, RESET, 1);
    ASSERT(!a->settings.v[PROGRAM]);
#ifndef ARM_LAB
    select_row(rows, DIAG, 1);
    select_row(rows, EXPO, 1);
    char value[35], help[100], warning[100];
    struct menu_display_info info = {.value = value, .help = help, .warning = warning};
    for (int i = 0; i < ROWS; i++) {
        rows[i].selected = 1;
        rows[i].update(rows + i, &info);
        if (i == READOUT)
            ASSERT(!strcmp(value, "800 1/125"));
        if (i == HEALTH)
            ASSERT(strstr(value, "256 KiB") && strstr(help, "unavailable"));
    }
    a->in.temp_status = 1;
    a->in.temperature = 77;
    rows[HEALTH].update(rows + HEALTH, &info);
    ASSERT(strstr(help, "uncalibrated 77"));
#endif
    ASSERT(!__module_info_t7still.deinit() && removed == 1);
    return 0;
}

int contracts(void) {
    CHECK_FN(config_tests);
    CHECK_FN(packing);
    CHECK_FN(images);
    CHECK_FN(sequences);
    CHECK_FN(readiness_tests);
    CHECK_FN(menu_tests);
    return 0;
}
#ifndef ARM_LAB
int main(void) {
    int rc = contracts();
    printf("Host contracts: %d assertions, failure line %d\n", checks, rc);
    return rc ? 1 : 0;
}
#else
// ML formats menu strings on the host only. No libc in the ARM test image.
int snprintf(char *buf, size_t size, const char *fmt, ...) {
    (void)buf;
    (void)size;
    (void)fmt;
    return 0;
}
__attribute__((used, retain)) int result_count(void) { return checks; }
#endif
