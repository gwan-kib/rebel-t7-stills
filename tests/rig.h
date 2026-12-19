// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "adapter.h"
typedef struct {
    int tv, focus, alt;
    int old_tv, old_focus, old_alt;
    int count, restores, moves;
    bool fail_step, fail_shot, fail_restore, fail_begin;
    enum status ended;
    Shot shots[40];
} Rig;
static bool begin(void *ctx, uint32_t group, int count) {
    Rig *r = ctx;
    if (r->fail_begin || !group || count < 1)
        return false;
    r->old_tv = r->tv;
    r->old_focus = r->focus;
    r->old_alt = r->alt;
    r->count = 0;
    return true;
}
static bool step(void *ctx, int d) {
    Rig *r = ctx;
    r->focus += d;
    r->moves++;
    return !r->fail_step;
}
static bool expose(void *ctx, const Shot *s) {
    Rig *r = ctx;
    r->tv = r->old_tv - 8 * s->ev;
    r->alt = s->recovery_iso;
    if (r->fail_shot)
        return false;
    if (r->count < 40)
        r->shots[r->count] = *s;
    r->count++;
    return true;
}
static bool restore(void *ctx, enum status why) {
    Rig *r = ctx;
    r->restores++;
    r->ended = why;
    if (r->fail_restore)
        return false;
    r->tv = r->old_tv;
    r->focus = r->old_focus;
    r->alt = r->old_alt;
    return true;
}
static Driver rig_driver(Rig *r) { return (Driver){r, begin, step, expose, restore}; }
static Inputs ready(void) {
    return (Inputs){.mode = LIVE,
                    .can_capture = true,
                    .can_step = true,
                    .can_confirm = true,
                    .can_bracket = true,
                    .can_dual = true,
                    .manual = true,
                    .raw = true,
                    .metered = true,
                    .ready = true,
                    .memory_kib = 256,
                    .storage_frames = 1000,
                    .frame_ms = 20,
                    .exposure = {.iso = 100, .iso_seen = true, .tv = 112}};
}
static void select_row(struct menu_entry *rows, int k, int d) { rows[k].select(rows[k].priv, d); }
